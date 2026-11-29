# Change requests during a task

### 4.8.1 Change requests during a task

The procedure for when the person changes the request before the task ends (before G3 acceptance). It is based on the my-dev Revisions procedure and adds what only my-agent has: parallel runs, worktrees, workflows and `.active` (P16).

- **The record of truth:** the single source of the revision history is the run-log `revision:` lines. `## Revisions` at the end of `plan.md` is a secondary record for people to read. It survives when the architect rewrites `plan.md` (4.4), and even if it does not, the history is in the run-log.
- **Core rule in SKILL.md:** this procedure is outside SKILL.md, in `l1-orchestration/changes.md` ("Rewrite before approval" in `phases/plan.md`), and is read when a change request comes (4.7.1 "Procedure files"). L1 also reads it for a `[plan]` review finding, by the pointer in `accept.md` step 4B ("Plan findings (Review)" below). So the core rules hold a one-line "change requests" rule (do not fix right away, follow this procedure; before approval, archive and write a `revision` line).

**1. Classify the request (L1, popup)**

When L1 gets a message that looks like a change, it first confirms the kind in a popup. If the user answered with a question, L1 answers it and then asks the same decision again in a popup (P3).

| Choice | Meaning | Next |
|---|---|---|
| Revise this task | The completion criteria, non-goals, constraints or exception cases change, or the method, work units or files of the approved plan change | Items 2–8 below |
| Adjust within approved scope | Keeping the approved request needs one more file, behavior or dependency | Record it as a `Scope change:` line under `## Approval` in `plan.md` (edit only that section with Edit), write a `fix: what="Scope change: <what>" files=plan.md` line to the run-log, then go on. The tally counts this line apart from L1 small fixes, as `adjustments within approved scope`, and the monitor shows it in the record list. Verify and Review also judge against this line. Since 2026-11-22 no Verify run starts while an adjustment is still being built (its coder call has not returned and been merged): a run started then is stale within minutes and counts as a FAIL toward E. |
| Split into a new task | A request independent of the current task | Finish or abort the current task, then start with a new task ID (4.7.3). |
| Cancel | No change | Continue the current step. |

- L1 picks the recommended option for the situation and puts it first with `(Recommended)`.
- **Deferred direct checks:** if the person defers a check they must do themselves, such as a hands-on check, L1 writes a `Scope change: criterion <n> is checked by the user later` line under `## Approval` in `plan.md` on the spot (and the same run-log `fix:` line). Verify takes this line and judges that criterion within that scope, so the deferred check does not make Verify end in FAIL. The G3 report lists such criteria. A `[check: person]` criterion the person did check gets a `Scope change: criterion <n> checked by the person: <what they reported>` line from L1 at Verify; the verifier judges that criterion only from one of these two lines and marks it FAIL when both are missing. For every criterion the verifier accepts only evidence it can cite (a command result, a file location, a fetched page); inferred or "likely" evidence is FAIL.
- **Profile change at the first gate:** at G1-A, or at G1-B in a small task, the person can switch the profile until that gate's approval line. To dev outside a git repository it is refused. L1 archives to `archive/<time>-rev<N>-profile/` (rev does not go up), updates `Profile:` (`Request:` stays as written), converts the files (to general: `scope.md` becomes the scope summary at the top of `plan.md`, back to ② Plan; from general: `scope.md` is written, `plan.md` archived, back to ① Define; before `scope.md` exists nothing is rolled back), and writes a `profile:` line. After G1-B approval a profile change is a new task (`Follows:`): the kind popup offers `Split into a new task (Recommended)`. The preset is asked again for the new profile with the Intake rule (`presets --profile <new profile>`; a popup only with 2 or more presets), `Models:` in `intake.md` is replaced or removed, and a new `models:` line is written when `Models:` is written.
- **Rewrite before approval:** every case where the architect rewrites `plan.md` before G1-B approval (G1-B `Request changes`, Plan Review `REVISE`, applying Plan Review findings, prototype popup `Plan change`) skips this classification popup and items 2–8. There is no approved plan yet, so rev does not go up either. Instead, before handing it back to the architect, L1 archives the task folder to `archive/<YYMMDD-hhmmss>-rev<N>-draft/` (N is the current rev, 0 if there was no revision) (the same way as item 4) and writes a `revision: rev=<N> before=G1-B why=… archive=…` line to the run-log. A small change (2 task files or fewer, about 10 lines) may be made by L1 with Edit instead, with the same archive and a `fix: … files=plan.md before=G1-B archive=…` line in place of `revision` (Plan Review runs again only after a BLOCKER fix). In a hand-back the architect changes the parts that change with Edit, and uses Write only for a full rewrite (most of the file changes). Nothing is written to `## Revisions`. The monitor shows this line as "plan rewrite before approval", and the tally counts it as `plan rewrites before approval`. If that request changes the confirmed scope (`scope.md`), it follows this procedure (revise the same task).

**2. Pause**

| What is running | Handling |
|---|---|
| New delegation | Not started. |
| Background subagent | Wait until it ends; its result is not thrown away. Add a new `stale: id=<agent_id> rev=<new rev>` line to the run-log (lines already written are not changed), and set that work unit in `plan.md` to `stale`. For a long research job, ask in a popup: `Stop (Recommended)` / `Wait until done`. |
| workflow | It takes no input while running (F4), so stop it (TaskStop). Record the finished units and the unhandled units in the run-log. |
| coder unit copy (`running`) | Neither deleted nor merged; left as is. Item 7 decides what to do with it: the approved `## Existing work` row for it is applied after the revised plan is approved, and a copy with no row is kept by the sweep before the next group (4.6). |
| Code rollback | Not done. Only after the changed plan is approved. |

**3. Decide which phase to go back to**

- If the WHAT/WHY changes (purpose, completion criteria, non-goals, constraints or exception cases), go to ① Define (Scope). In the general profile the scope summary is at the top of `plan.md`, so go to ② Plan.
- If only the HOW changes (method, work units, files), go to ② Plan.
- Tell the person in one line which phase and why.

**4. Archive**

- **Location:** `<task_dir>/<task-id>/archive/<YYMMDD-hhmmss>-rev<N>/`
  - The time is set once with `date +%y%m%d-%H%M%S`.
  - If the same name exists, add `-b`, `-c`. Never write into an existing archive folder.
  - A rewrite before approval ends in `-rev<N>-draft`, a verdict archive before going back to Execute or before a Review-only rerun ends in `-run<n>` (below), and the archive of a Scope Review `REVISE` judgment ends in `-scope-run<n>`. The monitor treats only folders ending in `-rev<N>` (N ≥ 1) as old approved plans and puts them in the mock-up history.
- **What is copied:** the whole task folder. L1 runs `l4-tools-guards/scripts/archive.py --task <task folder> --name <name>` (`--only verify.md review.md changed-files.md` for Back to Execute and a Review-only rerun, `--only scope-review.md` for a Scope Review `REVISE`): one call makes `archive/<time>-<name>/` from the clock, copies with the file times kept, compares every copy byte for byte and prints the folder, the `archive=` value; a copy that fails or differs is exit 3 and L1 stops. Before, L1 ran `date`, `mkdir -p`, `cp -pR` and one `cmp` per file, with absolute paths and without `cd`. The `work/` and `prototype/` subfolders are included; `archive/` itself is left out.
- **Check:** compare every file with `cmp`. If even one is missing or different, stop and tell the person. Nothing in the original is deleted at that point.
- **The archive folder is only a record.** It keeps earlier states, and none of them counts as current: no gate hook reads it, and a resumed task takes its state from the task folder and the run-log. It is read only where a rule says so. A judge (L2) gets a path in it only where a rule names it: on a rerun the verifier gets the previous `verify.md` and the reviewer the previous `review.md` from `archive/<ts>-run<N>/` (steps 4A and 4B). One named exception: after a plan-finding `Revise this task`, L1 passes the architect (an L2 agent) the archived `archive/<time>-rev<N>/review.md` path as the change request ("Plan findings (Review)" below).

**5. Record**

- Write a `revision: rev=<N> why=… archive=… to=<phase to go back to> invalidated=… keep=… state=pending` line to the run-log (example in 4.7.2). `to=` lets `continue` set the `phase:` of `.active` if this revision is cut off midway. It is written before anything else changes. The run-log belongs to the same task, so it is not moved; writing continues in it.
- Add one line to `## Revisions` at the end of `plan.md` (after `## Approval`). Create the section if it is missing. Even when going back to ①, write it in `plan.md`, not `scope.md` (the monitor and hooks look only at `plan.md`). When the architect rewrites `plan.md`, it carries this section over as is (4.4).
- **How to edit the sections:** find `## Revisions` and `## Approval` (item 6) by headings that start at the beginning of a line (`## Revisions`, `## Approval`), and edit only that section with the Edit tool. Do not cut the file by string position, and do not overwrite the whole file with Write. If the body quotes the same text, cutting by position duplicates or loses body text.

  ```text
  - rev<N> <YYYY-MM-DD HH:MM> <what changed, the user's request>; archive <path>; back to <phase>
  ```

- Whether invalidation is finished is recorded not on this line but on the run-log `state=` line (item 6). The `; invalidated: pending|done` tail is no longer written.
- An archive folder that appears in no `archive=` of any `revision:` line and no `archive=` of any `step:` line is the trace of a revision cut off midway. Leave it and ignore it.

**6. Invalidation and `.active`**

- Delete the files that judged the old version: `plan-review.md`, `verify.md`, `review.md`. Copies are in the archive folder.
- Empty `## Approval` in `plan.md`. Empty the `Scope change:` lines with it. When going back to ①, also delete `scope-review.md` and empty `## Confirmation` in `scope.md`.
- Rebuild `prototype/` only when the mock-up changed.
- Change the `phase:` of `.active` to the phase gone back to. The approval line is now empty, so the hook again blocks delegation and writes (4.4).
- When done, write a `revision: rev=<N> state=done` line to the run-log. The monitor shows the two lines of the same rev as one, and `check-run.py` counts a rev without `state=done` as a failure. When `continue` sees a rev without `state=done`, it finishes the rest. The archive was finished before the `revision` line, so it is not compared again (the verdict files may already be deleted); `continue` only checks that the archive folder exists and is not empty, then goes through the `## Revisions` line, deleting the verdict files, emptying `## Approval` and (for ①) `## Confirmation`, the `phase:` of `.active` (`to=`) and the `state=done` line in order, skipping what is already done.
- The Verify consecutive FAIL count is the number of `Verdict: FAIL`s since the last `Verdict: ALL PASS` or the last same-task revision. L1 and the monitor both count it from `result=` on the verifier's `stop:` lines in the run-log. `Run:` in `verify.md` is the verdict round and goes up even after a PASS, so it is not used as the consecutive count.

**7. Continue again**

- Proceed in order from the phase gone back to, and pass every gate again. The skip rules (4.3) are also decided again against the changed request.
- If deliverables already exist, the architect puts an `## Existing work` table (`| Target | Decision | Reason |`) in the changed plan after `## Estimate` and before `## Approval`. The decisions available per target:

  | Target | Decision |
  |---|---|
  | Notes and drafts in `work/` | keep / revise / discard. Discarded files are not deleted but moved to `archive/<this revision's folder>/discarded/`. |
  | Unmerged coder worktree or unit copy (`(running)` in `worktree.py list`) | merge / redo / discard. Merge runs `worktree.py merge` for that unit; redo and discard run `remove`. Discard makes the copy cleanup one work unit. |
  | Already merged code (dev) | keep / revise / revert. A revert is a work unit of its own. |

- Nothing is deleted or rolled back before the changed plan is approved at G1-B.

**8. Count**

- When the same task reaches its 4th revision (four-unit principle), ask in a popup before entering the revision procedure: `Keep revising (Recommended)` / `Restart as a new task` / `Abort`

**Before and after G3**

| When | Request | Handling |
|---|---|---|
| `Rework` in the G3 popup | The criteria stay; the result falls short | No revision procedure (rev); go to ③ Build through "Back to Execute" below. The shortfalls are passed like failed criteria, and the map step gets them as `--rework-criterion` arguments and the picked SHOULD-FIX locations as `--rework-finding` arguments ("Verify and Review scope"). When the items sent back include a `[plan]` finding, the plan-finding popup comes first, and its `Revise this task` does follow the revision procedure ("Plan findings (Review)" below). |
| A request in the G3 popup that changes the criteria | The criteria change | Follows this procedure (revise the same task). |
| After G3 acceptance | The deliverable is already saved, the retrospective is over and `.active` is deleted | A **new task**. Create a new task ID and write `Follows: <previous task ID>` in `intake.md`. The previous task folder is not touched. |

- The final deliverable (research note, document, commit) is saved only after G3. So a revision before G3 leaves no deliverable outside the project to clean up.
- The exception is code already merged into the main working tree in the dev profile. It is handled in `## Existing work` in item 7.

**Back to Execute**

This is for going back to ③ Build on Verify FAIL, a Review BLOCKER (when an L1 small fix is not enough), or G3 `Rework`. rev does not go up. The next verdict overwrites `verify.md` and `review.md`, so the current verdict is kept first (`phases/accept.md`). A Review BLOCKER or G3 `Rework` round that sends back a `[plan]` finding takes the plan-finding popup first, and comes here only after `Adjust within approved scope` or `Fix within current plan` ("Plan findings (Review)" below).

Items 1–3 are one call, `l4-tools-guards/scripts/back-execute.py --task <task folder> --units <u…> --back "<reason>" --model <model ID> --data-dir … --task-dir …`. It checks every input before the first write (a `Run:` line in `verify.md`, at least one judgment file, each named unit a `### u<n>` heading of `plan.md` with a `- Status:` line, a `phase:` line in `.active`; a failed check exits 1 and writes nothing), then does items 1–3 in order and prints one line for each; a failure after the first write names what was written and what failed (exit 3).

1. Archive `verify.md`, `review.md` and `changed-files.md` (each when present) with `archive.py --name run<n> --only verify.md review.md changed-files.md` to `archive/<YYMMDD-hhmmss>-run<n>/` (n is `Run:` of `verify.md`).
2. Set only the work units tied to the failed criteria (or the shortfalls named at G3) back to `Status: pending`. The last writer unit that assembles a document deliverable is also `pending` if any earlier unit is `pending`. The rest stay `done`.
3. Change the `phase:` of `.active` to `3`, and add `back="<reason>" archive=<archive folder>` to the Execute `step:` line (example in 4.7.2). The monitor shows this line as "back to Execute". For a G3 `Rework` the reason holds the shortfalls the person named, with criterion numbers, and `gate-report.py tally` lists every `back=` reason in a `Back to Execute reasons` row, so the retrospective can tell what the verifier missed. The reason of a G3 `Rework` also holds the picked SHOULD-FIX locations (`<path>:<line>`), so L1 can rebuild the `changed-files.py` arguments after a context reset. The map step of every rerun (Verify FAIL, Review BLOCKER, G3 `Rework`) gets `--previous` and `--review` (the `review.md` of the archive folder this step wrote, when it exists and its `verify.md` is not `Verdict: FAIL`), and for a G3 `Rework` the `--rework-criterion` and `--rework-finding` arguments ("Verify and Review scope").
4. Each rerun of a work unit goes to a new worker; the prompt carries the archived paths of the earlier verdict (`archive/…-run<n>/`) and the failed criteria, and for a coder unit the path of `coder-notes.md` when it exists (4.7.6), not the earlier worker's transcript. A worker that stopped once is likewise replaced by a new one. At every coder call, a rerun or not, a coder unit's files to change include those a `Scope change:` line under `## Approval` of `plan.md` adds for that unit, and L1 names that line as their source (`build.md` step 3A item 3, where L1 builds the list).
5. The repeated Execute does not redo the base point (`base:`) or the uncommitted-changes popup, and a coder group runs in unit copies like any other group (a unit with a kept copy reruns alone in the main tree). The copies are made from a snapshot that holds the changes already merged, and before the group is handed out L1 sweeps any stale `running` copy (4.6).

- **Small fix with only Review rerun:** when L1 fixes a BLOCKER with a small fix and reruns only Review without Verify, L1 first archives the judgment files as for Back to Execute (the new judgment overwrites `review.md`), then uses Edit to add an `## Applied after review` section at the end of the new `review.md` and lists each fix on one line. The verdict freshness hook lets G3 save or commit pass only if this section exists when `verify.md` is older than the change (4.4). When the round sends back a `[plan]` finding, the plan-finding popup comes before this small fix, also when L1 could make it at once ("Plan findings (Review)" below); a round without one takes this path as before; a documents-only small fix takes this route in place of the full rerun with both judges. A documents-only small fix is one where every file L1 changes is a document (a path with a `docs` folder segment and no `tests` segment) and the change fits the small fix (2 files or fewer, about 10 lines). In order: L1 fixes (`fix` line) and archives with `archive.py --only verify.md review.md changed-files.md`; it runs the check script, which narrows itself in a docs-only round, then `changed-files.py` with `--previous` and `--review`; when a file L1 fixed has a map row with criterion numbers, L1 records the 4A and 4B step lines and starts the verifier (light judgment) and the reviewer together, otherwise only Review runs, with `## Applied after review`; a failing narrowed command takes Back to Execute with the failing test, because no coder unit is in this round. Any other small fix keeps the two choices above.
- **Light path after G3 Rework:** when every open item is a NITPICK and the fix is a small fix (the SKILL.md level table), a G3 `Rework` takes the path of the bullet above instead of Back to Execute: L1 fixes the items (`fix` line), archives with `archive.py`, and only Review runs again, with the list of files L1 fixed; L1 then adds `## Applied after review`. Verify is not rerun. The round counts as one G3 Rework round (the cap of 3 under delegated approval). An open SHOULD-FIX or a larger fix still goes through Back to Execute. A picked SHOULD-FIX or NITPICK whose fix is a documents-only small fix takes the documents-only route of "Small fix with only Review rerun" above (the check script narrows itself, then the light verifier judgment and Review, or Review only when no fixed document maps to a criterion); a picked NITPICK small fix that touches code keeps the path above (no check run, Review only); a picked SHOULD-FIX whose fix touches any other file, or a larger fix, goes through Back to Execute. SHOULD-FIX and NITPICK items are fixed only after the person picks them at G3. The rule text is `accept.md` step 4B item 7; the G3 popup line says so (4.4 "Explanation lines"). When the items sent back include a `[plan]` finding, the plan-finding popup comes before the light path, and the path is taken only after `Adjust within approved scope` or `Fix within current plan`, under its own conditions ("Plan findings (Review)" below).

**Plan findings (Review)**

A Review BLOCKER that is not a small fix, and a G3 `Rework` that is not on the light path, go to Back to Execute above, which only reruns work units the approved plan already has. A finding whose fix needs another approach, a new work unit or files outside the plan therefore had no route. The reviewer marks such a finding, and L1 asks how to change course before any fix. The rule text is `changes.md` "Plan findings (Review)"; `accept.md` step 4B points to it.

- **A popup of its own:** the plan-finding popup (the "marked-finding popup"; another popup than the marked-findings popup of Scope Review and Plan Review in 4.4). It stands next to the four-choice kind popup of "Classify the request" above, which is unchanged and still asked for a request the person types.
- **The mark:** `[plan]` means that fixing the finding needs a change to the approach of `plan.md`, to its set of work units or to its target files (a file added by a `Scope change:` line under `## Approval` of `plan.md` counts as a target file); the reviewer sets it for any severity and in every profile (4.5). A finding is marked only when, on its `review.md` line, the exact lower-case token stands right before `[criterion …]` (BLOCKER, SHOULD-FIX) or right before `(new)`/`(carried)` (NITPICK). The token anywhere else, such as quoted in the problem text, reads as unmarked.
- **When it is asked:** before any fix of a round that sends back a marked finding: the BLOCKERs after Review, or the items a G3 `Rework` sends back (picked, all open items, or a set that would take the light path). The popup comes before the small fix, the light path and Back to Execute, also when the marked fix is small enough for L1 to make it, and no fix starts before its answer. A round that sends back no marked finding is handled as before. A marked item that is not sent back (taken, or not picked) gets no popup and stays an open item. A shortfall the person names in their own words carries no mark and follows the rules of an unmarked round; in a round answered `Revise this task` it is part of the change request.
- **The popup:** one per round, also for a round with marked and unmarked findings. Its label line is `[4B] Review → Deliver · Q`, and it follows the popup layout of the question rules: a short question; one `- ` line for each marked finding sent back, with what it contains (severity, location, text); when a SHOULD-FIX is listed, a plain `- ` line that a SHOULD-FIX is a problem worth fixing that does not block the gate; one `- ` line per choice saying what it leads to; `- Next:` last. It has exactly three choices, `Adjust within approved scope`, `Revise this task` and `Fix within current plan`, the recommended one first with `(Recommended)`. It is recorded with `ask gate=Q … rec="<recommended>"` and `answer gate=Q choice="<choice>"` (`by=L1` when L1 answers). The answer covers the whole round, its unmarked findings included.
- **Recommendation:** `Revise this task` when the approach or the set of work units must change, and also when the approved request does not stand (the fix changes the purpose, completion criteria, non-goals, constraints or exception cases). Otherwise `Adjust within approved scope`: the approved request stands, and the planned units can make the fix once one more target file, behavior or dependency is allowed. `Fix within current plan` is never recommended and is always listed last, because L1 does not set the reviewer's mark aside; the person can still pick it. With several marked findings, the largest need decides.
- **`Adjust within approved scope`:** the record of the table in "Classify the request": the `Scope change:` line under `## Approval` and its `fix` line; the approval is kept. The round is then handled as without a mark (after Review: small fix or Back to Execute; after a G3 `Rework`: light path or Back to Execute). L1 passes the `Scope change:` line to every worker of the round. The line names the unit and each added file, and L1 adds those files to the files to change in each later rerun call of that unit, naming the `Scope change:` line as their source.
- **`Revise this task`:** items 2–8 above, with no `back-execute.py`: back to ② Plan when only the method changes, and to ① Define when the purpose, completion criteria, non-goals, constraints or exception cases change (item 3 above); every gate is passed again from that phase. At the architect call L1 passes the path `archive/<time>-rev<new rev>/review.md` as the change request (the findings of the round, the unmarked ones included, so they go to the new plan with the marked ones), the locations (severity and `path:line`, no explanation) of the findings the round sends back (all open items for `Rework: fix all open items`), and the shortfalls the person named in their own words in that G3 `Rework` round, as written. L1 writes `plan finding`, those locations and those shortfalls, as written, into the `<what changed>` part of the `## Revisions` line (item 5), and takes the locations and shortfalls from that line at the architect call (`phases/plan.md` step 2A item 2). The architect carries that section over, so they survive a compaction or `continue`, also across ① Define.
- **`Fix within current plan`:** the round is handled exactly as a round without a mark: the small fix, the light path or Back to Execute, each under its own conditions.
- **Delegated approval:** when it is on, L1 answers with the recommended choice, `Revise this task` included. Whatever the answer, the round counts as one round of the loop it came from: after Review, the Review BLOCKER loop; at a G3 where L1 answered `Rework: fix all open items`, the G3 fix loop. `Revise this task` restarts neither count, and there is no new cap. When it is off, the settled-popup rule (4.4) applies.
- **The same finding comes back:** when a marked finding with the same severity and location returns in a later Review after `Fix within current plan` or `Adjust within approved scope`, the popup is asked again. The earlier answer did not clear it, so this one is not settled: the person is asked unless delegated approval is on, and then the loop caps and E end the repetition. When the earlier choice could not add the unit or the approach the fix needs, `Revise this task` is recommended.
- **Other answers and the 4th revision:** an answer typed in the Other field, or a question back, follows the question rules. The popup before a 4th revision (item 8 above) still applies.
- **What stays:** no new gate, agent or run-log line kind; the popup uses the `ask`, `answer`, `fix` and `revision` records. The parsers need no change: the mark stays part of the finding's text, the criterion tag and `(new)`/`(carried)` are read as before, and a finding keeps its identity (severity, location), so the findings table and the Report tab count it as before. A `review.md` without the mark is read as before.

**What the files look like after a revision**

```text
<work project>/<task_dir>/
├── .active                          # task unchanged, only phase set to the phase gone back to
└── 261024-cli-json-output/          # same task, so the folder stays
    ├── scope.md                     # (if gone back to ①) ## Confirmation emptied
    ├── plan.md                      # ## Approval emptied, ## Revisions line at the end, ## Existing work after the rewrite
    ├── work/                        # left as is → keep/revise/discard in Existing work
    ├── run-log.md                   # continued (revision: rev=1 … state=pending, revision: rev=1 state=done)
    └── archive/
        ├── 261024-140500-rev0-draft/ # before the rewrite for a G1-B change request (rewrite before approval)
        ├── 261024-150000-run1/       # verify.md before going back to Execute on Verify FAIL
        └── 261024-153000-rev1/      # whole state just before the revision (incl. work/, prototype/, verdict files)
            └── discarded/           # work/ files discarded in the changed plan
```
