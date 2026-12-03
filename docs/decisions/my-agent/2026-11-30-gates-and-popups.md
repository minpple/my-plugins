# Gates, popups and delegated approval

- Status: accepted
- Superseded in part by 2026-12-03-bundle-review-items-in-rework-rounds.md

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- A popup that lists SHOULD-FIX items carries one plain `- ` line saying what a SHOULD-FIX is; the G3 popup with open items also carries a line on what `Rework: fix all open items` does and what the re-judge scope covers (`Re-judge: all` says every criterion is judged again); a findings list with no popup shows no line — the person chose one task and one commit for the three retrospective items (261124-retro-items-0290)
- The Scope interview opens with one scope-width popup (`Only what was asked` recommended / `Related things too` / `The richer result`); the richer option (related items in the same task and the documents, screens and tests around them) is the second choice of every later scope or design popup and the first, recommended one after `The richer result`; a small task has no interview and no width popup — the person chose it at Scope (261124-retro-items-0291)
- In a remote (cloud) session, told by `CLAUDE_CODE_REMOTE` being `true`, G3 offers no remote take, because such a session may push only to its own branch (HTTP 403); any other value or an unset variable keeps the existing offer — the person chose this signal at Scope (261124-retro-items-0290)
- Before each G1-A, G1-B and G3 popup (every profile) one `pre-gate.py` call writes the `ask` line, writes the `cost` line at G3, prints the findings table and the pointer line; it checks every input before its first write, exits 0 when the gate can go on (also with no cost data, a findings FAIL or a missing judgment file), and runs the existing scripts so their rules stay in one place; at G3 it writes the `ask` line before the `cost` line while printing the cost text first — the person chose one call in place of the separate commands (261125-reduce-l1-cost)
- Every popup but the G2 dialog starts with its own line `[<step ID>] <step name> · <gate>` (gate `G1-A`, `G1-B`, `G3`, `E`, or `Q` for a non-gate popup), then the question on the next line; step names are the short English names (`Explore → Scope`, `Plan Review`, `Merge`, …) also in a popup written in another language; a popup outside a step's own procedure uses the step the task is in (the retrospective `[4B]`) and one asked before the task exists uses `[1A] Intake`; this holds on every host — the person chose it at Scope (261125-reduce-l1-cost)

## Alternatives considered

Not done, by decision:

- No writer for the G1-A report (L1 writes it and its Korean copy), no light path for SHOULD-FIX items, no new limit on what a later review round may raise, and no change to the text of the G2 permission dialog (261125-reduce-l1-cost)

## Consequences

What later work must keep:

- Add no new gate, and no new popup kind or question beyond those named here. A non-gate popup after Intake whose answer is settled is answered by L1 with the recommended choice; the questions added to a task are the scope-width popup that opens the Scope interview and, on an exception path, the plan-finding popup for `[plan]` review findings, and the marked-findings popup replaces the Scope Review and Plan Review findings popup, so no other question is added — the person decided this at Scope; architecture 4.1 principle 6; revised by 261126-plan-finding-route (261126-plan-finding-route)
- The gates are named `G1-A` and `G1-B` everywhere (rules, popups, run-log lines, scripts, hooks, monitor, tray, documents, tests); G2, G3, E keep their names; run-logs written with `G1a`/`G1b` are still read as `G1-A`/`G1-B` (`ma_schema.gate_name`, legacy map), and `run-log.py` writes only the new names; dated maintenance notes, the old plan documents, probe records, old-format monitor fixtures and `docs/agent/` keep the old names as history (261125-reduce-l1-cost)
- The writer joins the before-approval allow list only under its own conditions (the prototype, and the G1-B gate report); G2 and E always go to the person; the small-fix path after a Review BLOCKER does not change for unmarked findings (a `[plan]` BLOCKER gets the plan-finding popup before any fix), and the delegated G3 cap of 3 and the E rules do not change; the gate reports still work with the monitor off and the report-open setting and its default do not change — the small-fix clause revised by 261126-plan-finding-route and widened for documents-only fixes by 261127-docs-only-rounds (261126-plan-finding-route)
- One G3 answer covers one commit: the first commit attempt after it, allowed or asked, uses it up; pushes, tags, commits after L1's own G3 answer, subagent commits and non-qualifying commit forms always ask, `bypassPermissions` stays a deny, and the plugin makes and pushes no tag (261128-g3-commit-branch-return)
