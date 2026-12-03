# Failure handling

### Failure handling

L1 owns failure handling. A failure is retried at most once or twice inside the task; past that, E hands the decision to the person.

| Failure | Handling |
|---|---|
| API error, rate limit | Retry once with the same model (no move up to opus). If it happens again, E |
| A worker stopped once (its own `PARTIAL`, or a run that ended without a final answer) | Retry on opus as a new call, never a resume, with the same input and the stop report. `model: "opus"` beats the preset for that call |
| The same work unit (`u<n>` or `b<n>`) stopped twice | L1 makes the fix itself when it is a small fix; otherwise E. Back to Plan when the plan was wrong |
| Verify FAIL, 1st or 2nd | Archive the verdict, then Back to Execute with the failed criteria (change-requests.md). After a criterion's second FAIL the new worker gives a structural argument before the fix, or L1 offers `Change scope` through E |
| Verify FAIL 3 times in a row | E |
| A workflow ends as completed | Not a success until its "could not handle" list is checked. A workflow error is E |
| Merge conflict | "Handling merge conflicts" below |
| Delegated approval: 5 rounds of the same loop | E before a 6th round |
| Delegated approval: 3 G3 fix rounds with items still open | E |
| The person asks about a running background worker | L1 checks once how long ago the worker's output file (the file the host names for the background call) last changed, from its modification time only, and reports it. At 15 minutes or more it asks whether to stop the worker and rerun it as a new call, with `Stop and rerun` recommended; under delegated approval L1 answers it like the other non-gate popups. No output file found: L1 says so and asks nothing more. No monitor, interval check or background wait |
| Change request during a task | change-requests.md |

- E always goes to the person, also while delegated approval is on. Its choices are `Give direction` / `Change scope` / `Abort`, the fitting one first with `(Recommended)`.
- The Verify consecutive FAIL count is the number of `Verdict: FAIL` since the last `Verdict: ALL PASS` or the last in-flight revision. L1 and the monitor count it from `result=` on the verifier's `stop:` lines. `Run:` in `verify.md` also goes up after a PASS, so it is not this count.
- A loop round under delegated approval is one judgment that sends work back: Scope Review `REVISE`, Plan Review `REVISE`, Verify FAIL, Review BLOCKER. Rounds are counted since delegation was turned on or since the last E answer. The lower caps still apply to the third `REVISE`. Without delegated approval it goes to the person in the gate popup. With it, L1 fixes and has the judge run again until the loop cap (E before a 6th round).

**Estimate (for reference)**

- The architect writes `## Estimate` in `plan.md`: the number of subagents and, for a workflow, its steps and agents. A workflow is held to these counts.
- It is shown with the plan at G1-B.
- It has no expected tokens and no amount.
- It is not an E condition: going over the estimate does not stop the task.

**Models**

- When the task has a preset (`Models:` in `intake.md`), the architect writes `## Models` in `plan.md` after `## Estimate`: the line `Preset: <name>` and the table `| Agent | Model | Effort | Note |`, one row per agent the plan uses from step 2A on. Without a preset the line is `Preset: standard (definition values)`.
- The values come from the preset. A difference needs a one-line reason and a `Recommendation:` line.
- The plan-reviewer checks that the section exists and matches the preset; a missing section is a BLOCKER.
- G1-B shows a `Models` row. `Approve` takes the rows and the recommended change; after approval L1 takes the call arguments from these rows.

**Amount (for reference)**

- The amount is a reference figure and is used for no decision. It is a running total of the session: `/clear` resets it, other work in the same session is included, subagent cost is included (F32), and under a subscription it is not the bill.
- **Source:** Claude Code computes the session amount from token counts and list prices and gives it only to the status line script. The script reads the `cost_usd` that the person's status line saves per session. Without that value (a cloud session has no status line) it uses tokens times list prices from the session's transcripts.
- **Record:** `cost:` lines in the run-log (run-log.md), written only by a script; L1 never types a value. The `step` call that opens a phase writes one (the first is the baseline), and the G3 pre-gate call writes one before the G3 popup, and the retrospective writes one right before the tally.
- The task cost is the sum, over sessions, of the last value minus the value when the task started in that session. A value that fell gets `reset=1`.
- **Use:** one line in the G3 report, "about $N (reference, estimate at list prices)".
- With no value from either source, no `cost:` line is written, the amount line is left out and the task goes on.
- `l4-tools-guards/lib/prices.json` (monitor.md) holds the list prices for the fallback above, the monitor's estimate and the usage snapshot.

**Rollback base point (dev profile)**

- When Execute first starts, L1 writes the commit and the uncommitted state to the run-log as a `base:` line. A return to Execute does not write it again.
- When the main tree has uncommitted changes of the person, L1 asks: `User cleans up first (Recommended)` / `Proceed as is` / `Abort`. Once those changes and the task's changes mix, the task's changes are hard to tell apart.
- Derived files (`*.pyc`, `__pycache__/`, build outputs), which the explorer reports on a `- Derived:` line, do not count as uncommitted work.
- L1 never stashes or commits the person's changes on its own.
- The task's changes are the diff against the `base` commit. A rollback picks out only those, happens only when the person asks, and is one work unit.

**Handling merge conflicts**

- **Prevention (② Plan):** the architect lists the files to change for each work unit and splits units so that no file is shared within a parallel group. The plan-reviewer checks it; an overlap is a BLOCKER.
- **Owner:** L1 merges in ③ Build, one unit at a time, in the plan's work unit order.
- **What a conflict is:** a path of the unit's diff that changed in the main tree since the copy's snapshot, also when the changes are in different parts of the file, or a patch that does not apply. Nothing is applied, and the unit's copy is kept until the conflict is settled (delegation.md).

| Conflict | Handling |
|---|---|
| Small-fix size (2 files or fewer, about 10 lines) and the intent of both sides is clear | L1 resolves it |
| Larger | The unit merged later is rerun as a new worker, alone, in the main tree, on top of the merged result, with the conflict passed along |
| Both sides change the same code in different ways (the plan was wrong) | E: `Back to Plan (Recommended)` / `Take one side only` / `Abort` |

- **Record:** a `merge:` line with the files, how the conflict was resolved and who resolved it. Verify judges the merged result.

Detail (under `plugins/my-agent/`): `skills/my-agent/SKILL.md`, `l1-orchestration/recorder.md`, `l1-orchestration/retro.md`, `l1-orchestration/gates.md`, `l1-orchestration/unit-copies.md`, `l1-orchestration/phases/plan.md`, `l1-orchestration/phases/build.md`, `l1-orchestration/phases/accept.md`, `l1-orchestration/profiles/dev.md`, `l2-design-judge/agents/architect.md`, `l2-design-judge/agents/plan-reviewer.md`, `l3-workers/agents/explorer.md`, `l4-tools-guards/scripts/run-log.py`, `l4-tools-guards/scripts/pre-gate.py`, `l4-tools-guards/scripts/agent-models.py`, `l4-tools-guards/scripts/worktree.py`, `l4-tools-guards/lib/ma_prices.py`, `l4-tools-guards/lib/prices.json`
