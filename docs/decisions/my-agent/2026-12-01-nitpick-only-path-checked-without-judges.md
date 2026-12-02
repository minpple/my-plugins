# The NITPICK-only path is checked without the judges

- Status: accepted

## Context

After G3 `Rework`, a round whose items were all NITPICKs ran Review again and, when the fix was larger than the small-fix size, Back to Execute with both judges. In task 261201-spec-section-numbers-removed, fixing three NITPICKs cost about 0.09 USD, while judging again cost about 6 USD and 18 minutes and the new review had no findings (261201-nitpick-fix-check-only).

## Decision

- The NITPICK-only path: when every item a G3 `Rework` sends back is a NITPICK line of `review.md` (`Rework: fix all open items` with only NITPICKs open, or a typed `Rework` whose every item maps to exactly one NITPICK line), L1 fixes them, regenerates the generated outputs the fix made stale, runs the check script, records a `fix` line and appends one `## Applied after review` line per fix to the existing `review.md`. Neither judge runs, there is no Back to Execute and no archive; the task returns to G3.
- Each fix is about 10 lines; the number of files is not limited. A fix found larger, or a failing check command, takes Back to Execute with both judges.
- Precedence: the NITPICK-only path wins also when every fixed file is a document. A round with a picked SHOULD-FIX takes the SHOULD-FIX route; a BLOCKER, and a typed shortfall that maps to no NITPICK line or to more than one, take the existing routes.
- The name "light path" stays for the documents-only Review rerun of 261127-docs-only-rounds; the NITPICK-only path is never called a light path.
- The round counts as one G3 `Rework` round of the cap of 3.
- The freshness hook (`verdict-fresh-check.py`) voids the "`verify.md` older than a change" exception when no reviewer call in the run-log is newer than the newest changed file and an Applied line matches a BLOCKER or SHOULD-FIX finding of the same `review.md`. The commit is then asked and a deliver denied. The check matches by the location rules of `findings.py`.
- Accepted limit: a fix that no Applied line names, or one listed under another finding's location, cannot be caught mechanically.

## Alternatives considered

- Review only after the fix (the earlier route): rejected; it spent most of the cost to confirm a fix of a few lines the check script already covers.
- A new reviewer mode that reads only the Applied lines: rejected; it still costs a model call and changes `reviewer.md` and its generated copies for a fix with no judgment left.
- Letting the hook decide by wording or file type: rejected; wording is not observable, and a path rule would miss a NITPICK in code.
- Treating a fixed SHOULD-FIX the same way: rejected; a SHOULD-FIX can change behavior and keeps a judge.

## Consequences

- Superseded in part: 2026-11-30-accept-verify-review.md (the Review-only rerun of NITPICK items after G3 `Rework`). The documents-only light path of 261127-docs-only-rounds and the SHOULD-FIX route stay.
- The first task that takes the path should be measured (docs/backlog/my-agent/2026-12-01-measure-the-cost-of-the-first-nitpick-only-path.md).
- The feature pages state the NITPICK-only path.
