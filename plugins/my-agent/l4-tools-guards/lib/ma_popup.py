"""Read a popup (an `AskUserQuestion` call) into the fields of its run-log lines (architecture 4.7.2 "Popup records").
Standard library only. Shared by `popup-log.py` and the check that feeds real popup entries through the hook.

A question's first line is the label `[<step ID>] <step name> · <gate>` (gate `G1-A`, `G1-B`, `G3`, `E` or `Q`). `parse`
turns the call's `questions` into one `Item` per question: the gate (an unlabelled question takes the gate and step of the
first labelled one, else `Q`), the question number `qn` (only for a popup with several questions), the summary `q` (the
text without its label line, cut to `Q_MAX`), the recommended choice `rec` (the option marked ` (Recommended)`, without
it, else `-`) and the option labels. `answer_fields` reads one answer against its item: the choice without the
` (Recommended)` suffix and whether it was typed in Other.

A question that does not read raises `ValueError`. A part that cannot be read but leaves the line writable comes back for
the caller's `log-error` line: no label in the whole popup (`parse`), an item with no option labels (`Item.labels` None),
an answer that is not text (`answer_fields`).
"""
import json
import re
from typing import NamedTuple, Optional

import ma_g3
import ma_schema

Q_MAX = 120
INTAKE_STEP = '1A'
GATES = ma_schema.PEOPLE_POPUPS   # G2 is Claude Code's permission window, never a popup label
SCRIPT_ASK = ('G1-A', 'G1-B', 'G3')   # popups whose `ask` pre-gate.py writes: the hook writes only their `answer`
LABEL = re.compile(r'\[([^\]\n]+)\] [^\n]+ · ([A-Za-z0-9-]+)')


class Item(NamedTuple):
    question: str      # the question text as the popup carries it (the key of `tool_response.answers`)
    gate: str
    step: Optional[str]
    qn: Optional[int]
    q: str
    rec: str
    labels: Optional[list]   # the option labels as shown, or None when the question has none that read
    multi: bool
    labelled: bool


def label_of(text):
    """`(step ID, gate)` of the question's label line, or None."""
    m = LABEL.fullmatch(text.split('\n', 1)[0])
    return (m.group(1), m.group(2)) if m and m.group(2) in GATES else None


def _labels(options):
    if not isinstance(options, list) or not options:
        return None
    out = [o.get('label') if isinstance(o, dict) else None for o in options]
    return out if all(isinstance(l, str) for l in out) else None


def _rec(labels) -> str:
    for label in labels or ():
        if label.endswith(ma_g3.SUFFIX):
            return ma_g3.bare_label(label)
    return '-'


def parse(questions):
    """`(items, labelled)` of a popup's `questions` (`labelled`: some question has a label line); ValueError when it is
    no list of questions."""
    if not isinstance(questions, list) or not questions:
        raise ValueError('tool_input.questions is not a list of questions')
    if any(not isinstance(x, dict) or not isinstance(x.get('question'), str) for x in questions):
        raise ValueError('a question has no text')
    labelled = [label_of(x['question']) for x in questions]
    first = next((l for l in labelled if l), None)
    items = []
    for i, (x, lab) in enumerate(zip(questions, labelled), 1):
        text = x['question']
        step, gate = lab or first or (None, 'Q')
        body = text.split('\n', 1)[1] if lab and '\n' in text else '' if lab else text
        labels = _labels(x.get('options'))
        items.append(Item(text, gate, step, i if len(questions) > 1 else None, (body.strip() or '-')[:Q_MAX],
                          _rec(labels), labels, x.get('multiSelect') is True, lab is not None))
    return items, first is not None


def skipped(item) -> bool:
    """The Intake create call records the `[1A]` popups."""
    return item.step == INTAKE_STEP


def answer_fields(item, answer):
    """`(choice, other, problem)`: `choice` without ` (Recommended)`, `other` when it is no option label (multi-select: when
    a comma-separated part is none), `problem` a text for a `log-error` line or None. An answer that is not text, or a
    question with no option labels, is read as given, cut to `Q_MAX`, with no `other`."""
    if not isinstance(answer, str):
        text = json.dumps(answer, ensure_ascii=False, default=str)
        return text[:Q_MAX], False, 'answer is not text, read as given'
    whole = ma_g3.bare_label(answer)
    if item.labels is None:
        return whole[:Q_MAX], False, 'no options that read, other unread'
    known = {ma_g3.bare_label(l) for l in item.labels}
    if whole in known:
        return whole, False, None
    if item.multi:
        parts = [ma_g3.bare_label(p.strip()) for p in answer.split(',')]
        if all(p in known for p in parts):
            return ', '.join(parts), False, None
    return answer[:Q_MAX], True, None
