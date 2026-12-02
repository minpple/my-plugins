# A Plan Review NITPICK never goes to architect on its own

- Status: accepted

## Context

Plan Review sent any finding larger than the small-fix size to an architect rewrite, NITPICKs included. A rewrite costs 6 to 9 minutes of model time. Decision 2026-12-01-nitpick-only-path-checked-without-judges.md already keeps a NITPICK from causing a costly call after G3. Past run-logs held no architect call caused by a NITPICK alone, so this sets the rule rather than saving measured time.

## Decision

- A Plan Review NITPICK is never handed to architect on its own. L1 fixes it, or declines it only when its own fix is larger than about 10 lines, with the line `- NITPICK <path>:<line> <summary> → declined (<reason>)`. The reason holds no `→`.
- A NITPICK the person skips in the marked-findings popup is written `→ declined (skipped by the person)`.
- Architect is called only for BLOCKER and SHOULD-FIX findings. NITPICKs may ride along in such a rewrite.
- The G1-B Takeaway lists the declined NITPICKs with the applied findings.
- Unmarked findings are handled without a popup: an unmarked SHOULD-FIX is still applied, and only an unmarked NITPICK may be declined.
- No new gate and no new popup: the rule changes who fixes a finding, not how the person is asked.
- Scope Review, the G3 NITPICK-only path and SHOULD-FIX handling are unchanged.

Accepted limit: a declined NITPICK stays open in the findings count.

## Alternatives considered

- Keeping the architect route for large NITPICKs: rejected, because it keeps the 6 to 9 minute call for a finding that does not change what the plan does.
- Treating SHOULD-FIX the same way: rejected, because a SHOULD-FIX can change the plan's behavior and needs the rewrite.
- A cheaper architect mode for NITPICKs: rejected, because it is still a model call and needs an agent definition change.

## Consequences

- Narrows the idea of 2026-12-01-nitpick-only-path-checked-without-judges.md to plan time. 2026-12-01-nitpick-only-path-checked-without-judges.md is not changed.
