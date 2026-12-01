#!/usr/bin/env python3
"""The work branch and the task worktree of a dev task (docs/specs/my-agent/gates-g3.md, "Task branch cleanup after the commit").

usage: task-branch.py worktree --location TASK_LOCATION --task-id ID
       task-branch.py cleanup  --location TASK_LOCATION --task TASK_FOLDER

TASK_LOCATION is the folder the task runs in (a git work tree top), TASK_FOLDER the absolute task folder
`<TASK_LOCATION>/<task_dir>/<task-id>`. Standard library only. Every git call is a list argument (no shell) with
GIT_TERMINAL_PROMPT=0. No network call, no forced form, no branch deletion that git does not allow (`git branch -d`).

The record is in the repository's git config, on the branch itself (`intake.py work-branch` writes the first two):
  branch.my-agent-task/<id>.my-agent-task      the task ID
  branch.my-agent-task/<id>.my-agent-base      the branch it came from, or `(detached)`
  branch.my-agent-task/<id>.my-agent-worktree  the absolute path of the task worktree (`worktree` only)
`git branch -d` removes the branch's config section, so the record goes with the branch. A branch the person made has none.

worktree: `git worktree add -b my-agent-task/<id> <location>/.claude/worktrees/task-<id>` and the three keys. One line:
  `task-worktree: created <path> on my-agent-task/<id> (from <base>)` (exit 0), `task-worktree: not created: <first
  stderr line>` (exit 1); `; not recorded: <first stderr line>` follows when a config write failed (exit 0).

cleanup: after the task commit, brings the repository back to where the task started. One line, exit 0 done or nothing
  to do, 1 kept (nothing more is done; what already ran stays), 2 bad arguments.
  `task-branch: nothing to do (<reason>)`: no `Delivered: commit:<sha>` line in `<task folder>/intake.md`; the branch
  checked out at the location has no `my-agent-task` key; for a work branch the key is not this task's ID; for a task
  worktree the `my-agent-worktree` key is not the location (the task ID is not compared there: the worktree's ID was
  made in the old session).
  The task commit: the sha of `Delivered: commit:<sha>` (full or abbreviated; with several such lines in intake.md the
  last one counts, a task that went on after `Status: done` delivers again) is resolved in the repository before any
  step below, for the work branch and the task worktree alike. It is kept, with nothing moved, switched, removed or
  deleted, when the sha does not resolve to one commit (`the task commit <sha> cannot be resolved`: unknown, or an
  abbreviation that is ambiguous) or when the branch tip is not that commit (`<work> has commits after the task
  commit`: they were not judged).
  Work branch: (1) any path `git status --porcelain=v1 -z -uall` shows, except under the task folder, keeps it;
  (2) the target is the recorded base (`(detached)`: the local branch of `refs/remotes/origin/HEAD`); (3) a target that
  lacks the commit is moved forward with `git fetch --no-recurse-submodules . <work>:refs/heads/<target>` (no
  submodule fetch, whatever the person's `fetch.recurseSubmodules`) when it is an ancestor of the work branch (git
  refuses a branch checked out elsewhere), else kept; (4) `git switch <target>`; (5) `git branch -d`.
  Task worktree: every git call is `git -C <main checkout>` (the first `git worktree list --porcelain` entry). (1) It
  is kept unless the main checkout has the task log copy (`<task_dir>/<task-id>/`); (2) a target (as above) that lacks
  the commit is moved with `git merge --ff-only` when the main checkout is on it with no leftover change (the copy is
  not one), else kept; with the commit already on the target nothing is checked or moved, whatever the main checkout is
  on; (3) `git -c status.showUntrackedFiles=normal worktree remove` (it refuses a worktree with an untracked file; the
  option keeps the person's git config from hiding one; git does not count git-ignored files, so it also deletes the
  git-ignored files in the worktree, such as `.env.local`: only the task folder is copied to the main checkout
  before); (4) `git branch -d`, which compares with the target through
  `-c` options for that one call when the branch has no upstream of its own (`branch.<work>.merge`). When (4) is
  refused after (3) the kept line names the branch alone and ends with `this session's folder is gone, close this
  session`; the other kept lines do not.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
from ma_path import same, under  # noqa: E402

PREFIX = 'my-agent-task/'
TASK_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')
DELIVERED = re.compile(r'(?m)^Delivered:[ \t]*commit:([0-9A-Fa-f]+)')
DETACHED = '(detached)'
GIT_TIMEOUT = 60
SHOWN_PATHS = 5
NOT_MINE = 'not a branch this task made'


class Bad(Exception):
    """A bad argument (exit 2)."""


class Nothing(Exception):
    """Nothing to do (exit 0); the text is the reason."""


class Kept(Exception):
    """A step that stops the cleanup (exit 1); the text is the reason."""


def git(folder, *args):
    """(returncode, stdout, stderr); (127, '', cause) when git cannot run."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
    try:
        r = subprocess.run(['git', '-C', str(folder), *args], capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=GIT_TIMEOUT, env=env, cwd=str(folder))
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, '', str(exc)
    return r.returncode, r.stdout, r.stderr


def first_line(err, code):
    return next((line.strip() for line in err.splitlines() if line.strip()), f'git exited {code}')


def config_get(folder, key):
    code, out, _ = git(folder, 'config', '--get', key)
    return out.strip() if code == 0 else ''


def current_branch(folder):
    code, out, _ = git(folder, 'branch', '--show-current')
    return out.strip() if code == 0 else ''


def branch_exists(folder, name):
    return git(folder, 'show-ref', '--verify', '--quiet', f'refs/heads/{name}')[0] == 0


def short(folder, ref):
    return git(folder, 'rev-parse', '--short', ref)[1].strip()


def say(text, code=0):
    print(text)
    return code


def absolute_dir(value, what):
    path = Path(value)
    if not path.is_absolute() or not path.is_dir():
        raise Bad(f'{what} must be an absolute path of an existing folder')
    return path.resolve()


# ---- worktree ---------------------------------------------------------------------------------------------------

def make_worktree(args):
    loc = absolute_dir(args.location, '--location')
    if not TASK_ID.fullmatch(args.task_id):
        raise Bad('--task-id must be letters, digits, `.`, `_` and `-`, starting with a letter or digit')
    if git(loc, 'rev-parse', '--is-inside-work-tree')[0] != 0:
        raise Bad('--location must be a git work tree')
    branch = f'{PREFIX}{args.task_id}'
    base = current_branch(loc) or DETACHED
    path = loc / '.claude' / 'worktrees' / f'task-{args.task_id}'
    code, _, err = git(loc, 'worktree', 'add', '-b', branch, str(path))
    if code != 0:
        return say(f'task-worktree: not created: {first_line(err, code)}', 1)
    note = ''
    # the `my-agent-task` key goes last: it is the one that lets the branch be touched at the end
    for name, value in (('my-agent-worktree', str(path)), ('my-agent-base', base), ('my-agent-task', args.task_id)):
        code, _, err = git(loc, 'config', f'branch.{branch}.{name}', value)
        if code != 0:
            note = f'; not recorded: {first_line(err, code)}'
            break
    return say(f'task-worktree: created {path} on {branch} (from {base}){note}')


# ---- cleanup ----------------------------------------------------------------------------------------------------

def leftovers(folder, task_folder):
    """The paths `git status` shows in `folder`, less those under `task_folder`. Raises Kept when git fails."""
    code, top, err = git(folder, 'rev-parse', '--show-toplevel')
    if code != 0:
        raise Kept(f'git rev-parse refused: {first_line(err, code)}')
    code, out, err = git(folder, 'status', '--porcelain=v1', '-z', '-uall')
    if code != 0:
        raise Kept(f'git status refused: {first_line(err, code)}')
    entries = out.split('\0')
    paths, i = [], 0
    while i < len(entries):
        entry = entries[i]
        i += 1
        if len(entry) < 4:
            continue
        if entry[0] in 'RC' or entry[1] in 'RC':
            i += 1   # a rename or copy is followed by its source path
        path = entry[3:]
        if not under(Path(top.strip()) / path, task_folder):
            paths.append(path)
    return paths


def check_clean(folder, task_folder, what):
    paths = leftovers(folder, task_folder)
    if paths:
        shown = ', '.join(paths[:SHOWN_PATHS]) + (', ...' if len(paths) > SHOWN_PATHS else '')
        raise Kept(f'{what}uncommitted changes ({len(paths)} paths: {shown})')


def target_of(folder, base):
    """The local branch the task returns to; raises Kept when there is none."""
    if base == DETACHED:
        code, out, _ = git(folder, 'symbolic-ref', '--short', 'refs/remotes/origin/HEAD')
        name = out.strip()
        if code != 0 or not name.startswith('origin/') or len(name) == len('origin/'):
            raise Kept('started from a detached HEAD and origin has no default branch')
        target = name[len('origin/'):]
        if not branch_exists(folder, target):
            raise Kept(f'started from a detached HEAD and there is no local branch {target}')
        return target
    if not branch_exists(folder, base):
        raise Kept(f'the branch it came from, {base}, no longer exists')
    return base


def is_ancestor(folder, older, newer):
    code, _, err = git(folder, 'merge-base', '--is-ancestor', older, newer)
    if code > 1:
        raise Kept(f'git merge-base refused: {first_line(err, code)}')
    return code == 0


def advance(folder, work, tip, target, notes, checked_out=False):
    """Moves `target` to the task commit when it lacks it. True when it moved, False when it already had the commit.
    `checked_out`: the target is checked out in `folder` (a merge moves it); else a local fetch does."""
    if is_ancestor(folder, tip, f'refs/heads/{target}'):
        return False
    if not is_ancestor(folder, f'refs/heads/{target}', tip):
        n = git(folder, 'rev-list', '--count', f'{tip}..refs/heads/{target}')[1].strip()
        raise Kept(f'{target} has {n} commits the task commit lacks')
    if checked_out:
        code, _, err = git(folder, 'merge', '--ff-only', work)
    else:
        code, _, err = git(folder, 'fetch', '--no-recurse-submodules', '.', f'{work}:refs/heads/{target}')
    if code != 0:
        raise Kept(f'fast-forward of {target} refused: {first_line(err, code)}')
    notes.append(f'{target} was fast-forwarded to {short(folder, tip)}')
    return True


def check_task_commit(folder, work, delivered):
    """Raises Kept unless the tip of `work` is the commit `delivered` names (a full or abbreviated sha). It reads refs."""
    code, out, _ = git(folder, 'rev-parse', '--verify', '--quiet', f'{delivered}^{{commit}}')
    task_commit = out.strip()
    if code != 0 or not task_commit:
        raise Kept(f'the task commit {delivered} cannot be resolved')
    tip = git(folder, 'rev-parse', '--verify', '--quiet', f'refs/heads/{work}')[1].strip()
    if not tip:
        raise Kept(f'the tip of {work} cannot be read')
    if tip != task_commit:
        if is_ancestor(folder, task_commit, tip):
            raise Kept(f'{work} has commits after the task commit')
        raise Kept(f'{work} no longer holds the task commit (amended or reset)')


def cleanup(args):
    loc = absolute_dir(args.location, '--location')
    if not Path(args.task).is_absolute():
        raise Bad('--task must be an absolute path')
    task_folder = Path(args.task).resolve()
    try:
        text = (task_folder / 'intake.md').read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        text = ''
    found = DELIVERED.findall(text)
    if not found:
        raise Nothing('intake.md has no `Delivered: commit:` line')
    delivered = found[-1]
    if git(loc, 'rev-parse', '--is-inside-work-tree')[0] != 0:
        raise Nothing('not a git work tree')
    work = current_branch(loc)
    if not work or not work.startswith(PREFIX) or not config_get(loc, f'branch.{work}.my-agent-task'):
        raise Nothing(NOT_MINE)
    worktree = config_get(loc, f'branch.{work}.my-agent-worktree')
    if worktree:
        if not same(Path(worktree).resolve(), loc):
            raise Nothing(NOT_MINE)
        return clean_worktree(loc, task_folder, work, worktree, delivered)
    if config_get(loc, f'branch.{work}.my-agent-task') != task_folder.name:
        raise Nothing(NOT_MINE)
    return clean_work_branch(loc, task_folder, work, delivered)


def clean_work_branch(loc, task_folder, work, delivered):
    notes = []
    try:
        check_task_commit(loc, work, delivered)
        check_clean(loc, task_folder, '')
        base = config_get(loc, f'branch.{work}.my-agent-base')
        if not base:
            raise Kept('the branch it came from is not recorded')
        target = target_of(loc, base)
        tip = git(loc, 'rev-parse', f'refs/heads/{work}')[1].strip()
        moved = advance(loc, work, tip, target, notes)
        code, _, err = git(loc, 'switch', target)
        if code != 0:
            raise Kept(f'git switch {target} refused: {first_line(err, code)}')
        notes.append(f'switched to {target}')
        code, _, err = git(loc, 'branch', '-d', work)
        if code != 0:
            raise Kept(f'git branch -d refused: {first_line(err, code)}')
    except Kept as stop:
        return say(f'task-branch: kept {work}: {stop}' + ''.join(f'; {n}' for n in notes), 1)
    sha = short(loc, f'refs/heads/{target}')
    if moved:
        return say(f'task-branch: fast-forwarded {target} to {sha}, switched to {target}, deleted {work}')
    return say(f'task-branch: switched to {target} (already at {sha}), deleted {work}')


def main_checkout(loc):
    code, out, _ = git(loc, 'worktree', 'list', '--porcelain')
    first = out.splitlines()[0] if code == 0 and out.strip() else ''
    return Path(first[len('worktree '):]).resolve() if first.startswith('worktree ') else None


def clean_worktree(loc, task_folder, work, worktree, delivered):
    subject = f'worktree {worktree} and {work}'
    notes = []
    try:
        main = main_checkout(loc)
        if main is None or same(main, loc):
            raise Kept('the main checkout cannot be found')
        check_task_commit(main, work, delivered)
        try:
            rel = task_folder.relative_to(loc)
        except ValueError:
            raise Kept('the task folder is not inside the worktree')
        copy = main / rel
        if not copy.is_dir():
            raise Kept('the main checkout has no task log copy')
        base = config_get(main, f'branch.{work}.my-agent-base')
        if not base:
            raise Kept('the branch it came from is not recorded')
        target = target_of(main, base)
        tip = git(main, 'rev-parse', f'refs/heads/{work}')[1].strip()
        if not is_ancestor(main, tip, f'refs/heads/{target}'):
            # only a base that lacks the commit has to move, so only then does the main checkout's state matter
            if current_branch(main) != target:
                raise Kept(f'the main checkout is on {current_branch(main) or DETACHED}, not {target}')
            check_clean(main, copy, 'the main checkout has ')
            advance(main, work, tip, target, notes, checked_out=True)
        # the person's `status.showUntrackedFiles=no` would make git forget an untracked file and delete it
        code, _, err = git(main, '-c', 'status.showUntrackedFiles=normal', 'worktree', 'remove', worktree)
        if code != 0:
            raise Kept(f'git worktree remove refused: {first_line(err, code)}')
        subject = work
        notes.append(f'worktree {worktree} removed')
        # with no upstream `-d` compares with HEAD, which may be on another branch: compare with the target instead
        against = [] if config_get(main, f'branch.{work}.merge') else [
            '-c', f'branch.{work}.remote=.', '-c', f'branch.{work}.merge=refs/heads/{target}']
        code, _, err = git(main, *against, 'branch', '-d', work)
        if code != 0:
            raise Kept(f'git branch -d refused: {first_line(err, code)}')
    except Kept as stop:
        line = f'task-branch: kept {subject}: {stop}' + ''.join(f'; {n}' for n in notes)
        if subject == work:   # the worktree is gone: the session's folder is too
            line += "; this session's folder is gone, close this session"
        return say(line, 1)
    return say(f"task-branch: removed worktree {worktree} and deleted {work}; this session's folder is gone, close this session")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    w = sub.add_parser('worktree')
    w.add_argument('--location', required=True)
    w.add_argument('--task-id', required=True)
    c = sub.add_parser('cleanup')
    c.add_argument('--location', required=True)
    c.add_argument('--task', required=True)
    args = parser.parse_args()
    try:
        return make_worktree(args) if args.command == 'worktree' else cleanup(args)
    except Bad as exc:
        print(f'task-branch: {exc}', file=sys.stderr)
        return 2
    except Nothing as exc:
        return say(f'task-branch: nothing to do ({exc})')


if __name__ == '__main__':
    sys.exit(main())
