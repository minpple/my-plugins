# my-agent writes decision records and backlog items, not a blueprint

- Status: accepted
- Superseded in part by 2026-12-03-date-names-and-unit-folders-replace-numbered-records.md
- Superseded in part by 2026-12-04-records-step-adds-partial-supersede-line.md

## Context

Task 261202-records-replace-blueprint. Record 2026-11-30-decision-records-replace-the-blueprint.md replaced this repository's `docs/blueprint/` with `docs/decisions/` and `docs/backlog/`, but left the my-agent plugin writing `docs/blueprint/` after G3 (`docs/backlog/055-blueprint-feature-of-the-plugin.md`). Record 2026-12-02-shared-project-layout-contract.md gave the plugins one shared layout contract for those folders (`docs/specs/my-scaffold/project-layout.md`). This record changes the plugin to the same layout. It narrows 2026-11-30-decision-records-replace-the-blueprint.md to the plugin; 2026-11-30-decision-records-replace-the-blueprint.md stays accepted.

## Decision

- The records step writes decision records and backlog items under the layout contract. They replace the three blueprint files; the plugin writes no `docs/blueprint/`.
- The step runs once per task, after the take. It adds at most one new record, for a choice that is costly to reverse or binds later work, plus one record per `Change it` answer. Items are written only for open work (a review finding still open, a finding declined as left for later, a criterion the person checks later). It never rewrites an accepted record: a replaced record only gets its status line set to `superseded (→ NNN)`.
- The step is checked by comparison with a snapshot of the record folders taken before the writer (`records.py before` and `after`), without git. The writer gets the record folders as write roots only while the snapshot exists. `verdict-fresh-check.py` exempts the step's files by their content hash, so the step does not make a Verify or Review result stale.
- The read side uses settled records: an `accepted` record, also with a `Superseded in part` line. The explorer reports them under `## Records`; a request against one is asked in a popup; plan review blocks a plan that breaks one.
- An existing `docs/blueprint/` is not read, moved or deleted.
- There is no feature list: what a project does is in its specs and code.
- The writer's record and item lines are a run-time copy of the contract in `l3-workers/records-format.md`, because a writer in another project cannot read the contract. A test keeps the copy equal to the contract.

## Alternatives considered

- A configurable place for the records (the idea of backlog item 055): rejected, the contract fixes `docs/decisions/` and `docs/backlog/`, and a second place would need a setting every rule and guard reads.
- Exempting the step's files from the freshness check by path: rejected, a path exemption also hides a coder's edit to the same folder; the content hash exempts only what the step wrote.
- The step writing records with the status `proposed`: rejected, the person has accepted the task at the take, so a `proposed` record would settle nothing until someone edited it by hand.

## Consequences

- A my-agent task run in this repository no longer creates `docs/blueprint/`.
- The coder has no denial on the record folders; it may edit records as planned work of its unit.
- A change to the record or item format changes the contract and the run-time copy together.
