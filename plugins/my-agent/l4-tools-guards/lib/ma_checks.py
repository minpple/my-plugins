"""Check commands, working-tree fingerprint and check-record status (shared by check-commands.py and changed-files.py).

The check record `<task folder>/checks.md` is written only by `check-commands.py`:

    # Check record: <task-id>
    Fingerprint: head=<40 hex | none> files=<12 hex> paths=<n>
    Taken: <YYYY-MM-DD HH:MM:SS>
    Result: <n> run, <f> failed, <k> not run[, <s> skipped][, <c> carried | <m> kept]

    - 01 `<command>` (<source>) → exit <code> | <summary> | <secs> s | checks/01.log
    - 02 `<command>` (<source>) → timeout after <n> s | <summary> | <n> s | checks/02.log
    - 03 `<command>` (<source>) → not run (scope: Environment: <reason>)
    - 04 `<command>` (<source>) → skipped: covered by 05 `<wider command>`
    - 06 `<command>` (<source>) → not run: covered by 05 `<wider command>`, which failed | timed out
    - 07 `<command>` in `<folder>` (<source>) → exit 0 | <summary> | <secs> s | checks/07.log
    - 08 `<command>` in `<folder>` (<source>) → failed: folder does not exist | is outside the task location

A command that runs in a folder other than the task location has `` in `<folder>` `` (relative to the task location) after its
command on every line form that shows it; `parse_record` gives it as `folder` (None when absent). A `failed: folder <reason>`
line has no log and counts as failed. Commands are read as docs/specs/my-agent/check-run.md says (`unit_commands`,
`explore_commands`, `command_list`).

    ## Fingerprint paths
    - <path relative to the git root> <12 hex | deleted>

Covered commands (a full run only; docs/specs/my-agent/check-run.md): `covered_plan` finds each single-file
unittest discover command that a wider command of the same interpreter word already loads (or that an earlier equal one
runs); the script does not run it and writes a skipped line, `skipped:` when the cover passed and `not run:` with the
cover's end (`failed`, `timed out`) when it did not. `<s>` counts every skipped line, `<n>` only the commands that
ran; the `, <s> skipped` part is there only when s > 0. A skipped line passes (`passed`) only when its cover passed, and in a
narrowed run its base line is the cover's line (`_base_line`).

The second line is `Fingerprint: none (not a git location)`, `Fingerprint: none (tree changed by the run: <n> paths)` or
`Fingerprint: none (git status failed after the run)` when there is no fingerprint; then there is no `## Fingerprint paths`
section.

The fingerprint is taken from `git status --porcelain=v1 -z -uall` (every changed, deleted or untracked file, both paths of a
rename), without the task records folder; each path is hashed with `file_fp`; `files=` is the first 12 hex characters of sha1
over the sorted lines `<path>\\t<fp>\\n`; `head=` is `git rev-parse HEAD` or `none`. Git-ignored files are not in it, except
the settings file `.claude/my-agent/checks.json`, which is always in it when it exists: a change to it is a differing path
that is not a document, so the run is full.

`status` compares the record with the current tree: `current`, `stale (HEAD moved)`, `stale (<n> paths differ: <paths>)`,
`missing`, `no fingerprint`, or `not needed (no check commands)`; and, in a docs-only round (architecture Q48),
`docs-only (run due; <d> paths differ: <up to 5 paths>; test files: <names | none>)`,
`docs-only (checked; <d> document paths since <oldest kept id>: <up to 5 paths>)` and `stale (kept record <id> missing)`.

Docs-only round. A round is docs-only when the current record is a base (it parses, has a fingerprint and passed: `0 failed`
and no line with a nonzero exit or a timeout), its `head` is the current HEAD, at least one path differs between its
`## Fingerprint paths` and the tree, every differing path is a document of the current set (`ma_readers.is_document` with the
patterns of the settings file, read once per decision; docs/specs/my-agent/check-run.md) and none of them is
deleted in the tree (a deleted or renamed document gives the full run), and every kept record the base names (below) is
readable, has the same head and differs from the tree only in documents. `docs_round` decides this for the script and the map;
only the changed paths decide, never the round kind or the task folder's other files. Then `check-commands.py` narrows each
unittest discover command to the test files `ma_readers.rerun_files` selects for the changed documents, carries a command no
test file is selected for, and runs every other command in full. A first run, a failed or fingerprint-less base, a moved HEAD
or any non-document path gives the full run. The decision also holds `settings_problem` (None, or why the settings file is
ignored), which the script prints.
Same tree (docs/specs/my-agent/check-run.md, "Same tree"). When the record has a fingerprint, its head is the current HEAD
and its `files=` equals the tree's (a failed record too), `docs_round` gives the kind `same tree` with a per-command `plan`
(`_same_tree_plan`): `kept` (a passing full, narrowed or carried line of the same command text and folder whose log can be
read; also the failed line of a `fails before` command), `skipped` (a covered single-file command with no kept line),
`not run`, or `full` (run; a failed, timed-out, new or changed command). `check-commands.py` writes a kept line in the
carried form below and adds `, <m> kept` to `Result:`. The status is `current` when no kept record the references reach
differs from the tree, else `docs-only (checked; …)`. Every other case (no record, an unreadable one, no fingerprint, a
moved head, a differing non-document path, a missing kept record) is a full run; a differing document path goes through
the docs-only round.
Time limit (`time_limit`, `measured_run`): twice the measured seconds of the record present at the start (a passing full
line, or a carried line whose reference names a full run), else twice the explore duration of the same command and
folder, else DEFAULT_LIMIT; a timed-out line gives twice its limit, at least DEFAULT_LIMIT; kept between MIN_LIMIT and
MAX_LIMIT.
A narrowed or carried record adds these line forms; the backticked text is always the unnarrowed run text, and `Result:` gets a
`, <c> carried` suffix:

    - 01 `<command>` (<source>) → narrowed to <file>, <file>: exit 0 | <summary> | <secs> s | checks/01.log; rest carried from <id>/<nn>
    - 02 `<command>` (<source>) → carried from <id>/<nn>: exit 0 | <summary> | <secs> s | checks/kept/<id>/<nn>.log

`<id>` is `<yymmdd-HHMMSS>` from the `Taken:` line of the kept record (`record_id`; a second record with the same id gets `-2`).
The script keeps the base under `<task folder>/checks/kept/<id>/` (`checks.md` as written, and its `<nn>.log` files; inside a kept
record `checks/<nn>.log` means `checks/kept/<id>/<nn>.log`). A reference always names a line where the command ran (full or
narrowed), never a carried line: a carried base line passes its own reference on. `kept_closure` follows the references through
the kept records. A narrowed line's summary joins one `Ran <n> tests in <t>s, OK|FAILED …` part per `Ran` line with `; `.
"""
import hashlib
import math
import re
import subprocess
import sys
from pathlib import Path

import ma_readers
import ma_schema

MIN_LIMIT = 60        # seconds: the floor of a command's time limit
DEFAULT_LIMIT = 600   # seconds: the limit when neither the record nor `explore.md` gives a duration
MAX_LIMIT = 1200      # seconds: the ceiling of a command's time limit

BACKTICK = re.compile(r'`([^`]+)`')
CHECK_KEY = re.compile(r'^(?:-\s*)?Check commands\b[^:]*:\s*(.*)$')     # `- Check commands:` or with text before the colon
FENCE_OPEN = re.compile(r'^\s*(`{3,}|~{3,})[ \t]*[\w.+-]*[ \t]*$')
FENCE_CLOSE = re.compile(r'^\s*(`{3,}|~{3,})[ \t]*$')
FOLDER_AFTER = re.compile(r'^\s+in\s+(?:`([^`]+)`|([^\s`]+))')          # right after a command's closing backtick
DURATION = re.compile(r'\((\d+(?:\.\d+)?)\s*s\)')
ENVIRONMENT = re.compile(r'(?m)^\s*-\s*Environment:\s*(.+?)\s*$')
NOT_RUN_HERE = re.compile(r'^not run here\s*\((.*)\)$')
REPLACED_BY = re.compile(r'^replaced by\s+(.+)$')
FAILS_BEFORE = re.compile(r'^fails before the task\s*\((.*)\)$')
FP_LINE = re.compile(r'^Fingerprint: head=(none|[0-9a-f]{40}) files=([0-9a-f]{12}) paths=(\d+)$')
FP_NONE = re.compile(r'^Fingerprint: none \((.*)\)$')
RAN_LINE = re.compile(r'^Ran \d+ tests? in [\d.]+s')
REF = r'\d{6}-\d{6}(?:-\d+)?/\d{2,}'     # `<record id>/<line nn>`
LOG_PATH = r'checks/(?:kept/[\w.-]+/)?\d+\.log'
RECORD_LINE = re.compile(
    r'^- (?P<n>\d{2,}) `(?P<command>.+?)`(?: in `(?P<folder>[^`]+)`)? \((?P<source>.+?)\) → (?:'
    r'(?:narrowed to (?P<files>.+?): |carried from (?P<cref>' + REF + r'): )?'
    r'(?:exit (?P<code>-?\d+)|timeout after (?P<limit>\d+) s) \| (?P<summary>.*) \| (?P<secs>\d+) s \| '
    r'(?P<log>' + LOG_PATH + r')(?:; rest carried from (?P<rest>' + REF + r'))?'
    r'|not run \(scope: Environment: (?P<reason>.*)\)'
    r'|failed: folder (?P<fproblem>does not exist|is outside the task location)'
    r'|skipped: covered by (?P<scover>\d{2,}) `(?P<scommand>[^`]+)`'
    r'|not run: covered by (?P<ncover>\d{2,}) `(?P<ncommand>[^`]+)`, which (?P<nstate>failed|timed out))$')
TAKEN = re.compile(r'^\d\d(\d\d)-(\d\d)-(\d\d) (\d\d):(\d\d):(\d\d)$')
PATH_LINE = re.compile(r'^- (.+) ([0-9a-f]{12}|deleted)$')


# --- fingerprint ---

def file_fp(path: Path) -> str:
    """First 12 hex characters of sha1 of the file's bytes; `deleted` when it cannot be read."""
    try:
        return hashlib.sha1(path.read_bytes()).hexdigest()[:12]
    except OSError:
        return 'deleted'


def _git(root, *args):
    """Raw stdout of a git command in `root`, or None when git fails."""
    try:
        res = subprocess.run(['git', '-C', str(root), '-c', 'core.quotepath=false', *args],
                             capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return res.stdout if res.returncode == 0 else None


def git_root(location):
    """The git top-level folder of `location`, or None when it is not a git location."""
    out = _git(location, 'rev-parse', '--show-toplevel')
    return Path(out.decode('utf-8', 'surrogateescape').strip()) if out and out.strip() else None


def fingerprint(location, records_folder):
    """{'head', 'files', 'paths': {path: fp}} of the working tree at `location`, or None when it is not a git location.
    Paths under `records_folder` (the task's own records folder) are left out."""
    root = git_root(location)
    if root is None:
        return None
    out = _git(root, 'status', '--porcelain=v1', '-z', '-uall')
    if out is None:
        return None
    try:
        skip = Path(records_folder).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        skip = None
    tokens = out.decode('utf-8', 'surrogateescape').split('\0')
    paths, i = [], 0
    while i < len(tokens):
        tok = tokens[i]
        i += 1
        if len(tok) < 4:
            continue
        paths.append(tok[3:])
        if 'R' in tok[:2] or 'C' in tok[:2]:   # a rename or copy lists its source path next
            if i < len(tokens) and tokens[i]:
                paths.append(tokens[i])
            i += 1
    paths = {p: file_fp(root / p) for p in paths if not (skip and (p == skip or p.startswith(skip + '/')))}
    try:
        settings = (Path(location).resolve().relative_to(root.resolve()) / ma_schema.CHECKS_SETTINGS).as_posix()
    except ValueError:
        settings = ma_schema.CHECKS_SETTINGS
    if (root / settings).exists():     # always listed, also when git ignores it: a change to it is a differing path
        paths[settings] = file_fp(root / settings)
    head = _git(root, 'rev-parse', 'HEAD')
    head = head.decode().strip() if head and head.strip() else 'none'
    lines = ''.join(f'{p}\t{paths[p]}\n' for p in sorted(paths))
    return {'head': head, 'files': hashlib.sha1(lines.encode('utf-8', 'surrogateescape')).hexdigest()[:12],
            'paths': paths}


def differing_paths(before: dict, after: dict) -> list:
    """Sorted paths whose hash differs between two `paths` dicts (a path missing on one side counts)."""
    return sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))


# --- check commands ---

def applies(profile, plan_text) -> bool:
    """True in the dev profile, and in the general profile when the plan has a `my-agent:coder` unit."""
    if profile == 'dev':
        return True
    if profile != 'general':
        return False
    in_units = False
    for line in ma_schema.section_lines(plan_text, 'Work units') or []:
        if ma_schema.UNIT_HEAD.match(line):
            in_units = True
        elif in_units and re.match(r'^\s*-\s*Agent:.*my-agent:coder', line):
            return True
    return False


def _read_line(text):
    """(command, folder text or None, [prose span], seconds or None) of one check-commands line, or None when it has no
    backticked span. The first span is the command; `in <folder>` right after it (a backticked or a bare path, a trailing `,`
    or `;` dropped) is its folder; every later span is prose; `seconds` is the first `(<n> s)` after the command."""
    m = BACKTICK.search(text)
    if not m or not m.group(1).strip():
        return None
    rest, folder = text[m.end():], None
    f = FOLDER_AFTER.match(rest)
    if f:
        folder = f.group(1).strip() if f.group(1) is not None else f.group(2).rstrip(',;')
        rest = rest[f.end():]
    d = DURATION.search(text, m.end())
    return m.group(1).strip(), folder or None, [s.strip() for s in BACKTICK.findall(rest)], float(d.group(1)) if d else None


def _fence_commands(lines) -> list:
    """The commands of a fenced block's lines, given as (line number, text): each non-empty line not starting with `#`, a
    line ending in `\\` joined with the next. Returns [(number of the command's first line, command)]."""
    out, parts, first = [], [], None
    for n, raw in lines:
        s = raw.strip()
        if not parts and (not s or s.startswith('#')):
            continue
        if not parts:
            first = n
        cont = s.endswith('\\')
        parts.append(s[:-1].strip() if cont else s)
        if not cont:
            out.append((first, ' '.join(p for p in parts if p)))
            parts = []
    if parts:
        out.append((first, ' '.join(p for p in parts if p)))
    return [(n, c) for n, c in out if c]


def _numbered(text, name):
    """[(line number in `text`, line)] under the first `## <name>` heading, as `ma_schema.section_lines` reads it."""
    out, inside = [], False
    for n, line in enumerate((text or '').splitlines(), 1):
        heading = ma_schema.heading_name(line)
        if heading is not None:
            if inside:
                break
            inside = heading == name
            continue
        if inside:
            out.append((n, line))
    return out


def _refusal(command):
    """Why a listed command is not run, or None: it starts with `cd ` or has `...` or `…` as a word of its own."""
    if command.startswith('cd '):
        return 'starts with cd'
    for placeholder in ('...', '…'):
        if placeholder in command.split():
            return f'holds the placeholder {placeholder}'
    return None


def _fence_closes(line, fence) -> bool:
    m = FENCE_CLOSE.match(line)
    return bool(m) and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1]


def _read_units(plan_text):
    """(items, prose, unclosed, refused) of `unit_commands`, with the commands it leaves out as (command, `plan.md`, line
    number, reason)."""
    items, prose, unclosed, refused = [], [], [], []
    uid, in_check, fence = None, False, None   # fence: [char, length, lines, was it under the check-commands key]

    def keep(command, folder, n):
        why = _refusal(command)
        if why:
            refused.append((command, 'plan.md', n, why))
        else:
            items.append((uid, command, folder))

    def add(text, n):
        read = _read_line(text)
        if read:
            keep(read[0], read[1], n)
            prose.extend((span, uid) for span in read[2])

    for n, line in _numbered(plan_text, 'Work units'):
        head = ma_schema.UNIT_HEAD.match(line)
        if head:
            if fence is not None and fence[3]:
                unclosed.append(uid)
            uid, in_check, fence = head.group(1), False, None
            continue
        if uid is None:
            continue
        if fence is not None:
            if _fence_closes(line, fence):
                if fence[3]:
                    for cn, c in _fence_commands(fence[2]):
                        keep(c, None, cn)
                fence = None
            else:
                fence[2].append((n, line))
            continue
        opened = FENCE_OPEN.match(line)
        if opened:
            fence = [opened.group(1)[0], len(opened.group(1)), [], in_check]
            continue
        top = not line[:1].isspace()
        key = CHECK_KEY.match(line) if top else None
        if key:
            in_check = True
            add(key.group(1), n)
        elif top and ma_schema.UNIT_KEY.match(line):
            in_check = False
        elif in_check:
            bullet = re.match(r'\s+-\s+(.*)$', line)
            if bullet:
                add(bullet.group(1), n)
    if fence is not None and fence[3]:
        unclosed.append(uid)
    return items, prose, unclosed, refused


def unit_commands(plan_text):
    """([(unit id, command, folder text or None)], [(prose span, unit id)], [unit id with an unclosed fence]) from the
    units' `- Check commands…:` parts: the first backticked span of the key line and of each nested `  - ` bullet is a
    command, a later span is prose (not run), and a fenced block under the key is read line by line (`_fence_commands`).
    A fence not closed before the next unit heading or the end of the section gives no command. A command that
    `_refusal` names is left out."""
    return _read_units(plan_text)[:3]


def _read_explore(explore_text):
    """(items, prose, unclosed, refused) of `explore_commands`; refused as in `_read_units`, the file `explore.md`."""
    items, prose, refused, fence = [], [], [], None

    def keep(command, seconds, folder, n):
        why = _refusal(command)
        if why:
            refused.append((command, 'explore.md', n, why))
        else:
            items.append((command, seconds, folder))

    for n, line in _numbered(explore_text, 'Check commands'):
        if fence is not None:
            if _fence_closes(line, fence):
                for cn, c in _fence_commands(fence[2]):
                    keep(c, None, None, cn)
                fence = None
            else:
                fence[2].append((n, line))
            continue
        opened = FENCE_OPEN.match(line)
        if opened:
            fence = [opened.group(1)[0], len(opened.group(1)), []]
        elif line.startswith('- '):
            read = _read_line(line[2:])
            if read:
                keep(read[0], read[3], read[1], n)
                prose.extend((span, 'explore') for span in read[2])
    return items, prose, ['explore'] if fence is not None else [], refused


def explore_commands(explore_text):
    """([(command, seconds or None, folder text or None)], [(prose span, 'explore')], ['explore' when a fence is unclosed])
    from `## Check commands`: the first backticked span of each `- ` line is a command (with the first `(<n> s)` duration
    after it), a later span is prose, and a fenced block is read line by line. A fence not closed before the end of the
    section gives no command. A command that `_refusal` names is left out."""
    return _read_explore(explore_text)[:3]


def reading_notes(plan_text, explore_text) -> dict:
    """What the script prints about the reading: {'prose': [(span, source)], 'unclosed': [source], 'refused': [(command,
    file, line number, reason)]} (the commands left out for a leading `cd ` or a `...`/`…` word)."""
    _i, prose, unclosed, refused = _read_units(plan_text)
    _j, more, open_explore, more_refused = _read_explore(explore_text)
    return {'prose': prose + more, 'unclosed': unclosed + open_explore, 'refused': refused + more_refused}


def resolve_folder(location, raw):
    """(key, label, folder, problem) of a command's folder text: `folder` is the resolved folder (None for the task
    location itself or no folder), `label` the text the record line shows (relative to the task location; the text as given
    for a bad folder), `problem` None, `does not exist` or `is outside the task location`, `key` what identifies the folder
    (the resolved path; None for the task location). Without `location` the text is not resolved."""
    if not raw or location is None:
        return None, None, None, None
    loc = Path(location).resolve()
    given = Path(raw)
    res = (given if given.is_absolute() else loc / given).resolve()
    if res == loc:
        return None, None, None, None
    try:
        rel = res.relative_to(loc).as_posix()
    except ValueError:
        return str(res), raw, None, 'is outside the task location'
    if not res.is_dir():
        return str(res), raw, None, 'does not exist'
    return str(res), rel, res, None


def environment(text) -> dict:
    """{command: (kind, value)} from the `- Environment:` lines: kind `not run` (value: reason), `replaced` (value: the
    replacement command) or `fails before` (value: the tests). Backticks are stripped."""
    out = {}
    for raw in ENVIRONMENT.findall(text or ''):
        raw = re.sub(r"\s*\(the person's choice\)\s*$", '', raw.replace('`', ''))   # the mark of a settled line
        parts = re.split(r'\s[—–]\s', raw, maxsplit=1)
        if len(parts) != 2:
            continue
        command, rest = parts[0].strip(), parts[1].strip()
        for pattern, kind in ((NOT_RUN_HERE, 'not run'), (REPLACED_BY, 'replaced'), (FAILS_BEFORE, 'fails before')):
            m = pattern.match(rest)
            if m:
                out[command] = (kind, m.group(1).strip())
                break
    return out


def time_limit(command, durations, measured=None) -> int:
    """The time limit of a command (docs/specs/my-agent/check-run.md, "Time limit"): `measured` is `('ran', secs)` (twice
    that) or `('timeout', limit)` (twice that, at least DEFAULT_LIMIT) from the record present at the start; without it,
    twice the duration of the matching `(command, seconds)` pair of `durations`; without that, DEFAULT_LIMIT, never a value
    taken from another command. Kept between MIN_LIMIT and MAX_LIMIT."""
    if measured is not None:
        kind, secs = measured
        d = max(2 * secs, DEFAULT_LIMIT) if kind == 'timeout' else 2 * secs
    else:
        known = [d for c, d in durations if c == command and d is not None]
        d = 2 * known[0] if known else DEFAULT_LIMIT
    return min(MAX_LIMIT, max(MIN_LIMIT, math.ceil(d)))


def _source_line(closure, ref):
    """The line a reference `<id>/<nn>` names, followed through carried lines; None when it cannot be found."""
    for _ in range(20):
        kid, nn = ref.split('/')
        line = next((l for l in ((closure or {}).get(kid) or {}).get('lines', []) if l['n'] == nn), None)
        if line is None or line['kind'] != 'carried':
            return line
        ref = line['ref']
    return None


def measured_run(rec, closure, run, label):
    """`('ran', secs)` from a passing full line (or a carried line whose reference names a full run) of the record `rec` for
    the command text `run` in the folder `label`, `('timeout', limit)` from a timed-out line, else None (a narrowed, failed,
    not-run, skipped or covered line gives none)."""
    for l in (rec or {}).get('lines', []):
        if l['command'] != run or l.get('folder') != label:
            continue
        if l['kind'] == 'timeout':
            return 'timeout', l['limit']
        if l['kind'] == 'exit' and l['code'] == 0:
            return 'ran', l['secs']
        if l['kind'] == 'carried' and l['code'] == 0:
            src = _source_line(closure, l['ref'])
            if src is not None and src['kind'] == 'exit' and src['code'] == 0:
                return 'ran', src['secs']
        return None
    return None


def command_list(plan_text, explore_text, env_text, location=None, record=None, closure=None) -> list:
    """The commands to run, in order, duplicates removed: [{command (as listed), run (as run), source, not_run (reason or
    None), folder (the resolved folder, None for the task location), folder_label (None, or the folder as the record line
    shows it), bad_folder (None, `does not exist` or `is outside the task location`), fails_before (bool), limit}]. Unit
    commands come first in plan order, then the explore commands. A command is identified by its text and its resolved
    folder (`resolve_folder`; without `location` folders are not resolved). `record` (the parsed record present at the start)
    and `closure` (its `kept_closure`) give the measured durations for `time_limit`."""
    order, sources, where = [], {}, {}
    explore_items = explore_commands(explore_text)[0]
    listed = [(uid, c, f) for uid, c, f in unit_commands(plan_text)[0]] + [('explore', c, f) for c, _d, f in explore_items]
    for src, c, raw in listed:
        key_folder, label, folder, problem = resolve_folder(location, raw)
        key = (c, key_folder)
        if key not in sources:
            order.append(key)
            where[key] = (folder, label, problem)
        if src not in sources.setdefault(key, []):
            sources[key].append(src)
    durations = [(c, d, resolve_folder(location, f)[0]) for c, d, f in explore_items]
    env = environment(env_text)
    out = []
    for key in order:
        c = key[0]
        label = ', '.join(sorted(sources[key], key=lambda s: s != 'explore'))
        folder, folder_label, problem = where[key]
        entry = {'command': c, 'run': c, 'source': label, 'not_run': None, 'folder': folder, 'folder_label': folder_label,
                 'bad_folder': problem, 'fails_before': False}
        kind, value = env.get(c, (None, None))
        if kind == 'not run':
            entry['not_run'] = value
        elif kind == 'replaced':
            entry['run'], entry['source'] = value, f'{label}; replaces `{c}`'
        elif kind == 'fails before':
            entry['source'] = f'{label}; fails before the task: {value}'
            entry['fails_before'] = True
        mine = [(dc, d) for dc, d, fk in durations if fk == key[1]]
        entry['limit'] = time_limit(entry['run'], mine, measured_run(record, closure, entry['run'], folder_label))
        out.append(entry)
    return out


def _read(path: Path, strict: bool) -> str:
    try:
        return path.read_text(encoding='utf-8')
    except FileNotFoundError:
        return ''
    except (OSError, UnicodeDecodeError):
        if strict:
            raise
        return ''


def commands_for(task: Path, profile, plan_text, strict=False, location=None) -> list:
    """The command list of a task folder; [] when the script does not apply. `strict`: an unreadable explore.md or
    scope.md raises instead of counting as empty. `location`: the task location, against which folders resolve."""
    if not applies(profile, plan_text):
        return []
    explore = _read(task / 'explore.md', strict)
    scope = task / 'scope.md'
    env = _read(scope, strict) if scope.is_file() else plan_text
    rec = parse_record(_read(task / ma_schema.CHECKS, False))   # the record present now: the measured durations
    return command_list(plan_text, explore, env, location, rec, kept_closure(task, rec) if rec else None)


def notes_for(task: Path, profile, plan_text, strict=False) -> dict:
    """`reading_notes` of a task folder (the prose spans and unclosed fences the script prints); empty when the script does
    not apply."""
    if not applies(profile, plan_text):
        return {'prose': [], 'unclosed': [], 'refused': []}
    return reading_notes(plan_text, _read(task / 'explore.md', strict))


# --- record ---

def summary_of(output: str) -> str:
    """One `Ran <n> tests in <t>s, OK|FAILED …` part per unittest `Ran` line (the first OK/FAILED line after it), joined with
    `; `; else the last non-blank line (200 characters), else `(no output)`."""
    lines = [l.rstrip() for l in output.splitlines()]
    ran = [i for i, line in enumerate(lines) if RAN_LINE.match(line)]
    parts = []
    for k, i in enumerate(ran):
        end = ran[k + 1] if k + 1 < len(ran) else len(lines)
        tail = [l for l in lines[i + 1:end] if l.startswith('OK') or l.startswith('FAILED')]
        if tail:
            parts.append(f'{RAN_LINE.match(lines[i]).group(0)}, {tail[-1]}')
    if parts:
        return '; '.join(parts)
    spoken = [l for l in lines if l.strip()]
    return spoken[-1].strip()[:200] if spoken else '(no output)'


def parse_record(text):
    """{task, head, files, count, none_reason, taken, result, lines, paths} of a checks.md, or None when it does not
    parse. `lines` holds {n, command, folder (the `in `<folder>`` part, else None), source, kind (`exit`, `timeout`,
    `not run`, `narrowed`, `carried`, `skipped`, `failed` for `failed: folder <reason>`), outcome (`exit` or `timeout`;
    None for a not-run, skipped or failed line), code (exit lines), limit (timeout lines), summary, secs, log, reason
    (not-run lines; the folder problem of a failed line), files (narrowed lines: the test file names), ref (`<id>/<nn>`:
    a carried line's source, a narrowed line's `rest carried from`, else None), cover (skipped lines: the covering line number), cover_command, cover_state
    (`passed`, `failed` or `timed out`)}."""
    rows = (text or '').splitlines()
    if len(rows) < 4 or not rows[0].startswith('# Check record: '):
        return None
    rec = {'task': rows[0][len('# Check record: '):].strip(), 'head': None, 'files': None, 'count': None,
           'none_reason': None, 'lines': [], 'paths': {}}
    m = FP_LINE.match(rows[1])
    if m:
        rec['head'], rec['files'], rec['count'] = m.group(1), m.group(2), int(m.group(3))
    else:
        m = FP_NONE.match(rows[1])
        if not m:
            return None
        rec['none_reason'] = m.group(1)
    if not rows[2].startswith('Taken: ') or not rows[3].startswith('Result: '):
        return None
    rec['taken'], rec['result'] = rows[2][len('Taken: '):].strip(), rows[3][len('Result: '):].strip()
    in_paths = False
    for line in rows[4:]:
        if line.startswith('## '):
            in_paths = line.strip() == '## Fingerprint paths'
            continue
        if not line.strip():
            continue
        if in_paths:
            m = PATH_LINE.match(line)
            if not m:
                return None
            rec['paths'][m.group(1)] = m.group(2)
            continue
        m = RECORD_LINE.match(line)
        if not m:
            return None
        g = m.groupdict()
        item = {'n': g['n'], 'command': g['command'], 'folder': g['folder'], 'source': g['source'], 'code': None,
                'limit': None, 'summary': None, 'secs': None, 'log': None, 'reason': None, 'outcome': None, 'files': None,
                'ref': None, 'cover': None, 'cover_command': None, 'cover_state': None}
        if g['fproblem'] is not None:
            item.update(kind='failed', reason=g['fproblem'])
        elif g['scover'] is not None:
            item.update(kind='skipped', cover=g['scover'], cover_command=g['scommand'], cover_state='passed')
        elif g['ncover'] is not None:
            item.update(kind='skipped', cover=g['ncover'], cover_command=g['ncommand'], cover_state=g['nstate'])
        elif g['code'] is None and g['limit'] is None:
            item.update(kind='not run', reason=g['reason'])
        else:
            if g['code'] is not None:
                item.update(outcome='exit', code=int(g['code']))
            else:
                item.update(outcome='timeout', limit=int(g['limit']))
            item.update(kind=item['outcome'], summary=g['summary'], secs=int(g['secs']), log=g['log'])
            if g['files'] is not None:
                item.update(kind='narrowed', files=g['files'].split(', '), ref=g['rest'])
            elif g['cref'] is not None:
                item.update(kind='carried', ref=g['cref'])
        rec['lines'].append(item)
    return rec


def passed(rec) -> bool:
    """A record counts as a base only when it has a fingerprint, says `0 failed` and no line failed (a nonzero exit or a
    timeout). A skipped line counts only when its cover passed (`skipped: covered by`, and the covering line of the record
    passed); any `not run: covered by` line makes the record no base."""
    if not rec or rec.get('head') is None:
        return False
    m = re.search(r'(\d+) failed', rec['result'])
    if not m or int(m.group(1)):
        return False
    return all(_line_passed(l, rec) for l in rec['lines'])


def _ran_ok(line) -> bool:
    return line['kind'] != 'not run' and line['outcome'] == 'exit' and line['code'] == 0


def _line_passed(line, rec) -> bool:
    if line['kind'] == 'not run':
        return True
    if line['kind'] == 'skipped':
        return line['cover_state'] == 'passed' and any(c['n'] == line['cover'] and _ran_ok(c) for c in rec['lines'])
    return _ran_ok(line)


def record_id(rec):
    """`<yymmdd-HHMMSS>` from the record's `Taken:` line, or None."""
    m = TAKEN.match(rec.get('taken') or '') if rec else None
    return f'{m.group(1)}{m.group(2)}{m.group(3)}-{m.group(4)}{m.group(5)}{m.group(6)}' if m else None


def _kept_record(task: Path, kid: str):
    try:
        return parse_record((task / ma_schema.CHECKS_LOGS / ma_schema.CHECKS_KEPT / kid / ma_schema.CHECKS)
                            .read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError):
        return None


def kept_closure(task: Path, rec) -> dict:
    """{kept id: its parsed record, or None when missing or unreadable} for every kept record that `rec` names, followed
    through the lines the references name, in the order found."""
    out, todo = {}, [(l['ref'], l) for l in rec['lines'] if l.get('ref')]
    seen = set()
    while todo:
        ref, _line = todo.pop(0)
        kid, nn = ref.split('/')
        if (kid, nn) in seen:
            continue
        seen.add((kid, nn))
        if kid not in out:
            out[kid] = _kept_record(task, kid)
        for l in (out[kid] or {}).get('lines', []):
            if l['n'] == nn and l.get('ref'):
                todo.append((l['ref'], l))
    return out


def _only_documents(kept, now, patterns=()):
    """The non-document paths in which a kept record differs from the tree, plus `HEAD` when its head differs; [] when the
    kept record is a usable base (a fingerprint, the same head, only documents differ)."""
    if kept is None or kept['head'] is None:
        return ['no fingerprint']
    bad = ['HEAD'] if kept['head'] != now['head'] else []
    return bad + [p for p in differing_paths(kept['paths'], now['paths']) if not ma_readers.is_document(p, patterns)]


def _base_line(base, run, folder=None):
    """The passing full or narrowed or carried line of `base` for the command text `run` in the folder `folder` (the record
    line's folder label, None for the task location), or None. A line `skipped: covered by <nn>` whose cover passed gives
    the covering line (docs/specs/my-agent/check-run.md)."""
    for l in base['lines']:
        if l['command'] != run or l.get('folder') != folder:
            continue
        if l['kind'] == 'skipped':
            cover = next((c for c in base['lines'] if c['n'] == l['cover']), None)
            if l['cover_state'] == 'passed' and cover is not None and cover['kind'] != 'skipped' and _ran_ok(cover):
                return cover
        elif _ran_ok(l):
            return l
    return None


def covered_plan(entries, location) -> dict:
    """{index in `entries`: index of the cover} for the single-file unittest discover commands a full run skips.
    A command is a candidate when it is not `not run here`, `ma_readers.parse_discover` reads it (no shell operator), it has
    no `-k` and `covered_files` gives files. S (one file) is skipped and names the first wider command of the same
    interpreter word that loads all of S's files and at least one more; else it names the first earlier single-file
    command of the same interpreter word that loads the same file and has no wider cover itself. See docs/specs/my-agent/check-run.md."""
    info = []
    for entry in entries:
        parsed = None if entry['not_run'] is not None or entry.get('bad_folder') else ma_readers.parse_discover(entry['run'])
        files = (ma_readers.covered_files(entry['run'], entry.get('folder') or location)
                 if parsed is not None and '-k' not in parsed['tokens'] else None)
        word = re.search(r'\b(python3?) -m unittest discover\b', entry['run'])
        info.append((word.group(1), frozenset(Path(f).resolve() for f in files)) if files and word else None)
    wider, plan = {}, {}
    for i, mine in enumerate(info):
        if mine is None or len(mine[1]) != 1:
            continue
        wider[i] = next((j for j, other in enumerate(info) if other and other[0] == mine[0] and other[1] > mine[1]), None)
    for i, cover in wider.items():
        if cover is None:
            cover = next((j for j in wider if j < i and wider[j] is None and info[j][0] == info[i][0] and info[j][1] == info[i][1]), None)
        if cover is not None:
            plan[i] = cover
    return plan


def _narrowing_plan(entries, base, docs, location, patterns=()):
    """[{entry, action (`not run`, `full`, `carried`, `narrowed`), base (the base line, or None), files (narrowed: test file
    names sorted), run (narrowed: the command text of the && chain)}] in the order of `entries`. The test files come from
    `ma_readers.rerun_files` (the reader analysis, plus the name and listing rules for `named` documents)."""
    plan = []
    for entry in entries:
        item = {'entry': entry, 'action': 'full', 'base': None, 'files': [], 'run': entry['run']}
        plan.append(item)
        if entry['not_run'] is not None:
            item['action'] = 'not run'
            continue
        line = None if entry.get('bad_folder') else _base_line(base, entry['run'], entry.get('folder_label'))
        covered = ma_readers.covered_files(entry['run'], entry.get('folder') or location) if line else None
        if line is None or covered is None:
            continue
        item['base'] = line
        readers = ma_readers.rerun_files(covered, docs, location, patterns)
        if not readers:
            item['action'] = 'carried'
            continue
        item['action'] = 'narrowed'
        item['files'] = sorted({Path(f).name for f in readers})
        item['run'] = ma_readers.narrowed_command(entry['run'], item['files'])
    return plan


def _log_readable(task: Path, rel) -> bool:
    try:
        with open(task / rel, 'rb') as f:
            f.read(1)
        return True
    except OSError:
        return False


def _kept_line(task: Path, rec, entry):
    """The line of `rec` a same-tree run keeps for `entry`: the same command text (`run`) and folder, a full, narrowed or
    carried line that exited 0 (also one that exited nonzero when the command `fails before the task`), with a readable log;
    else None (a timeout, a failure, a skipped or not-run line, an unreadable log)."""
    for l in rec['lines']:
        if l['command'] != entry['run'] or l.get('folder') != entry.get('folder_label'):
            continue
        if l['outcome'] == 'exit' and (l['code'] == 0 or entry.get('fails_before')) and _log_readable(task, l['log']):
            return l
    return None


def _same_tree_plan(entries, rec, task: Path, location) -> list:
    """[{entry, action (`not run`, `kept`, `skipped`, `full`), base (the kept line, or None), cover (skipped: index of the
    covering entry), files, run}] in the order of `entries`. A command with no kept line is skipped when `covered_plan` says
    a full run would skip it; the other commands run."""
    covers = covered_plan(entries, location)
    plan = []
    for k, entry in enumerate(entries):
        item = {'entry': entry, 'action': 'full', 'base': None, 'files': [], 'run': entry['run'], 'cover': None}
        plan.append(item)
        if entry['not_run'] is not None:
            item['action'] = 'not run'
        elif entry.get('bad_folder'):
            continue
        else:
            line = _kept_line(task, rec, entry)
            if line is not None:
                item.update(action='kept', base=line)
            elif k in covers:
                item.update(action='skipped', cover=covers[k])
    return plan


def docs_round(task: Path, location, profile, plan_text, entries=None) -> dict:
    """The decision of the check record against the tree, for `check-commands.py` and the map: {kind, status, ...}.
    `kind` is `full` (a full run is due or not needed: `status` is the 0.37.0 value), `same tree` (an equal fingerprint: also
`base` (the parsed record) and `plan`, see `_same_tree_plan`), `run due` (a docs-only round: also
    `docs` (the differing documents), `plan` (see `_narrowing_plan`), `base` (the parsed base record), `files` (the narrowed
    test file names)). Never raises: a failure falls back to the 0.37.0 `stale (…)` value."""
    try:
        return _decide(task, location, profile, plan_text, entries)
    except Exception as e:   # the map and the script must keep working; a failure means no docs-only round
        print(f'docs_round failed, a full run is due: {type(e).__name__}: {e}', file=sys.stderr)
        return {'kind': 'full', 'status': 'stale (0 paths differ: none)'}


def _decide(task, location, profile, plan_text, entries):
    """`_decide_with` on the settings file read once (the current file); the result also holds `settings_problem`."""
    patterns, problem = ma_readers.load_settings(location)
    out = _decide_with(task, location, profile, plan_text, entries, patterns)
    out['settings_problem'] = problem
    return out


def _decide_with(task, location, profile, plan_text, entries, patterns):
    if entries is None:
        entries = commands_for(task, profile, plan_text, location=location)
    if not entries:
        return {'kind': 'full', 'status': 'not needed (no check commands)'}
    try:
        rec = parse_record((task / ma_schema.CHECKS).read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError):
        rec = None
    if rec is None:
        return {'kind': 'full', 'status': 'missing'}
    if rec['head'] is None:
        return {'kind': 'full', 'status': 'no fingerprint'}
    now = fingerprint(location, task)
    if now is None:
        return {'kind': 'full', 'status': 'no fingerprint'}
    if now['head'] != rec['head']:
        return {'kind': 'full', 'status': 'stale (HEAD moved)'}
    closure = kept_closure(task, rec)
    for kid, kept in closure.items():
        if kept is None:
            return {'kind': 'full', 'status': f'stale (kept record {kid} missing)'}
    if now['files'] == rec['files']:   # the same tree: a run keeps what passed (docs/specs/my-agent/check-run.md, "Same tree")
        for kid in sorted(closure):
            bad = _only_documents(closure[kid], now, patterns)
            if bad:
                return {'kind': 'full', 'status': f'stale (kept record {kid} differs: {", ".join(bad[:5])})'}
        oldest = min(closure) if closure else None
        diff = differing_paths(closure[oldest]['paths'], now['paths']) if oldest else []
        differs = any(differing_paths(kept['paths'], now['paths']) for kept in closure.values())
        status = (f'docs-only (checked; {len(diff)} document paths since {oldest}: {", ".join(diff[:5]) or "none"})'
                  if differs else 'current')
        return {'kind': 'same tree', 'status': status, 'base': rec, 'plan': _same_tree_plan(entries, rec, task, location)}
    diff = differing_paths(rec['paths'], now['paths'])
    if not diff:
        return {'kind': 'full', 'status': 'stale (0 paths differ: none)'}   # the hash differs but no path is listed
    stale = {'kind': 'full', 'status': f'stale ({len(diff)} paths differ: {", ".join(diff[:5])})'}
    root = git_root(location)
    if (not passed(rec) or not all(ma_readers.is_document(p, patterns) for p in diff)
            or any(now['paths'].get(p) == 'deleted' for p in diff) or root is None
            or root.resolve() != Path(location).resolve()
            or any(_only_documents(kept, now, patterns) for kept in closure.values())):
        return stale
    plan = _narrowing_plan(entries, rec, diff, location, patterns)
    files = sorted({f for item in plan for f in item['files']})
    return {'kind': 'run due', 'docs': diff, 'plan': plan, 'base': rec, 'files': files,
            'status': f'docs-only (run due; {len(diff)} paths differ: {", ".join(diff[:5])}; '
                      f'test files: {", ".join(files) or "none"})'}


def status(task: Path, location, profile, plan_text) -> str:
    """The check-record status of a task folder (see the module docstring); `location` is the task location."""
    return docs_round(task, location, profile, plan_text)['status']
