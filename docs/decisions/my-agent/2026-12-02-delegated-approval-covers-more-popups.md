# Delegated approval also answers the no-recommendation, third-REVISE and Intake popups

- Status: accepted

## Context

While delegated approval was on, L1 answered gate and non-gate popups with the recommended choice, but still left three kinds to the person: a popup without a recommended choice, the G1-A or G1-B popup after the third `REVISE` of Scope Review or Plan Review, and the Intake popups. A task started with `--auto` therefore still stopped for the person at these points. Decision 2026-11-30-scope-and-plan.md sent the third `REVISE` to the person, and decision 2026-11-30-run-log-and-records.md kept the run-log line kinds and fields as they were.

## Decision

- While delegated approval is on, L1 picks a choice itself on a popup without a recommended choice, among the choices that keep the task going. The answer line is `answer … by=L1 why="<reason>"` and the chat line is `<question> → <choice> (picked by L1: <reason>)`. When every choice ends or abandons the task, that popup goes to the person.
- While delegated approval is on, the third `REVISE` of Scope Review or Plan Review does not go to the person: L1 fixes the findings and has the judge run again, under the existing loop cap (before a 6th round of the same loop, E goes to the person). Without delegated approval the third `REVISE` still goes to the person in the gate popup.
- Under `--auto`, L1 answers the Intake popups with their recommended choices: profile (including `--dev` outside a git repository), models preset (including the preset error popup), `.gitignore`, the Git check, and the first item-failure `Retry` / `Abort` or create-call exit-3 popup of an item. The task-already-running popup is answered `Cancel`, with nothing created and the running task named in the chat. A second failure of the same Intake item goes to the person.
- Still never answered by L1: G2, E, the flag popups, the popup that confirms turning delegated approval on, and the Codex and Antigravity agents install popup. Delegated approval turned on by message starts after Intake and never covers Intake popups.
- The `answer` line of the run-log gets one additive field, `why="<reason>"`: one line, never empty (the run-log script and the Intake create call refuse an empty value), quote characters left out as in `q=`.

This supersedes decision 2026-11-30-scope-and-plan.md in part (the third `REVISE` goes to the person, which now holds only without delegated approval) and decision 2026-11-30-run-log-and-records.md in part (the run-log line kinds and fields stay as they are, which now has the one `why=` exception).

## Alternatives considered

- Leave the third `REVISE` and the no-recommendation popups to the person: rejected, because an `--auto` task would keep stopping for a person who asked not to be asked.
- Let L1 pick any choice on a popup without a recommendation, including one that ends the task: rejected, because L1 would then abandon work on its own pick.
- Make delegated approval turned on by message cover the Intake popups: rejected, because that approval starts after Intake.

## Consequences

- Every L1 decision stays visible in the run-log (`by=L1`, `why=`) and in the chat.
- Existing task records stay readable: the gate tally counts an L1 pick as a delegated answer (shown recommendation `none`), and the monitor and tray app read a `why=` line without error (a test feeds such a line to the tally and to the monitor reader).
- The gate tally and the gate report do not show L1 picks apart from other delegated answers.
- The loop caps (5 rounds per loop, the G3 cap of 3, 3 Verify FAILs in a row) do not change; decision 2026-11-30-gates-and-popups.md still holds for G2 and E.
- Task 261202-delegate-more-popups. Decisions 2026-11-30-scope-and-plan.md and 2026-11-30-run-log-and-records.md are left unchanged.
