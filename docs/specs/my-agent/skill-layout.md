# Skill layout

### Skill layout (`SKILL.md`)

my-agent is one skill. The main session that runs it becomes L1. `SKILL.md` holds the core rules and the arguments; every procedure is in a file L1 reads when its moment comes.

**Install and invocation**

- **Install:** the skill ships in the plugin, `skills/my-agent/SKILL.md`, found by the plugin's `skills/` folder scan. Nothing is installed apart from the plugin, and no link is made in `~/.claude/skills/`.
- **Invocation:** the model may start the skill by itself and the person may call `/my-agent` (full name `/my-agent:my-agent`, F18). `disable-model-invocation` is not set.
- **Description:** narrow, so that it matches only requests that need several steps: never a one-line fix, a typo, a short factual question or a request to explain code.
- **Other skills of the plugin:** `skills/monitor/` (`/my-agent:monitor`, monitor.md) and `skills/mock-up/`.
- **Not loaded with the skill:** agent definitions load because `plugin.json` lists them (agents.md, "Loading as a plugin"); `docs/` is never read automatically.

**Arguments**

| Call | What it does |
|---|---|
| `/my-agent <request>` | Starts a new task from step 1A Intake. |
| `/my-agent --general` · `--research` · `--dev` `<request>` | Starts a new task with that profile; the Router does not pick one. |
| `/my-agent --auto <request>` | Starts a new task with delegated approval on (gates.md). `--auto` may stand with one profile flag, in either order. |
| `/my-agent continue` | Resumes the task `.active` points to, from its phase (resume-and-task-location.md). |
| `/my-agent status` · `status all` | Shows the running task and the 4 most recent tasks (`all`: every task). It only reads. |
| `/my-agent define` · `plan` · `build` · `accept` | Reruns that phase. After G1-B approval, define and plan go through the in-flight revision (change-requests.md); build and accept are handled like G3 `Rework`. |

- No argument: a popup `New task (Recommended)` / `continue` / `status`.

**Profile flag**

- Only the leading words of the argument that start with `--` are flags: `--auto` and the profile flags `--general`, `--research`, `--dev` (lowercase). A leading em dash reads as `--`. A `--` word later in the request is request text.
- Valid: one profile flag, `--auto` alone, or `--auto` with one profile flag, followed by a request.
- Invalid: an unknown name, another case, two profile flags, `--auto` twice, or a flag before `continue`, `status` or a phase name. L1 shows the valid flags and asks `Let the Router pick (Recommended)` / `Abort`. `Let the Router pick` drops every flag, `--auto` included.
- Valid flags without a request: a popup asks for the request in the Other field.
- `--dev` with a task location outside a git repository: `Proceed as general (Recommended)` / `Abort`.
- `Abort` in these popups stops the call and creates nothing.
- The flag check runs before Intake item 1, also when `continue`, `status` or a phase name follows.
- No profile flag: the Router recommends a profile from the request and the person confirms it in an Intake popup (`dev` is not offered outside a git repository).
- **Models preset:** when the profile has two or more presets (agents.md), an Intake popup asks which one; the choice is the `Models:` line of `intake.md`.
- **Label:** the Intake report and the first gate popup show the profile as `(set by you)` when a profile flag leads `Request:` or the run-log has a `profile` line, else `(Router)`. The label is not stored; it is derived from these two records, so it survives compaction and `continue`.
- `Request:` in `intake.md` keeps the leading valid flags as written. Accepted effect: the task title in the monitor and in `status` starts with the flag.
- The flag popups always go to the person, also under `--auto`. Under `--auto`, L1 answers these Intake popups with the recommended choice: profile (including `--dev` outside a git repository), models preset (including the preset error popup), `.gitignore`, the Git check, and the first item-failure `Retry` / `Abort` or create-call exit-3 popup of an item. A second failure of the same item goes to the person. The task-already-running popup is answered `Cancel`: nothing is created, and the chat names the running task. What follows `Fix it first` stays with the person as that choice defines it. Delegated approval turned on by message starts after Intake and never covers Intake popups. The Codex and Antigravity agents install popup is always the person's. For each Intake answer L1 shows one chat line, `<question> → <choice> (answered by L1)`. Intake popups are recorded only when a task is created.

**Frontmatter**

```yaml
---
name: my-agent
description: Use when a request needs several steps — implementing a feature, fixing a bug, or refactoring across files; researching a topic into a note; or producing a multi-part document. Do not use for one-line fixes, typo corrections, quick factual answers, or questions about how the code works.
argument-hint: '[--auto] [--general|--research|--dev] <request> | continue | status [all] | define|plan|build|accept'
model: opus
---
```

- No `hooks:` key: the gate hooks are plugin hooks (agents.md, "Loading as a plugin"), because a hook in skill frontmatter does not run in subagents and gets no plugin setting (F9, F20, F35).
- `model:` applies only to the turn that called the skill (F13). To keep L1 on opus the person opens the session with opus; a main session on another model is reported once per task and model as `MISMATCH` (run-log.md).
- No path of the repository is hard-coded. The skill text and the hook commands name plugin files through `${CLAUDE_PLUGIN_ROOT}` (F18, F21).
- `${user_config.*}` is substituted only in the skill body, not in hook commands or rule files (F35). So the body gets the data folder and `<task_dir>` from one script call, and every rule file says `<data folder>` and `<task_dir>` (file-layout.md).
- Codex and Antigravity pass both variables literally. A Codex session is sent to `hosts.md` by the host line near the top of `SKILL.md`, an Antigravity session to `hosts-antigravity.md` by `rules/AGENTS.md`; both find the plugin folder from the layout `<plugin folder>/skills/my-agent/SKILL.md` (hosts.md).

**SKILL.md writing rules**

- **Rules, not a procedure:** skill content enters the conversation once, at the call, and is not reread. `SKILL.md` is written as rules to keep on every turn.
- **What it holds:** the question rules, the gate table, delegated approval, the level table, the `.active` rules, data and instructions, tool choice, the one-line change-request rule, the list of phase and profile files, the table of procedure files and the arguments. Nothing else.
- **Size:** `SKILL.md` stays under 15,000 characters, measured on the decoded text. After compaction only the first 5,000 tokens of a skill are attached again (about 13,000 characters), so the rules needed after compaction stand first.
- **Files L1 reads in one go:** the six procedure files, the four phase files, the three profile files, `hosts.md` and `unit-copies.md` each stay under 15,000 characters; `hosts-antigravity.md` under 11,500. `test_skill_md` and `test_antigravity` check the sizes.
- **Place by purpose:** a rule goes where L1 needs it, not where room is left. A file is not split only to fit the limit.
- **One file per Read.** L1 reads a file again after `continue` or compaction when its text is gone from context. A phase file is re-read at each phase start; a profile file only when its text is not in context.
- **No substitution in rule files:** a procedure, phase or profile file has no `${user_config.*}` slot.
- **One place per rule:** a phase file points to a core rule or to a procedure section (`gates.md "Gate reports"`) and does not repeat it.

**Procedure files**

| File (`l1-orchestration/`) | Read | Sections |
|---|---|---|
| `new-task.md` | at a new task, before Intake item 1 | Flags, Intake (step 1A, Router) |
| `resume.md` | on `continue` and `status` | status, continue |
| `recorder.md` | before the first run-log command or delegation of a session | Recorder rules, Popup label, Revision records and archive, Failure handling, Model and effort per call |
| `gates.md` | before the first gate popup of a session, when delegated approval is asked for or turns on, and before a deliverable leaves the task folder | Delegated approval details, Check before anything leaves, Gate reports, E escalation |
| `retro.md` | before the dev G3 popup; after G3 `Accept` or `Commit`, before the retrospective | Remote update, Retrospective |
| `changes.md` | on a change request, a profile change at the first gate, `Abort`, or `New task in a worktree` | In-flight revision, Abort, Task worktree |

- The table in `SKILL.md` "Procedure files" has the same rows.
- Other files L1 reads: `phases/<phase>.md` and `profiles/<profile>.md` (steps-and-profiles.md), `hosts.md` and `hosts-antigravity.md` (the host name tables), and `unit-copies.md` when a parallel group has two or more coder units (delegation.md).
- What L1 holds in context follows the call: `status` reads `SKILL.md` and `resume.md`; `continue` adds `recorder.md`; a new task reads `new-task.md` and `recorder.md` at Intake and `gates.md` before its first gate.

**Core rules SKILL.md carries**

- **Question rules:** everything is asked in a popup with 2–4 choices, the recommended one first; one popup per topic; a popup stands alone. After Intake, a non-gate popup whose answer is settled is answered by L1 and recorded `by=L1` (gates.md).
- **Tool choice:** files are read and written with the file tools. Bash is for plugin scripts, single git commands, `date`, check commands and copy commands: one command per call, absolute paths, no chaining, redirection or substitution.
- **Fewer main-session calls:** every message of the main session re-reads the whole conversation, so the number of messages is a cost. Steps that always go together are one script call (Intake create, the preparation of a gate popup, an archive, the return to Execute), and tool calls that do not need each other's result go in one message.
- **Small fixes:** an L1 fix that changes a decision the person made is asked in a popup first; after an L1 edit in an HTML file L1 runs a syntax check.

**Intake script**

- Intake is two calls of `intake.py` with the popups between them. The script asks nothing and decides nothing.
- `facts` is read-only: it prints the data folder, `<task_dir>`, the presets and, per candidate task location, the `.active`, git and `.gitignore` state. Its only side effect is the remote-tracking ref that the behind-count fetch updates (resume-and-task-location.md). L1 may rerun it.
- `create` runs once, after every popup is answered. It validates everything before the first write and then writes in a fixed order: `.gitignore`, the task folder and `.active`, `intake.md`, the project list line, the monitor start, the run-log lines.
- A refused create call writes nothing. A failure after the first write names what was written and undoes nothing; L1 then finishes the Abort procedure.
- A request file inside the data folder that the create call read is removed after a successful create; a create call that fails leaves it, and a file outside the data folder is never removed.
- `.active` exists before the first run-log line, and `intake.md` comes right after `.active`: a task with `.active` but without `intake.md` can be neither continued nor aborted.
- The create call writes the popup lines after all answers, so their run-log times are the time of the call.
- **Intake order:** the task location is worked out first and without a popup (resume-and-task-location.md). The running-task popup then comes before the other popups and covers every candidate location: the folder L1 ran in, the location the run index gives for it, and the picked location.
- **Git check at Intake:** in every profile, when the task location is a git repository. L1 asks only for a problem (uncommitted changes outside the task folder, a detached HEAD, the branch `main` or `master`, a branch behind `origin`'s default branch) with `Fix it first (Recommended)` / `Proceed as is` / `Abort`.
- **Work branch:** after `Fix it first` on `main`, `master` or a detached HEAD, `intake.py work-branch` creates `my-agent-task/<task-id>` from the current commit and switches to it. The branch and the task folder share one ID. The call records in the branch's git config that the task made the branch and which branch it came from; only a branch with that record is cleaned up at the end of the task (gates-g3.md). The person fixes every other problem.
- **`.gitignore` question:** asked only in a git repository whose task records folder is not git-ignored and has no `.gitignore` of its own. The recommended choice is not to commit the task log.
- **Stays with L1:** every popup and its answer, the Router's profile pick and the slug, the judgment of the Git check values, the host checks (hosts.md) and the Intake report.

Detail (under `plugins/my-agent/`): `skills/my-agent/SKILL.md`, `l1-orchestration/new-task.md`, `l1-orchestration/resume.md`, `l1-orchestration/recorder.md`, `l1-orchestration/gates.md`, `l1-orchestration/hosts.md`, `l4-tools-guards/scripts/intake.py`, `l4-tools-guards/scripts/data-dir.py`, `l4-tools-guards/scripts/task-branch.py`, `l4-tools-guards/scripts/pre-gate.py`, `l4-tools-guards/scripts/agent-models.py`, `tests/test_skill_md.py`
