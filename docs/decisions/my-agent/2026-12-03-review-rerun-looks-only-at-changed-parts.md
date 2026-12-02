# 032: A Review rerun looks for new findings only in the changed parts

- Date: 2026-12-03
- Status: accepted

## Context

Every Review call judged the whole deliverable again. A rerun already got the changed-file map and the previous `review.md` and rechecked the previous BLOCKER and SHOULD-FIX findings, but nothing limited where it looked for new ones. A rerun that re-read unchanged files cost time and tokens and could raise new findings in parts nobody touched, which sent the task round again (261202-review-rerun-changed-only).

## Decision

- From the second Review of a task on, with a previous Review of the current revision, the reviewer looks for new findings only in the parts changed since it, and checks every BLOCKER and SHOULD-FIX of that Review again, wherever it is: a finding still present is listed again, one that is gone is dropped.
- In unchanged code a new finding is raised only for a break the change itself causes, such as a caller of changed code. A NITPICK of the previous Review in an unchanged part is listed again as `(carried)` without a new look.
- The first Review, and any rerun that cannot tell what changed, judge the whole deliverable: no previous Review of the current revision, `Changed parts: unknown`, a map with no previous-run column, or an empty or missing list of fixed files on a Review-only rerun.
- The standard is in `docs/specs/my-agent/gates-g3.md` ("Verify and Review scope"); the reviewer rule is in `reviewer.md` and the inputs L1 passes are in `phases/accept.md`.

## Alternatives considered

- Pass `--previous` and `--review` to the map after a non-documents small fix with both judges, so that path also narrows: rejected because it would narrow the verifier's `Re-judge:` line, which this task keeps unchanged. That path judges the whole deliverable instead.
- Change the output of `changed-files.py`: rejected because the existing map (`Previous:`, `Since previous`) already shows the changed parts; the cases it cannot show (a stale review copy, a Review-only rerun) are stated by L1 in the reviewer call.

## Consequences

- Fewer re-read files and fewer new findings in untouched parts on later rounds.
- A defect in unchanged code that the change does not cause is not found on a rerun; only the first Review, or a rerun that falls back to the whole deliverable, looks there.
- L1 must state `Review-only rerun` with the files it fixed, or `Changed parts: unknown`, in the reviewer call; the reviewer depends on those lines.
