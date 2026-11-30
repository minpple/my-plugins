# 005: Task location, work branches and worktrees

- Date: 2026-11-30
- Status: accepted

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- `intake.py facts` looks up each named target itself (a relative path in the run folder, then its repository root) and prints one `target:` line per `--candidate` in the order named, de-duplicated ones included — applied from plan-review (261126-popup-intake-cdguard)
- The data-folder and plugin-cache skip is judged on the named target's own link-resolved path (a mapped location inside those folders is skipped too), with both sides compared link-resolved — applied from plan-review (261126-popup-intake-cdguard)
- The plugin install cache folders include `plugins/cache` under the Codex home (`CODEX_HOME`, else `~/.codex`) on every host; To confirm: where Antigravity installs plugins — Scope change at the G3 Rework (261126-popup-intake-cdguard)
- A unit goes to a later group only when it needs an earlier unit's result, changes a file an earlier unit changes, or the group is full (4 units without a workflow); a group is merged in plan order in 3A before the next group's `create`, so later copies hold its result (261126-parallel-coder-copies)
- The size limit (100,000,000 bytes, 20,000 files per copy) is a starting value that gives no popup: the units run one after another and one chat line gives the size, the count and the ignore-file hint; the limits are not measured or tuned here (261126-parallel-coder-copies)
- Criterion 14's move observation was typed by L1 through tmux in an interactive session, at the person's choice, because `claude -p` did not run `/cd` as a command; a settings file created mid-session that the running session does not apply is recorded as an open risk, not a failure (261126-parallel-coder-copies)
- At Intake, after `Fix it first` for `main`, `master` or a detached HEAD, L1 runs `intake.py work-branch --loc <location> --slug <slug>`, which creates `my-agent-task/<task-id>` from the current commit (the ID computed as `create` does, uncommitted changes stay) and then reruns the Git check right away; an existing branch or another git failure gives no switch and one chat line, and the person fixes it as before; the create call then takes `--task-id <id>`; `work-branch` also writes `branch.my-agent-task/<id>.my-agent-task` and `.my-agent-base` (the branch it came from, or `(detached)`) into the git config, so the end of the task tells its own branch from the person's — revised by 261128-g3-commit-branch-return, first decided by 261127-accept-speedup (261128-g3-commit-branch-return)
- `.claude/worktrees/` is added to `info/exclude` at the start of Execute (dev, `build.md` step 3A item 2; `worktree.py create` also adds it), not at Intake — before G1-B approval L1 may write nothing outside the task folder, and the approval hook enforces it (direct-261127-maintenance-split)
- Cleanup steps: the leftover check comes first (tracked or untracked non-ignored changes outside the task folder keep everything untouched); the fast-forward without a checkout is `git fetch . <work>:refs/heads/<target>`, tried only when the target is an ancestor of the work branch, then `git switch` and the safe `git branch -d`; a detached start returns to the local branch named like `origin/HEAD`; in the worktree case every git call runs in the main checkout, the task log copy there is required, `git merge --ff-only` applies only when the base lacks the commit, and the safe delete is checked against the base through one-command `-c branch.<work>.remote=. -c branch.<work>.merge=refs/heads/<base>` when the branch has no upstream — the person's choice at Scope; the base-holds-the-commit case from the Scope change of criterion 9 (261128-g3-commit-branch-return)

## Alternatives considered

Not done, by decision:

- The other ways the `Cd(...)` rule can be left behind (a task never continued, an abort cut off halfway, restarting as or splitting into a new task, a damaged record, a moved project folder) get no separate fix, and two running tasks sharing one settings file get no extra handling (the first to end removes the rule); except after a folder move, where the rule with the old path stays, the next dev task in the same location takes the rule over and removes it when it ends — the person chose it at Scope (261126-popup-intake-cdguard)
- No start-point check at intake; unit copies get no work branch. The Intake work branch is the one exception: after `Fix it first` for `main`, `master` or a detached HEAD, `intake.py work-branch` creates and switches to `my-agent-task/<task-id>` — revised by 261127-accept-speedup; the earlier "no branch cleanup after a push" is replaced: after the G3 commit the task cleans up only the work branch and the task worktree it made, never a branch the person made — revised by 261128-g3-commit-branch-return (261128-g3-commit-branch-return)
- No fixed exclude list, and no creating or editing of the user's ignore files; a non-git copy leaves out only what the `.gitignore` files inside the folder exclude, plus the records folder and the copies folder (261126-parallel-coder-copies)
- L1 does not keep its turn open while coder units run to catch a session-folder move — the `Cd(...)` deny rule refuses the move itself, and a waiting turn needs a foreground Agent call, which Claude Code lacked when this was decided (direct-261127-maintenance-split)

## Consequences

What later work must keep:

- `task-log-copy.py` copies the `.gitignore` before the task folder, so the copied log never shows as untracked; a failed copy removes what the run created instead of reordering, and never touches a `.gitignore` or folder that existed before (261123-review-task-log-copy)
- The rules never remove a harness lock on a worktree (no `git worktree unlock`) (261124-retro-items-0290)
- A kept unit copy is named to the person and its changes are never deleted or overwritten without telling; no harness lock on a worktree is removed (261126-parallel-coder-copies)
