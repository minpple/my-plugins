#!/usr/bin/env python3
"""Append one L1 Recorder line to the active task's run-log.md (docs/specs/my-agent/run-log.md).

usage: run-log.py <kind> [key=value ...] [--model MODEL_ID] [--cwd DIR] [--data-dir DIR] [--task-dir DIR]

The time comes from the clock. `step` needs n= (one of 1A 1B 2A 2B 3A 3B 4A 4B) and name=; rev= (latest revision:
line, else 0) and session= ($CLAUDE_CODE_SESSION_ID or Codex's $CODEX_THREAD_ID, else .active) are filled in.
On step lines (and any line given --model), model= is the model of the session
transcript's last main-chain reply (F13: the skill's `model:` holds for one
turn), else --model; it is checked against the configured main model (opus, P9; the Codex default for a Codex model id)
and a main-session MISMATCH is printed once per task and model.
`ask` and `answer` lines get session= the same way; their gate= is G1-A, G1-B, G3, E or Q (or G2 for the permission relay), else exit 2. `cost` takes no value from the command line (usd= or
session= is refused): it reads `cost_usd` from the statusline file `<session>.json` in $MA_STATUSLINE_DIR (default
~/.cache/claude-sessions/statusline), session from .active first, else $CLAUDE_CODE_SESSION_ID. Without a value
there (a cloud session has no statusline file) the cost is tokens times list prices, from the session's transcripts
and its subagent transcripts (`ma_usage.claude_cost`). With neither it prints `run-log: no cost line (<reason>)`
and writes nothing (exit 0); a value below the previous
`cost:` line of that session gets reset=1. `cost` also refuses baseline=.
`inline` records a role that ran in the main session (the inline pass of agent-models.py): agent=my-agent:<role> of the
ten roles and file= (the result file, or `-` for my-agent:coder) are needed, unit= is optional (`-`). result= is the
first non-empty line of the file (cut to 200 characters); for `file=-` (coder only) it is given as result=, and for
every other role it is refused. A missing result file prints
`run-log: inline needs the result file <path> (missing)`, exit 1, nothing written. Fields: agent unit file
result model (--model gives model=).
After the `step` line with n=1A the script writes a second line `cost: session=<sid> usd=<value> baseline=1` (the
baseline the tally measures the Intake stretch against), when the statusline file gives a value (same lookup as
`cost`) and the run-log has no `cost:` line yet; otherwise it writes and prints nothing extra.
After a `step` line that opens a phase (n=2A Plan, n=3A Execute, also with back=, n=4A Verify) the script writes the
`cost:` line of that moment itself, as `cost` would (reset=1 when lower), so the two lines keep their order in one
call; without a statusline value it writes and prints nothing extra. The other steps (1B, 2B, 3B, 4B) never write a cost line.
`base` fills in commit= (`git rev-parse HEAD` of the task location) and dirty= (`clean`, or `<n> entries: <first paths>`, `1 entry: <path>` for one, cut
to 120 characters, from `git status --porcelain` without the task records folder and derived files: `.pyc`, `__pycache__/`)
when not given; a value given is kept, and one the script cannot find (no repository, no git, a failure, a timeout) is `-`.
An `ask` of G1-A, G1-B or G3 writes no line while the same session's latest `ask` or `answer` of that gate and `qn` is an
`ask` with the same q= (a popup shown again after a cancel): it prints that it reused the pending `ask` and exits 0.
`ask` takes no prose=, other= or pre= (they belong on the `answer` line): one line on stderr, exit 1, nothing written.
Prints the line, then one MISMATCH line per subagent stop: line with
mismatch=1 written since the previous L1 line, and PARTIAL lines (with unit=)
for workers the sweep closed. Unreadable record lines are named on stderr.
--data-dir is the data folder, where the run index (active-index.json) is read for a run folder
outside git. --task-dir is the task subfolder (setting `task_dir`, default .my-agent): the records are in
<task location>/<task_dir>/. Exit 0 written, 1 no active task (or an `ask` with prose=/other=/pre=, the one
argument error that exits 1), 2 bad arguments.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import ma_active  # noqa: E402
import ma_data  # noqa: E402
import ma_gate_report  # noqa: E402
import ma_host  # noqa: E402
import ma_logline  # noqa: E402
import ma_prices  # noqa: E402
import ma_schema  # noqa: E402
import ma_subagent  # noqa: E402
import ma_usage  # noqa: E402

PHASE_STEPS = ('2A', '3A', '4A')   # the steps that open phases ② ③ ④: their step line is followed by a cost line
GATE_VALUES = ma_schema.PEOPLE_POPUPS + ('G2',)   # G2 answers are recorded here too (the Codex permission relay, ma_g2)
KINDS = ('step', 'ask', 'answer', 'revision', 'cost', 'stale', 'base', 'abort', 'deliver', 'resume',
         'rules-changed', 'merge', 'fix', 'delegate', 'profile', 'models', 'inline')
GIT_TIMEOUT = 10   # seconds for each git command of `base`
DIRTY_CHARS = 120   # longest `dirty=` value `base` finds
RESULT_CHARS = 200  # longest `result=` an inline line takes from its result file


def statusline_cost(session):
    """(cost_usd, None) from the session's statusline file, else (None, reason)."""
    if not session or re.search(r'[/\\\0]', session) or session in ('.', '..'):
        return None, 'no session id'
    base = os.environ.get('MA_STATUSLINE_DIR') or os.path.expanduser('~/.cache/claude-sessions/statusline')
    path = Path(base) / f'{session}.json'
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return None, f'{path} is missing'
    except (OSError, ValueError) as exc:
        return None, f'{path} is unreadable: {type(exc).__name__}'
    value = data.get('cost_usd') if isinstance(data, dict) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None, f'{path} has no cost_usd number'
    return value, None


def session_cost(session, data_dir):
    """(cost_usd, None) or (None, reason): a Claude session's statusline value; without a statusline file, tokens
    times list prices: a Codex record's, else the Claude transcript's with its subagent transcripts (a cloud
    session has no statusline file). When neither gives a value the reason is the statusline one."""
    usd, why = statusline_cost(session)
    if not why:
        return usd, None
    prices = ma_prices.load_prices(ma_prices.prices_file(data_dir))
    if ma_host.codex_record(session):
        return ma_usage.codex_cost(session, prices)
    est, _ = ma_usage.claude_cost(session, ma_subagent.claude_projects(), prices)
    return (est, None) if est is not None else (None, why)


REUSE_GATES = ('G1-A', 'G1-B', 'G3')   # the popups pre-gate.py records; the popup hook reuses a pending `ask` the same way


def pending_ask(lines, fields) -> bool:
    """The latest `ask` or `answer` of this gate, session and `qn` is an `ask` of the same question, `q` (a popup shown
    again after a cancel); any `answer`, a `prose=1` one included, makes the next `ask` a new decision."""
    if fields.get('gate') not in REUSE_GATES:
        return False
    last = None
    for kind, f in lines:
        if kind in ('ask', 'answer') and f.get('gate') == fields['gate'] and f.get('session') == fields.get('session') \
                and f.get('qn') == fields.get('qn'):
            last = f if kind == 'ask' else None
    return last is not None and last.get('q') == (ma_logline.flat(fields['q']) if 'q' in fields else None)


def subagent_mismatches(lines) -> list:
    """MISMATCH lines for stop: lines with mismatch=1 after the last L1 line. On Claude Code a popup `ask` or `answer`
    without L1's marks (by=, prose=, pre=) is no reference point: the popup hook writes those lines too. On Codex and
    Antigravity L1 writes every popup line, so each is a reference point."""
    hook_popups = ma_host.env_host() == 'claude'
    last_l1 = max((i for i, (k, f) in enumerate(lines)
                   if not ma_logline.is_hook_line(k, f)
                   and not (hook_popups and k in ('ask', 'answer') and not {'by', 'prose', 'pre'} & set(f))),
                  default=-1)
    starts = {f.get('id'): f for k, f in lines if k == 'start'}
    out = []
    for kind, f in lines[last_l1 + 1:]:
        if kind == 'stop' and f.get('mismatch') == '1':
            s = starts.get(f.get('id'), {})
            out.append(f"MISMATCH: {s.get('agent', '?')} configured {s.get('configured', '?')}, "
                       f"actual {f.get('actual', '?')}")
    return out


def inline_fields(fields, given, cwd):
    """The ordered fields of an `inline` line, or the exit code (message printed) when the arguments are refused."""
    role = (given.get('agent') or '').partition(':')[2]
    if not given.get('agent', '').startswith('my-agent:') or role not in ma_schema.AGENTS or 'file' not in given:
        print('run-log: inline needs agent=my-agent:<role> (one of the ten roles) and file=', file=sys.stderr)
        return 2
    extra = {k for k, _ in fields} - {'agent', 'unit', 'file', 'result'}
    if extra:
        print(f"run-log: inline takes agent=, unit=, file= and result=, not {', '.join(sorted(extra))}=",
              file=sys.stderr)
        return 2
    path = given['file']
    if role == 'coder' and path == '-':
        if not given.get('result'):
            print('run-log: inline for my-agent:coder with file=- needs result= (the first line of its report)',
                  file=sys.stderr)
            return 2
        result = given['result']
    elif path == '-' or 'result' in given:
        print('run-log: inline takes file=- and result= for my-agent:coder only; other roles give the result file',
              file=sys.stderr)
        return 2
    else:
        full = Path(path) if os.path.isabs(path) else Path(cwd) / path
        try:
            text = full.read_text(encoding='utf-8', errors='replace')
        except OSError:
            print(f'run-log: inline needs the result file {path} (missing)')
            return 1
        result = next((ln.strip() for ln in text.splitlines() if ln.strip()), '-')[:RESULT_CHARS]
    return [('agent', given['agent']), ('unit', given.get('unit') or '-'), ('file', path), ('result', result)]


def git_out(location, *args):
    """Stripped stdout of `git -C <location> <args>`, or None (git missing, not a repository, failure or timeout)."""
    try:
        res = subprocess.run(['git', '-C', str(location), '-c', 'core.quotepath=false', *args],
                             capture_output=True, text=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return res.stdout if res.returncode == 0 else None


def base_fields(active, given):
    """The `commit=` and `dirty=` fields a `base` line lacks: HEAD of the task location, and its uncommitted entries
    (as `<n> entries: <first paths>` cut to DIRTY_CHARS, or `clean`) without the task records folder and derived
    files (`.pyc`, `__pycache__/`). A value that cannot be found is `-`."""
    out = []
    if 'commit' not in given:
        head = git_out(active.location, 'rev-parse', 'HEAD')
        out.append(('commit', head.strip() or '-' if head is not None else '-'))
    if 'dirty' not in given:
        dirty = '-'
        top = git_out(active.location, 'rev-parse', '--show-toplevel')
        status = git_out(active.location, 'status', '--porcelain', '--untracked-files=all') if top else None
        if status is not None:
            try:
                records = active.task_dir.parent.relative_to(Path(top.strip()).resolve()).as_posix() + '/'
            except ValueError:
                records = None
            paths = []
            for row in status.splitlines():
                path = row[3:].rpartition(' -> ')[2].strip('"')
                if (records and (path + '/').startswith(records)) or path.endswith('.pyc') \
                        or '__pycache__' in path.split('/'):
                    continue
                paths.append(path)
            noun = 'entry' if len(paths) == 1 else 'entries'
            dirty = f"{len(paths)} {noun}: {', '.join(paths)}"[:DIRTY_CHARS] if paths else 'clean'
        out.append(('dirty', dirty))
    return out


def cost_fields(active, lines, data_dir):
    """(the fields of a `cost:` line for the task's session, None), or (None, reason) without a statusline value."""
    sid = active.session or ma_host.session_id()
    usd, why = session_cost(sid, data_dir)
    if why:
        return None, why
    prev = [f.get('usd') for k, f in lines if k == 'cost' and f.get('session') == sid]
    try:
        lower = bool(prev) and usd < float(prev[-1])
    except (TypeError, ValueError):
        lower = False
    return [('session', sid), ('usd', usd)] + ([('reset', '1')] if lower else []), None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('kind')
    ap.add_argument('fields', nargs='*', metavar='key=value')
    ap.add_argument('--model')
    ap.add_argument('--cwd', default=os.getcwd())
    ap.add_argument('--data-dir', help='the my-agent data folder (default: the setting, else ~/.my-agent-data)')
    ap.add_argument('--task-dir', help='the task subfolder, setting `task_dir` (default: the setting, else .my-agent)')
    args = ap.parse_args(argv)
    if args.kind not in KINDS:
        print(f"run-log: unknown kind {args.kind!r}; one of: {' '.join(KINDS)}", file=sys.stderr)
        return 2
    fields = []
    for item in args.fields:
        key, sep, value = item.partition('=')
        if not sep or not re.fullmatch(r'[a-z][a-z0-9_-]*', key):
            print(f'run-log: {item!r} is not key=value', file=sys.stderr)
            return 2
        fields.append((key, value))
    keys = {k for k, _ in fields}
    if args.kind == 'step' and not {'n', 'name'} <= keys:
        print('run-log: step needs n= and name=', file=sys.stderr)
        return 2
    fields_d = dict(fields)
    if args.kind == 'step' and fields_d.get('n') not in ma_schema.STEP_IDS:
        print(f"run-log: step n= is one of {' '.join(ma_schema.STEP_IDS)} (got {fields_d.get('n')!r})", file=sys.stderr)
        return 2
    if args.kind in ('ask', 'answer') and 'gate' in fields_d and fields_d['gate'] not in GATE_VALUES:
        print(f"run-log: {args.kind} gate= is one of {' '.join(ma_schema.PEOPLE_POPUPS)} (got {fields_d['gate']!r})",
              file=sys.stderr)
        return 2
    if args.kind == 'answer' and 'why' in fields_d and not fields_d['why'].strip():
        print('run-log: answer why= needs a one-line reason (got an empty value)', file=sys.stderr)
        return 2
    if args.kind == 'cost' and keys & {'usd', 'session', ma_gate_report.BASELINE}:
        print('run-log: cost takes no usd=, session= or baseline=; it reads the statusline file', file=sys.stderr)
        return 2
    if args.kind == 'ask' and keys & {'prose', 'other', 'pre'}:
        got = ' '.join(f'{k}={v}' for k, v in fields if k in ('prose', 'other', 'pre'))
        print(f'run-log: prose=, other= and pre= go on the answer line, not on ask (got {got})', file=sys.stderr)
        return 1
    if args.kind == 'delegate' and fields_d.get('state') not in ma_schema.DELEGATE_STATES:
        print('run-log: delegate needs state=on|off', file=sys.stderr)
        return 2
    if args.kind == 'profile' and not {'from', 'to'} <= keys:
        print('run-log: profile needs from= and to=', file=sys.stderr)
        return 2
    if args.kind == 'models' and not {'preset', 'source'} <= keys:
        print('run-log: models needs preset= and source=', file=sys.stderr)
        return 2
    if args.kind == 'inline':
        code = inline_fields(fields, fields_d, args.cwd)
        if isinstance(code, int):
            return code
        fields = code
    active = ma_active.find_active(args.cwd, ma_data.data_dir(args.data_dir), sub=args.task_dir)
    if active is None:
        print(f'run-log: no active my-agent task under {args.cwd}')
        return 1
    try:
        partial = ma_subagent.sweep(active)
    except Exception as exc:   # the sweep never blocks an L1 record
        ma_logline.log_error(active, 'run-log sweep', exc)
        partial = []
    lines = ma_logline.read(active.log)
    if args.kind == 'step':
        if 'rev' not in keys:
            revs = [f.get('rev') for k, f in lines if k == 'revision' and f.get('rev')]
            fields.append(('rev', revs[-1] if revs else '0'))
        if 'session' not in keys:
            fields.append(('session', ma_host.session_id() or active.session or None))
    if args.kind in ('ask', 'answer') and 'session' not in keys:
        sid = ma_host.session_id() or active.session
        if sid:
            fields.append(('session', sid))
    if args.kind == 'ask' and pending_ask(lines, dict(fields)):
        print('run-log: reused the pending ask (no answer after it yet); nothing written')
        return 0
    if args.kind == 'base':
        fields += base_fields(active, keys)
    if args.kind == 'cost':
        cost, why = cost_fields(active, lines, args.data_dir)
        if why:
            print(f'run-log: no cost line ({why})')
            return 0
        fields += cost
    session = dict(fields).get('session') or ma_host.session_id() or active.session
    try:
        model = (ma_subagent.main_model(session) if args.kind == 'step' or args.model else None) or args.model
    except OSError as exc:   # an unreadable transcript never blocks an L1 record
        ma_logline.log_error(active, 'run-log main model', exc)
        model = args.model
    if model:
        fields.append(('model', model))
    line = ma_logline.format_line(args.kind, fields)
    report = subagent_mismatches(lines)
    try:
        ma_logline.append(active.log, line)
    except OSError as exc:
        print(f'run-log: cannot write {active.log}: {exc}', file=sys.stderr)
        return 1
    print(line)
    if args.kind == 'step' and dict(fields).get('n') == '1A' and not any(k == 'cost' for k, _ in lines):
        sid = active.session or ma_host.session_id()
        usd, why = session_cost(sid, args.data_dir)
        if not why:   # no statusline value: no baseline, nothing printed
            base = ma_logline.format_line('cost', [('session', sid), ('usd', usd), (ma_gate_report.BASELINE, '1')])
            try:
                ma_logline.append(active.log, base)
                print(base)
            except OSError as exc:
                print(f'run-log: cannot write {active.log}: {exc}', file=sys.stderr)
    if args.kind == 'step' and dict(fields).get('n') in PHASE_STEPS:
        cost, why = cost_fields(active, lines, args.data_dir)
        if not why:   # no statusline value: no cost line, nothing printed
            opened = ma_logline.format_line('cost', cost)
            try:
                ma_logline.append(active.log, opened)
                print(opened)
            except OSError as exc:
                print(f'run-log: cannot write {active.log}: {exc}', file=sys.stderr)
    if model:
        seen = any(f.get('model') == model for k, f in lines if not ma_logline.is_hook_line(k, f))
        if ma_host.main_mismatch(model) and not seen:   # once per task and model
            print(f'MISMATCH: main session configured {ma_host.main_family(model)}, actual {model}')
    for m in report:
        print(m)
    for agent, agent_id, unit in partial:
        print(f'PARTIAL: {agent} {agent_id}{f" unit={unit}" if unit else ""} stopped before its final reply (maxTurns?)')
    bad = ma_logline.unreadable(active.log)
    if bad:   # C9: such lines drop out of every reader, so say so instead of losing them quietly
        print(f"run-log: unreadable line(s) {', '.join(map(str, bad))} in {active.log}", file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
