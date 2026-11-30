#!/usr/bin/env python3
"""Plugin hook (hooks.json, PreToolUse and PostToolUse: AskUserQuestion): write the run-log `ask` and `answer` lines of
a popup the task's main session shows (architecture 4.7.2 "Popup records").

usage: popup-log.py pre|post   (hook input JSON on stdin)

pre   one `ask: gate qn q rec session` per question. Not written: the `ask` of a G1-A, G1-B or G3 popup (`pre-gate.py`
      writes it), anything of a `[1A]` Intake popup (the Intake create call records it), and an `ask` whose gate, session
      and `qn` already have an `ask` of the same question (`q`) with no `answer` after it (a popup shown again after a
      cancel: the pending `ask` is reused). A call with a non-empty `tool_input.answers` (prefilled) writes no line; its
      `tool_use_id` goes into `<task folder>/popup-prefill.json` (the latest 20). Prints nothing.
post  a call whose `tool_use_id` is in that file writes nothing and drops the id. Else one
      `answer: gate qn choice [other=1] session` per answered question, matched to its question by the question text in
      `tool_response.answers` (`tool_input.answers` is not read in `post`). It pairs with the pending `ask` (same gate,
      session, `qn`, and `q` except for G1-A, G1-B and G3, whose `ask` `pre-gate.py` wrote with its own summary); with
      none the `answer` is still written, with a `log-error` naming the missing `ask`. Prints the written lines as
      `additionalContext` for L1, each as `popup-log: <YYYY-MM-DD HH:MM:SS> answer: …`, joined with ` | `. The same
      questions are skipped as in `pre` (but a gate popup gets its `answer`).

The hook never writes `by=`, `prose=` or `pre=` (L1's marks). Acts on Claude Code only, for a call of the session that owns
the active task, from the main session (a call with `agent_id` is ignored). Anything else writes nothing. It never prints a
decision and always exits 0; a failure goes to a `log-error` line of the task's run-log and no popup line is written.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import ma_active  # noqa: E402
import ma_host  # noqa: E402
import ma_logline  # noqa: E402
import ma_popup  # noqa: E402

PREFILL = 'popup-prefill.json'   # `tool_use_id`s of prefilled popup calls, between their `pre` and `post`
KEEP = 20   # a call that never reaches `post` (cancelled) leaves its id: only the latest ones stay


def error(active, where, text) -> None:
    ma_logline.log_error(active, where, ValueError(text))


def questions_of(inp):
    ti = inp.get('tool_input')
    if not isinstance(ti, dict):
        raise ValueError('tool_input is not an object')
    if 'questions' in ti:
        return ti['questions']
    tr = inp.get('tool_response')
    return tr.get('questions') if isinstance(tr, dict) else None


def pending(lines, item, session) -> bool:
    """The latest popup line of the item's gate, session and `qn` is an `ask`, of the same question (`q`) unless the
    gate is a script-asked one (G1-A, G1-B, G3: `pre-gate.py` wrote that `ask` with a rule summary, not the body)."""
    last = None
    qn = str(item.qn) if item.qn else None
    for kind, f in lines:
        if kind in ('ask', 'answer') and f.get('gate') == item.gate and f.get('session') == session \
                and f.get('qn') == qn:
            last = f if kind == 'ask' else None
    if last is None:
        return False
    return item.gate in ma_popup.SCRIPT_ASK or last.get('q') == ma_logline.flat(item.q)   # a line holds a newline as a space


def prefilled(inp) -> bool:
    """The call carries a non-empty `tool_input.answers` (the model put an answer into it): L1 records that popup.
    Read in `pre` only: a PostToolUse `tool_input` carries the chosen answers of every popup."""
    ti = inp.get('tool_input')
    return isinstance(ti, dict) and isinstance(ti.get('answers'), dict) and bool(ti['answers'])


def prefill_ids(active) -> list:
    """The `tool_use_id`s of the prefilled calls in `<task folder>/popup-prefill.json` (empty when unreadable)."""
    try:
        ids = json.loads((Path(active.task_dir) / PREFILL).read_text(encoding='utf-8'))
        return [i for i in ids if isinstance(i, str)] if isinstance(ids, list) else []
    except Exception:
        return []


def save_prefill(active, ids) -> None:
    """Write the id list through a temporary file and a rename (as `ma_g3.write`); an empty list removes the file."""
    d = Path(active.task_dir)
    tmp = d / f'.{PREFILL}.{os.getpid()}.tmp'
    try:
        if not ids:
            (d / PREFILL).unlink(missing_ok=True)
            return
        tmp.write_text(json.dumps(ids) + '\n', encoding='utf-8')
        os.replace(tmp, d / PREFILL)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def line(kind, item, fields) -> str:
    head = [('gate', item.gate)] + ([('qn', item.qn)] if item.qn else [])
    return ma_logline.format_line(kind, head + fields)


def do_pre(inp, active, where) -> list:
    items, labelled = ma_popup.parse(questions_of(inp))
    if prefilled(inp):   # L1 records this popup; `post` finds the call again by its `tool_use_id`
        uid = inp.get('tool_use_id')
        if isinstance(uid, str) and uid:
            save_prefill(active, [i for i in prefill_ids(active) if i != uid][-(KEEP - 1):] + [uid])
        return []
    session = inp.get('session_id') or '-'
    todo = [it for it in items if not ma_popup.skipped(it) and it.gate not in ma_popup.SCRIPT_ASK]
    if not todo:
        return []
    if not labelled:
        error(active, where, 'no label line in the popup, gate Q')
    seen = ma_logline.read(active.log)
    for it in todo:
        if it.labels is None:
            error(active, where, f'question {it.qn or 1} has no options that read, rec unread')
        if not pending(seen, it, session):
            ma_logline.append(active.log, line('ask', it, [('q', it.q), ('rec', it.rec), ('session', session)]))
    return []


def do_post(inp, active, where) -> list:
    uid = inp.get('tool_use_id')
    ids = prefill_ids(active)
    if isinstance(uid, str) and uid in ids:   # a prefilled call: L1 records it
        save_prefill(active, [i for i in ids if i != uid])
        return []
    items, _labelled = ma_popup.parse(questions_of(inp))
    todo = [it for it in items if not ma_popup.skipped(it)]
    if not todo:
        return []
    tr = inp.get('tool_response')
    answers = tr.get('answers') if isinstance(tr, dict) else None
    if not isinstance(answers, dict):
        raise ValueError('tool_response.answers is not an object')
    session = inp.get('session_id') or '-'
    seen = ma_logline.read(active.log)
    written = []
    for it in todo:
        if it.question not in answers:
            error(active, where, f'no answer for question {it.qn or 1}')
            continue
        if not pending(seen, it, session):   # the answer is real: write it and say the `ask` is missing
            error(active, where, f'no pending ask for question {it.qn or 1}')
        choice, other, problem = ma_popup.answer_fields(it, answers[it.question])
        if problem:
            error(active, where, f'question {it.qn or 1}: {problem}')
        text = line('answer', it, [('choice', choice)] + ([('other', 1)] if other else []) + [('session', session)])
        ma_logline.append(active.log, text)
        written.append(text)
    return written


def main(argv) -> int:
    active = None
    where = f"popup-log {' '.join(argv[1:])}".rstrip()
    try:
        try:
            inp = json.loads(sys.stdin.read() or '{}')
        except ValueError:
            inp = None
        if not isinstance(inp, dict):   # nothing says whose call it is: the folder's task gets the error line
            active = ma_active.find_active(os.getcwd())
            raise ValueError('the hook input is not a JSON object')
        if ma_host.hook_host(inp) != 'claude' or ma_active.in_subagent(inp) or inp.get('tool_name') != 'AskUserQuestion':
            return 0
        active = ma_active.find_active(inp.get('cwd') or os.getcwd())
        if active is None or not ma_active.owns(active, inp):
            active = None
            return 0
        written = {'pre': do_pre, 'post': do_post}[argv[1] if len(argv) > 1 else ''](inp, active, where)
        if written:
            print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse',
                                                     'additionalContext': ' | '.join('popup-log: ' + w for w in written)}},
                             ensure_ascii=False))
    except Exception as exc:   # a record hook never fails the popup
        if active is not None:
            ma_logline.log_error(active, where, exc)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
