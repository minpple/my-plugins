#!/usr/bin/env python3
"""Check the project records (docs/specs/my-agent/records-and-coder-notes.md, "Project records") before and after the records step.

usage: records.py before|after --loc <task location> --task <absolute task folder> [--data-dir X]

before: prints the record folders (`decisions:` / `backlog:` lines, or `missing:` lines), one `problem: <path>[:<line>] <what>`
  per format problem, and writes the snapshot `<task folder>/records-before.json`; a second run keeps the snapshot, prints
  `snapshot: kept` and the `wrote:` / `changed:` lines since it. Ends with `ok: decisions <n>, backlog <n>` without problems.
after: compares the folders with the snapshot (no git), prints `wrote:` / `changed:` lines, `problem:` lines for what the
  step caused and `old problem:` lines for what was there before, writes `<task folder>/records-step.json` (the allowed
  files and their sha256) and ends with `ok: decisions +<n>, backlog +<n>` when the step caused no problem.
Location = the data folder: `records: off (...)`, nothing written. Files under `docs/blueprint/` are never read.
Exit 0 ok or off, 1 problems (after: only those the step caused), 2 bad arguments or no snapshot.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import ma_records as R  # noqa: E402


def _folder_lines(location: Path, files: dict) -> None:
    texts = R.texts(files)
    for d in R.DIRS:
        label = d.rsplit('/', 1)[-1]
        folder = location / d
        if not folder.is_dir():
            print(f'missing: {d}/ (nothing is written there; the folder is not created)')
            continue
        top = R.highest(texts, d)
        if d == R.DECISIONS_DIR:
            state = f'highest {top:03d}' if top is not None else 'empty, next 001'
        else:
            num = R.numbering(texts)
            state = (f'numbering line {num[0]:03d}' if num else 'numbering line none') + \
                (f', highest item {top:03d}' if top is not None else ', no item')
        print(f'{label}: {folder} ({state})')
    if (location / R.BACKLOG_DIR).is_dir() and R.README not in texts:
        print(f'missing: {R.README} (no numbering line is written)')


def _counts(texts: dict) -> str:
    return f'decisions {len(R._numbered(texts, R.DECISIONS_DIR))}, backlog {len(R._numbered(texts, R.BACKLOG_DIR))}'


def _print_changes(res: dict) -> None:
    for rel in res['wrote']:
        print(f'wrote: {rel}')
    for rel, what in res['changed']:
        print(f'changed: {rel} ({what})')


def main() -> int:
    parser = argparse.ArgumentParser(description='check the project records before and after the records step')
    parser.add_argument('command', choices=['before', 'after'])
    parser.add_argument('--loc', required=True)
    parser.add_argument('--task', required=True)
    parser.add_argument('--data-dir', default=None)
    args = parser.parse_args()
    location = Path(args.loc).expanduser()
    task = Path(args.task).expanduser()
    if not location.is_dir():
        print(f'records: no such folder: {location}', file=sys.stderr)
        return 2
    if not task.is_dir() or not task.is_absolute():
        print(f'records: the task folder must be an existing absolute path: {task}', file=sys.stderr)
        return 2
    location = location.resolve()
    if R.location_is_data_folder(location, args.data_dir):
        print('records: off (the task location is the data folder)')
        return 0
    snap_path = task / R.SNAPSHOT
    snap = R.load(snap_path)
    if args.command == 'after':
        if snap is None:
            print(f'records: no snapshot {snap_path}; run `before` first', file=sys.stderr)
            return 2
        res = R.compare(location, snap)
        _print_changes(res)
        for p in res['old']:
            print(f'old problem: {p}')
        for p in res['problems']:
            print(f'problem: {p}')
        (task / R.STEP).write_text(json.dumps({'files': res['step']}, indent=1), encoding='utf-8')
        if res['problems']:
            return 1
        print(f'ok: decisions +{res["counts"][0]}, backlog +{res["counts"][1]}')
        return 0
    files = R.read_files(location)
    _folder_lines(location, files)
    problems = R.problems_of(R.texts(files))
    for p in problems:
        print(f'problem: {p}')
    if snap is None:
        snap_path.write_text(json.dumps(R.make_snapshot(location)), encoding='utf-8')
    else:
        print('snapshot: kept')
        _print_changes(R.compare(location, snap))
    if problems:
        return 1
    print(f'ok: {_counts(R.texts(files))}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
