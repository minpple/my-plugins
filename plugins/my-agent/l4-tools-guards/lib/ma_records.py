"""The project records check (docs/specs/my-agent/records-and-coder-notes.md, "Project records"): decision records in
`docs/decisions/` and backlog items in `docs/backlog/` of the task location, in the format of the shared layout contract
(docs/specs/my-scaffold/project-layout.md).

`before` takes a snapshot of both folders (`records-before.json` in the task folder: path, text and mtime of each file);
`after` compares the folders with it, without git, reports the problems the records step caused and writes
`records-step.json` with each file the step wrote or changed in an allowed way and its sha256. The allowed changes are a new
file, an old record's status line (to `superseded (→ NNN)`) and the numbering line of `docs/backlog/README.md`.
Files under `docs/blueprint/` are never read.
"""
import hashlib
import json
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

NAME = re.compile(r'^(\d{3})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$')
NUMBERING = re.compile(r'The highest number used so far is (\d+)\.')
KINDS = ('next', 'review')
STATUS_ANY = re.compile(r'^- Status: (proposed|accepted|superseded \(→ \d{3}\))\s*$')
STATUS_SUPERSEDED = re.compile(r'^- Status: superseded \(→ (\d{3})\)\s*$')
DATE = re.compile(r'^- Date: \d{4}-\d{2}-\d{2}\s*$')
TITLE = re.compile(r'^# (\d{3}): \S')
HEADINGS = ['## Context', '## Decision', '## Alternatives considered', '## Consequences']


def location_is_data_folder(location, data_dir=None) -> bool:
    location = Path(location)
    try:
        return same(location.resolve(), ma_data.data_dir(data_dir).expanduser().resolve())
    except OSError:
        return False


def folders(location, data_dir=None) -> Optional[List[Path]]:
    """None when `location` is the data folder (no project, no records), else the record folders that exist."""
    if location_is_data_folder(location, data_dir):
        return None
    location = Path(location)
    return [location / d for d in DIRS if (location / d).is_dir()]


def read_files(location) -> Dict[str, dict]:
    """`{relative path: {'text', 'mtime'}}` of every file directly in the record folders that exist."""
    out = {}
    for d in DIRS:
        folder = Path(location) / d
        if not folder.is_dir():
            continue
        for p in sorted(folder.iterdir()):
            if p.is_file():
                try:
                    out[f'{d}/{p.name}'] = {'text': p.read_text(encoding='utf-8', errors='replace'),
                                            'mtime': p.stat().st_mtime}
                except OSError:
                    continue
    return out


def _dirs_present(location) -> List[str]:
    return [d for d in DIRS if (Path(location) / d).is_dir()]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _numbered(files: Dict[str, str], d: str) -> Dict[str, int]:
    """`{rel: number}` of the files of folder `d` whose name is of the form NNN-slug.md."""
    out = {}
    for rel in files:
        if rel.startswith(d + '/'):
            m = NAME.match(rel[len(d) + 1:])
            if m:
                out[rel] = int(m.group(1))
    return out


def highest(files: Dict[str, str], d: str) -> Optional[int]:
    nums = _numbered(files, d).values()
    return max(nums) if nums else None


def numbering(files: Dict[str, str]) -> Optional[Tuple[int, int]]:
    """`(value, line number)` of the numbering sentence in the backlog README, or None."""
    text = files.get(README)
    if text is None:
        return None
    for i, line in enumerate(text.splitlines(), 1):
        m = NUMBERING.search(line)
        if m:
            return int(m.group(1)), i
    return None


def _record_form(rel: str, text: str) -> List[str]:
    """Problems of a record against the contract's lines: title, date, one status value, the four headings, in order."""
    lines = [l for l in text.splitlines() if l.strip()]
    out = []
    num = NAME.match(rel.rsplit('/', 1)[-1])
    t = TITLE.match(lines[0]) if lines else None
    if not t:
        out.append(f'{rel}:1 the first line is not `# NNN: <title>`')
    elif num and t.group(1) != num.group(1):
        out.append(f'{rel}:1 the title number {t.group(1)} is not the file number {num.group(1)}')
    if len(lines) < 2 or not DATE.match(lines[1]):
        out.append(f'{rel} the line after the title is not `- Date: YYYY-MM-DD`')
    if len(lines) < 3 or not STATUS_ANY.match(lines[2]):
        out.append(f'{rel} the third line is not `- Status:` with one value (proposed, accepted or superseded (→ NNN))')
    heads = [l.strip() for l in lines if l.startswith('## ')]
    if heads != HEADINGS:
        out.append(f'{rel} the headings are not {", ".join(HEADINGS)} in this order')
    return out


def problems_of(files: Dict[str, str]) -> List[str]:
    """Format problems of the state `files` (`{rel: text}`)."""
    out = []
    for d in DIRS:
        seen = {}
        for rel in sorted(r for r in files if r.startswith(d + '/')):
            name = rel[len(d) + 1:]
            if not name.endswith('.md') or name == ('_TEMPLATE.md' if d == DECISIONS_DIR else 'README.md'):
                continue
            m = NAME.match(name)
            if not m:
                out.append(f'{rel} the file name is not of the form NNN-slug.md')
                continue
            n = int(m.group(1))
            if n in seen:
                out.append(f'{rel} the number {m.group(1)} is also used by {seen[n]}')
            else:
                seen[n] = rel
            if d == BACKLOG_DIR:
                text = files[rel]
                kind = re.search(r'^- Kind:\s*(.*?)\s*$', text, re.M)
                if not kind:
                    out.append(f'{rel} has no `- Kind:` line')
                elif kind.group(1) not in KINDS:
                    out.append(f'{rel} `- Kind:` is `{kind.group(1)}`, not next or review')
                if not re.search(r'^- From:\s*\S', text, re.M):
                    out.append(f'{rel} has no `- From:` line')
    num = numbering(files)
    top = highest(files, BACKLOG_DIR)
    if num and top is not None and num[0] < top:
        out.append(f'{README}:{num[1]} the numbering line {num[0]:03d} is lower than the highest item {top:03d}')
    return out


def texts(snapshot_files: Dict[str, dict]) -> Dict[str, str]:
    return {rel: v['text'] for rel, v in snapshot_files.items()}


def _normalize_readme(text: str) -> str:
    return ' '.join(NUMBERING.sub('', text).split())


def compare(location, snap: dict) -> dict:
    """What changed in the record folders since the snapshot `snap`: files written, allowed changes, problems the
    step caused, problems that were already there, and the sha256 of every file the step wrote or changed."""
    before = texts(snap['files'])
    now_files = read_files(location)
    now = texts(now_files)
    old = problems_of(before)
    wrote, changed, problems, step = [], [], [], {}
    present = _dirs_present(location)
    for d in DIRS:
        if d in present and d not in snap.get('dirs', []):
            problems.append(f'{d}/ the folder was created by the step')
    for rel in sorted(before):
        if rel not in now:
            name = rel.rsplit('/', 1)[-1]
            if name.endswith('.md'):
                problems.append(f'{rel} was deleted')
    caused_new_records, new_items, pointers = [], [], []
    for rel in sorted(now):
        d, name = rel.rsplit('/', 1)
        if not name.endswith('.md'):
            continue
        if rel not in before:
            if rel == README:
                problems.append(f'{rel} was created by the step')
                continue
            if rel == TEMPLATE or not NAME.match(name):
                if rel == TEMPLATE:
                    problems.append(f'{rel} was created by the step')
                continue                                   # a bad name is reported by problems_of
            wrote.append(rel)
            step[rel] = _sha(now[rel])
            (caused_new_records if d == DECISIONS_DIR else new_items).append(rel)
            if d == DECISIONS_DIR:
                problems.extend(_record_form(rel, now[rel]))
        elif now[rel] != before[rel]:
            if rel == README:
                if _normalize_readme(now[rel]) != _normalize_readme(before[rel]):
                    problems.append(f'{rel} was changed beyond the number in the numbering line')
                else:
                    a, b = numbering(before), numbering(now)
                    old_n = '%03d' % a[0] if a else 'none'
                    new_n = '%03d' % b[0] if b else 'none'
                    changed.append((rel, f'numbering line {old_n} → {new_n}'))
                    step[rel] = _sha(now[rel])
            elif d == DECISIONS_DIR and NAME.match(name):
                ol, nl = before[rel].splitlines(), now[rel].splitlines()
                diffs = [i for i in range(min(len(ol), len(nl))) if ol[i] != nl[i]]
                if len(ol) == len(nl) and len(diffs) == 1 and ol[diffs[0]].startswith('- Status:') \
                        and nl[diffs[0]].startswith('- Status:'):
                    sup = STATUS_SUPERSEDED.match(nl[diffs[0]])
                    if sup:
                        pointers.append((rel, diffs[0] + 1, int(sup.group(1))))
                        changed.append((rel, 'status line'))
                    else:
                        problems.append(f'{rel}:{diffs[0] + 1} the status line was changed to something other than '
                                        '`superseded (→ NNN)`')
                else:
                    problems.append(f'{rel} an existing record was changed beyond its status line')
            elif d == BACKLOG_DIR and NAME.match(name):
                problems.append(f'{rel} an existing item was changed')
            else:
                problems.append(f'{rel} was changed')
    added = {_numbered(now, DECISIONS_DIR)[r] for r in caused_new_records}
    for rel, line, n in pointers:
        if n not in added:
            problems.append(f'{rel}:{line} `superseded (→ {n:03d})` names {n:03d}, not a record the step added')
        else:
            step[rel] = _sha(now[rel])                     # exempt only a pointer that passed the check
    # numbers of the new records and items, against the state before the step
    top = highest(before, DECISIONS_DIR)
    expect = (top or 0) + 1
    for rel in sorted(caused_new_records, key=lambda r: _numbered(now, DECISIONS_DIR)[r]):
        n = _numbered(now, DECISIONS_DIR)[rel]
        if n != expect:
            problems.append(f'{rel} the number is {n:03d}, the next one is {expect:03d}')
        expect = n + 1 if n >= expect else expect
    base = highest(before, BACKLOG_DIR) or 0
    nb = numbering(before)
    if nb:
        base = max(base, nb[0])
    for rel in sorted(new_items):
        n = _numbered(now, BACKLOG_DIR)[rel]
        if n <= base:
            problems.append(f'{rel} the number {n:03d} is not after {base:03d}, the higher of the numbering line '
                            'and the highest item')
    if README in now and new_items and numbering(now) is None:
        problems.append(f'{README} has no numbering line `The highest number used so far is NNN.` after the step')
    # problems of the form that the step caused
    now_problems = problems_of(now)
    old_still = [p for p in now_problems if p in old]
    problems.extend(p for p in now_problems if p not in old)
    return {'wrote': wrote, 'changed': changed, 'problems': problems, 'old': old_still, 'step': step,
            'counts': (len(caused_new_records), len(new_items))}


def make_snapshot(location) -> dict:
    return {'dirs': _dirs_present(location), 'files': read_files(location)}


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
            current = _sha(p.read_text(encoding='utf-8', errors='replace'))
        except OSError:
            continue
        if current != sha:
            continue
        out[p] = before[rel]['mtime'] if rel in before else None
    return out
