# Resume, concurrent tasks, abort and task location

### 4.8.2 Resume · concurrent tasks · abort · task location [proposed]

**Task status (`intake.md`)**

- The top of `intake.md` holds one line, `Status: active | done | aborted`. L1 writes `active` at Intake, changes it to `done` at G3 acceptance (before the retrospective, 4.11) and to `aborted` on abort.
- Below it is one line, `my-agent: <commit hash>`. It is the value for the plugin folder only, taken at Intake: `git -C <plugin folder> log -1 --format=%h -- .`, plus `-dirty` if that folder has uncommitted changes (`status --porcelain -- .`). Other plugins share the repository, so their commits are not counted as my-agent rule changes.
- `/my-agent status` collects this line from every task folder under `<task_dir>/` of the task location and shows them as a table. The task `.active` points to also gets its phase and gate state.
  - **What is shown:** the running task and the 4 tasks with the most recent task ID dates (four-unit principle). `status all` shows everything.
  - **Piled-up task folders:** task folders and `archive/` are records, so they are never deleted automatically. When there are more than 20 task folders, `status` only adds one line at the end: "N task folders. To clean up, delete or move them yourself". Deleting is done by the person.

**Work unit progress (`plan.md`)**

- Work units are written under `## Work units` with `### u<n> <name>` headings (v0.27, review D3). When the plan is rewritten, kept or revised units keep the same ID, new units get the next unused number, and discarded IDs are never reused. L1 writes `Work unit: u<n> <name>` on the first line of the delegation prompt, and the hook uses this line to add `unit=` to `call:`/`stop:` (4.7.2). So "a work unit stopped twice" and the `continue` comparison can be done from the run-log.
- Each work unit has a `- Status:` line.

  | Value | When it changes |
  |---|---|
  | `pending` | When the plan is written |
  | `running` | Just before delegation |
  | `done` | After the result file is checked (writer, researcher); for a coder unit, when its final report starts with `DONE` and its `stop:` has `end=ok` |
  | `stale` | When an in-flight revision (4.8.1) makes it an old-version result |

- The architect writing the plan sets the first value (on a rewrite, units whose results are kept as is in `## Existing work` are `done`); after that only L1 changes the status. Workers do not change it. `check-run.py` checks that every unit of an accepted task is `done` or `stale`.
- **When the status changes (review D5):**

  | Event | Work unit `Status:` | `.active` `phase:` | Verify consecutive FAIL count |
  |---|---|---|---|
  | Plan written | all `pending` | 2 | none |
  | Just before delegation / result file checked (coder: `DONE` report and `end=ok`) | `running` / `done` | 3 | unchanged |
  | Verify FAIL, Review BLOCKER, G3 rework (4.8.1 "Back to Execute") | only the affected units `pending`, the rest `done` | 3 | if sent back by FAIL, keeps counting; after a PASS (Review BLOCKER, G3 rework), from 0 |
  | Revise this task (rev) | finished background results `stale`. In the rewritten plan the architect sets them to `pending` or `done` again according to `## Existing work`, or drops the unit | the phase gone back to | from 0 |
  | `running` at `continue` but no `end=ok` `stop:` or (writer, researcher) no result file | `pending` | unchanged | unchanged |

- **Three levels of `Status:` (review D4):** `Status:` in `intake.md` is the whole task (`active`, `done`, `aborted`), `- Status:` in `plan.md` is a work unit (`pending`, `running`, `done`, `stale`), and `end=` of a run-log `stop:` is one run (`ok`, `partial`, `error`). `done` means G3 acceptance for a task and a checked result file for a writer or researcher unit, and a `DONE` report with `end=ok` for a coder unit (a coder unit has no result file).

**Resume (`/my-agent continue`)**

1. Read `.active` and check that the task's `intake.md` says `Status: active`.
   - **If `Status: done` (the session was cut off during the retrospective, 2026-10-26):** remove the `Cd(...)` rule with `worktree.py cleanup` (4.6, which runs `cd-guard.py --remove`, 4.4, itself), then delete only `.active` and that task's line in `active-index.json`, then (a dev task, since 2026-11-29, plugin 0.38.0, Q49) run `task-branch.py cleanup` for the task's work branch or task worktree (4.4 "Task branch cleanup after the commit"; it checks for itself: the `Delivered: commit:` line, the recorded branch and, in a worktree, the task log copy in the main checkout), report one line, "Task `<id>` already accepted. The retrospective may not have finished, so only `.active` and the `Cd(...)` rule cleared, and the task branch cleaned up when it can be", followed by the cd-guard line and the `task-branch:` line, and end. The task folder and run-log are not touched and the retrospective is not redone (the retrospective needs `.active`). For `Status: aborted`, the abort procedure has already deleted `.active`, so report as before and end.
   - If the `my-agent:` commit in `intake.md` differs from the current repository commit, show the list of files changed in between (`git diff --stat`) and ask in a popup: `Proceed as is (Recommended)` / `Abort`. The plugin reads the repository in place (F17), so a change to my-agent during a task applies the new rules from the next session on. On proceed, update the `my-agent:` line to the new commit and write a `rules-changed` line to the run-log.
2. If the `session:` of `.active` differs from the current session, ask in a popup: `Take over (Recommended)` / `Cancel`. On take over, set `session:` to the current session.
3. Read the phase file and the profile file again.
4. Compare the `running` work units in `plan.md` with `unit=` on the run-log `call:`/`stop:` lines. If that unit's `stop:` has `end=ok` and, for a writer or researcher unit, the result file exists, set it to `done` (a coder unit has no result file); otherwise set it back to `pending`.
   - Interactive `/exit` asks whether to stop running background tasks, and by default stops them too (F31, probe 6). A stopped worker has no `stop:` line or has `end=partial`, so `continue` decides from the result file (writer, researcher) and the run-log and hands the unit out again.
5. Find leftover unit copies with `worktree.py list` (git and non-git locations; the non-git list is the store's list plus a scan of the copies folder) and leftover harness worktrees with `git worktree list`. Each copy is handled by its state. A `(running)` copy (never merged) gets the popup `Merge` / `Redo` / `Discard`: `Merge` is `worktree.py merge` for that unit, `Redo` and `Discard` run `remove`, and `Redo` hands the unit out again. A `(kept)` copy gets no popup and no `Merge`, because it may already be applied (a `kept:` after exit 0, or exit 5) or wait for its unit's main-tree rerun; L1 names it, with the store path when there is one, in one chat line and in the G3 "Open risks" row, and it stays as it is. The task's own `my-agent-<task-id>-u*` copies in the `git worktree list` output are not handled twice. A leftover harness `agent-<id>` worktree (from an older run) gets the same popup, and its `Merge` follows the steps that stay in `dev.md` 3B Merge; a `my-agent-task/` worktree gets no popup.
6. If the run-log has a `revision:` line with `state=pending` but no `state=done` line for the same rev, finish the cut-off revision first (4.8.1 item 6).
7. Continue from the remaining work units and write a `resume` line to the run-log.

**new-session notice (Q8 decision)**

- The plan approval hook applies to the session in `.active` `session:` (Q21; Q8 had kept it a skill hook). A new session has the plugin's hooks, but `session:` is another session's ID, so until it takes the task over with `/my-agent continue` the gate does not apply to it. This also holds after `/clear` (the session ID after `/clear` is probably new; not confirmed).
- To narrow this gap, a `SessionStart` hook (matcher `startup|resume|clear|compact|fork`) is set up as a plugin hook (4.5.1).
  - `clear`, `compact`: after `/clear` or compaction the running task may be forgotten, so the same notice is added again.
  - A session whose id differs from `.active` `session:` (any start source, `fork` included: a session copied by `/fork`, `/branch` or sending to the background) gets no text (2026-11-23, plugin 0.26.0, Q44: the hooks apply only to the session that runs the task; before, it was told that the original session is running the task). It can still take the task over with `/my-agent continue`, through the session check popup.
  - The owner session, or a marker or input without an id, gets the notice below. A side without an id counts as the owner, so a `fork` start with no input `session_id` gets the old notice.
  - When `.active` is found from the launch folder (the lookup order under "task location" below), this text is added to the context: "Unfinished my-agent task `<task>`, phase `<phase>`. Run `/my-agent continue` before doing anything else. If `plan.md` has no approval line, do not delegate or write."
  - When `.active` points to a task with `Status: done` (cut off during the retrospective), the notice still goes out, and when the user runs `continue`, only `.active` and the `Cd(...)` rule are cleared by rule 1 of resume above, and since plugin 0.38.0 `task-branch.py cleanup` runs after them (Q49). The session-notice hook does not read `Status`, so its code is not changed.
  - Without `.active` nothing is added. It runs in every session, so it reads one file and ends. On failure the session still starts (no `onFailure`).
- **remaining risk (accepted as an exception to principle 2):**
  - This notice is an instruction. If Claude does not follow it, nothing stops it.
  - It is the result of choosing not to block other sessions of the same project while waiting for approval (Q21 choice 1).
  - If the retrospective shows a case that actually went ahead without approval, removing the `session:` check (choice 2: the gate applies to every main session of the repository) is reconsidered.

**Concurrent tasks**

- One task location has one running task. `.active` marks it. Different task locations can run at the same time.
- `.active` also holds `session:` and `started:` lines (4.7.3). At Intake L1 runs `date '+%Y-%m-%d %H:%M'` first and writes `.active` with the Write tool, without command substitution (2026-10-30), as for the G1-B approval line.
- If `.active` already exists at Intake, ask in a popup: `Continue it (Recommended)` / `Abort that task and start new` / `Cancel`
  - "Abort and start new" first finishes the abort procedure below, then starts the new task.
  - `Continue it` continues only the task the popup showed (2026-11-26). It runs `continue`, which searches for `.active` again in the order of `status` item 1 (the git root of the run folder, then the index, then the data folder), so it can miss a task at the picked location. When that search finds no `.active` or the one of another task, L1 continues none: it tells the person to run `/my-agent continue` from a session in the folder of the shown task, and stops, creating nothing.
  - Intake item 1 looks in the task location candidates: the run folder (its git root, if any), the `active-index.json` location of the run folder, and the location item 2 picks ("Task location without a popup" below; 2026-11-26).
- `.active` is overwritten only after this popup.

**Abort**

The procedure when `Abort` is picked in a popup, or when Intake decides to abort the previous task.

1. Stop what is running. The method is the same as item 2 of the in-flight revision (4.8.1).
2. Change `intake.md` to `Status: aborted <YYYY-MM-DD HH:MM> <reason>` and write an `abort` line to the run-log. Then save the usage snapshot with `usage-snapshot.py` ("Task records over time" below, v0.29).
3. Remove the `Cd(...)` rule with `worktree.py cleanup` (4.6), which runs `cd-guard.py --remove` (4.4) first and unconditionally and prints its line, and show that line; then delete `.active`.
4. Leave the task folder as is. Report the leftover copies and worktrees (`worktree.py list`; with a copy left, `cleanup` keeps it and the store and names both paths) and the list of uncommitted changes this task left in the main tree.
5. Ask in a popup: `Leave as is (Recommended)` / `Clean up worktrees`. `Clean up worktrees` runs `worktree.py remove` for each copy and then `cleanup` again, which finishes the removal of the store and of what `create` made. Changes in the main tree are not rolled back. To roll them back, the person asks separately.

- An aborted task is not continued with `continue`. To redo it, create a new task and write `Follows: <aborted task ID>` in `intake.md`.

**task location (Q10 decision)**

- **Run inside a project:** when the picked location is in a git repository (the picked location is then the repository root, "Task location without a popup" below), use `<task_dir>/` (setting `task_dir`, default `.my-agent`; `docs/agent` is the former layout) at that repository's root. Only the subfolder is the setting; the location rules below are unchanged. The hooks read `<root>/<task_dir>/.active` and compare the task folder resolved, like tool paths, so a records folder that is a link (here `.my-agent` → `docs/agent`) matches every resolved tool path.
- **Task location without a popup (2026-11-26):** Intake asks no popup for the task location. L1 works it out before item 1 by the rules below: the named work target first (1, with its mapping in 2 and the skipped targets in 3), then the run folder (4). Reason: the popup was asked every time, although the answer usually follows from the request or from the folder the session runs in. It replaces the 2026-11-20 rule (a popup every time) and the Q10 decision.
  1. The existing folder, file or skill the request names as what the work is on, the first one named when there are several. A path the request names only as a reference, a comparison or the explanation of a cause is not counted. L1 reruns the facts call with one `--candidate` per named target, in the order named, and reads the `target:` lines (4.7.1 "Intake script"). A relative path is passed as written: it is looked up in the folder the session runs in (the run folder), then in its repository root. A skill named by name is passed as its installed skill folder, and the link to its source is followed. A name that is not found as a folder, file or skill, such as a repository name or a session name, is not counted.
  2. A target in a git repository, also a subfolder or a file of it, gives the repository root; in a linked worktree, such as a task worktree, that is that worktree's own top folder, not the main checkout. Outside a repository a folder is used as it is, and a file or a skill gives its folder.
  3. A named target that does not exist is skipped, and so is one inside the data folder or the plugin install cache: the next named target is used.
  4. Otherwise the run folder gives the location: its repository root (in a linked worktree that worktree's own top folder), or outside a repository the folder itself. This also holds when the request names paths only as references.
  - The Intake report says which location was picked and why in one line, `Location: <path> (<reason>)`, within the line limit of item 11. The reason is the target the location came from, for example `repository root of the named target <target>`, or `the folder you ran in`; when every `target:` line was skipped, the reason also adds `; skipped <target>: <missing | data folder | plugin cache>` for each, so the report differs from that of a request that named no target. A person who wants another place names it in the request or runs the session from it; a task meant for the data folder (the setting, default `~/.my-agent-data`, 4.7) is started by running the session from it.
  - The checks that depend on the location apply to the picked one before the task is created: the running-task popup of item 1, the Git check, and with `--dev` the question about a location outside a git repository (4.7.1 "Intake order"). After `Fix it first` for `main`, `master` or a detached HEAD, `intake.py work-branch` creates and switches to `my-agent-task/<task-id>` in that location, and the Git check runs again right away (4.7.1 "Git check at Intake", Q47); an existing branch or a failed switch leaves the branch as it is, with one chat line. The call records the branch and its base in the git config, which `task-branch.py cleanup` reads at the end of the task (4.4 "Task branch cleanup after the commit").
- **Record:** the chosen location goes into `intake.md` as `Location: <path>`.
- **Project list (v0.19):** after the task location is set, if `<data folder>/projects.txt` does not have its absolute path, add one line. Lines are never removed. The monitor finds the projects to show from this list. L1 writes absolute paths; the monitor also reads lines starting with `~` that the person added by hand.
- **Who writes the records (2026-11-16):** `intake.py create` writes `.gitignore` (when chosen), `.active`, the `active-index.json` line, `intake.md` and the `projects.txt` line in that order, then starts the monitor and writes the run-log lines (4.7.1 "Intake script"); the formats in this section are unchanged.
- **Starting the monitor (v0.20, autostart v0.38):** right after registering, Intake item 9 applies (4.7.4):

  > 9. **Monitor:** The create call starts it only with `"autostart": true` in `<data folder>/monitor-config.json`; report its `monitor:` line as `Monitor: <line>`. Else it says `not started` and why (`autostart off`, or how to start by hand); the task goes on. Not a run-log line.
- **the order in which hooks find .active:** the launch folder and the task location can differ, so the hooks and `continue` look in this order.
  1. `<task_dir>/.active` at the root of the git repository the launch folder belongs to. If that root is a linked worktree (`.git` is a `gitdir:` file) and has no `.active`, `<task_dir>/.active` of the containing checkout (the nearest ancestor folder with a `.git` entry of the same repository; a worktree under `<task location>/.claude/worktrees/`), then of the main worktree (worktree agents, F19). When no checkout above was found and the git root is a linked worktree named `my-agent-*` directly under `<X>/.claude/worktrees/` whose common git folder lies inside `X` (a copy of a non-git location, whose common folder is the store `<task folder>/copy-store`), `ma_active.find_active` also reads `X`'s `<task_dir>/.active` (the store-backed copy step; without it a hook call from inside such a copy finds no task and the guard gives no verdict). The index candidates are `[root, container, main]`, nearest first
     When launched outside a git repository, the nearest `<task_dir>/.active` among the launch folder and its parent folders (the case where the task location is the launch folder itself, so there is no index line)
  2. The task location matching the launch folder in `<data folder>/active-index.json`. Inside a git repository, only the line for that repository's root (or main worktree) is used. So a task started in `~/dev` does not block sessions of other repositories under `~/dev`. Outside a git repository, the nearest line among the launch folder and its parent folders is used (v0.24, final review C1).
     - Remaining risk: if the L1 session `cd`s into a git repository under the launch folder, the hook cannot find the task during that time and G1-B does not apply.
  - When the task location differs from the launch folder, L1 adds one line to this index and removes it when the task ends or is aborted. The data folder is a place the plan approval hook allows (4.4), so no separate approval is needed.

**Intake behind-count, request file, worktree removal and folder copy (2026-11-22, plugin 0.25.0)**

- **Intake behind-count (#104):** in `intake.py facts`, each candidate with `git: true` gets one more line, `behind:`, after its `uncommitted:` and `path:` lines. The cases, in this order:
  1. A detached HEAD: `behind: not counted (detached HEAD)`.
  2. No remote: `(no remote)`. Remotes but none named `origin`: `(no origin remote)`.
  3. The default branch comes from `git symbolic-ref --short refs/remotes/origin/HEAD`; when that is missing, from `git ls-remote --symref origin HEAD`; when neither names it: `(origin has no default branch)`.
  4. `git fetch origin <default>`, then `git rev-list --count HEAD..origin/<default>`: `behind: <n> (origin/<default>)`. A branch that was never pushed is counted too.
  5. Each network call runs under a time limit (`FETCH_TIMEOUT = 10` seconds in `intake.py`) with `GIT_TERMINAL_PROMPT=0` in its environment, so a hanging fetch or a credential prompt cannot stop Intake. A timeout gives `(fetch timed out after 10 s)`, a non-zero exit `(fetch failed: <first stderr line>)`.
  - The call writes nothing except the remote-tracking ref that `git fetch` updates; `profiles/dev.md` "Upstream check" reads the same refs.
  - L1 judges it in the Git check (`new-task.md`): a count above 0 is a problem, also when it is the only one. The question names the count and `origin/<default>` and advises a pull or merge first, with the usual `Fix it first (Recommended)` / `Proceed as is` / `Abort`; it is an item 1–5 popup, so it goes to the person also under `--auto`. A `not counted (<case>)` line asks nothing and the case is named in one line: the item 11 `Git:` line reads `<n> behind origin/<b>` or `behind not counted (<case>)`. Why: 7 commits already on `origin/main` were found only after G1-B.
- **Request file (#120):** the `--request-file` option of `intake.py create` takes the request from a file in place of `--request=<line>`, for a request that quotes text the pattern deny list refuses (a request about the deny rules); L1 writes it with Write to `<data folder>/request.txt` first. The two options exclude each other: both or neither is exit 2. The file is read as UTF-8 and one trailing newline is stripped; the text then goes through the same checks as `--request` (not empty, one line, kept as it is). A missing file is exit 2 (`--request-file: no such file <path>`) and an empty file is refused as an empty request.
- **Unit-copy removal after the compare (plugin 0.36.0):** `worktree.py merge` (4.6) does the compare itself (each file against the copy's, through git) and removes the unit's copy with `git worktree remove --force` (one `--force`, so a locked copy is refused and kept, never unlocked). All equal: `removed: <path>`. A refused removal prints `kept: <path> (<cause>)` with exit 0, a difference exits 5 with the files named, and both keep the copy, tell the person in one chat line and in the "Open risks" row of the G3 report, and ask no popup. A copy of a non-git location has no branch, and a copy of a git location is detached, so no branch is deleted.
- **Worktree removal after the compare for a leftover harness worktree (#83):** after 3B Merge has moved a coder's files (the steps that stay in `dev.md` 3B Merge, for an `agent-<id>` worktree an older run left), L1 compares each moved file with its worktree copy (`cmp`, one call each). All equal: it reads the worktree's branch (`git -C <worktree> branch --show-current`), removes the worktree with `git worktree remove --force <worktree>` (a coder does not commit, so the worktree holds an uncommitted diff and the plain command refuses) and deletes the branch with `git branch -D <branch>` (it was left behind before). When that removal is refused for any reason (a lock from a background process the coder left), L1 makes one attempt per worktree and keeps that worktree and its branch (no `git branch -D`), names the path in one chat line and in the "Open risks" row of the G3 report, asks no popup and goes on with the next worktree; it runs no `git worktree unlock` and kills no process. A difference: the worktree is kept, the files that differ are named in one chat line and in the "Open risks" row of the G3 report, and no popup is asked.
- **A folder copy copies its contents (#23):** a plan step that copies a folder into the task folder copies `<folder>/.` (its contents), so a rerun does not nest the copy in the existing target (the rule is in SKILL.md "Tool choice", 4.7.1).

**Whether to commit `<task_dir>/` to git**

- On the first run in a task location that is a git repository, ask once in a popup: `Don't commit (Recommended)` / `Commit`
  - Reason for the recommendation: task records do not mix into the repository history.
- The decision is kept in `<task_dir>/.gitignore`. For do not commit it holds `*`; for commit it holds only one comment line, `# my-agent: commit`. If this file exists, the question is not asked again.
- When the chosen location is not a git repository (for example the data folder), it is not asked.

**Task records over time (v0.29)**

Task folders pile up one per task, and the records the monitor shows for a finished task must not quietly change.

- **What decays:** the main session's tokens per step come only from the session transcript (`~/.claude/projects/*/<session>.jsonl`, monitor design 5.3). Claude Code deletes transcripts after `cleanupPeriodDays` (default 30 days). Without a copy, a finished task's main session row turns into `–` and its cost drops to the subagent share. run-log keeps the rest: `cost:` snapshots, subagent tokens in `stop:` lines, and `gate-tally.md`.
- **Usage snapshot:** at the end of a task, while `.active` still names it, L1 runs `l4-tools-guards/scripts/usage-snapshot.py`. It writes `main-usage.json` in the task folder: one row per (rev, step, model) with the four usage counts, summed by the same rule the monitor uses (`lib/ma_usage.py`, shared by both). It prints `saved: <path> (<n> rows, ≈ $<usd>)`, the USD from the same price table and data-folder override as the monitor (`lib/ma_prices.py`); with no priced row the `$` part is left out, and with no row it prints `(0 rows)`. The file keeps only the four counts. The last window ends 1 second after the last run-log line.
  - On accept: the last item of the retrospective (`retro.md`). On abort: right after the `abort` line (`changes.md` "Abort").
  - If a session's transcript is missing it writes nothing (exit 3) and never replaces an existing file with a partial one. L1 states the cause in one line; the task's outcome is not undone.
  - A retrospective cut off before this item leaves no snapshot (`continue` only clears `.active`). `archive-tasks.py` takes one before moving the task while the transcript still exists, and `usage-snapshot.py --task-folder <folder>` does the same by hand (`--task-dir` is the setting on every script, not feedback).
- **The monitor reads it:** for a finished (done or stopped) task with `main-usage.json`, the monitor reads the file instead of the transcript, costs it at the current prices, and no longer watches that transcript. A running task always reads the transcript. The monitor itself still writes nothing.
- **Moving finished tasks out (`archive-tasks.py`):** the person runs `python3 l4-tools-guards/scripts/archive-tasks.py [--days N] [--dry-run]` (not L1). For each project in `projects.txt`, a task with `Status: done` or `aborted` whose last run-log line is N days old or more (default 30) moves to `<project>/<task_dir>/.archived/<task-id>/` (`-b`, `-c` when the name is taken). The task named in `.active` never moves.
  - The monitor, the menu bar app and `/my-agent status` read only `<task_dir>/*/intake.md`, so moved tasks leave them with no change on their side. `.archived/` sits inside `<task_dir>/`, so the `.gitignore` decision above covers it.
  - Nothing else reads finished task folders: `.active`, `continue` and the hooks look only at the running task, and a deliverable path is relative to the task location.
  - To bring a task back, move its folder back to `<task_dir>/`. Task IDs start with the date, so with the default 30 days a new task does not take an archived task's name; if it does (a small `--days`), rename the folder when moving it back.
- **Why this way:** a status like `archived` or a server-side filter would touch `ma_schema`, the web filter, the menu bar filter and their tests for the same result. The server cost of a long list is small (13 tasks: about 0.25 s for the first read, about 1 ms after), so no further caching is needed.

### 4.9 Asynchronous HITL [proposed]

- **Notifications (Q3 decision):** my-agent makes no notifications of its own and **leaves them to `claude-sessions`**.
  - `claude-sessions` sends macOS notifications for every session through the global `Notification` hook in `~/.claude/settings.json`. The notification types are `permission_prompt`, `elicitation_*`, `agent_needs_input` and `worker_permission_prompt`. A click goes to the matching Terminal tab.
  - If my-agent made its own notifications, the same notice would show twice.
  - G1 and G3 popups (`AskUserQuestion`) raise a `permission_prompt` Notification, so a Mac notification goes out (F34, probe 7). The decision (Q3) stands.
- **Answering from another device:** Remote Control allows answering from a phone. [unverified: `remote-control.md` not saved]
- **Receiving external events:** channels can push external events such as CI results into a running session. Not used in phase 1.

### 4.10 Example run

```text
> /my-agent "Research how to send approval notifications with Claude Code hooks and write it up as a note"
[Intake] Profile: Research · docs                    ← the Router's recommendation, confirmed in a popup; with `/my-agent --research …` it shows `(set by you)`
[Explore] found 2 related docs in the project, 3 official docs
[Scope]  ┌ popup ─────────────────────────────────┐
         │ Scope: Notification/PermissionRequest   │
         │ Deliverable: 1 note → docs/notes/       │
         │ ▸ Confirm (Recommended) ▸ Revise ▸ Abort│  ← G1-A
         └─────────────────────────────────────────┘
[Plan]   (architect) 4 sub-questions → 4 researchers in parallel → writer 1 → verifier
[Plan Review] READY FOR APPROVAL · NITPICK 2 (no SHOULD-FIX): applied by L1, no second round
         (chat) full mock-up: note outline + 1 sample paragraph, criterion numbers marked   ← not a summary
         ┌ popup: Plan approval ▸ Approve ▸ Request changes ▸ Abort ┐   ← G1-B (the hook denies delegation before approval)
[Execute] researcher ×4 (background) → writer
          ⚠ permission request: researcher-2 WebFetch(external domain) ▸ Allow once    ← G2
[Verify] Verdict: FAIL (Run: 1) 4 of 5 criteria PASS, 1 FAIL (1 quote with a broken link) → archive the verdict (archive/…-run1), then back to Execute
[Verify] Verdict: ALL PASS (Run: 2)
[Deliver] (chat) result summary · about $N (reference)
          ┌ popup: save path docs/notes/claude-code-approval-notify.md ▸ Accept ▸ Rework ▸ Abort ┐  ← G3
```
