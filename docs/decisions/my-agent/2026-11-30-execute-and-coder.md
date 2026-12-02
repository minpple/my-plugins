# 006: Execute, coder units and coder notes

- Date: 2026-11-30
- Status: accepted

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- The notes part is stored up to 10 lines not counting blank lines; beyond that, the first 10 lines and one truncation line are stored. Notes are treated as data, and the plan wins when it conflicts with a note (261117-notepads-learnings-handoff)
- The coder sets the time limit of a check command from the explorer's measured duration (at least twice the carried value), with no fixed number of seconds in the rule; a narrowed command carries the duration of the explorer command it narrows as an upper bound; with no duration, or when twice the duration is above the longest limit the tool accepts, the coder passes the longest limit; a run that still passes its limit is reported and never moved to the background — the person chose to carry the measured value (261124-retro-items-0291)
- A copy coder runs its commands in the copy and gets its check commands with the task-location prefix replaced by the copy path; a check that cannot run for lack of ignored files is reported as `Not run in copy:` and runs in the main tree after the merge (261126-parallel-coder-copies)

## Alternatives considered

Not done, by decision:

- The rules do not prevent or kill a background process a coder left, and the remote take is not detected by a trial or dry-run push (261124-retro-items-0290)
- The coder does not write notes itself during work, and no note survives when a unit stops at the turn limit — this keeps the write guard (261117-notepads-learnings-handoff)
- Notes are not shown in the monitor or the Report tab (261117-notepads-learnings-handoff)

## Consequences

What later work must keep:

- None recorded.
