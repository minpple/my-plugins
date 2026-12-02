#!/usr/bin/env python3
"""Plugin hook (hooks.json, PreToolUse: Bash|Edit|Write|NotebookEdit): commit or deliver only on fresh verdicts
(docs/specs/my-agent/gates-g3.md, "Verdict freshness"; P11); also the main session's write guard for the check record (docs/specs/my-agent/gates-guards.md, "Record deny").

Runs in every session where the plugin is on, so it first narrows down: no task found passes (a `.active` without
`task:` warns, before the session check); a `.active` whose `session:` differs from the input `session_id` (both set)
passes. Then the G3 record deny below, for the main session and for subagents alike; only then a call from inside a
subagent (`agent_id` in the input) passes.

G3 record deny (docs/specs/my-agent/gates-g3.md, "Record deny for the G3 answer"; Q49): a call that writes `<task folder>/g3-answer.json`
or runs the hook `g3-answer.py` is denied (`ma_g3.RECORD_DENY`); so is a Bash command whose write targets cannot be told
while the person's G3 answer is unused (`ma_g3.UNKNOWN_DENY`, `ma_g3.deny_reason`). Each deny writes one `guard:` line
(`agent=main`, or the subagent's type and id); a failed write never changes the decision. The `checks.md` deny and the
freshness logic below stay main-session only.

Record deny: while a task is active, a main-session call that writes `<task folder>/checks.md` or a path under
`<task folder>/checks/` is denied before the freshness logic (Edit, Write and NotebookEdit by their path; Bash by
`ma_bash.write_targets` plus `ma_bash.interpreter_writes`, a command whose targets cannot be told is left to the
freshness logic; a Codex patch or an Antigravity write arrives as one input per target). Only `check-commands.py`
writes them. The deny writes one `guard:` line (`hook=verdict-fresh-check agent=main`); a failed write never changes
the decision.

A stale result on a commit (or a command that may be one) gets `ask` (the G2 dialog) naming the judgment; a stale
deliver stays `deny`, also when the same command line holds a commit. A command that does not parse but has the
commit shape is scanned leniently on its raw text: a literal cp, mv or rsync with an argument under the task folder's
`work/` or `deliverable/` (relative paths resolved against the cwd and every literal `cd`/`pushd` target before it)
counts as a deliver, so a stale result denies instead of asking. Limits: a relative path after a `cd` to a variable is
not followed, and an argument containing `$` (such as `cp $F /x`) is skipped, so a variable source is not recognised.
On Codex an `ask` is not shown as a dialog: it stops the call with exit 2 and writes a G2 `ask` line (`ma_g2`, via
`ma_host.emit`); one `answer gate=G2` line releases one call. The Claude Code output is unchanged.

Applies while a task is active, to a `git commit` and to the G3 deliver: any write into the task folder's
`deliverable/` (the default save place, accept.md), and a Bash cp, mv or rsync from the task folder's `work/` or `deliverable/` to a place outside
`<location>/<task_dir>/` (other copy forms and plain reads do not count). It needs `verify.md` starting
`Verdict: ALL PASS` and `review.md` starting
`BLOCKER 0`, both no older than the newest changed file: git changes outside `<task_dir>/`, plus the task folder's
`work/` (and `deliverable/` when the deliver leaves the task folder; a copy into `deliverable/` does not count the
copies made just before it). The files of the records step (docs/specs/my-agent/records-and-coder-notes.md, "Project records";
`ma_records.exempt`, listed with their sha256 in `records-step.json`) do not count as the step wrote them: a file the
step added is left out, a file whose status line the step changed counts with its mtime from `records-before.json`, and
a file whose hash no longer matches counts as any other change. A `verify.md` older than a change is accepted when `review.md` is newer than every change
and has `## Applied after review`, unless that exception is voided (next paragraph). No `.active`, or another command →
exit 0 at once (a `.active` without `task:` prints a warning, C9). Any error → exit 2 (blocked).

Applied-line check (docs/specs/my-agent/gates-g3.md, "Verdict freshness"): when the `verify.md` exception applies and no
`call:`, `start:` or `inline:` line of `my-agent:reviewer` (or `my-agent-reviewer`) in the task's `run-log.md` is newer than the newest changed file (no Review ran
after the change), each `## Applied after review` line is tested against each BLOCKER and SHOULD-FIX finding of the
same `review.md` by the `findings.py` location rules (`ma_schema.finding_applied`: a file-only line matches every finding
of that file, a `<path>:<line>` line does not match another line). The first match voids the exception: a commit gets
`ask`, a deliver is denied, naming the line and the finding. A reviewer call newer than the change skips the check (a
Review-only rerun). Limit: a fix that no Applied line names, or one listed under another finding's location, cannot be
caught mechanically.
"""
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import ma_active  # noqa: E402
import ma_bash  # noqa: E402
import ma_g3  # noqa: E402
import ma_host  # noqa: E402
import ma_logline  # noqa: E402
import ma_records  # noqa: E402
import ma_schema  # noqa: E402
from ma_path import under  # noqa: E402

REVIEWER_NAMES = ('my-agent:reviewer', 'my-agent-reviewer')   # Claude Code and host (Codex, Antigravity) names
REASON = 'Task {task}: {why} Before G3, get Verify ALL PASS and Review BLOCKER 0 again as the latest results.'
ASK_OLDER = 'my-agent verdict gate: {name} is older than {file}; allow the commit only if it is your own change, not the task\'s'
ASK_NOT_PASS = ('my-agent verdict gate: {name} does not start with {line}; '
                'allow the commit only if it is your own change, not the task\'s')
ASK_APPLIED = ('my-agent verdict gate: the `## Applied after review` line "- {line}" matches {finding} of review.md, '
               'and no Review ran after the change; allow the commit only if it is your own change, not the task\'s')
ASK_UNPARSED = 'my-agent verdict gate: cannot parse the command; allow it only if it is your own commit, not the task\'s'


def first_line(path: Path) -> str:
    try:
        with path.open(encoding='utf-8') as f:
            return f.readline().strip()
    except (OSError, UnicodeDecodeError):
        return ''


def files_in(d: Path):
    return [p for p in d.rglob('*') if p.is_file()] if d.is_dir() else []


def mtime(p: Path) -> float:
    return p.stat().st_mtime


def changed_files(active, with_deliverable: bool = True) -> list:
    """`(path, mtime)` of the files the verdicts must be newer than (see module docstring). The files of the records
    step (`ma_records.exempt`) are left out when the step added them and count with their mtime before the step when it
    changed them."""
    L, agent = active.location, active.task_dir.parent   # agent: the records folder, resolved by the reader
    step = {p.resolve(): before for p, before in ma_records.exempt(L, active.task_dir).items()}
    out = [(p, mtime(p)) for p in files_in(active.task_dir / 'work')
           + (files_in(active.task_dir / 'deliverable') if with_deliverable else [])]
    if (L / '.git').exists():
        r = subprocess.run(['git', '-C', str(L), 'status', '--porcelain', '-uall', '-z'],
                           capture_output=True, text=True, timeout=20)
        if r.returncode != 0:
            raise RuntimeError(f'git status failed: {r.stderr.strip()}')
        entries = r.stdout.split('\0')
        i = 0
        while i < len(entries):
            e = entries[i]
            i += 1
            if len(e) < 4:
                continue
            if e[0] in 'RC':
                i += 1          # -z: the rename source follows as its own entry
            p = (L / e[3:]).resolve()
            if under(p, agent) or not p.is_file():
                continue
            if p in step:
                if step[p] is not None:
                    out.append((p, step[p]))
                continue
            out.append((p, mtime(p)))
    return out


def reviewer_after(task_dir: Path, newest: float) -> bool:
    """A `call:`, `start:` or `inline:` line of the reviewer (`my-agent:reviewer` or `my-agent-reviewer`) in the run-log
    is newer than `newest` (epoch seconds)."""
    return any(at > newest for _stamp, at in ma_schema.agent_stamps(task_dir / 'run-log.md', REVIEWER_NAMES))


def applied_match(review_text: str):
    """(Applied line, 'SEVERITY where') of the first Applied line that names a BLOCKER or SHOULD-FIX finding, else None."""
    findings = [f for f in ma_schema.review_findings(review_text) if f[0] != 'NITPICK']
    for line in ma_schema.review_applied(review_text):
        for sev, where, _text, _mark in findings:
            if ma_schema.finding_applied(where, [line]):
                return line, f'{sev} {where}'
    return None


def stale_result(active, changed: list):
    """None when fresh; else ('not-pass', 'verify.md'|'review.md', pass line), ('older', 'verify.md'|'review.md', newest file)
    or ('applied', 'review.md', (Applied line, finding))."""
    verify, review = active.task_dir / 'verify.md', active.task_dir / 'review.md'
    if first_line(verify) != ma_schema.VERIFY_PASS:
        return 'not-pass', 'verify.md', ma_schema.VERIFY_PASS
    if first_line(review) != ma_schema.REVIEW_PASS:
        return 'not-pass', 'review.md', ma_schema.REVIEW_PASS
    newest_file, newest = max(changed, key=lambda c: c[1], default=(None, 0))
    if review.stat().st_mtime < newest:
        return 'older', 'review.md', newest_file
    if verify.stat().st_mtime < newest:
        try:
            review_text = review.read_text(encoding='utf-8')
            applied = ma_schema.has_section(review_text, ma_schema.APPLIED_AFTER_REVIEW)
        except (OSError, UnicodeDecodeError):
            review_text, applied = '', False
        if not applied:
            return 'older', 'verify.md', newest_file
        if not reviewer_after(active.task_dir, newest):
            hit = applied_match(review_text)
            if hit:
                return 'applied', 'review.md', hit
    return None


def deliver_why(stale) -> str:
    kind, name, extra = stale
    if kind == 'not-pass':
        return f'The first line of {name} is not `{extra}`.'
    if kind == 'applied':
        return f'The Applied after review line "- {extra[0]}" matches {extra[1]} of {name}, and no Review ran after the change.'
    return f'A file changed after {name}.'


def ask_reason(active, stale, unparsed: bool) -> str:
    kind, name, extra = stale
    if unparsed:
        return ASK_UNPARSED
    if kind == 'not-pass':
        return ASK_NOT_PASS.format(name=name, line=extra)
    if kind == 'applied':
        return ASK_APPLIED.format(line=extra[0], finding=extra[1])
    p = Path(extra)
    try:
        rel = os.path.relpath(p, active.location) if under(p, active.location) else p
    except ValueError:
        rel = p
    return ASK_OLDER.format(name=name, file=rel)


_PIECE_SPLIT = re.compile(r'&&|\|\||\$\(|[;|&\n)`]')
_COPY_WORDS = ('cp', 'mv', 'rsync')


def raw_task_copy(cmd: str, cwd: Path, T: Path):
    """Lenient scan of a command that does not parse: the first cp, mv or rsync argument under `T/work` or
    `T/deliverable`, else None. The destination is not read (a copy whose destination is unknown counts)."""
    try:
        text = ma_bash._strip_heredocs(cmd)
    except ValueError:
        text = cmd
    folders = [cwd]
    for piece in _PIECE_SPLIT.split(text):
        try:
            words = shlex.split(piece)
        except ValueError:
            words = piece.split()
        if not words:
            continue
        name = os.path.basename(words[0])
        if name in ('cd', 'pushd'):
            args = [w for w in words[1:] if not w.startswith('-')]
            if args and '$' not in args[0] and '`' not in args[0]:
                folders += [(f / os.path.expanduser(args[0])).resolve() for f in list(folders)]
        elif name in _COPY_WORDS:
            for w in words[1:]:
                if w.startswith('-') or '$' in w:
                    continue
                for f in folders:
                    p = (f / os.path.expanduser(w)).resolve()
                    if under(p, T / 'work') or under(p, T / 'deliverable'):
                        return p
    return None


def applies(tool: str, ti: dict, cwd: Path, active, commit: bool = True):
    """None when the call is neither a commit nor a deliver (`commit=False`: not a deliver); else whether `deliverable/` counts as changed."""
    T, agent = active.task_dir, active.task_dir.parent   # agent: the records folder, resolved by the reader
    deliverable = T / 'deliverable'
    if tool in ('Edit', 'Write', 'NotebookEdit'):
        raw = ti.get('file_path') or ti.get('notebook_path') or ''
        p = Path(os.path.expanduser(raw))
        return False if under((p if p.is_absolute() else cwd / p).resolve(), deliverable) else None
    if tool != 'Bash':
        return None
    cmd = ti.get('command') or ''
    if commit and any(s in ('commit', '?') for s in ma_bash.git_subcommands(cmd)):
        return True
    targets = ma_bash.write_targets(cmd, cwd)
    from_task = any(under(s, T / 'work') or under(s, deliverable)
                    for s in ma_bash.copy_sources(cmd, cwd))   # cp, mv, rsync sources only
    if targets is None:
        if from_task or (not commit and '?' in ma_bash.git_subcommands(cmd) and raw_task_copy(cmd, cwd, T)):
            return True
        return None
    if from_task and any(not under(t, agent) for t in targets):
        return True
    return False if any(under(t, deliverable) for t in targets) else None


def writes_record(tool, ti: dict, cwd: Path, active) -> bool:
    """The call writes the check record `T/checks.md` or a path under `T/checks/`."""
    T = active.task_dir
    if tool in ('Edit', 'Write', 'NotebookEdit'):
        raw = ti.get('file_path') or ti.get('notebook_path') or ''
        paths = [(lambda p: (p if p.is_absolute() else cwd / p).resolve())(Path(os.path.expanduser(raw)))] if raw else []
    elif tool == 'Bash':
        cmd = ti.get('command') or ''
        paths = (ma_bash.write_targets(cmd, cwd) or []) + (ma_bash.interpreter_writes(cmd, cwd) or [])
    else:
        return False
    return any(ma_schema.is_record_path(p, T) for p in paths)


def judge(inp):
    """Hook output (deny, ask or a system message) for one Claude-shaped input, or None to let the call through."""
    if not isinstance(inp, dict):
        raise ValueError('hook input is not an object')
    sub = ma_active.in_subagent(inp)
    broken = []
    active = ma_active.find_active(inp.get('cwd') or os.getcwd(), broken=broken)
    if active is None:
        return {'systemMessage': ma_active.BROKEN.format(path=broken[0])} if broken and not sub else None
    if not ma_active.owns(active, inp):
        return None
    cwd = Path(inp.get('cwd') or os.getcwd()).resolve()
    why = ma_g3.deny_reason(inp.get('tool_name'), inp.get('tool_input'), cwd, active)   # main session and subagents
    if why:
        ma_logline.log_guard(active, 'verdict-fresh-check', (inp.get('agent_type') or 'subagent') if sub else 'main',
                             (inp.get('agent_id') or '-') if sub else '-', inp.get('tool_name') or '-', 'deny', why,
                             inp.get('cwd') or '-')
        return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                       'permissionDecisionReason': why}}
    if sub:
        return None
    if writes_record(inp.get('tool_name'), inp.get('tool_input') or {}, cwd, active):
        why = ma_schema.RECORD_DENY.format(task=active.task, folder=active.task_dir)
        ma_logline.log_guard(active, 'verdict-fresh-check', 'main', '-', inp.get('tool_name') or '-', 'deny', why,
                             inp.get('cwd') or '-')
        return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                       'permissionDecisionReason': why}}
    mode = applies(inp.get('tool_name'), inp.get('tool_input') or {}, cwd, active)
    if mode is None:
        return None
    stale = stale_result(active, changed_files(active, mode))
    if not stale:
        return None
    ti_cmd = (inp.get('tool_input') or {}).get('command') or ''
    subs = ma_bash.git_subcommands(ti_cmd) \
        if inp.get('tool_name') == 'Bash' else []
    if any(x in ('commit', '?') for x in subs) and applies(inp.get('tool_name'), inp.get('tool_input') or {}, cwd, active, commit=False) is None:
        decision, reason = 'ask', ask_reason(active, stale, '?' in subs)
    else:
        why = deliver_why(stale)
        seen = raw_task_copy(ti_cmd, cwd, active.task_dir) if '?' in subs else None
        if seen:
            kind, name, _ = stale
            what = 'is not a pass' if kind == 'not-pass' else 'a file changed after it'
            why = (f'The unparsed command copies {os.path.relpath(seen, cwd) if under(seen, cwd) else seen} '
                   f'from the task folder while {name} {what}.')
        decision, reason = 'deny', REASON.format(task=active.task, why=why)
    return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': decision,
                                   'permissionDecisionReason': reason}}


def main() -> int:
    try:
        call = ma_host.parse(sys.stdin.read())
        out = None
        for inp in call.inps:   # one per target path of a Codex patch; the first deny wins
            out = ma_host.stronger(out, judge(inp))
            if ma_host.decision(out) == 'deny':
                break
        return ma_host.emit(call, out)
    except Exception as e:   # block the call: exit 2 is a blocking error for PreToolUse
        print(f'verdict-fresh-check: {type(e).__name__}: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
