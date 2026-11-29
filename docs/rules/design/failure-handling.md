# Failure handling

### 4.8 Failure handling

```text
API error · rate limit ──► retry once with the same model (no move up to opus), E if it happens again
worker stopped once ──► retry with opus (`model: "opus"` beats the preset for that call), same input + stop report (includes a partial result cut by maxTurns)
worker stopped twice ──► main session handles it directly, or E (back to Plan if the plan was wrong)
Verify FAIL 1–2 times ──► archive the verdict, then back to Execute (pass the failed criteria, 4.8.1 "Back to Execute")
Verify FAIL 3 times in a row ──► E: keep fixing / change scope or criteria / abort
workflow result completed ──► not a success until the "could not handle" list is checked
merge conflict ──► "Handling merge conflicts" below
delegated approval, 5 rounds of the same loop ──► E (before a 6th round; the person decides)
delegated approval, 3 G3 fix rounds with items still open ──► E (the person decides)
change request during a task ──► 4.8.1
```

**Estimate (for reference)**

- The architect writes it in `## Estimate` of `plan.md`: number of subagents, number of workflow steps and agents. build.md holds a workflow to these counts.
- It is shown with the plan in the G1-B popup.
- It has no expected tokens (dropped in v0.34). The architect had no basis for the number: the actual tokens (input, output, cache write and cache read of every subagent and the main session) came out 13 to 200 times the guess over 20 tasks, mostly cache reads, and no decision used it. The monitor shows the actual cost only, in USD from the token counts at list prices (v0.37).
- It is not an E condition. Going over the estimate does not stop the task (dropped in v0.17).
- The estimate has no amount either; the list-price table (`l4-tools-guards/lib/prices.json`, 4.7.4) only turns actual token counts into the USD the monitor and the usage snapshot line show. The amount is recorded separately, as in "Amount (for reference)" below.

**Models (2026-11-02)**

- When the task has a preset (`Models:` in `intake.md`), the architect writes `## Models` in `plan.md` after `## Estimate`: the line `Preset: <name>` and the table `| Agent | Model | Effort | Note |` with one row per agent the plan uses from step 2A on. Values come from the preset (L1 passes the `agent-models.py show` lines); a difference from the preset needs a one-line reason and a `Recommendation:` line. Without a preset the line is `Preset: standard (definition values)`.
- plan-reviewer checks that `## Models` exists and matches the passed lines (a missing section is a BLOCKER).
- G1-B shows a `Models` row (preset and the recommended change). `Approve` takes the rows and the change; `Request changes` refuses it. After approval L1 passes the call arguments from these rows (`show --plan`).

**Amount (for reference)**

- **Where the amount is computed:** Claude Code computes the session amount itself from token counts and list prices and shows it in `cost.total_cost_usd` of the status line input and in `/usage` (statusline docs "Available data", costs docs "Using the /usage command"). Organization pricing `modelPricing` applies only in managed settings (settings-reference). So the G3 amount line uses this figure; `l4-tools-guards/lib/prices.json` (4.7.4) only feeds the monitor's estimate and the snapshot line.
- **Where it is read:** hooks do not get this value; only the status line script does. The user's status line (`~/.claude/statusline-command.sh`) writes `cost_usd` per session to `~/.cache/claude-sessions/statusline/<session_id>.json` for claude-sessions, and the Recorder only reads this file (`run-log.py cost` does it; L1 types no value, and `usd=`/`session=` on the command line are refused). The session ID comes from the `session:` line of `.active`, else `$CLAUDE_CODE_SESSION_ID`; `$MA_STATUSLINE_DIR` overrides the folder for tests. Without a value in that file (a cloud session has no status line script, 2026-11-19), `run-log.py` uses tokens times list prices instead: a Codex record's, else the session's Claude transcripts with their subagent transcripts (`ma_usage.claude_cost`). A session whose working folder changed has one transcript per project folder; all of them are read, for this estimate and for the usage snapshot (4.8.2).
- **Record:** the run-log gets a `cost: session=<session_id> usd=<cost_usd>` line (4.7.2 line format) at these moments (2026-11-01, items 35, 38, 45): a baseline line that `run-log.py step n=1A` writes itself (`baseline=1`) when the statusline file gives a value, at every phase change (the start of Verify is the change into ④ Accept), and right before the G3 popup. Since 2026-11-16 the phase-change lines are written by `run-log.py step` itself for `n=2A`, `n=3A` and `n=4A`, right after the step line, and L1 runs `cost` only before the G3 popup. The task cost is the sum, over sessions, of (last value − the value when the task started in that session).
- **Where it is used:** the G3 report gets one line, "about $N (reference, estimate at list prices)". It is not used for any decision.
- **Why it is not used for decisions:**
  - It is a session running total. `/clear` resets it to 0, and other work in the same session is included.
  - Subagent cost is included too (F32, probe 9).
  - With a Pro or Max subscription it has nothing to do with the actual bill (costs docs).
- **When the file is missing:** if the status line was changed or claude-sessions is not used, the file does not exist. Then the amount line is left out and the task goes on. If the value went down from before (`/clear`), the `cost:` line gets `reset=1`. A missing, unreadable or number-less file prints `run-log: no cost line (<reason>)` and writes nothing.

**Rollback base point (dev profile)**

- When Execute starts, L1 writes the output of `git rev-parse HEAD` and `git status --porcelain` to the run-log as a `base:` line.
- Derived files (`*.pyc`, `__pycache__/`, build outputs) are reported by explorer on a `- Derived:` line and do not count as uncommitted work here.
- If the plan's list of files to change includes uncommitted changes of the user, L1 asks in a popup: `User cleans up first (Recommended)` / `Proceed as is` / `Abort`. Once the user's changes and this task's changes mix, it is hard to roll back only this task later. L1 does not stash or commit on its own.
- A rollback picks out only this task's changes from the diff against the `base` commit. Rollback happens only when the person asks, as one work unit.

**Handling merge conflicts**

- **Prevention (② Plan):**
  - The architect writes a **list of files to change** for each work unit that runs in parallel, and splits units so that files do not overlap within a parallel group.
  - The plan-reviewer checks for overlapping files within a parallel group. If they overlap, it has the plan changed so those units run in order.
- **When a conflict happens (③ Build, owner L1):**
  1. L1 merges one at a time, in the order of the work units in the plan.
  2. If the conflict is within the small-fix size (2 files or fewer, about 10 lines) and the intent of both sides is clear, L1 resolves it directly.
  3. If it is bigger, L1 reruns the coder of the work unit merged later **in the main tree**, alone, on top of the merged result, passing the conflict along. A conflict is any path of the unit's diff that changed in the main tree since the snapshot (the base compare runs before the apply, so changes in different parts of one file are a conflict too), or a patch `git apply` refuses; nothing is applied and the unit's copy is kept until the rerun succeeds (then `remove`). A copy is made from a snapshot taken before the merge, so the rerun uses no copy (Q9, Q46; the merge outcome table is in 4.6).
  4. If the conflict shows that the plan was wrong (both sides change the same code in different ways), L1 hands it to the person through E. The choices are `Back to Plan (Recommended)` / `Take one side only` / `Abort`.
- **Record:** the conflicting files, how they were resolved and who resolved them go into the run-log. Verify judges the merged result.
