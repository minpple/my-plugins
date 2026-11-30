# Resume, concurrent tasks, abort and task location

### 4.8.2 Resume · concurrent tasks · abort · task location

**Task status (`intake.md`)**

- The first line of `intake.md` is `Status: active | done | aborted`.

  | Value | Set | Meaning |
  |---|---|---|
  | `active` | by the Intake create call | The task is running. `.active` names it. |
  | `done` | by L1 at G3 acceptance, before the retrospective (4.11) | Accepted. It is never continued; a later request is a new task. |
  | `aborted <YYYY-MM-DD HH:MM> <reason>` | by L1 on abort | Stopped. It is never continued; a redo is a new task with `Follows:`. |

- The second line is `my-agent: <commit hash>`: the last commit of the plugin folder only (other plugins of the repository do not count), plus `-dirty` when that folder has uncommitted changes.
- `/my-agent status` only reads. It shows the running task with its phase and gate state and the 4 tasks with the newest task ID dates; `status all` shows every task.
- Task folders and `archive/` are never deleted automatically. Above 20 task folders `status` adds one line that says so; the person cleans up.
- **Three levels of status:** `Status:` in `intake.md` is the task, `- Status:` in `plan.md` a work unit, `end=` of a run-log `stop:` line one run.

**Work unit progress (`plan.md`)**

- Work units are `### u<n> <name>` headings under `## Work units`. In a rewritten plan a kept or revised unit keeps its ID, a new unit gets the next unused number, and a discarded ID is never reused.
- The first line of a delegation prompt is `Work unit: u<n> <name>` (for Background research, `Background question: b<n> <slug>`); the hooks take `unit=` from it (4.7.2).
- Each unit has a `- Status:` line. architect sets the first value; after that only L1 changes it, never a worker.

  | Value | When |
  |---|---|
  | `pending` | The plan is written; or the unit is sent back (Verify FAIL, Review BLOCKER, G3 rework: the affected units only) |
  | `running` | Just before delegation |
  | `done` | writer, researcher: the result file is checked. coder: the final report starts with `DONE` and its `stop:` has `end=ok` |
  | `stale` | An in-flight revision (4.8.1) made its result an old-version result |

- An accepted task has only `done` and `stale` units.

**Resume (`/my-agent continue`)**

`continue` finds `.active` in the lookup order below and acts on the state it finds.

| State | What `continue` does |
|---|---|
| `Status: active` | Takes the task up from the remaining steps and writes a `resume` line. |
| `Status: done` (cut off during the retrospective) | Removes the `Cd(...)` rule, deletes `.active` and the index line, cleans up the task branch or worktree (dev), reports one line and stops. The task folder and run-log stay untouched; the retrospective is not redone. |
| `Status: aborted` | Says so and stops. |
| The `my-agent:` value differs from the plugin's commit | Shows the changed files and asks `Proceed as is (Recommended)` / `Abort`: the plugin is read in place (F17), so the new rules already apply. Proceed updates the line and writes `rules-changed`. |
| `.active` `session:` is another session | Asks `Take over (Recommended)` / `Cancel`; take over sets `session:` to this session. |
| A unit is `running` | `done` when its `stop:` has `end=ok` (or it has an `inline:` line) and, for a writer or researcher, the result file exists; otherwise back to `pending`. Background workers stop when the session ends (F31). |
| A leftover unit copy or harness `agent-<id>` worktree | A copy never merged gets `Merge` / `Redo` / `Discard`. A `(kept)` copy gets no popup and stays; L1 names it in one chat line and in the G3 "Open risks" row. |
| Cut off during Background research | Runs only the questions that have no note. |
| A `revision:` line with `state=pending` and no `state=done` | Finishes that revision first (4.8.1), without archiving again. |

**new-session notice**

- The gate hooks apply to the session named in `.active` `session:`. Another session of the same project is not gated until it takes the task over with `continue`.
- The plugin's `SessionStart` hook (matcher `startup|resume|clear|compact|fork`, 4.5.1) narrows this gap. When it finds `.active` from the launch folder, it tells the owner session the task and phase, to run `/my-agent continue` first, and not to delegate or write while `plan.md` has no approval line.
- A session whose ID differs from `session:` gets no text, whatever the start source. A side without an ID counts as the owner.
- The hook does not read `Status:` and never stops a session from starting. Without `.active` it adds nothing on Claude Code; on Codex and Antigravity it always prints the folder line (4.14, 4.15).
- **Remaining risk (accepted as an exception to principle 2):** the notice is an instruction, and nothing stops a session that does not follow it. It is the price of not blocking other sessions of the project while one waits for approval.

**Concurrent tasks**

- One task location has one running task, marked by `.active`. Different locations run at the same time.
- A task has one owner session, the `session:` of `.active` (4.7.3). Another session becomes the owner only through the take-over popup.
- When Intake finds `.active` in a location candidate, it asks: `Continue it (Recommended)` / `Abort that task and start new` / `Cancel`, and in a git repository also `New task in a worktree`.
  - `Continue it` continues only the task the popup showed. When `continue` finds none or another task, L1 continues nothing and tells the person to run `continue` from that task's folder.
  - `Abort that task and start new` finishes the abort below first.
- `.active` is never overwritten without this popup. The create call refuses a location that has one.

**Abort**

Runs on `Abort` in a popup, or when Intake aborts the previous task.

1. No new delegation starts; running background subagents finish and a workflow is stopped.
2. Delegated approval is turned off, `intake.md` gets the `aborted` status line, the run-log an `abort` line, and the usage snapshot is saved ("Task records over time").
3. The `Cd(...)` rule is removed (4.6), then `.active` and the task's index line are deleted.
4. The task folder stays. L1 reports the leftover copies and worktrees and the uncommitted changes the task left in the main tree.
5. One popup: `Leave as is (Recommended)` / `Clean up worktrees`.

- Abort never rolls back changes in the main tree; the person asks for that separately.
- An aborted task is not continued. A redo is a new task with `Follows: <aborted task ID>` in `intake.md`.

**task location**

- **Task records:** a task's records are in `<task location>/<task_dir>/<task-id>/`. `task_dir` is a setting (default `.my-agent`) that names the subfolder only.
- **Data folder:** a setting (default `~/.my-agent-data`, 4.7). It holds `active-index.json`, `projects.txt` and `monitor-config.json`, and the plan approval hook allows writes to it (4.4).
- **Task location without a popup:** Intake asks no popup for the location; the answer follows from the request or from the folder the session runs in. Priority:
  1. The existing folder, file or skill the request names as what the work is on; the first one when several are named. A path named only as a reference, a comparison or a cause is not counted, nor is a name not found as a folder, file or skill.
  2. A target in a git repository gives the repository root; in a linked worktree, that worktree's own top folder. Outside a repository a folder is used as it is, and a file or skill gives its folder.
  3. A target that does not exist, or that lies in the data folder or the plugin install cache, is skipped and the next one is tried.
  4. Otherwise the run folder: its repository root (in a linked worktree that worktree's top folder), or outside a repository the folder itself.
  - The Intake report gives `Location: <path> (<reason>)`. A person who wants another place names it in the request or runs the session from it.
  - The running-task popup and the Git check apply to the picked location before anything is created.
- **Record:** `intake.py create` writes `.gitignore` (when chosen), `.active`, the index line, `intake.md` (with `Location: <path>`) and the `projects.txt` line, then the first run-log lines.
- **Project list:** `projects.txt` holds one absolute path per task location. Lines are never removed; the monitor finds its projects there.
- **Index:** when the task location differs from the run folder, `active-index.json` holds one line `{"<run folder>": "<task location>"}` until the task ends or is aborted.
- **the order in which hooks find .active:** the hooks and `continue` look from the launch folder (`ma_active.find_active`).
  1. `<task_dir>/.active` at the root of the launch folder's git repository. When that root is a linked worktree without one: the checkout that contains it, then the main worktree (F19), then for a unit copy of a non-git location, that location. Outside a repository: the nearest `.active` among the launch folder and its parents.
  2. The location `active-index.json` gives for the launch folder. Inside a repository only the line for that repository's root counts, so a task started in `~/dev` does not reach the repositories below it.
  - Accepted gap: while the L1 session is in a git repository below the launch folder, the hooks find no task and G1-B does not apply.
- **Intake behind-count:** Intake counts the commits the location lacks from the default branch of `origin`. A count above 0 is a problem of the Git check (4.7.1), also alone and also under `--auto`. Each network call has a 10-second limit and cannot prompt; a count that cannot be taken asks nothing and is named in the report.

**Task worktree and branch**

- **Work branch:** after `Fix it first` on `main`, `master` or a detached HEAD, `intake.py work-branch` creates and switches to `my-agent-task/<task-id>` and records the branch it came from in the git config.
- **Task worktree:** `New task in a worktree` makes `<task location>/.claude/worktrees/task-<task-id>` on `my-agent-task/<task-id>` (`task-branch.py worktree`) and nothing else. The person opens a new session in that folder and sends the request again, so the two tasks have different task locations.
- **Cleanup guarantee (dev, 4.4):** after the task commit, as the last step of the task and also on the `continue` path, `task-branch.py cleanup` brings the repository back to the branch the task started from and removes the branch, or the worktree and the branch.
  - It touches only a branch or worktree with this task's record, and only after `Delivered: commit:<sha>` is in `intake.md`.
  - It never undoes the commit, never forces and makes no network call; the branch goes only when `git branch -d` allows.
  - When anything is unsure (the tip is not the task commit, other changes are present, the base cannot be moved forward) it keeps everything and prints the reason in one line. L1 then does nothing by hand.
  - A task worktree is removed only after the task folder is copied to the main checkout. Its git-ignored files go with it, and the person is told to close that session.
- **Worktree removal after the compare (4.6):** a unit copy or harness worktree is removed only after its files compare equal to the merged ones. A difference or a refused removal keeps it, with one chat line and the G3 "Open risks" row, and no popup. L1 never unlocks a worktree or kills a process.

**Whether to commit `<task_dir>/` to git**

- In a git repository whose task records folder is neither git-ignored nor has its own `.gitignore`, Intake asks once: `Don't commit (Recommended)` / `Commit`.
- The decision is `<task_dir>/.gitignore`: `*` for don't commit, the one comment line `# my-agent: commit` for commit. While the file exists the question is not asked again.

**Task records over time**

- **What decays:** the main session's tokens per step come only from its transcript, which Claude Code deletes after `cleanupPeriodDays` (default 30). The run-log keeps the rest.
- **Usage snapshot:** so a finished task's record stays fixed, `usage-snapshot.py` writes `main-usage.json` in the task folder on accept (last item of the retrospective) and on abort: one row per (rev, step, model) with the four usage counts and the L1 call counts (`maintenance.md`), summed by the monitor's rule (`ma_usage`).
  - Without the transcript it writes nothing, and it never replaces an existing file with a partial one.
- **The monitor reads it:** for a finished task with `main-usage.json` the monitor reads the file, not the transcript, at the current prices. The monitor writes nothing.
- **Moving finished tasks out:** the person, not L1, runs `archive-tasks.py`. A `done` or `aborted` task whose last run-log line is N days old (default 30) moves to `<task_dir>/.archived/<task-id>/`, after a snapshot when it has none. The task in `.active` never moves.
  - The monitor, the menu bar app and `status` read only `<task_dir>/*/intake.md`, so a moved task leaves their lists.

Detail (under plugins/my-agent/): l1-orchestration/resume.md, l1-orchestration/new-task.md, l1-orchestration/changes.md, l1-orchestration/retro.md, l1-orchestration/unit-copies.md, l1-orchestration/profiles/dev.md, l4-tools-guards/scripts/intake.py, l4-tools-guards/scripts/task-branch.py, l4-tools-guards/scripts/worktree.py, l4-tools-guards/scripts/usage-snapshot.py, l4-tools-guards/scripts/archive-tasks.py, l4-tools-guards/lib/ma_active.py, l4-tools-guards/lib/ma_data.py, l4-tools-guards/hooks/session-notice.py, monitor/README.md

### 4.9 Asynchronous HITL

- **Notifications:** my-agent makes none of its own and registers no `Notification` hook. The person's own notification hook sends them (F14); a second sender would show every notice twice.
- A G1-A, G1-B or G3 popup fires a `permission_prompt` notification at once (F34), so such a hook reaches the person when a gate waits.
- **Answering from another device:** Remote Control.
- **External events:** my-agent does not use channels (events such as CI results pushed into a session).

### 4.10 Example run

```text
> /my-agent --research "How to send approval notifications with Claude Code hooks, as a note"
[1A] Intake           task ID, location, profile: research (set by you)
[1B] Explore → Scope  scope.md → Scope Review → popup: Confirm / Revise / Abort                 ← G1-A
[2A] Plan             architect: 4 research units → 1 writer unit, mock-up (outline, 1 sample paragraph)
[2B] Plan Review      READY FOR APPROVAL → popup: Approve / Request changes / Abort             ← G1-B
[3A] Execute          researcher ×4; a permission request goes to the person                    ← G2
[3B] Merge            writer places the notes into work/final.md; L1 checks the note form
[4A] Verify           FAIL (Run: 1, one broken quote) → back to Execute → ALL PASS (Run: 2)
[4B] Review → Deliver report and save path → popup: Accept / Rework / Abort                     ← G3
```
