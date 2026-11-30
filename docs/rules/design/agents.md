# Agent definitions and plugin loading

### 4.5 Agent definitions (`agents/` in the level folders)

L2: 6, L3: 4, 10 in all. The definition files sit in `l2-design-judge/agents/` (L2) and `l3-workers/agents/` (L3), are loaded as a plugin and called in place (4.5.1). The names in the table are the names used in calls.

| Level | Agent | Model | effort | tools | Other | Role |
|---|---|---|---|---|---|---|
| L2 | `my-agent:scope-reviewer` | sonnet | high | Read, Grep, Glob, Write (its own verdict file only) | | Judges `scope.md` against the request before G1-A (profiles with G1-A) |
| L2 | `my-agent:architect` | opus | high | Read, Grep, Glob, Edit, Write (its own plan file only) | | Writes the plan from the scope document and exploration results |
| L2 | `my-agent:plan-reviewer` | sonnet | high | Read, Grep, Glob, Write (its own verdict file only) | | Judges the plan |
| L2 | `my-agent:verifier` | opus | high | Read, Grep, Glob, Bash (reading and checking only), WebFetch, Write (its own verdict file only) | | Verdict against the criteria, quote checks |
| L2 | `my-agent:reviewer` | sonnet | high | Read, Grep, Glob, Bash (reading and checking only), Write (its own verdict file only) | | Quality verdict |
| L2 | `my-agent:gate-analyst` | sonnet | high | Read (`gate-tally.md` · `gate-report.md` only), Write (`gate-report.md` only) | no `maxTurns` (L2) | In the retrospective, interprets the gate decision tally and writes a tendency report |
| L3 | `my-agent:explorer` | sonnet | low | Read, Grep, Glob, Bash (reading) | `maxTurns` set | Gathers locations and facts |
| L3 | `my-agent:researcher` | sonnet | medium | Read (chiefly its own task folder), WebSearch, WebFetch, Write (`background/` before plan approval; `work/` and `background/` after it) | `maxTurns` set | One sub-question into one note with sources: a research unit in 3A (`work/`), or a confirmed `b<n>` question after G1-A (`background/`, 4.3) |
| L3 | `my-agent:writer` | sonnet | medium | Read, Grep, Write, Edit | `maxTurns` set | Writes document drafts, the prototype page and the gate reports; updates the project blueprint after G3 (4.7.5) |
| L3 | `my-agent:coder` | sonnet (opus on retry) | medium | Read, Edit, Write, Bash | `maxTurns` set; no worktree fixed in the definition | Implements one work unit |

- **Frontmatter:** every definition has `name` (the role only, no `:`), `description`, `model`, `effort`, `level` (`L2` or `L3`, matching the folder and `ma_schema.AGENTS`) and `tools`. No agent has the `Agent` tool. No definition sets `hooks`, `permissionMode`, `mcpServers` or `isolation`.
- **L2 layout:** an L2 definition states each common rule once, before its per-profile sections, which hold only what differs.
- **Naming rules:** the call name `my-agent:<name>` satisfies the `my-` prefix rule (CLAUDE.md).
- **Language:** working files and reports are English, with the headings and marker lines of the file formats kept. Text inside the deliverable follows the request's language unless the project's instructions fix one.
- **effort:** fixed in the definition. L2 is high, because a mistake in judging or design is costly to undo. The platform's order is `CLAUDE_CODE_EFFORT_LEVEL` > the call's `effort` argument > the definition > the session effort. L1 has no `effort:` and follows the session.
- **Presets:** a task may use a named preset from `agent-models.json` in the data folder.
  - Format: `{"<profile>": {"<preset>": {"<agent>": {"model": "…", "effort": "…"}}}}`. Models are opus, sonnet, haiku, fable; efforts are low, medium, high, xhigh, max. A missing key keeps the definition value. A missing, empty or `{}` file means no preset. Any unknown name rejects the whole file.
  - A call passes `model` and `effort` only for the fields where the preset differs from the definition (the `pass=` column of `agent-models.py show`), and none without a preset. The coder's retry on opus beats the preset's model.
  - The top-level `codex` section has the same nesting with Codex models (`CODEX_MODELS`); `effort` is passed as `reasoning_effort`, and a role without a model inherits the main session's.
  - After G1-B approval L1 reads the `## Models` rows of `plan.md`, not the file.
  - L1 stays on opus and has no entry.
- **Inline roles:** a preset entry `{"model": "inline"}` marks a role the main session runs itself; it takes no `effort`.
  - L1 does not start that agent: it follows the definition with the hand-off's inputs, writes the result file where the agent would, inside the role's write scope, and records an `inline:` line (4.7.2).
  - Accepted limit: an inline run has no context of its own, the definition's `tools`, `maxTurns`, `model` and `effort` do not apply, and the guards judge its calls as the main session's.
  - The shipped presets `standard`, `economy` and `max` run every role as an agent; `inline` runs the roles it names in L1.
- **`maxTurns`:** set on every L3 worker. A worker that hits it counts as "worker stopped once" (4.8).
- **Researcher notes:** an item is `- <claim> · <source URL> · "<quote>"` or `- Not found: …`; the Merge form check and the Verify quote check read these two forms.
  - A quote is word for word from a page the researcher opened, from the primary source where one exists, and a claim says no more than its quote supports.
  - Sources that disagree each get their own attributed item; the researcher picks none, and in research 3B Merge the writer keeps both as `To confirm`.
- **Check commands and time limits:**
  - Each result line of the explorer's `## Check commands` ends with the measured time (`pass (123 s)`); L1 passes it to the coder, which sets the command's time limit to at least twice it.
  - A unit's check command is an explorer command, run from the same folder and narrowed only with its own options; plan-reviewer judges any other form as a SHOULD-FIX.
  - Agents with Bash run commands in the foreground, with absolute paths and no reliance on an earlier `cd`.
- **Marks that several parts read:**
  - reviewer: each NITPICK line ends with `(new)` or `(carried)`. A finding whose fix needs a change to the plan's approach, work units or target files carries `[plan]` (4.8.1). In the code review, a test the diff deletes, skips or loosens is a BLOCKER unless the plan changes the behavior it asserts or the old assertion contradicts a completion criterion; the reviewer judges it from the diff, not from the coder's report.
  - architect: each test to add carries `(criterion <n>)` or `(exception: <case>)`. A unit that adds or renames an agent, skill or hook carries `- Plugin reload: needed (<what>)`.
  - coder: the report has a `Test first` line and may end with `Notes for later units:` and at most 10 lines (4.7.6). After a write-guard deny it reports `PARTIAL` and never retries the write another way. When a test fails it fixes the implementation: it changes an existing test only when the test is wrong or the plan changes the behavior it asserts, names each such test on a `Tests changed` line, and never deletes, skips or loosens a test to make a check pass.
  - writer: a call with `Gate report: G1-B` or `Gate report: G3` and no `Work unit:` line writes `report/G1-B.md` or `report/G3.md` (4.4).
- **Criteria only L1 can meet after G3** (the final save path, the blueprint update) are not Verify criteria: scope-reviewer and plan-reviewer flag one as a SHOULD-FIX.
- **read and write path limits:** `tools` cannot limit paths, so the plugin hook `scope-guard.py` limits them per `agent_type` (F9). It applies only to `my-agent:` agents of an active task (F18) and has `onFailure: block`.
  - L2 default: reads the task location, writes only its own result file, Bash that only reads and checks, no web.
  - L3 default: reads the task location, writes nothing.
  - Read scope of every agent except gate-analyst (4.12): also the data folder, the plugin folder, the session's scratchpad and the plan's reference files.
  - verifier and researcher may use the web.
  - researcher writes `background/` before plan approval, `work/` and `background/` after it.
  - writer writes `work/`, `prototype/`, `report/`, `report-ko.json` and the project blueprint folder (4.7.5).
  - coder writes the task location or its own copy, never `<task_dir>/`, `.git/`, `.claude/` (files there run in L1's context) or the blueprint folder.
  - gate-analyst reads only `gate-tally.md` and `gate-report.md` and writes only `gate-report.md`, so it sees the L4 tally and no source record.
  - **Bash for L2 judges:** only read and check commands pass (tests, lint, `grep`, git subcommands on the read list).
- **coder's copy:** the definition fixes no worktree and L1 passes no `isolation`. In a parallel group of 2 or more coder units each coder gets `Worktree: <copy path>` as the second prompt line, under `Work unit:` (4.6). A coder in the main tree has no `Worktree:` line.
- **Which copy is the coder's own:** the guard reads the coder's first prompt and the state file `unit-copies.json`.
  - Own copy: the unit is running and the `Worktree:` line names its copy, a linked worktree of the location's repository or of the store. The coder writes only inside it and runs only read forms of git.
  - Main tree: the prompt has no `Worktree:` line, and no unit is running or its named `Work unit:` is not running.
  - Refused: every other case (no readable prompt or no `Work unit:` first line while a unit runs, a running unit without the `Worktree:` line, a `Worktree:` line without a `Work unit:` line, another path, a copy that is missing or not running). Every write is denied; reads stay allowed.
  - A copy that merely exists never becomes a write root.
- **Which worktree is the coder's own, F19:** a harness worktree is a coder's write root only when its folder is `agent-<agent_id>` of the input; in any other worktree the coder has the main-tree rules.

Detail (under `plugins/my-agent/`): `l2-design-judge/agents/*.md`, `l3-workers/agents/*.md`, `skills/my-agent/SKILL.md`, `l1-orchestration/phases/build.md`, `l4-tools-guards/hooks/scope-guard.py`, `l4-tools-guards/scripts/agent-models.py`, `l4-tools-guards/lib/ma_models.py`, `docs/agent-models.example.json`

### 4.5.1 Loading as a plugin

**Why a plugin**

- Only a plugin can point to agent files in an arbitrary folder (F16), so the definitions stay in the level folders. No symlink is made under `~/.claude/agents/` or `~/.claude/skills/`: the skill would be loaded twice.
- The repository is a marketplace with the plugin inside it at `plugins/my-agent`, because a marketplace path cannot point outside its folder. Added by local path it is read in place (F17): the repository files are the installed copy.

**Plugin manifest (`.claude-plugin/plugin.json`)**

- `name` is `my-agent`, the same as the marketplace entry; otherwise install cannot find it.
- `version` is required by `claude plugin validate --strict` and follows the versioning rule of CLAUDE.md.
- `agents` lists the ten definition files by path. A listed file is called `my-agent:<name>` without its folder, and the default `agents/` folder is not read.
- `hooks` points to `./l4-tools-guards/hooks/hooks.json`, not the default location.
- `userConfig` declares `data_dir` (required) and `task_dir`.
- There is no `skills` key: the three skills come from the scan of `skills/` (F18): `my-agent` (`/my-agent`), `monitor` (4.7.4) and `mock-up`.

**Marketplace file (`.claude-plugin/marketplace.json` at the repository root)**

- One entry per plugin, with `name` and a `source` relative to the marketplace folder (`./plugins/<name>`).

**Plugin hooks (`l4-tools-guards/hooks/hooks.json`)**

| Event | matcher | Script | On failure |
|---|---|---|---|
| `PreToolUse` | all tools | `scope-guard.py`: per-role read and write roots (4.5, 4.12) | blocks |
| `PreToolUse` | `Agent\|collaborationspawn_agent` | `subagent-log.py call` (4.7.2) | passes |
| `PreToolUse` | `Agent\|collaborationspawn_agent\|Workflow\|Edit\|Write\|NotebookEdit\|apply_patch\|Bash` | `plan-approved-check.py`: G1-B hard gate (4.4) | blocks |
| `PreToolUse` | `Bash\|Edit\|Write\|NotebookEdit\|apply_patch` | `verdict-fresh-check.py`: verdict freshness (4.4 G3) | blocks |
| `PreToolUse` | `Bash` | `git-guard.py`: force push, hook skipping (4.4) | blocks |
| `PreToolUse` | `Bash\|Read\|Grep\|Glob\|mcp__.*` | `permission-guard.py`: the ask and deny list (4.4) | blocks |
| `PreToolUse` | `AskUserQuestion` | `g3-answer.py pre`: the G3 popup record (4.4) | passes |
| `PostToolUse` | `AskUserQuestion` | `g3-answer.py post`: its answer (4.4) | passes |
| `SubagentStart`, `SubagentStop` | `^my-agent:\|^my-agent-` | `subagent-log.py start` / `stop` (4.7.2) | passes |
| `PermissionRequest` | all tools | `permission-log.py ask`: the G2 request (4.7.2) | passes |
| `PostToolUse` | all tools | `permission-log.py answer`: the G2 grant (4.7.2) | passes |
| `SessionStart` | `startup\|resume\|clear\|compact\|fork` | `session-notice.py`: the `.active` notice (4.8.2) | passes |

- "blocks" is `onFailure: block`; a recording hook has none and never blocks.
- The hooks run in every session that has the plugin on (F18). Each one first looks at `agent_type` or `.active` and ends at once when neither applies: they act only while a task is active (4.4).
- The plan approval and verdict freshness hooks are plugin hooks because skill hooks get no plugin settings (F35); they judge only the session named in `.active` and skip calls with an `agent_id` (4.4).
- `collaborationspawn_agent` and `apply_patch` are the Codex names of the spawn and edit tools (4.14).

**What stays in settings (`~/.claude/settings.json`)**

- Only `my-agent@my-plugins` in `enabledPlugins`, written by the install command.
- No permission rules: plugin settings accept only `agent` and `subagentStatusLine`, and user-settings rules would act in every session, so `permission-guard.py` applies the list during a task (4.4, 4.12).
- An edit of this file needs the person's approval and a backup first.

**Install (once, with user approval)**

- Validate the repository and the plugin folder with `claude plugin validate --strict`, add the marketplace, then install `my-agent@my-plugins`.
- After install, an edit takes effect at the next session start or on `/reload-plugins` (F17); no reinstall.
- `claude --plugin-dir` is for tests before install only (4.13), so the same name is not loaded twice.

**What is lost and how it is handled**

- Plugin agents ignore `hooks`, `permissionMode` and `mcpServers` in their definitions (F16). A per-agent hook goes in the plugin hooks with the matcher `^my-agent:<name>$`.
- Cloud sessions do not load plugins enabled only in user settings: my-agent covers local runs only.
- **Load failures pass silently:** an agent file with unreadable frontmatter is loaded with every field ignored (no tool limits, model or `maxTurns`), and a wrong `hooks` path registers no hook at all.
  - So `claude plugin validate --strict` runs in the plugin folder after every change to an agent definition, `hooks.json` or the manifest, and `tools/claude-skill-check.py` checks that a fresh session lists the three skills (4.13).
  - Load errors show in the **Errors** tab of `/plugin`, not in `/hooks` (4.11).

Detail (under `plugins/my-agent/`): `.claude-plugin/plugin.json`, `l4-tools-guards/hooks/hooks.json`, `l4-tools-guards/hooks/*.py`; at the repository root: `.claude-plugin/marketplace.json`, `README.md`, `tools/claude-skill-check.py`
