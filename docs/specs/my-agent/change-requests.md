# Change requests during a task

### Change requests during a task

A change the person asks for before G3 acceptance is never applied at once. L1 first settles what kind of change it is, and each kind has one path. A revision of the same task archives the task folder, records a `revision:` line, removes the old verdicts and the approval, and passes every gate again from the phase it goes back to. The task ID stays the same; revisions are told apart by `rev`.

- The run-log `revision:` lines are the record of revisions. `## Revisions` at the end of `plan.md` is a copy for people to read, and the architect carries it over on every rewrite.
- SKILL.md holds only the one-line core rule (do not fix right away). L1 reads the procedure when a change request or a `[plan]` review finding comes.

**Kinds of change and their paths**

| Change | Path | rev | Approval |
|---|---|---|---|
| A request the person types after G1-B approval | Kind popup: `Revise this task` / `Adjust within approved scope` / `Split into a new task` / `Cancel`, the fitting one first with `(Recommended)` | | |
| `Revise this task`: the purpose, completion criteria, non-goals, constraints or exception cases change, or the method, work units or files of the approved plan | In-flight revision | +1 | emptied |
| `Adjust within approved scope`: the approved request stands and needs one more file, behavior or dependency | A `Scope change:` line under `## Approval` of `plan.md` and a `fix` line | same | kept |
| `Split into a new task`: a request independent of this task | Finish or abort this task, then a new task ID (run-log.md, "Task ID rules") | | |
| `Cancel` | The current step goes on | same | kept |
| Plan rewrite before G1-B approval (G1-B `Request changes`, Plan Review `REVISE`, applying Plan Review findings, prototype `Plan change`) | No kind popup. Archive as `rev<N>-draft`, then a `revision … before=G1-B` line (architect rewrite) or a `fix … before=G1-B` line (small edit by L1). Nothing goes into `## Revisions` | same | none yet |
| The same, when the request changes the confirmed scope (`scope.md`) | In-flight revision | +1 | emptied |
| Profile change at the first gate (G1-A, or G1-B in a small task), before that gate's approval line | Archive as `rev<N>-profile`, convert the task files, go back to ① Define, write a `profile:` line, ask the preset again. To dev outside a git repository it is refused | same | none yet |
| Profile change after G1-B approval | A new task (`Follows:`) | | |
| Verify FAIL, a Review BLOCKER beyond a small fix, G3 `Rework` (the criteria stay, the result falls short) | Back to Execute | same | kept |
| A round that sends back a `[plan]` review finding | Plan-finding popup, before any fix | by the answer | by the answer |
| A request at G3 that changes the criteria | In-flight revision | +1 | emptied |
| A request after G3 acceptance, or a redo of an aborted task | A new task with `Follows: <previous task ID>`; the earlier task folder is not touched | | |


**Adjust within approved scope**

- The `Scope change:` line is part of the approval: Verify and Review judge against it, and a coder unit's files to change include the files it adds for that unit, and the changed-file map maps them to that unit.
- No Verify run starts while an adjustment is still being built.
- Small adjustments asked for after the G3 report are collected into one round and judged once.
- A check the person defers is recorded as `Scope change: criterion <n> is checked by the user later`; a `[check: person]` criterion the person did check as `Scope change: criterion <n> checked by the person: <what they reported>`. The verifier judges such a criterion only from one of these lines, and FAILs it when both are missing. The G3 report lists the deferred criteria.

**In-flight revision**

1. **Pause.** No new delegation starts. A background subagent runs to its end and its result is kept, marked `stale` (a `stale:` line, and `stale` on the unit in `plan.md`). A workflow takes no input while running (F4), so it is stopped. A `running` coder unit copy is neither merged nor deleted.
2. **Phase.** A change of WHAT or WHY goes back to ① Define; a change of HOW only goes back to ② Plan. In the general profile the scope summary is in `plan.md`, so both go to ② Plan. L1 tells the person in one line.
3. **Archive** the whole task folder as `rev<new rev>`.
4. **Record.** The `revision: … state=pending` line (with `to=`, the phase to go back to) is written before anything else changes. One line is added to `## Revisions` of `plan.md`, also when going back to ①.
5. **Invalidate.** `plan-review.md`, `verify.md` and `review.md` are deleted, and `## Approval` is emptied with its `Scope change:` lines. Going back to ① also deletes `scope-review.md` and empties `## Confirmation` of `scope.md`. `phase:` of `.active` is set, and a `revision: … state=done` line closes the revision.
6. **Continue.** Every gate is passed again from that phase, and the skip rules (steps-and-profiles.md) are decided again.

- With the approval line empty, the plan approval hook blocks delegation and writes again (gates-guards.md).
- A rev without `state=done` was cut off: `continue` finishes the rest without archiving again, and `check-run.py` counts it as a failure.
- Nothing is deleted, merged or rolled back before the revised plan is approved at G1-B.

**Existing work**

When deliverables already exist, the revised plan has an `## Existing work` table, `| Target | Decision | Reason |`, written by the architect.

| Target | Decisions |
|---|---|
| Notes and drafts in `work/` | keep / revise / discard. A discarded file is moved to `discarded/` in that revision's archive folder, not deleted |
| Unmerged coder unit copy (`running`) | merge / redo / discard. A copy with no row is kept (delegation.md) |
| Code already merged (dev) | keep / revise / revert |

- A revert and a copy discard are each a work unit of their own.

**Archive**

- An archive folder is `<task folder>/archive/<YYMMDD-hhmmss>-<name>/`. `archive.py` makes it: it copies with the file times kept, compares every copy byte for byte with its source and prints the folder, which is the `archive=` value of the run-log line. L1 does not copy or compare by hand.
- A copy that fails or differs stops L1, and nothing in the original is deleted. A name that exists gets `-b`, `-c`; an existing archive folder is never written into.

| Name | When | Holds |
|---|---|---|
| `rev<N>` (N ≥ 1) | In-flight revision | The whole task folder, `work/` and `prototype/` included, without `archive/` |
| `rev<N>-draft` | Plan rewrite before approval (N is the current rev) | The same |
| `rev<N>-profile` | Profile change at the first gate | The same |
| `run<n>` | Back to Execute and a Review-only rerun (n is `Run:` of `verify.md`) | `verify.md`, `review.md`, `changed-files.md` |
| `scope-run<n>` | Scope Review `REVISE` | `scope-review.md` |

- **The archive is only a record.** No state in it counts as current: no gate hook reads it, and a resumed task takes its state from the task folder and the run-log.
- It is read only where a rule names it. On a rerun the verifier and the reviewer get their previous verdict from `run<n>`, and after a plan-finding `Revise this task` the architect gets the archived `review.md`.
- The monitor treats only `rev<N>` folders (N ≥ 1) as old approved plans.
- An archive folder that no `archive=` value names is the trace of a revision cut off midway; it is left and ignored.

**Back to Execute**

The return to ③ Build on Verify FAIL, on a Review BLOCKER that a small fix by L1 does not cover, and on G3 `Rework`. `back-execute.py` does it in one call.

- The rev does not go up and the approval is kept.
- The current verdict is archived first (`run<n>`), because the next verdict overwrites it.
- Only the work units tied to the failed criteria, or to the shortfalls named at G3, go back to `pending`, as do the units tied to the files of bundled items. The last writer unit that assembles a document does too when an earlier unit is `pending`.
- The Execute `step:` line carries `back=` (the reason) and `archive=`. For a G3 `Rework` the reason holds the shortfalls with their criterion numbers and the picked SHOULD-FIX locations, so they survive a context reset and reach the tally.
- Each rerun of a unit is a new worker, never a resume. It gets the archived verdict paths and the failed criteria, and a coder also `coder-notes.md` (records-and-coder-notes.md, "Coder notes").
- The repeated Execute does not redo the base point or the uncommitted-changes popup.
- SHOULD-FIX and NITPICK items are fixed after the person picks them at G3, or bundled into a Verify FAIL or Review BLOCKER round under delegated approval (`gates-g3.md`, "Bundled review items").

| Fix by L1 instead of Back to Execute | Condition | Judged again by |
|---|---|---|
| Small fix | 2 files or fewer, about 10 lines, bundled items included; the NITPICK-only path is the exception: each fix about 10 lines, any number of files | Verify and Review, or Review only |
| Documents-only small fix | Every changed file is a document (check-run.md) | The narrowed checks; then the verifier (light judgment) and the reviewer when a fixed file maps to a criterion, else Review only |
| NITPICK-only path after G3 `Rework` | Every item sent back is a NITPICK line of `review.md`: `Rework: fix all open items` with only NITPICKs open, or a typed `Rework` whose every item maps to exactly one NITPICK line by `<path>:<line>` or by quoting its text | None, the check script only |

- Before a Review-only rerun the verdict files are archived as for Back to Execute. Afterwards L1 adds `## Applied after review` to the new `review.md`, one line per fix. The verdict freshness hook lets the G3 save or commit pass with a `verify.md` older than the change only when this section exists (gates-g3.md).
- A failing check in a documents-only round, a picked SHOULD-FIX whose fix is not documents-only, and any larger fix take Back to Execute.
- **NITPICK-only path steps:** L1 fixes, regenerates the generated outputs the fix made stale (they count toward neither the size nor the file count), runs the check script (it narrows itself as for any fix), records a `fix` line, and appends one line per fix, `- <what was fixed> (<path>:<line>)`, with the location as `review.md` writes it, to the same `## Applied after review` section at the end of the existing `review.md`; then back to G3. No Verify, no Review, no Back to Execute and no archive.
- **Precedence:** the NITPICK-only path wins also when every fixed file is a document. A round with a picked SHOULD-FIX (alone or mixed with NITPICKs) takes the SHOULD-FIX route above. A BLOCKER, and a typed shortfall that maps to no NITPICK line or to more than one, take the existing routes.
- **Too large or failing:** a fix found larger than about 10 lines while L1 makes it stops L1. A failing check command leaves L1's edits in the tree. Both take Back to Execute with both judges. Only the units tied to the fixed files go back, and `back=` names the picked NITPICK locations and the failing command.

**Plan findings (Review)**

Back to Execute only reruns units the approved plan has. A finding whose fix needs more is marked by the reviewer, and L1 asks how to change course before any fix.

- **The mark:** `[plan]` means the fix needs a change to the approach of `plan.md`, to its set of work units or to its target files (files a `Scope change:` line added count as target files). The reviewer sets it at any severity and in every profile (agents.md).
- **Where it counts:** only as the exact lower-case token right before `[criterion …]` (BLOCKER, SHOULD-FIX) or right before `(new)`/`(carried)` (NITPICK) on the finding's `review.md` line. Anywhere else it reads as unmarked.
- **When:** one popup per round that sends back a marked finding (the BLOCKERs after Review, or the items a G3 `Rework` sends back). It comes before the small fix, the NITPICK-only path, the light path and Back to Execute, also when the fix is small. A marked item that is not sent back gets no popup, and a shortfall the person names in their own words carries no mark.
- **The popup:** a popup of its own, recorded as `gate=Q`, with exactly three choices. Its answer covers the whole round, the unmarked findings included.

| Choice | Recommended | Leads to |
|---|---|---|
| `Revise this task` | When the approach or the set of work units must change, or the approved request does not stand | In-flight revision, with no `back-execute.py`. The architect gets the archived `review.md`, the locations of the findings sent back and the shortfalls the person named; L1 also writes them into the `## Revisions` line, so they survive a compaction or `continue` |
| `Adjust within approved scope` | Otherwise | The `Scope change:` record; the approval is kept. The round then goes on as a round without a mark, and every worker of the round gets the line |
| `Fix within current plan` | Never, and always listed last: L1 does not set the reviewer's mark aside | The round goes on as a round without a mark |

- With several marked findings, the largest need decides the recommendation.
- **Delegated approval:** L1 answers with the recommended choice, `Revise this task` included.
- **The same finding comes back:** when a marked finding with the same severity and location returns after `Fix within current plan` or `Adjust within approved scope`, the popup is asked again and is not settled by the earlier answer. `Revise this task` is recommended when the earlier choice could not add what the fix needs.

**Caps**

- Before the 4th revision of the same task, L1 asks: `Keep revising (Recommended)` / `Restart as a new task` / `Abort`. This also applies to a plan-finding `Revise this task`.
- A plan-finding round counts as one round of the loop it came from (the Review BLOCKER loop or the G3 fix loop), whatever the answer. `Revise this task` restarts neither count, and there is no new cap.
- A bundling round counts as one round of its Verify FAIL or Review BLOCKER loop, not as a G3 `Rework` round.
- A NITPICK-only round counts as one G3 `Rework` round (cap of 3 under delegated approval, failure-handling.md).
- The Verify consecutive FAIL count starts again after an in-flight revision (failure-handling.md).

Detail (under `plugins/my-agent/`): `l1-orchestration/changes.md`, `l1-orchestration/recorder.md`, `l1-orchestration/resume.md`, `l1-orchestration/unit-copies.md`, `l1-orchestration/phases/plan.md`, `l1-orchestration/phases/accept.md`, `l2-design-judge/agents/architect.md`, `l2-design-judge/agents/reviewer.md`, `l2-design-judge/agents/verifier.md`, `l4-tools-guards/scripts/archive.py`, `l4-tools-guards/scripts/back-execute.py`, `l4-tools-guards/scripts/changed-files.py`, `monitor/monitor/taskview.py`
