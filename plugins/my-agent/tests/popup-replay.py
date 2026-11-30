#!/usr/bin/env python3
"""Replay the real popup entries of a task through run-log.py and popup-log.py and check what they record.

usage: popup-replay.py --entries <popup-entries.jsonl> --task-folder <dir>

--entries has the `AskUserQuestion` entries of the task's session as the transcript wrote them (the assistant entry
with the `tool_use`, the user entry with the matching `tool_result` and `toolUseResult`). --task-folder holds the task's
run-log.md; its `step:` lines give the window and the steps. Nothing else is read (no transcript), and nothing is
written outside a temporary task (a fake project with its own `.active`, owned by a fixed fake session).

In time order (entry time against step-line times, converted as `ma_usage` does), the replay feeds the temporary task:
each `step:` line to `run-log.py step`, a G1-A, G1-B or G3 popup first to `run-log.py ask` (what pre-gate.py writes),
each popup to `popup-log.py pre` and, when it was answered, to `popup-log.py post`. Then it checks for one `ask` and one
`answer` per answered question (matched by gate and `qn`; `[1A]` questions are left out) and one `step` per step entered.

Prints `popup-replay: popups=<n> questions=<n> multi=<n> other=<n> steps=<n> gaps=<n> duplicates=<n>`; exit 0 when
there is no gap, duplicate or hook error, 1 when there is (each named after the line), 2 when the entries or the run-log
cannot be used (the reason is printed).
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

L4 = Path(__file__).resolve().parents[1] / 'l4-tools-guards'
sys.path.insert(0, str(L4 / 'lib'))
import ma_logline  # noqa: E402
import ma_popup  # noqa: E402
import ma_schema  # noqa: E402
import ma_usage  # noqa: E402

OWNER = 'replay-session'
TASK = '261130-popup-replay'
STEP_KEYS = ('n', 'name', 'rev', 'back')
DROP = ('CODEX_THREAD_ID', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_PLUGIN_ROOT', 'MA_TASK_DIR',
        'CLAUDE_PLUGIN_OPTION_TASK_DIR', 'PLUGIN_ROOT', 'PLUGIN_DATA')


class Unusable(Exception):
    pass


def local(ts):
    return datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone().replace(tzinfo=None)


def read_popups(path):
    """[{'id', 'time', 'questions', 'result'}] of the non-sidechain `AskUserQuestion` calls, in file order; `result` is
    the `toolUseResult` of the matching `tool_result` (None when there is none)."""
    try:
        text = Path(path).read_text(encoding='utf-8')
    except OSError:
        raise Unusable(f'the entries file {path} is missing or unreadable')
    calls, results = [], {}
    for raw in text.splitlines():
        try:
            e = json.loads(raw)
            content = (e.get('message') or {}).get('content')
        except ValueError:
            continue
        if not isinstance(e, dict) or not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get('type') == 'tool_use' and part.get('name') == 'AskUserQuestion':
                if e.get('isSidechain'):
                    continue
                qs = (part.get('input') or {}).get('questions')
                try:
                    calls.append({'id': part.get('id'), 'time': local(e['timestamp']), 'questions': qs})
                except (KeyError, ValueError, AttributeError):
                    continue
            elif part.get('type') == 'tool_result':
                results[part.get('tool_use_id')] = e.get('toolUseResult')
    if not calls:
        raise Unusable(f'the entries file {path} holds no AskUserQuestion entry')
    for c in calls:
        c['result'] = results.get(c['id'])
    return calls


def read_steps(task_folder):
    """(steps, start, end): the `step:` lines as (time, fields) and the window `ma_usage` gives them."""
    lines = ma_usage.read_log(Path(task_folder) / 'run-log.md')
    steps = [(ts, f) for ts, kind, f in lines if kind == 'step' and ma_schema.step_index(f.get('n')) is not None]
    if not steps:
        raise Unusable(f'{task_folder}/run-log.md has no step line')
    wins = ma_usage.windows(ma_usage.step_enter(lines), lines[-1][0], running=False)
    return steps, wins[0][1], wins[-1][2]


class Temp:
    """A fake project with a `.active` of its own session, and the commands that feed it."""

    def __init__(self, root):
        self.proj = Path(root) / 'proj'
        (self.proj / '.git').mkdir(parents=True)
        self.dir = self.proj / '.my-agent' / TASK
        self.dir.mkdir(parents=True)
        (self.proj / '.my-agent' / '.active').write_text(
            f'task: {TASK}\nphase: 1\nsession: {OWNER}\nstarted: 2026-11-30 09:00\n', encoding='utf-8')
        self.env = {k: v for k, v in os.environ.items() if k not in DROP}
        self.env.update({'MA_HOST': '', 'CLAUDECODE': '1', 'MA_DATA_DIR': str(Path(root) / 'data'),
                         'MA_STATUSLINE_DIR': str(Path(root) / 'statusline')})
        self.log = self.dir / 'run-log.md'

    def run(self, script, *args, payload=None):
        return subprocess.run([sys.executable, str(script), *args], cwd=self.proj, env=self.env, capture_output=True,
                              text=True, timeout=60, input=None if payload is None else json.dumps(payload))

    def step(self, fields):
        args = [f'{k}={fields[k]}' for k in STEP_KEYS if fields.get(k)] + [f'session={OWNER}']
        return self.run(L4 / 'scripts' / 'run-log.py', 'step', *args, '--cwd', str(self.proj))

    def ask(self, item):
        args = [f'gate={item.gate}'] + ([f'qn={item.qn}'] if item.qn else []) + [f'q={item.q}', f'rec={item.rec}',
                                                                                  f'session={OWNER}']
        return self.run(L4 / 'scripts' / 'run-log.py', 'ask', *args, '--cwd', str(self.proj))

    def hook(self, mode, popup, answers=None):
        event = 'PostToolUse' if mode == 'post' else 'PreToolUse'
        ti = {'questions': popup['questions']}
        payload = {'hook_event_name': event, 'tool_name': 'AskUserQuestion', 'session_id': OWNER,
                   'tool_use_id': popup['id'], 'cwd': str(self.proj), 'tool_input': ti}
        if mode == 'post':
            payload['tool_response'] = popup['result']
            if isinstance(popup['result'], dict) and popup['result'].get('answers'):
                ti['answers'] = popup['result']['answers']   # a real PostToolUse tool_input carries the chosen answers
        return self.run(L4 / 'hooks' / 'popup-log.py', mode, payload=payload)


def expected_popup_lines(popups):
    """The (kind, gate, qn) lines the replay should leave for the popups, in order, with the counts; a question shown
    again while its `ask` has no `answer` yet reuses that `ask` (the hook's rule)."""
    want, pending = [], set()
    questions = multi = other = 0
    for p in popups:
        items, _ = ma_popup.parse(p['questions'])
        items = [it for it in items if not ma_popup.skipped(it)]
        answers = p['result'].get('answers') if isinstance(p['result'], dict) else None
        questions += len(items)
        multi += len(items) > 1
        for it in items:
            key = (it.gate, it.qn)
            if it.gate in ma_popup.SCRIPT_ASK or key not in pending:
                want.append(('ask', it.gate, it.qn))
            pending.add(key)
            if isinstance(answers, dict) and it.question in answers:
                want.append(('answer', it.gate, it.qn))
                pending.discard(key)
                other += bool(ma_popup.answer_fields(it, answers[it.question])[1])
    return want, questions, multi, other


def counted(active_log):
    """Counters of the (kind, gate, qn) popup lines, of the step `n` values, and the `log-error` lines of the log."""
    popup, steps, errors = Counter(), Counter(), []
    for kind, f in ma_logline.read(active_log):
        if kind in ('ask', 'answer'):
            popup[(kind, f.get('gate'), int(f['qn']) if f.get('qn') else None)] += 1
        elif kind == 'step':
            steps[f.get('n')] += 1
        elif kind == 'log-error':
            errors.append(' '.join(f'{k}={v}' for k, v in f.items()))
    return popup, steps, errors


def name(entry):
    kind, gate, qn = entry
    return f'{kind} gate={gate}' + (f' qn={qn}' if qn else '')


def replay(entries, task_folder, faults=None):
    """(summary, problems): the counts of the printed line and one text per gap, duplicate or hook error. `faults`
    (tests): `drop_post` a set of `tool_use` ids whose `post` is not run, `repeat_step` an index of a step line fed twice."""
    faults = faults or {}
    popups = read_popups(entries)
    steps, start, end = read_steps(task_folder)
    popups = [p for p in popups if start <= p['time'] < end]
    if not popups:
        raise Unusable('no AskUserQuestion entry falls in the window of the run-log step lines')
    events = sorted([(ts, 0, i, f) for i, (ts, f) in enumerate(steps)] + [(p['time'], 1, i, p) for i, p in enumerate(popups)],
                    key=lambda e: e[:3])
    problems = []
    with tempfile.TemporaryDirectory() as root:
        tmp = Temp(Path(root).resolve())
        for _, order, i, ev in events:
            if order == 0:
                for _ in range(2 if faults.get('repeat_step') == i else 1):
                    tmp.step(ev)
                continue
            items, _ = ma_popup.parse(ev['questions'])
            for it in items:
                if it.gate in ma_popup.SCRIPT_ASK and not ma_popup.skipped(it):
                    tmp.ask(it)
            tmp.hook('pre', ev)
            if isinstance(ev['result'], dict) and isinstance(ev['result'].get('answers'), dict) \
                    and ev['id'] not in faults.get('drop_post', ()):
                tmp.hook('post', ev)
        got, got_steps, errors = counted(tmp.log)
    want, questions, multi, other = expected_popup_lines(popups)
    want_c, want_steps = Counter(want), Counter(f.get('n') for _, f in steps)
    gaps = duplicates = 0
    for text, w, g in ((name, want_c, got), (lambda n: f'step n={n}', want_steps, got_steps)):
        for key, n in (w - g).items():
            gaps += n
            problems += [f'gap: {text(key)} missing'] * n
        for key, n in (g - w).items():
            duplicates += n
            problems.append(f'duplicate: {text(key)} written {g[key]} times, expected {w[key]}')
    problems += [f'hook error: {e}' for e in errors]
    summary = {'popups': len(popups), 'questions': questions, 'multi': multi, 'other': other, 'steps': len(steps),
               'gaps': gaps, 'duplicates': duplicates}
    return summary, problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--entries', required=True)
    ap.add_argument('--task-folder', required=True)
    args = ap.parse_args(argv)
    try:
        summary, problems = replay(args.entries, args.task_folder)
    except Unusable as exc:
        print(f'popup-replay: {exc}')
        return 2
    print('popup-replay: ' + ' '.join(f'{k}={v}' for k, v in summary.items()))
    for p in problems:
        print(f'popup-replay: {p}')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
