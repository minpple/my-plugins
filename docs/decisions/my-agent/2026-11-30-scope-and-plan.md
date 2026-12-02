# Scope, plan findings and background research

- Status: accepted
- Superseded in part by 2026-12-02-delegated-approval-covers-more-popups.md

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- A `scope.md` line settled by an answer the person gave in the Scope interview (the `- Environment:` lines, `Keep it` / `Change it` and Person-check answers included) ends with ` (the person's choice)`, on a completion criterion right before its check tag; L1's own reading and its delegated or settled-popup answers carry no mark, and the scope judge does not report a marked line as not settled by the person (261124-retro-items-0291)
- A decision line of a scope or plan judgment counts a finding as applied by severity, line number and file name: the decision path equals the judge's path or a run of whole trailing path components of it, or the decision uses the judge's exact location text; one short decision counts for every finding it fits — the person chose to match by file name and line (261124-retro-items-0291)

## Alternatives considered

Not done, by decision:

- The monitor's Status tab step list and its time sums (Background research time stays under step 1B there), the event log lines, the file list and the stopped-worker count are not changed for Background research; the menu bar app and the architecture page get no Background research display (261124-monitor-background-research)

## Consequences

What later work must keep:

- A scope or plan judgment file written before the marks (no `[ask person]` on its findings) is read and counted as before, and the mark does not change the `(severity, location)` of a finding; the handling of BLOCKER findings and of the rounds of a `REVISE` judgment (fix, judge again, third `REVISE` to the person) does not change (261124-retro-items-0291)
- Existing behavior for tasks without a `## Background research` section does not change (261124-background-research-q45)
- Who changes the plan does not change: a small change before approval is an L1 edit (2 task files or fewer, about 10 lines), anything else goes back to the architect; only L1 writes the approval line and the `Prototype: requested` line, and the `## Revisions` lines stay as they are (261122-architect-edit-tool)
- A `review.md` written without the `[plan]` mark is read as before, a line without the mark in its stated place is unmarked, and the mark changes neither the criterion tag, the `(severity, location)` of a finding nor the counts; no stored format other than the review finding line changes for it, and a round with no marked finding is handled as before (261126-plan-finding-route)
