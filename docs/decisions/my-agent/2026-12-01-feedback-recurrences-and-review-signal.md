# Feedback recurrences and the REVIEW signal

- Status: accepted

## Context

Every retrospective appended its improvement points to `feedback.md` as new lines. The same problem met in several tasks became several lines, suggestions that asked for no change were filed too, and the signal `REVIEW: L<n> has <v> open items` fired for a level with 4 open items. With 66 open items it fired in every task and told the person nothing (261201-feedback-recurrence-review).

Decision 2026-11-30-retrospective-and-usage.md binds the feedback file on two points: nothing closes an item by itself, and the person sees the closings before they run. Both stay. This record changes the signal only; 2026-11-30-retrospective-and-usage.md stays accepted.

## Decision

- An open item may end with ` (again: <task-id>, <task-id>)`, the tasks it came back in. A line without that part is valid and is an item met in one task; no existing line is converted.
- Before the retrospective files a point, it reads the open items of that point's level (`feedback.py list L<n>`) and does one of three things: a new problem is a new item (`add`), a problem an open item already describes gets no new line and its task ID is recorded on that item (`again <n> <task-id>`), a suggestion that asks for no change is not filed.
- L1 judges whether two points are the same problem. It records a recurrence only when the open item clearly describes the same problem and files a new item when in doubt. The script never merges by likeness of text.
- The same task recorded twice, or the item's own task, changes nothing.
- The signal is one `REVIEW: <n>. L<k> met in <m> tasks: <text>` line per open item met in 3 or more tasks, most tasks first, at most 5 lines and then `REVIEW: <r> more`. The count of open items per level is no signal any more.
- `add` refuses a text that ends with (or is only) an ` (again: …)` part and a task ID that contains whitespace; `again` refuses an open line that is not in the item form. A text can therefore not be read as recurrences by mistake.
- The Judge-misses L2 item is always filed as a new item; the three cases do not apply to it.

## Alternatives considered

- A separate count field or a second file for recurrences: rejected, because the old lines would need converting and two places could disagree.
- The script proposes or merges duplicates by likeness of text: rejected; two lines that read alike can be different problems, and a wrong merge loses one of them silently.
- Reading all open items in the retrospective: rejected in favour of the one level of the point, which keeps L1's input small (the file had 31 open L1 items).
- Keeping the per-level count as a second signal: rejected; it is the signal that fired always.
- Closing or expiring items that never come back: rejected; decision 2026-11-30-retrospective-and-usage.md keeps every closing with the person.
- A threshold of 2 tasks: rejected; one recurrence is common and would bring the constant signal back.

## Consequences

- The quality of the signal rests on L1's judgment of sameness. When L1 is cautious, the same problem still becomes several items and none reaches 3 tasks; the person's periodic cleanup stays the remedy.
- The existing open items carry no recurrences, so the signal starts empty and grows from the tasks after this change.
- A recurrence recorded in the missing-call step of a retrospective shows in the next task's count, because the count runs before that step.
- No command merges two open items, edits an item's text or reopens a closed one.
