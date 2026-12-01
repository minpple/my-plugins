#!/usr/bin/env python3
"""Plugin hook (hooks.json, PreToolUse and PostToolUse: AskUserQuestion): record the person's G3 popup answer in the
task folder (docs/specs/my-agent/gates-guards.md, "Permission guard"; Q49).

usage: g3-answer.py pre|post   (hook input JSON on stdin)

pre   a G3 popup (a question whose first line is `[<step ID>] <step name> · G3`) is about to be shown: write
      `<task folder>/g3-answer.json` with the question and `answer` null, replacing any earlier record. `prefilled` is
      true when `tool_input.answers` is a non-empty object (the model put an answer into the call).
post  the popup was answered: when the record's `tool_use_id` is this call's and `answer` is still null, set `answer`
      to `tool_response.answers[<question>]` (stored as Claude Code gives it, ` (Recommended)` included) and
      `answered` to now. A popup with two G3 questions is not one that counts: `answer` stays null.

The permission guard allows one qualifying `git commit` from a live record (`ma_g3`); L1's run-log `answer gate=G3`
lines are never evidence. Acts on Claude Code only, for a call of the session that owns the active task, from the main
session (a call with `agent_id` is ignored). Anything else writes nothing. It never prints a decision and always exits
0; an exception goes to a `log-error` line of the task's run-log and the record stays as it was.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import ma_active  # noqa: E402
import ma_g3  # noqa: E402
import ma_host  # noqa: E402
import ma_logline  # noqa: E402


def g3_questions(questions) -> list:
    """The G3 question texts among a popup's `questions`."""
    texts = [q.get('question') for q in questions if isinstance(q, dict)] if isinstance(questions, list) else []
    return [t for t in texts if ma_g3.is_g3_question(t)]


def do_pre(inp, active) -> None:
    ti = inp.get('tool_input')
    ti = ti if isinstance(ti, dict) else {}
    found = g3_questions(ti.get('questions'))
    uid, sid = inp.get('tool_use_id'), inp.get('session_id')
    if not found or not isinstance(uid, str) or not uid or not isinstance(sid, str):
        return
    answers = ti.get('answers')
    ma_g3.write(active.task_dir, {
        'format': ma_g3.FORMAT, 'task': active.task, 'session': sid, 'tool_use_id': uid, 'question': found[0],
        'prefilled': isinstance(answers, dict) and bool(answers), 'asked': ma_g3.now(), 'answer': None,
        'answered': None, 'used': None})


def do_post(inp, active) -> None:
    rec = ma_g3.read(active.task_dir)
    if rec is None or rec['answer'] is not None or rec['tool_use_id'] != inp.get('tool_use_id') \
            or rec['task'] != active.task:
        return
    ti, tr = inp.get('tool_input'), inp.get('tool_response')
    if not isinstance(tr, dict):
        return
    questions = ti.get('questions') if isinstance(ti, dict) and 'questions' in ti else tr.get('questions')
    if g3_questions(questions) != [rec['question']]:   # no G3 question left, or two: nothing is recorded
        return
    answers = tr.get('answers')
    answer = answers.get(rec['question']) if isinstance(answers, dict) else None
    if not isinstance(answer, str):
        return
    rec['answer'], rec['answered'] = answer, ma_g3.now()
    ma_g3.write(active.task_dir, rec)


def main(argv) -> int:
    active = None
    try:
        inp = json.loads(sys.stdin.read() or '{}')
        if not isinstance(inp, dict) or ma_host.hook_host(inp) != 'claude' or ma_active.in_subagent(inp):
            return 0
        if inp.get('tool_name') != 'AskUserQuestion':
            return 0
        active = ma_active.find_active(inp.get('cwd') or os.getcwd())
        if active is None or not ma_active.owns(active, inp):
            return 0
        {'pre': do_pre, 'post': do_post}[argv[1] if len(argv) > 1 else ''](inp, active)
    except Exception as exc:   # a record hook never fails the popup
        if active is not None:
            ma_logline.log_error(active, f"g3-answer {' '.join(argv[1:])}".rstrip(), exc)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
