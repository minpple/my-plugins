#!/usr/bin/env python3
"""Retro improvement points in <data folder>/feedback.md (docs/specs/my-agent/maintenance.md).

usage: feedback.py add L<1-4> <task-id> "<text>"   append `- [open] L<n> <YYYY-MM-DD> <task-id>: <text>` under ## Open
                                                   (a text ending with ` (again: …)` is refused)
       feedback.py count                           print `L1 <n> · L2 <n> · L3 <n> · L4 <n>`, then one line
                                                   `REVIEW: <n>. L<k> met in <m> tasks: <text>` for each open item met in
                                                   3 or more tasks (most tasks first, at most 5), then `REVIEW: <r> more`
       feedback.py list [L<1-4>]                   print the open items numbered `<n>. <item without "- [open] ">`;
                                                   with a level, only that level's items (same numbers)
       feedback.py again <n> <task-id>             record a recurrence on open item <n> (as `list` numbers it): add the
                                                   task to its ` (again: …)` part; print `<n>. met in <m> tasks`
       feedback.py done <n> "<what fixed it>"      move open item <n> (as `list` numbers it) to the end of ## Done
                                                   as `- [done] … → <what fixed it>`
File format: `# my-agent feedback`, `## Open`, `## Done`; one `- [open|done] L<1-4> <YYYY-MM-DD> <task-id>: <text>`
line per item, an open one optionally ending ` (again: <task-id>, <task-id>)`. $MA_FEEDBACK_FILE overrides the file.
Any form ends with `--data-dir <folder>` (the data folder; default: the setting, else ~/.my-agent-data); it is taken
only as the last two arguments. Exit 0 done, 2 bad arguments (also `again` on a line that is not in the item form).
"""
import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import ma_data  # noqa: E402
import ma_schema  # noqa: E402

OPEN = re.compile(r'^- \[open\] L([1-4]) ')
AGAIN = re.compile(r' \(again: ([^()\n]*)\)$')
ITEM = re.compile(r'^- \[open\] L([1-4]) \S+ (\S+?): (.*)$')
REVIEW_FROM = 3   # an open item met in this many tasks is shown to the person
REVIEW_MAX = 5
TEXT_MAX = 80


DATA_DIR = None   # set by main() from a trailing `--data-dir X`


def path() -> Path:
    return ma_data.feedback_file(DATA_DIR)


def load() -> list:
    p = path()
    return p.read_text(encoding='utf-8').splitlines() if p.exists() else ['# my-agent feedback', '', '## Open',
                                                                         '', '## Done']


def save(lines: list) -> None:
    path().parent.mkdir(parents=True, exist_ok=True)
    path().write_text('\n'.join(lines).rstrip('\n') + '\n', encoding='utf-8')


def span(lines: list, name: str):
    """(heading index, end index) of `## <name>`, adding the section at the end when it is missing."""
    if not any(ma_schema.heading_name(l) == name for l in lines):
        lines += ['', f'## {name}']
    start = next(i for i, l in enumerate(lines) if ma_schema.heading_name(l) == name)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('## ')), len(lines))
    return start, end


def append_item(lines: list, name: str, entry: str) -> None:
    start, end = span(lines, name)
    last = max((i for i in range(start + 1, end) if lines[i].strip()), default=None)
    if last is None:
        lines[start + 1:end] = ['', entry] + ([''] if end < len(lines) else [])
    else:
        lines.insert(last + 1, entry)


def add(level: str, task: str, text: str) -> None:
    lines = load()
    append_item(lines, 'Open', f'- [open] {level} {datetime.date.today().isoformat()} {task}: {text}')
    save(lines)


def open_items(lines: list) -> list:
    start, end = span(lines, 'Open')
    return [i for i in range(start + 1, end) if OPEN.match(lines[i])]


def listing(level: str = '') -> str:
    lines = load()
    return '\n'.join(f'{n}. {lines[i][len("- [open] "):]}' for n, i in enumerate(open_items(lines), 1)
                     if not level or lines[i].startswith(f'- [open] {level} '))


def recurrences(line: str) -> list:
    m = AGAIN.search(line)
    return [t.strip() for t in m.group(1).split(',') if t.strip()] if m else []


def again(n: int, task: str):
    """Record `task` on open item n; the item's task count, or None when n is no open item or the file is missing."""
    if not path().exists():
        return None
    lines = load()
    items = open_items(lines)
    if not 1 <= n <= len(items):
        return None
    line = lines[items[n - 1]]
    own = ITEM.match(line)
    if not own:
        return None
    ids = recurrences(line)
    if task == own.group(2) or task in ids:
        return 1 + len(set(ids))
    ids.append(task)
    base = AGAIN.sub('', line)
    lines[items[n - 1]] = f'{base} (again: {", ".join(ids)})'
    save(lines)
    return 1 + len(set(ids))


def done(n: int, fixed: str) -> bool:
    lines = load()
    items = open_items(lines)
    if not 1 <= n <= len(items):
        return False
    item = lines.pop(items[n - 1])
    append_item(lines, 'Done', f'- [done] {item[len("- [open] "):]} → {fixed}')
    save(lines)
    return True


def count() -> str:
    p = path()
    n = {str(i): 0 for i in range(1, 5)}
    if p.exists():
        for line in p.read_text(encoding='utf-8').splitlines():
            m = OPEN.match(line)
            if m:
                n[m.group(1)] += 1
    out = [' · '.join(f'L{k} {v}' for k, v in n.items())]
    if p.exists():
        lines = load()
        met = []
        for num, i in enumerate(open_items(lines), 1):
            m = ITEM.match(lines[i])
            tasks = 1 + len(set(recurrences(lines[i])))
            if m and tasks >= REVIEW_FROM:
                text = AGAIN.sub('', m.group(3))
                met.append((-tasks, num, m.group(1), text if len(text) <= TEXT_MAX else text[:TEXT_MAX] + '…'))
        met.sort(key=lambda e: e[:2])
        out += [f'REVIEW: {num}. L{k} met in {-t} tasks: {text}' for t, num, k, text in met[:REVIEW_MAX]]
        if len(met) > REVIEW_MAX:
            out.append(f'REVIEW: {len(met) - REVIEW_MAX} more')
    return '\n'.join(out)


def main(argv) -> int:
    global DATA_DIR
    DATA_DIR = None
    if len(argv) >= 2 and argv[-2] == '--data-dir':
        DATA_DIR, argv = argv[-1], argv[:-2]
    if argv[:1] == ['count'] and len(argv) == 1:
        print(count())
        return 0
    if argv == ['list'] or (len(argv) == 2 and argv[0] == 'list' and re.fullmatch(r'L[1-4]', argv[1])):
        out = listing(argv[1] if len(argv) == 2 else '')
        if out:
            print(out)
        return 0
    if (len(argv) == 3 and argv[0] == 'again' and re.fullmatch(r'[0-9]+', argv[1]) and argv[2]
            and not re.search(r'[\s,()]', argv[2])):
        met = again(int(argv[1]), argv[2])
        if met is not None:
            print(f'{int(argv[1])}. met in {met} tasks')
            return 0
    if (len(argv) == 3 and argv[0] == 'done' and argv[1].isdigit() and argv[2].strip() and '\n' not in argv[2]
            and done(int(argv[1]), argv[2].strip())):
        return 0
    if (len(argv) == 4 and argv[0] == 'add' and re.fullmatch(r'L[1-4]', argv[1]) and argv[2].strip()
            and not re.search(r'\s', argv[2].strip()) and argv[3].strip() and '\n' not in argv[3]
            and not AGAIN.search(' ' + argv[3].strip())):
        add(argv[1], argv[2].strip(), argv[3].strip())
        return 0
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
