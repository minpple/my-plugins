# Delegation

### Choosing a delegation method

| Situation | Method | Reason |
|---|---|---|
| 1~4 tasks, and the next action depends on seeing the results | **subagents** | The main session judges every turn. |
| 5 or more tasks of the same shape, independent of each other | **workflow** (inside one Execute step) | Intermediate results stay in script variables and do not pile up in the main context (F4). |
| Agents must debate and rebut each other | (agent teams: not used) | F6 |
| A parallel group with 2 or more coder units that touch different files | parallel coders, each in its own unit copy (`worktree.py`) | Units never write into each other's files. Every profile, in a git repository and in a folder that is not one. Units that overlap run in order. |
| A single coder unit, a unit with a kept copy, an inline coder role, a group the tool answers with `sequential:` (exit 3), a host without unit copies | coder in the main tree, one unit at a time | Where no copy can be made, or the guard cannot tell the unit, the unit runs alone. |

The architect arranges the groups in the plan and plan-reviewer checks them.

- **Parallel coders in unit copies:** `worktree.py` makes one detached copy of the task location per coder unit at `<location>/.claude/worktrees/my-agent-<task-id>-<unit>`.
  - A copy is made from a snapshot that holds the uncommitted changes, one snapshot per group. No `isolation` argument is passed.
  - Git location: the snapshot is a commit no ref names. No branch is made, and HEAD, the index and the history stay as they are. The location must be the repository's top folder.
  - Non-git location: the copies come from a bare repository, the store `<task folder>/copy-store`, reused by every group. No `.git` and no `.gitignore` is created in the location.
  - The records folder is never part of a snapshot.
  - Calls: `create`, `merge`, `keep`, `remove`, `list`, `cleanup`. Exit codes: 0 done, 1 not done, 2 bad arguments, 3 sequential, 4 `conflict`, 5 `differs`.
  - Not used: an inline coder role, Codex and Antigravity run the coder units of a group one at a time in the main tree (hosts.md).
- **State file:** `<task folder>/unit-copies.json`, written only by `worktree.py`: `{"running": [...], "created": [...]}`.
  - `running` holds the units whose copy has not gone through `merge`, `keep` or `remove`; scope-guard reads it (agents.md, "Which copy is the coder's own"). A missing file means no unit runs.
  - `created` holds the paths my-agent made in the location, so `cleanup` removes only those.
  - The coder cannot write it: the records folder is outside its copy.
- **Exit 3 fallbacks:** `create` answers `sequential: <reason>` and leaves no copy; the group's coder units then run one at a time in the main tree, with one chat line and no popup.
  - Causes: Windows, no git program, a location that is not the repository top, a nested repository or submodule, a file list over 100,000,000 bytes or 20,000 files, and a session guard that could not be added.
- **Session guard before the first copy:** in every profile, every `create` runs `cd-guard.py` after the checks and before any copy. `cleanup` runs its removal on every path that ends the task.
- **Merge:** per unit, in plan order, in 3A right after the group finishes and before the next group's `create`, so the next copies hold its result. A group run in a workflow is merged after the workflow returns and its result checks pass.
  - The unit's diff is saved as `<task folder>/work/<unit>.patch`.
  - Any path of the diff that changed in the main tree since the snapshot is a conflict, also when the two changes are in different parts of the file.
  - The patch is applied all or nothing, and each file is then compared with the copy's.
  - A file the ignore rules exclude is not merged and is named in an `ignored:` line.

  | Result | Applied | Copy | Next |
  |---|---|---|---|
  | exit 0, `removed:` | yes | removed | next unit |
  | exit 0 with `kept:`, or exit 5 | yes | kept | next unit, no rerun; one chat line and the G3 "Open risks" row |
  | exit 4 | no | kept | small conflict: L1 resolves it; larger: the unit reruns alone in the main tree; the same code changed differently: E (failure-handling.md) |
  | exit 1 | no | kept | the unit reruns alone in the main tree after the group's other merges; no popup, no E |
  | exit 2 | no | unchanged | L1 corrects the command and runs `merge` again |
  | `keep` (a unit given up at E, or a stale copy) | no | kept | a rerun runs alone in the main tree; one chat line and the "Open risks" row |

- **Kept copies and the sweep:** a unit with a kept copy reruns alone in the main tree with no `Worktree:` line, and the copy stays.
  - A copy can stay in `running` after its group stopped without a merge. Before a group's coder units are first handed out (never before a retry), L1 applies the approved `## Existing work` rows that name a running copy, then runs `keep` for each running copy left and names them in one chat line.
  - Reason: a main-tree coder is refused every write while its own unit is `running` (agents.md).
- **Cleanup:** `cleanup` deletes the store and the folders my-agent created only when no copy of the task is left; otherwise it keeps the copy and the store and prints both paths. It deletes nothing my-agent did not create.
- **Earlier harness worktrees (F19):** a leftover `agent-<id>` worktree is found at resume and gets the `Merge` / `Redo` / `Discard` popup (resume-and-task-location.md).
- **Session folder check:** the session's folder can move while Execute runs, and L1 cannot move it back; agents without a `Worktree:` line inherit it.
  - In the dev profile, before every hand-out and at the start of 3B Merge, L1 compares the session's repository top with the task location.
  - When they differ, L1 hands nothing out and asks the person, also under delegated approval: `I moved the session back (Recommended)` / `Abort`. It checks again after the answer.
- **Session folder guard:** `cd-guard.py` adds the deny rule `Cd(/<resolved location>/.claude/worktrees/**)` to `permissions.deny` of `<location>/.claude/settings.local.json`, so no move of the session into a folder under `.claude/worktrees` is accepted.
  - It runs at the start of Execute in the dev profile, and before the first copy in every profile.
  - The rule lives as long as the task (gates-guards.md): the task folder's `cd-guard.json` records it, and the removal takes out only the exact recorded rule.
  - A rule already in the file is taken over and removed with the task. Accepted limit: a person's own identical rule is not kept, and of two tasks sharing the file the first to end removes it.
  - The script keeps everything else in the file and leaves a file it cannot read untouched. L1 shows its `added`, `taken over`, `present` or `not added` line in the chat, because the file is the person's settings.
  - The rule covers only moves of the session; a coder starts inside its copy, and reads and writes are not touched.
  - Claude Code may warn at startup that the rule matches no tool; the rule still works.
  - Known gaps: only a typed `/cd` is known to be refused, not a host's move request, and a settings file created in this session may be read only from the next one. So the session folder check stays as the second line of defence.
- **The person's task worktree:** the Intake choice `New task in a worktree` (git locations only) runs `task-branch.py worktree`, which makes `<location>/.claude/worktrees/task-<task-id>` on the branch `my-agent-task/<task-id>` and records it in the repository's git config.
  - The person opens a new session there and sends the request again; no `.active`, task folder or run-log line is created before that.
  - At the end of the task `task-branch.py cleanup` removes the worktree and its branch when it can (gates-g3.md).
  - A worktree on a `my-agent-task/` branch is never offered as a leftover coder worktree (resume-and-task-location.md).
- **Task log copy back:** the task folder of a task worktree lives only in that worktree, so `task-log-copy.py` copies it to the same relative place in the main checkout as the last item of the retrospective. A failed copy removes what that run created in the main checkout and names any part it could not remove.
  - It acts only in a linked worktree on a `my-agent-task/*` branch, never overwrites an existing target and deletes nothing it did not create.
  - A failed copy never undoes the Accept or the Commit. The worktree is removed only when the copy is in the main checkout.
- **Workflow size:** one workflow has at most 9 `agent()` calls, the count of the plan approved at G1-B; more are split over several runs.
  - Parallel subagents without a workflow stay at 4 or fewer at a time.
  - The settings value `workflowSizeGuideline` is advice, not a cap, so settings are not changed.
- **Protection conditions for workflow agents:** every `agent()` names a plugin agent with `agentType: 'my-agent:<name>'` (F29), so scope-guard, the definition's tool limits and run-log recording apply. A script with any `agent()` call that does not name one is not run (security.md).
  - A coder unit run in a workflow gets its `Worktree:` line and the notes file path like any coder call (blueprint-and-coder-notes.md, "Coder notes").

Detail (under `plugins/my-agent/`): `l1-orchestration/unit-copies.md`, `l1-orchestration/phases/build.md`, `l1-orchestration/resume.md`, `l1-orchestration/changes.md`, `l1-orchestration/retro.md`, `l4-tools-guards/scripts/worktree.py`, `l4-tools-guards/scripts/cd-guard.py`, `l4-tools-guards/scripts/task-branch.py`, `l4-tools-guards/scripts/task-log-copy.py`, `l4-tools-guards/hooks/scope-guard.py`
