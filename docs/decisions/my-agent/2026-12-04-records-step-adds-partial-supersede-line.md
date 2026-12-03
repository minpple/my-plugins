# The records step adds a `Superseded in part by` line to a partly replaced record

- Status: accepted

## Context

Task 261203-recurring-feedback-bundle. The project layout contract asks for the line `Superseded in part by <file name>` on a record replaced only in part. The records step left it out and the records check reported the line as a change beyond the status line, so L1 added it by hand against the check.

## Decision

- For a record replaced only in part (a `Change it` answer, the scope or the plan), the step writes the new record and adds to the old one only that line, never twice for the same new record.
- The records check accepts an existing record changed only by its status line or such added lines. It still reports any other change, a line naming a file that is not a record the step added, and a second line for the same record.
- This replaces in part 2026-12-02-my-agent-writes-records-not-a-blueprint.md ("a replaced record only gets its status line set").

## Alternatives considered

- Leave the line to L1: rejected, it keeps a hand step the check reports as a problem.
- Skip the line and say so in a chat line: rejected, it does not follow the layout contract.

## Consequences

- An accepted record is still never rewritten; only a status line or this one added line changes.
- The check loads in two gate hooks (`scope-guard.py`, `verdict-fresh-check.py`), so a change to it is merged only after their tests pass.
