# Open review items are bundled into a rework round that happens anyway, under delegated approval only

- Status: accepted

## Context

Under delegated approval, open SHOULD-FIX and NITPICK review items waited for G3 even when the task went back to Execute anyway for a Verify FAIL or a Review BLOCKER. L1 then answered G3 with `Rework: fix all open items`, and a second round fixed them, with Verify and Review again. In 261202-delegate-more-popups that separate round took about 21 minutes. The standard was stated as "SHOULD-FIX and NITPICK wait for G3" in `docs/specs/my-agent/gates-g3.md` and `docs/specs/my-agent/change-requests.md`, and repeated in the Accept rules. It was set by `2026-11-30-gates-and-popups.md` (the small-fix path after a Review BLOCKER does not change for unmarked findings) and `2026-11-30-accept-verify-review.md` (`Re-judge:` adds picked SHOULD-FIX lines at a G3 Rework only).

Review runs in every round in which Verify runs (`plugins/my-agent/l1-orchestration/phases/accept.md`, `hosts.md`, `hosts-antigravity.md`), so a FAIL round has a review of the same round unless a judge stopped and left no usable file.

## Decision

- Only under delegated approval, a round that goes Back to Execute for a Verify FAIL or a Review BLOCKER, or that L1 fixes by a small fix after a BLOCKER, also fixes the open SHOULD-FIX and NITPICK items of that round's review. The units tied to each bundled item's files go back too. The standard is in `gates-g3.md` ("Bundled review items"); the procedure is in `l1-orchestration/gates.md` ("Bundling").
- Left for G3: items marked `[plan]`, items no unit covers, items that would take a small fix over its limit (2 files, about 10 lines), and, in a round whose check narrows to documents, items in a file that is not a document of the current set. L1 decides this before the fix starts. Bundling never turns a small fix into Back to Execute, nor a documents-only round into a full one.
- With no current review (a judge that stopped and was not called again, or a review older than the round's changed-file map), nothing is bundled.
- A bundled SHOULD-FIX always keeps a judge, and its criteria are judged again (`Re-judge:` takes the criteria tagged on bundled SHOULD-FIX lines; a documents-only small fix gets the light verifier judgment for them). Every fixed bundled item gets an `## Applied after review` line.
- A bundling round counts as one round of the Verify FAIL or Review BLOCKER loop it belongs to, not as one of the 3 G3 fix rounds.
- Without delegated approval, and in a round with no FAIL and no BLOCKER, the items go to G3 as before. The NITPICK-only path is unchanged.
- This narrows feedback L1-48 ("fix open review items before G3 is shown"): items are fixed before G3 only where a rework happens anyway. It also narrows L1-60 (each open NITPICK under delegated approval costs a full Rework round): that still holds in a round with no FAIL and no BLOCKER.
- Related fixes of the same task: `changed-files.py --rework-finding` accepts the repository-relative form of a finding location (L4-85), and a G3 that L1 answers `Rework: fix all open items` under delegated approval gets no writer call (L1-87).

This changes in part `2026-11-30-gates-and-popups.md` (the small-fix path after a Review BLOCKER bundles the items that keep the fix inside its limit) and `2026-11-30-accept-verify-review.md` (`Re-judge:` also takes the criteria tagged on bundled SHOULD-FIX lines). The rest of both records holds, including that a SHOULD-FIX always keeps a judge.

## Alternatives considered

- Bundle also without delegated approval: rejected, because without it the person picks the items at G3.
- Bundle every open item in every FAIL or BLOCKER round: rejected, because it would turn a small fix into Back to Execute and a documents-only narrowed round into a full one.
- Bundle `[plan]` items: rejected, because they would bring the plan-finding popup into a FAIL or BLOCKER round.

## Consequences

- A rework that happens anyway fixes the open items in the same round, and both judges, which rerun anyway, judge those fixes too; no separate G3 Rework round is needed for them.
- A round with no FAIL and no BLOCKER still sends its open items to G3, so a NITPICK there still costs a Rework round.
- Items left out wait for G3 even when the round ends up changing other files.
