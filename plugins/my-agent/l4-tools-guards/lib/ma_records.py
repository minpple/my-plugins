"""The project records check (docs/specs/my-agent/records-and-coder-notes.md, "Project records"): decision records in
`docs/decisions/` and backlog items in `docs/backlog/` of the task location, in the format of the shared layout contract
(docs/specs/my-scaffold/project-layout.md). With the unit list `.claude/rules/project-units.md` the records are the files
of `common/` and the listed unit folders under each of the two folders; without it, the files directly in them.

`before` takes a snapshot of both folders and every subfolder in them (`records-before.json` in the task folder: path,
text and mtime of each file, the unit list and its problems); `after` compares the folders with it, without git, reports
the problems the records step caused and writes `records-step.json` with each file the step wrote or changed in an allowed
way and its sha256. The allowed changes are a new file (also in a unit or `common/` folder the step creates) and, in an
old record, its status line (to `superseded (→ <file name>)`), a `Superseded in part by <file name>` line inserted before
its first `## ` heading naming a record the step added (once per record), or both. Files under `docs/blueprint/` are never read.
"""
import datetime
import difflib
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import ma_data
from ma_path import same

DECISIONS_DIR, BACKLOG_DIR = DIRS = ('docs/decisions', 'docs/backlog')
SNAPSHOT = 'records-before.json'
STEP = 'records-step.json'
README = 'docs/backlog/README.md'
TEMPLATE = 'docs/decisions/_TEMPLATE.md'
UNITS_FILE = '.claude/rules/project-units.md'
COMMON = 'common'
NOT_RECORDS = (README, TEMPLATE)               # the only files of the folders that are not records, at these paths

NAME = re.compile(r'^(\d{4})-(\d{2})-(\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$')
KINDS = ('next', 'review')
FILE_NAME = r'[a-z0-9]+(?:-[a-z0-9]+)*\.md'
STATUS_ANY = re.compile(rf'^- Status: (proposed|accepted|superseded \(→ {FILE_NAME}\))\s*$')
STATUS_SUPERSEDED = re.compile(rf'^- Status: superseded \(→ ({FILE_NAME})\)\s*$')
PARTIAL = re.compile(rf'^(?:- )?Superseded in part by ({FILE_NAME})\s*$')
DATE = re.compile(r'^- Date:')
TITLE = re.compile(r'^# \S')
NUMBERED_TITLE = re.compile(r'^# \d+:')
HEADINGS = ['## Context', '## Decision', '## Alternatives considered', '## Consequences']
UNIT_LINE = re.compile(r'^- Unit:')
UNIT_FORM = re.compile(r'^- Unit: ([a-z0-9]+(?:-[a-z0-9]+)*) <- (\S.*)$')
NOT_OF_FORM = 'the unit line is not of the form `- Unit: <name> <- <path pattern>, …`'


def valid_name(name: str) -> bool:
    m = NAME.match(name)
    if not m:
        return False
    try:
        datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return False
    return True


def read_units(location) -> Tuple[Optional[List[str]], List[str]]:
    """`(units, problems)` of the unit list: `units` is None without the file (flat folders), else the valid unit names
    in order (an empty list: the project still has units, only `common/`). A line not of the form, a unit named twice and
    a list with no unit lines are problems; the other lines still count. Never raises."""
    try:
        text = (Path(location) / UNITS_FILE).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return None, []
    units, problems, first = [], [], {}
    found = False
    for i, line in enumerate(text.splitlines(), 1):
        if not UNIT_LINE.match(line):
            continue
        found = True
        m = UNIT_FORM.match(line.rstrip())
        if not m or m.group(1) == COMMON or not all(part.strip() for part in m.group(2).split(',')):
            problems.append(f'{UNITS_FILE}:{i} {NOT_OF_FORM}')
        elif m.group(1) in first:
            problems.append(f'{UNITS_FILE}:{i} the unit {m.group(1)} is also named on line {first[m.group(1)]}')
        else:
            first[m.group(1)] = i
            units.append(m.group(1))
    if not found:
        problems.append(f'{UNITS_FILE} the unit list has no unit lines')
    return units, problems


def location_is_data_folder(location, data_dir=None) -> bool:
    location = Path(location)
    try:
        return same(location.resolve(), ma_data.data_dir(data_dir).expanduser().resolve())
    except OSError:
        return False


def folders(location, data_dir=None) -> Optional[List[Path]]:
    """None when `location` is the data folder (no project, no records), else the folders the records step may write:
    with a unit list `common/` and each listed unit folder (it need not exist yet) under each existing top folder,
    without one the existing top folders."""
    if location_is_data_folder(location, data_dir):
        return None
    location = Path(location)
    tops = [location / d for d in DIRS if (location / d).is_dir()]
    units, _ = read_units(location)
    if units is None:
        return tops
    return [top / sub for top in tops for sub in [COMMON] + units]


def read_files(location) -> Dict[str, dict]:
    """`{relative path: {'text', 'mtime'}}` of every file in the record folders that exist, at any depth, and
    `{'text': '', 'mtime': 0}` under `<folder>/` for each subfolder that holds nothing (so an empty one is reported)."""
    out = {}
    for d in DIRS:
        folder = Path(location) / d
        if not folder.is_dir():
            continue
        for root, dirnames, filenames in os.walk(folder):
            dirnames.sort()
            base = Path(root)
            if not dirnames and not filenames and base != folder:
                out[f'{d}/{base.relative_to(folder).as_posix()}/'] = {'text': '', 'mtime': 0}
            for name in sorted(filenames):
                q = base / name
                rel = f'{d}/{q.relative_to(folder).as_posix()}'
                try:
                    with q.open(encoding='utf-8', errors='replace', newline='') as f:     # keep the line endings
                        out[rel] = {'text': f.read(), 'mtime': q.stat().st_mtime}
                except OSError:
                    continue
    return out


def _dirs_present(location) -> List[str]:
    return [d for d in DIRS if (Path(location) / d).is_dir()]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _split(rel: str) -> Tuple[str, Optional[str], str]:
    """`(top folder, subfolder or None, file name)` of a relative path under a record folder."""
    for d in DIRS:
        if rel.startswith(d + '/'):
            sub, _, name = rel[len(d) + 1:].rpartition('/')
            return d, sub or None, name
    return '', None, rel


def _folder_ok(sub: Optional[str], units: Optional[List[str]]) -> bool:
    if units is None:
        return sub is None
    return sub is not None and (sub == COMMON or sub in units)


def is_record(rel: str, units: Optional[List[str]]) -> bool:
    """True for a file with a valid record name in a record folder."""
    _, sub, name = _split(rel)
    return valid_name(name) and _folder_ok(sub, units)


def records_of(files: Dict[str, str], d: str, units: Optional[List[str]]) -> List[str]:
    return sorted(r for r in files if r.startswith(d + '/') and is_record(r, units))


def _record_form(rel: str, text: str) -> List[str]:
    """Problems of a record against the contract's lines: title without a number, no date line, one status value on the
    line after the title, the four headings, in order."""
    lines = [l for l in text.splitlines() if l.strip()]
    out = []
    if not lines or not TITLE.match(lines[0]):
        out.append(f'{rel}:1 the first line is not `# <title>`')
    elif NUMBERED_TITLE.match(lines[0]):
        out.append(f'{rel}:1 the title has a number (`# <digits>:`)')
    head = []
    for l in lines:
        if l.startswith('## '):
            break
        head.append(l)
    if any(DATE.match(l) for l in head):
        out.append(f'{rel} has a `- Date:` line')
    if len(lines) < 2 or not STATUS_ANY.match(lines[1]):
        out.append(f'{rel} the line after the title is not `- Status:` with one value '
                   '(proposed, accepted or superseded (→ <file name>))')
    heads = [l.strip() for l in lines if l.startswith('## ')]
    if heads != HEADINGS:
        out.append(f'{rel} the headings are not {", ".join(HEADINGS)} in this order')
    return out


def problems_of(files: Dict[str, str], units: Optional[List[str]]) -> List[str]:
    """Format problems of the state `files` (`{rel: text}`) of a project whose valid units are `units` (None: no unit
    list)."""
    out = []
    seen = {}
    for d in DIRS:
        reported = set()
        for rel in sorted(r for r in files if r.startswith(d + '/')):
            _, sub, name = _split(rel)
            if sub is not None and not _folder_ok(sub, units):
                if sub not in reported:
                    reported.add(sub)
                    if units is None:
                        out.append(f'{d}/{sub}/ a subfolder in a project without a unit list (its files are not records)')
                    else:
                        out.append(f'{d}/{sub}/ the folder is neither common/ nor a listed unit')
                continue
            if not name.endswith('.md') or rel in NOT_RECORDS:
                continue
            if sub is None and units is not None:
                out.append(f'{rel} a record directly in {d}/ of a project with a unit list')
            if not valid_name(name):
                out.append(f'{rel} the file name is not of the form yyyy-mm-dd-<slug>.md')
                continue
            if name in seen:
                out.append(f'{rel} the name is also used by {seen[name]}')
            else:
                seen[name] = rel
            text = files[rel]
            if d == DECISIONS_DIR:
                out.extend(_record_form(rel, text))
                continue
            kind = re.search(r'^- Kind:\s*(.*?)\s*$', text, re.M)
            if not kind:
                out.append(f'{rel} has no `- Kind:` line')
            elif kind.group(1) not in KINDS:
                out.append(f'{rel} `- Kind:` is `{kind.group(1)}`, not next or review')
            if not re.search(r'^- From:\s*\S', text, re.M):
                out.append(f'{rel} has no `- From:` line')
    return out


def texts(snapshot_files: Dict[str, dict]) -> Dict[str, str]:
    return {rel: v['text'] for rel, v in snapshot_files.items()}


def _record_edit(ol: List[str], nl: List[str]):
    """How an old record's lines `ol` became `nl`, when only allowed edits were made, else None: `(status, partials)`
    with `status` the `(line number, text, old index)` of a changed `- Status:` line or None, and `partials` the
    `(line number, name, already named)` of each `Superseded in part by` line inserted before the first `## ` heading."""
    head = next((i for i, l in enumerate(ol) if l.startswith('## ')), len(ol))
    named = {m.group(1) for m in map(PARTIAL.match, ol[:head]) if m}
    status, partials = None, []

    def take(j1, j2):
        for j in range(j1, j2):
            m = PARTIAL.match(nl[j])
            if not m:
                return False
            partials.append((j + 1, m.group(1), m.group(1) in named))
            named.add(m.group(1))
        return True

    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ol, nl, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        if i2 > head or tag == 'delete':
            return None
        if tag == 'insert':
            if not take(j1, j2):
                return None
            continue
        if i2 - i1 != 1 or not ol[i1].startswith('- Status:') or status is not None:
            return None
        picked = [j for j in range(j1, j2) if nl[j].startswith('- Status:')]
        if len(picked) != 1:
            return None
        status = (picked[0] + 1, nl[picked[0]], i1)
        if not take(j1, picked[0]) or not take(picked[0] + 1, j2):
            return None
    return status, partials


def _bytes_match(old: str, new: str, edit) -> bool:
    """True when `new` is `old` byte for byte once the edited lines (the changed status line's text, the inserted
    partial lines) are set aside: a changed line ending or a dropped final newline `splitlines()` hides is a difference."""
    status, partials = edit
    ol, nl = old.splitlines(True), new.splitlines(True)
    drop = {line - 1 for line, _, _ in partials}
    if status is not None:                         # the status line keeps only its line ending
        ol[status[2]] = ol[status[2]][len(ol[status[2]].rstrip('\r\n')):]
        nl[status[0] - 1] = nl[status[0] - 1][len(nl[status[0] - 1].rstrip('\r\n')):]
    return ol == [l for j, l in enumerate(nl) if j not in drop]


def compare(location, snap: dict) -> dict:
    """What changed in the record folders since the snapshot `snap`: files written, allowed changes, problems the
    step caused, problems that were already there, and the sha256 of every file the step wrote or changed."""
    before = texts(snap['files'])
    now = texts(read_files(location))
    old = list(snap.get('unit_problems') or []) + problems_of(before, snap.get('units'))
    units, unit_problems = read_units(location)
    now_problems = unit_problems + problems_of(now, units)
    wrote, changed, problems, step = [], [], [], {}
    present = _dirs_present(location)
    for d in DIRS:
        if d in present and d not in snap.get('dirs', []):
            problems.append(f'{d}/ the folder was created by the step')
    for rel in sorted(before):
        if rel not in now and rel.endswith('.md'):
            problems.append(f'{rel} was deleted')
    new_records, new_items, pointers, partial_lines = [], [], [], []
    failed = set()
    for rel in sorted(now):
        d, sub, name = _split(rel)
        if not name.endswith('.md'):
            continue
        if rel not in before:
            if rel in (README, TEMPLATE):
                problems.append(f'{rel} was created by the step')
                continue
            if sub is not None and not _folder_ok(sub, units):
                problems.append(f'{rel} was added in {d}/{sub}/, which is not a record folder')
                continue
            if not is_record(rel, units):
                continue                                   # a bad name or folder is reported by problems_of
            wrote.append(rel)
            step[rel] = _sha(now[rel])
            (new_records if d == DECISIONS_DIR else new_items).append(rel)
        elif now[rel] != before[rel]:
            if rel == README:
                problems.append(f'{rel} was changed')
            elif d == DECISIONS_DIR and is_record(rel, units):
                edit = _record_edit(before[rel].splitlines(), now[rel].splitlines())
                if edit is not None and edit != (None, []) and not _bytes_match(before[rel], now[rel], edit):
                    edit = None
                if edit is None or edit == (None, []):
                    problems.append(f'{rel} an existing record was changed beyond its status line')
                else:
                    status, partials = edit
                    if status is not None:
                        line, text, _ = status
                        sup = STATUS_SUPERSEDED.match(text)
                        if sup:
                            pointers.append((rel, line, sup.group(1)))
                            changed.append((rel, 'status line'))
                        else:
                            problems.append(f'{rel}:{line} the status line was changed to something other than '
                                            '`superseded (→ <file name>)`')
                            failed.add(rel)
                    if partials:
                        changed.append((rel, 'superseded in part'))
                    for line, name, dup in partials:
                        partial_lines.append((rel, line, name, dup))
            elif d == BACKLOG_DIR and is_record(rel, units):
                problems.append(f'{rel} an existing item was changed')
            else:
                problems.append(f'{rel} was changed')
    added = {r.rsplit('/', 1)[-1] for r in new_records}
    for rel, line, target in pointers:
        if target not in added:
            problems.append(f'{rel}:{line} `superseded (→ {target})` names {target}, not a record the step added')
            failed.add(rel)
    for rel, line, name, dup in partial_lines:
        if dup:
            problems.append(f'{rel}:{line} already names {name}')
            failed.add(rel)
        elif name not in added:
            problems.append(f'{rel}:{line} `Superseded in part by {name}` names {name}, not a record the step added')
            failed.add(rel)
    for rel in {r for r, _, _ in pointers} | {r for r, _, _, _ in partial_lines}:
        if rel not in failed:
            step[rel] = _sha(now[rel])                     # exempt only a pointer or line that passed the check
    old_still = [p for p in now_problems if p in old]
    problems.extend(p for p in now_problems if p not in old)
    return {'wrote': wrote, 'changed': changed, 'problems': problems, 'old': old_still, 'step': step,
            'counts': (len(new_records), len(new_items))}


def make_snapshot(location) -> dict:
    units, unit_problems = read_units(location)
    return {'dirs': _dirs_present(location), 'files': read_files(location), 'units': units,
            'unit_problems': unit_problems}


def load(path: Path) -> Optional[dict]:
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def exempt(location, task_dir) -> Dict[Path, Optional[float]]:
    """The files of the records step that the freshness check does not count, by content: `{absolute path: None for a
    file the step added, the mtime before the step for a file the step changed}`. Only a file whose current sha256 is the
    one in `records-step.json` is kept."""
    step = load(Path(task_dir) / STEP)
    snap = load(Path(task_dir) / SNAPSHOT)
    if not isinstance(step, dict) or not isinstance(snap, dict):
        return {}
    out = {}
    before = snap.get('files') or {}
    for rel, sha in (step.get('files') or {}).items():
        p = Path(location) / rel
        try:
            with p.open(encoding='utf-8', errors='replace', newline='') as f:
                current = _sha(f.read())
        except OSError:
            continue
        if current != sha:
            continue
        out[p] = before[rel]['mtime'] if rel in before else None
    return out
