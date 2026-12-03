# The commit after a delegated G3 is asked by the guard; the host mode may resolve the ask

- Status: accepted

## Context

Task 261203-recurring-feedback-bundle. The run-logs of the last three tasks show a G2 `ask` line right before the commit after a G3 that L1 answered, then `allowed`. The guard behaved as designed; what resolved the `ask` without a dialog the person saw was not probed.

## Decision

- No guard change. The design states that the guard asks for a commit after a G3 that L1 answered under delegated approval, and records as an unprobed dependence on external behaviour that the host's permission mode may resolve that `ask` without showing the person a dialog. The guard cannot tell.

## Alternatives considered

- Change the guard's answer: rejected, the guard's answers stay as tested.

## Consequences

- Who approved such a commit is not shown by the guard's record. A probe of the host's permission mode is still open.
