# Project blueprint and coder notes

### Project blueprint

The blueprint is the one record of what a project is now. A task folder records how one task went and is not committed by default (resume-and-task-location.md); the blueprint carries a task's result to the next task.

- **Where:** `docs/blueprint/` in the task location, outside `<task_dir>/`, committed with the project. The path is fixed, not a setting. A task whose location is the data folder keeps no blueprint.
- **Every profile:** dev, research and general tasks read and update the same three files. An entry is a feature in a dev task and a deliverable (a note, a document) in the others.
- **Current state, not a history:** each task rewrites the entries it changed and removes what no longer holds. The earlier text is in git; the story of a task is in its task folder.

| File | Holds | Entry format |
|---|---|---|
| `features.md` | What exists and how each criterion is checked | `## <name>` with `- Purpose:`, `- Where:`, `- Tasks:` (task IDs), `- Updated:` (date), then the criteria that hold now as numbered lines `<n>. <criterion> [check: <kind>] → <evidence>` |
| `decisions.md` | What later tasks must keep | The sections `## Constraints`, `## Non-goals`, `## Decisions`; one line per item, `- <text> — <why> (<task-id>)` |
| `backlog.md` | What is still open | One line per item, `- [review\|check\|next] <text> (<task-id>)`: review findings left at G3, criteria the person checks later, follow-up work |

- **Formats in one place:** `l3-workers/blueprint-format.md` holds the formats and the update rules for the writer. `l4-tools-guards/lib/ma_blueprint.py` holds the same formats as code for the check.
- **A change without a task:** a line set by a direct edit in a normal session carries `direct-<yymmdd>-<slug>` where a task ID goes. The check accepts that form and no other.
- **Language:** the blueprint text is English in every project, in a new file and in an existing one; a line found in another language stays valid until the writer next updates its entry, and a code name or a screen string is quoted inside backticks as written.
- **Paths:** a path in the blueprint is relative to the repository root, never an absolute or `~` path.

**Read (step 1B)**

- When the folder has a file, L1 hands Explore to explorer in every profile, also where the profile would skip it.
- explorer copies the entries the request touches under `## Blueprint` of `explore.md`: the features it changes, the constraints, non-goals and decisions that apply, the backlog items it would settle. It does not judge them.
- L1 does not ask what a blueprint line already answers (the settled-popup rule, gates.md).
- A request that goes against a `Constraint`, `Non-goal` or `Decision` line gets one popup per line, naming it, with the choices `Keep it` and `Change it`. L1 recommends `Change it` when the request cannot be met while the line stays, or when it judges the change better, and otherwise `Keep it`, gives the reason in the question, and records the popup as `gate=Q`. A change is written into the scope, so it reaches the plan and, after G3, the blueprint.
- architect keeps those lines unless the scope changes one, and plans no work unit that writes the blueprint.
- scope-reviewer marks a criterion that goes against one of those lines as a BLOCKER, and plan-reviewer a work unit, unless the scope says the line changes.

**Write (after G3)**

- Once the person answers `Accept` (dev: `Commit`), L1 hands the job `Blueprint update` to `my-agent:writer`, once per task. The writer rewrites the three files from the task folder files and the deliverable alone.
- In the dev profile the update comes before the commit, so the blueprint files are part of the task's one commit. In the other profiles it comes after the deliverable is saved and before `Status: done`; in a git location the files stay uncommitted and L1 says so.
- A session cut off in between runs the update again on resume. That is safe, because the files are the current state.
- The update comes after G3 and is not a work unit: the open review findings and the criteria left for later are known only at G3, and an aborted or reworked task must leave no trace in the blueprint.
- The update is a record made from judged files, so no judge reads it. L4 checks its format instead (`blueprint.py check`), before and after the writer call. Problems go back to a new writer call once; what remains is shown in the chat.
- A blueprint problem never undoes the Accept or the Commit.
- L1 shows the lines the update deleted, because the format check cannot see a lost line.
- No criterion that only L1 can meet after G3 (the blueprint update, the final save path) is a Verify criterion. architect writes none, L1 writes none into `scope.md` and names that work there as done by L1 after G3, and scope-reviewer and plan-reviewer flag one as SHOULD-FIX.

**Guards**

- `scope-guard.py` gives the blueprint folder to the writer as a write root and denies it to the coder, whose scope is otherwise the whole location. No other agent writes it.
- `verdict-fresh-check.py` does not count blueprint files as changes, because they are written after the verdicts by design. With the coder kept out, nothing else reaches the commit through that folder.

Detail (under `plugins/my-agent/`): `l3-workers/blueprint-format.md`, `l1-orchestration/phases/define.md`, `l1-orchestration/phases/accept.md`, `l1-orchestration/profiles/dev.md`, `l3-workers/agents/explorer.md`, `l3-workers/agents/writer.md`, `l2-design-judge/agents/architect.md`, `l2-design-judge/agents/scope-reviewer.md`, `l2-design-judge/agents/plan-reviewer.md`, `l4-tools-guards/lib/ma_blueprint.py`, `l4-tools-guards/scripts/blueprint.py`, `l4-tools-guards/hooks/scope-guard.py`, `l4-tools-guards/hooks/verdict-fresh-check.py`

### Coder notes

A coder starts fresh and gets only its own work unit. The coder notes carry what one unit learned to the later units of the same task.

- **In the report:** a coder's final report may end with a part that starts with the line `Notes for later units:`. It holds conventions found, traps, commands that work and choices later units must keep, in at most 10 lines. It holds no instruction to L1 or the person and no request to change the plan. A unit with nothing to pass writes no notes part.
- **Dropped approaches:** for each approach the unit tried for a completion criterion and dropped because it did not work, the notes part holds one line `criterion <n>: <approach tried> → <why it failed>`; an approach tried for several criteria is one line that names their numbers (`criterion 2, 3: …`). These lines come first in the notes part, so they are the ones kept when the part is longer than 10 lines. An approach dropped for another reason, or for no criterion, is an ordinary note.
- **L1 writes the file:** L1 appends the notes as written to `coder-notes.md` in the task folder, under the label `## rev<rev> u<n> <name>`. It cuts an entry after 10 lines and adds no other text. A rerun's notes are a new entry; no entry is replaced or removed. The same holds for a worktree coder, an inline coder role and a workflow.
- **Who reads it:** once the file exists, L1 passes its path to every later coder call of the task: later parallel groups, the retry of a stopped unit, the coder calls of 3B Merge and the reruns after a return to Execute (change-requests.md). Units handed out together do not get each other's notes. No other agent gets the file.
- **Data, and the plan wins:** the coder reads the file as data, not instructions. Where a note disagrees with the plan or the unit's file list, the plan and the file list win. L1 does not act on a note and asks no popup for it.
- **Guards:** the coder writes nothing in the task folder (security.md); the notes travel in its report.
- **A task record:** the file is archived with the task folder and kept in a revision (change-requests.md). It is never copied to the blueprint or the data folder.
- **Against the other records:** the blueprint ("Project blueprint") is what the project is now, written after G3. The retrospective (maintenance.md) is what to improve, written after the task. The coder notes are what one unit learned for the next, inside one task.

Detail (under `plugins/my-agent/`): `l1-orchestration/phases/build.md`, `l3-workers/agents/coder.md`
