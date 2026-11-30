# Host layers

### 4.14 Host layer (Codex)

The rules (`SKILL.md`, the phase, profile and procedure files, the agent definitions) are written once, with Claude Code names. Codex runs the same rules through a thin host layer; no rule file has a Codex branch. The layer has three parts.

| Part | What it does |
|---|---|
| `l1-orchestration/hosts.md` | The name table: each Claude Code name in the shared text with the Codex name beside it, or `not available in Codex`. One line of `SKILL.md`, before `## Core rules`, sends a Codex session to it before the first question or command. It also holds the Codex-only steps of Intake and the rule for waiting on a popup. |
| `l4-tools-guards/lib/ma_host.py` | The one code adapter. The gate hooks (`scope-guard.py`, `plan-approved-check.py`, `verdict-fresh-check.py`, `git-guard.py`, `permission-guard.py`) call it only at input and output: it turns host input into the Claude-shaped input they judge and writes the decision in the host's form. The decision logic is the same on every host. Input it cannot read raises, so the hook fails closed; on Antigravity, with no active task the session owns, `permission-guard.py` passes it through. |
| Generated files | `l4-tools-guards/scripts/build-codex.py --write` writes `.codex-plugin/plugin.json` (from `.claude-plugin/plugin.json`, so the version is the same) and `codex/agents/my-agent-<role>.toml` for the ten agents. `--check` fails when one differs. The Codex marketplace file is `.agents/plugins/marketplace.json`. |

**Host differences** (the Codex names are in `l1-orchestration/hosts.md`)

| Subject | Claude Code | Codex |
|---|---|---|
| Question to the person | `AskUserQuestion` popup | `request_user_input` with the choices; L1 writes the `ask`/`answer` lines. The tool runs in Plan mode, and in Default mode only when the feature `default_mode_request_user_input` is on. When it is unavailable L1 names the feature, asks nothing in chat text and stops; at Intake nothing is created. An unanswered popup is asked again until the person answers. |
| Subagent start | `Agent` with `subagent_type` `my-agent:<role>` | `collaborationspawn_agent` with `agent_type` `my-agent-<role>`. No `isolation` and no `run_in_background` field. |
| Agent definitions | loaded from the plugin | loaded only from `<codex home>/agents/`. `build-codex.py --install-agents` copies the ten files there with a version comment and never overwrites a file without that comment. Intake checks them (`--check-agents`) and asks `Install (Recommended)` / `Skip`; L1 never answers that popup. New agents show in a new session. |
| `tools`, `maxTurns` of a definition | honored | not available: the installed files carry neither, so the role checks of scope-guard are what limits an agent. |
| Model and effort | call arguments from the task preset (4.5) | `model` and `reasoning_effort` on the spawn, from the `codex` section of `agent-models.json`; a role without a model value inherits the main session's model. |
| File tools | `Read`, `Grep`, `Glob`, `Edit`, `Write` | Reading goes through `Bash`, one rule file per command. A change is one `apply_patch` call; the adapter turns it into one `Write` or `Edit` per target path, and the call is denied if any path is. |
| Web | `WebFetch`, `WebSearch` | not available: L1 writes no Background research questions and the architect writes `To confirm`. |
| Agent identity on tool calls | `agent_id` and `agent_type` on a subagent's call | the same two fields, on every subagent call and on none of the main session's. |
| Unit copies and parallel work | `worktree.py` copies for parallel coder units (4.6); background starts; `Workflow` | none of the three. The coder units of one parallel group run one at a time in the main tree. Subagents started together overlap, so the verifier and the reviewer start in one turn. |
| G2 | the permission dialog | Codex ignores a hook `ask`, so a gate hook's ask stops the call. L1 asks in its own popup (`Allow once` / `Deny`, never answered by L1) and records the answer; the same call, retried unchanged, then passes once (4.7.2 "Codex G2 lines"). |
| Permission guard and the G3 commit | the `ask` and `deny` list is applied, and the one commit after the person's G3 answer is allowed (4.4) | `permission-guard.py` applies the list: an ask stops the call as in the G2 row, a deny is a deny, and a subagent's ask is a deny (see the guards design). `g3-answer.py` does nothing, so there is no commit exception and the first commit after the G3 answer is asked like any other. `task-branch.py` cleanup is the same. |
| Skill text variables | `${CLAUDE_PLUGIN_ROOT}` and `${user_config.*}` expanded | passed literally. `session-notice.py` prints one line at session start, `my-agent on Codex: plugin folder …, data folder …, task folder …`, and L1 reads the variables as those folders. Without the line: the plugin folder is two levels above the folder of `SKILL.md`, and the data and task folders come from `$MA_DATA_DIR` and `$MA_TASK_DIR` or the defaults. Plugin options are not passed. |
| Session id | `$CLAUDE_CODE_SESSION_ID` | `$CODEX_THREAD_ID` |
| Usage and cost | transcripts under the Claude projects folder | the Codex session record; a model id without a price is shown as not priced. |
| Skills | `/my-agent`, `/my-agent:monitor` | the skills `my-agent:my-agent` and `my-agent:monitor`, listed from `skills/<name>/SKILL.md`. Codex drops symlinks from its install copy, so a skill is never a link. |

**Codex G2 grants.** A grant keeps one share per asking hook, with no time limit. A share a hook did not use on the retry stays open and can release a later call with the same tool and key; this is accepted. For `apply_patch` the key covers the patch's paths only, so the next patch to the same paths counts as the same call.

**Hook trust.** A Codex hook runs only after the person trusts it in the Codex TUI; Codex has no command for it. A changed hook file makes the trust stale and stops every hook of the plugin until it is trusted again. Intake's hook-health check names the gate hooks that did not run. The session line shows only after the hooks are trusted.

**Codex limitations**

- An inline role (4.5) runs in the main session and has neither the tool limits nor the role checks.
- Until the ten agents are installed and a new session has started, Codex refuses `my-agent-<role>` as an unknown agent type. Subagents then run without my-agent roles, so the start and stop records and the role checks do not apply.
- A gate hook that must stop a call exits 2: Codex honors a deny on `apply_patch` only that way and does not block on a hook that fails another way. Codex fails open on malformed hook output, so the scripts print none.
- The rules version in `intake.md` is always `none`, because Codex's install copy is not a git repository. The rules-changed check of `continue` therefore finds nothing.
- The Intake create call writes `.active` before its first run-log line, and `run-log.py` refuses a call without `.active`, so the model cannot run the two out of order.
- my-agent never turns the question-popup feature on. A Default-mode session without it cannot run a task.
- The spawn `task_name` allows only `[a-z0-9_]`. A colon in an agent name is not verified, so the Codex names use a hyphen.
- The same limits are rows of `tools/codex-probe/capabilities.json`.

Detail (under `plugins/my-agent/`): `l1-orchestration/hosts.md`, `l4-tools-guards/lib/ma_host.py`, `l4-tools-guards/lib/ma_g2.py`, `l4-tools-guards/scripts/build-codex.py`, `l4-tools-guards/hooks/session-notice.py`, `l4-tools-guards/hooks/permission-log.py`, `l4-tools-guards/scripts/intake.py`

### 4.15 Host layer (Antigravity)

Antigravity (`agy`) is the third host, with the same three parts as Codex (4.14). The shared rule text has no Antigravity branch and no Antigravity line, and what Claude Code and Codex read is unchanged.

**How far it is checked:** `agy plugin validate --strict` passes on the plugin, and `tests/test_antigravity.py` runs the build, the adapter and each hook on Antigravity-shaped input. No task has run in Antigravity from Intake to G3. What Antigravity sends to a hook and does with a hook's answer is what the code is written for, not something observed in a session; "Not verified" lists what the gates depend on.

| Part | What it does |
|---|---|
| `l1-orchestration/hosts-antigravity.md` | The name table for Antigravity, the Intake step that checks the installed agents, and the Antigravity session rules. `SKILL.md` is not changed for it: `rules/AGENTS.md`, a rule file only Antigravity loads, and the session line of `session-notice.py` send the main session to the table before the first question or command. The file stays under the size limit of a file L1 reads in one go (4.7.1). |
| `l4-tools-guards/lib/ma_host.py` | The same adapter. It recognises Antigravity input by its camelCase fields, copies them to the names the hooks read and maps each Antigravity tool to the Claude tool the hooks judge. A gate hook's answer is one JSON object with exit 0: `allow`, `deny` with a reason, or `force_ask` for an ask. A tool call it cannot read raises, and the gate hook then exits 2. |
| Generated files | `l4-tools-guards/scripts/build-antigravity.py --write` writes `.antigravity-plugin/plugin.json` (same version), `hooks.json` at the plugin root (from the `ANTIGRAVITY_HOOKS` table of the script), `rules/AGENTS.md` and `antigravity/agents/my-agent-<role>.md` for the ten agents. `--check` fails when one differs. |

**Host differences** (the Antigravity names are in `l1-orchestration/hosts-antigravity.md`)

| Subject | Claude Code | Antigravity |
|---|---|---|
| Question to the person | `AskUserQuestion` popup | `ask_question` with the choices; L1 writes the `ask`/`answer` lines. |
| Subagent start | `Agent` with `subagent_type` `my-agent:<role>` | `invoke_subagent` with `TypeName` `my-agent-<role>`. It always runs in the background and the session is resumed when the subagent replies; L1 waits without polling. The verifier and the reviewer start in one turn. |
| Agent definitions | loaded from the plugin | loaded from `<agy home>/agents/`, not from a root `agents/` folder, which Claude Code would load a second time. `build-antigravity.py --install-agents` copies the ten files there with a version comment and leaves a file without that comment alone. Intake checks them (`--check-agents`) and asks `Install (Recommended)` / `Skip`; L1 never answers that popup. New agents show in a new session. |
| Generated agent file | the definition file as written | frontmatter `name`, `description`, `subagent: true` and the mapped `tools`, then the body verbatim. `model` is left out so the `Model` call argument takes effect. A role whose tools include `Grep` or `Glob` gets a short search-scope note. |
| Model and effort | call arguments from the task preset (4.5) | the `antigravity` section of `agent-models.json`: `Model` is `inherit`, `pro`, `flash` or `flash_lite`, or the role runs inline. There is no effort argument. Without `Model` the session model is inherited. |
| Unit copies | `worktree.py` copies for parallel coder units (4.6) | none: every role gets `Workspace: "inherit"` and the coder units of one parallel group run one at a time in the main tree. |
| G2 | the permission dialog | a gate hook's ask (`plan-approved-check.py`, `verdict-fresh-check.py`, `git-guard.py`, `permission-guard.py`) is `force_ask`: Antigravity asks the person once for that call. There is no my-agent G2 popup and no grant. |
| Permission guard and the G3 commit | the list is applied, and the one commit after the person's G3 answer is allowed (4.4) | the generated `hooks.json` registers `permission-guard.py` for every tool (`*`) and not `g3-answer.py`: an ask is `force_ask`, a deny is `deny`, and a subagent's ask is a deny. There is no commit exception. `task-branch.py` cleanup is the same. |
| Hooks registered | all of `l4-tools-guards/hooks/hooks.json` | `PreToolUse` (scope-guard, the subagent `call:` record, the plan approval hook, the verdict freshness hook, the git guard, the permission guard), `PostToolUse` (`permission-log.py answer`) and `SessionStart` (`session-notice.py`). The commands are relative paths, run with the plugin folder as the working directory. |
| Skill text variables | expanded | passed literally. `session-notice.py` returns one system message at session start, `my-agent on Antigravity: plugin folder …, data folder …, task folder …, session <id>`. Hooks get the plugin folder as `$PLUGIN_ROOT`. |
| Session id | `$CLAUDE_CODE_SESSION_ID` | `$ANTIGRAVITY_CONVERSATION_ID` (`conversationId` in hook input) |
| Scratchpad | the session's scratchpad under `/tmp/claude-<uid>/` | `<artifactDirectoryPath>/scratch` of the hook input, and `my-agent-antigravity/` in the OS temp folder. |

**Limitations**

- There is no `SubagentStart`, `SubagentStop` or `PermissionRequest` event. A task has `call:` lines but no `start:`, no `stop:` and no G2 `ask:` line, so whatever reads those lines (4.7.2, 4.7.4, 4.11) finds none.
- Usage and cost are not read: there is no reader for Antigravity session records.
- `maxTurns` is not available in an agent file.
- `WebFetch` in an agent's `tools` becomes `search_web`, so the researcher's rule that a quote comes from a page it opened (4.5) and the verifier's quote check rest on what `search_web` returns.
- `grep_search` and `find_by_name` are not available in `agy` CLI sessions. A role without a shell tool gets none added; its search-scope note tells it to read the files that `explore.md` and `plan.md` name. The explorer searches through its shell tool.
- The terminal sandbox allows only the workspace and `/tmp`, so a command on the data folder fails once unless the session adds the folder (`agy --add-dir`, or the filesystem allowlist).
- A Gemini model id of the main session is never reported as a model mismatch.

**Not verified**

- That the hook input of a call made inside a subagent carries the subagent's type. Scope-guard passes any input that names no `my-agent-<role>`, so the read and write limits of a role (4.5) depend on it.
- That the owner test of the git guard (4.4) holds for a subagent's call. If a subagent's input carries another `conversationId` than the main session's, its Bash calls get no verdict.
- That Antigravity honors `deny` and `force_ask` as written, and what it does with a hook that exits 2 or prints nothing.
- That the session-start message reaches the model before its first action, and that `rules/AGENTS.md` is loaded in every session of the plugin.
- The tool names and argument names in the name table.
- The commit path after G3 and the task branch cleanup, end to end.

Detail (under `plugins/my-agent/`): `l1-orchestration/hosts-antigravity.md`, `l4-tools-guards/lib/ma_host.py`, `l4-tools-guards/scripts/build-antigravity.py`, `l4-tools-guards/hooks/session-notice.py`, `rules/AGENTS.md`, `tests/test_antigravity.py`
