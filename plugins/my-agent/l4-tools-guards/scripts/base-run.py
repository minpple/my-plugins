#!/usr/bin/env python3
"""Run named tests against the base commit of a task and append the raw result to a work file (docs/specs/my-agent/records-and-coder-notes.md, "Coder notes").

usage: base-run.py --task TASK_FOLDER --out OUT --test PATH [--test PATH ...] [--time-limit SECONDS] -- COMMAND WORD...

TASK_FOLDER is the absolute task folder. OUT is an absolute file inside `<TASK_FOLDER>/work/` (its folder must exist).
Each PATH is an absolute test file inside the task location (`Location:` of `<TASK_FOLDER>/intake.md`). SECONDS defaults to 600.

The base is the last `base:` line of `<TASK_FOLDER>/run-log.md`: its `commit=`, and its `dirty=` value when that is neither
`clean` nor `-`. The script makes a temporary shared clone of the task location's repository, checks the base commit out
detached, and copies only the named test files from the working tree to the same relative place in the clone. Every other
file comes from the base commit. The command runs there without a shell, in a new process group, with the folder of the
task location (and each word that is or starts with it, or whose value after `=` does) replaced by its place in the clone. Nothing in the task location
is written: no git command here changes its tree, index, branches or `.git`. The clone is removed on every path.

Appends to OUT one block:
  `--- base run <YYYY-MM-DD HH:MM:SS> base <short sha>` (then ` (base recorded dirty: <value>)` when dirty)
  `$ <command as given>`, the unedited output (stdout and stderr merged), and `exit <code>`
  (on a time-out the last line is `timeout after <n> s` instead).
Prints one line: `base-run: wrote <OUT>; <result line>`, the result line being the last output line that starts with
`OK` or `FAILED`, else the last non-empty line, or `timeout after <n> s`.
exit: 0 the tests ran (passed or failed), 1 a time-out (the process group is killed), 2 missing or invalid input (nothing
is written), 3 the copy cannot be made or the command cannot start.
"""
import argparse
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import ma_logline  # noqa: E402

GIT_TIMEOUT = 120   # seconds for each git command


class Refused(Exception):
    """Invalid input (exit 2)."""


class CopyFailed(Exception):
    """The copy cannot be made or the command cannot start (exit 3)."""


def say(text: str, code: int = 0) -> int:
    print(f'base-run: {text}')
    return code


def git(cwd, *args):
    try:
        r = subprocess.run(['git', '-C', str(cwd), *args], capture_output=True, text=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as e:
        raise CopyFailed(f'git {args[0]}: {e}')
    return r


def location_of(task: Path) -> Path:
    try:
        text = (task / 'intake.md').read_text(encoding='utf-8')
    except OSError:
        raise Refused(f'no intake.md in {task}')
    for line in text.splitlines():
        if line.startswith('Location:'):
            value = line.partition(':')[2].strip()
            if value:
                return Path(value).resolve()
    raise Refused(f'no Location: line in {task / "intake.md"}')


def base_of(task: Path):
    """(commit, dirty value or '') of the last `base:` line of the run-log."""
    last = None
    for kind, fields in ma_logline.read(task / 'run-log.md'):
        if kind == 'base':
            last = fields
    if last is None or not last.get('commit') or last.get('commit') == '-':
        raise Refused(f'no base line in {task / "run-log.md"}')
    dirty = last.get('dirty', '')
    return last['commit'], '' if dirty in ('', 'clean', '-') else dirty


def inside(path: Path, folder: Path) -> bool:
    return folder == path or folder in path.parents


def check_input(a, command):
    if not a.test:
        raise Refused('no --test given')
    if not command:
        raise Refused('no command given after --')
    task = Path(a.task).resolve()
    if not task.is_dir():
        raise Refused(f'--task {a.task} is not a folder')
    out = Path(a.out)
    work = (task / 'work').resolve()
    out_parent = out.parent.resolve()
    if not out.is_absolute() or not inside(out_parent, work):
        raise Refused(f'--out {a.out} is outside {work}/')
    if not out_parent.is_dir():
        raise Refused(f'--out {a.out}: its folder does not exist')
    if out.is_dir():
        raise Refused(f'--out {a.out} is a folder')
    loc = location_of(task)
    commit, dirty = base_of(task)
    top = git(loc, 'rev-parse', '--show-toplevel')
    if top.returncode != 0:
        raise Refused(f'{loc} is not a git work tree')
    top = Path(top.stdout.strip()).resolve()
    sha = git(top, 'rev-parse', '--verify', '--quiet', f'{commit}^{{commit}}')
    if sha.returncode != 0:
        raise Refused(f'base commit {commit} does not resolve in {top}')
    tests = []
    for t in a.test:
        p = Path(t)
        if not p.is_absolute():
            raise Refused(f'--test {t} is not an absolute path')
        if not p.is_file():
            raise Refused(f'--test {t} does not exist')
        p = p.resolve()
        if not inside(p, loc) or p == loc:
            raise Refused(f'--test {t} is outside the task location {loc}')
        tests.append(p)
    short = git(top, 'rev-parse', '--short', sha.stdout.strip()).stdout.strip() or commit[:7]
    return out, loc, top, sha.stdout.strip(), short, dirty, tests


def make_copy(top: Path, sha: str) -> Path:
    try:
        copy = Path(tempfile.mkdtemp(prefix='base-run-')).resolve()
    except OSError as e:
        raise CopyFailed(f'no temporary folder: {e}')
    try:
        r = subprocess.run(['git', 'clone', '-q', '--shared', '--no-checkout', str(top), str(copy / 'repo')],
                           capture_output=True, text=True, timeout=GIT_TIMEOUT)
        if r.returncode != 0:
            raise CopyFailed(f'git clone failed: {r.stderr.strip()}')
        r = git(copy / 'repo', 'checkout', '-q', '--detach', sha)
        if r.returncode != 0:
            raise CopyFailed(f'git checkout of {sha} failed: {r.stderr.strip()}')
    except BaseException:
        shutil.rmtree(copy, ignore_errors=True)
        raise
    return copy


def swap_words(command, loc: Path, new_loc: Path):
    """Replace the location in each word that is or starts with it, or whose value after the first `=` is or starts with it."""
    old, new = str(loc), str(new_loc)

    def swap(w):
        return new + w[len(old):] if w == old or w.startswith(old + '/') else w

    words = []
    for w in command:
        if '=' in w and not (w == old or w.startswith(old + '/')):
            name, _, value = w.partition('=')
            w = f'{name}={swap(value)}'
        words.append(swap(w))
    return words


def run_command(words, cwd: Path, limit: int):
    """(output, exit code), or (output, None) on a time-out."""
    try:
        proc = subprocess.Popen(words, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, start_new_session=True)
    except OSError as e:
        raise CopyFailed(f'could not start {words[0]}: {e.strerror or e}')
    try:
        out, _ = proc.communicate(timeout=limit)
        return out.decode('utf-8', errors='replace'), proc.returncode
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        out, _ = proc.communicate()
        return out.decode('utf-8', errors='replace'), None


def result_line(output: str) -> str:
    lines = [ln for ln in output.splitlines() if ln.strip()]
    for ln in reversed(lines):
        if ln.startswith('OK') or ln.startswith('FAILED'):
            return ln
    return lines[-1] if lines else '(no output)'


def run(a, command) -> int:
    try:
        out, loc, top, sha, short, dirty, tests = check_input(a, command)
    except Refused as e:
        return say(f'{e}; nothing written', 2)
    except CopyFailed as e:
        return say(f'{e}; nothing written', 3)
    copy = None
    try:
        copy = make_copy(top, sha)
        new_loc = copy / 'repo' / loc.relative_to(top)
        for t in tests:
            target = new_loc / t.relative_to(loc)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(t, target)
        output, code = run_command(swap_words(command, loc, new_loc), new_loc, a.time_limit)
    except (CopyFailed, OSError) as e:
        return say(f'{e}; copy removed', 3)
    finally:
        if copy is not None:
            shutil.rmtree(copy, ignore_errors=True)
    head = f'--- base run {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} base {short}'
    if dirty:
        head += f' (base recorded dirty: {dirty})'
    tail = f'timeout after {a.time_limit} s' if code is None else f'exit {code}'
    body = output if output == '' or output.endswith('\n') else output + '\n'
    try:
        with open(out, 'a', encoding='utf-8') as f:
            f.write(f'{head}\n$ {" ".join(command)}\n{body}{tail}\n')
    except OSError as e:
        return say(f'could not write {out}: {e}', 3)
    result = f'timeout after {a.time_limit} s' if code is None else result_line(output)
    say(f'wrote {out}; {result}')
    return 1 if code is None else 0


def main() -> int:
    argv = sys.argv[1:]
    command = []
    if '--' in argv:
        i = argv.index('--')
        argv, command = argv[:i], argv[i + 1:]
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--task', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--test', action='append', default=[])
    p.add_argument('--time-limit', type=int, default=600)
    try:
        a = p.parse_args(argv)
    except SystemExit:
        return 2
    return run(a, command)


if __name__ == '__main__':
    sys.exit(main())
