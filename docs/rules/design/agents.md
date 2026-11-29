# Agent definitions and plugin loading

### 4.5 Agent definitions (`agents/` in the level folders) [proposed]

L2: 6, L3: 4, 10 in all. Every agent drops the `Agent` tool. Definition file frontmatter has `level: L2` or `level: L3` (v0.27, review D1). Claude Code does not use this field (`claude plugin validate --strict` passes), and `test_agents.py` checks it matches the folder and `ma_schema.AGENTS`. Definition files sit in `l2-design-judge/agents/` for L2 and `l3-workers/agents/` for L3, and are loaded as a plugin and called in place (4.5.1). The names in the table are the names used in calls.

| Level | Agent | Model | effort | tools | Other | Role |
|---|---|---|---|---|---|---|
| L2 | `my-agent:scope-reviewer` | sonnet | high | Read, Grep, Glob, Write (its own verdict file only) | | Judges `scope.md` against the request before G1-A (profiles with G1-A) |
| L2 | `my-agent:architect` | opus | high | Read, Grep, Glob, Edit, Write (its own plan file only) | | Writes the plan from the scope document and exploration results |
| L2 | `my-agent:plan-reviewer` | sonnet | high | Read, Grep, Glob, Write (its own verdict file only) | | Judges the plan |
| L2 | `my-agent:verifier` | opus | high | Read, Grep, Glob, Bash (reading and checking only), WebFetch, Write (its own verdict file only) | | Verdict against the criteria, quote checks |
| L2 | `my-agent:reviewer` | sonnet | high | Read, Grep, Glob, Bash (reading and checking only), Write (its own verdict file only) | | Quality verdict |
| L2 | `my-agent:gate-analyst` | sonnet | high | Read (`gate-tally.md` · `gate-report.md` only), Write (`gate-report.md` only) | no `maxTurns` (L2) | In the retrospective, interprets the gate decision tally and writes a tendency report |
| L3 | `my-agent:explorer` | sonnet | low | Read, Grep, Glob, Bash (reading) | `maxTurns` set | Gathers locations and facts |
| L3 | `my-agent:researcher` | sonnet | medium | Read (its own task folder only), WebSearch, WebFetch, Write (`background/` before plan approval; `work/` and `background/` after it) | `maxTurns` set | Researches one sub-question → writes a note with sources. Two call points: step 3A after G1-B (a research unit, note in `work/`), and Background research right after G1-A (one confirmed `b<n>` question, note in `background/`, 4.3, Q45) |
| L3 | `my-agent:writer` | sonnet | medium | Read, Grep, Write, Edit | `maxTurns` set | Writes document drafts; updates the project blueprint after G3 (4.7.5) |
| L3 | `my-agent:coder` | sonnet (opus on retry) | medium | Read, Edit, Write, Bash | `maxTurns` set. No worktree is fixed in the definition file; the prompt's `Worktree:` line names the unit copy (4.6) | Implements one work unit |

- **Layout of the L2 definitions (2026-11-22, plugin 0.25.1):** a definition is loaded on every call of its agent, so the six L2 files state each common rule once, in the part before the per-profile sections, and the per-profile sections (`(general)`, `(research)`, `(dev)`) hold only what differs between the profiles. The architect's long bullets state one rule per line. The plan-reviewer no longer restates the three plan formats that `plan-lint.py` and `plan-approved-check.py` enforce, and the no-tag exemption was dropped on purpose. No other behavior changes.
- **Language (2026-10-29):** every agent writes working files and reports in English and keeps the headings and marker lines of the file formats as they are; coder, writer and researcher write text inside the deliverable in the request's language unless the project's own instructions fix one. The writer's `work/` notes are English, but the deliverable (the combined file, or a document one writer unit produces) follows the request's language; combining English notes into it translates claims faithfully and keeps sources and quotes as they are. L1 translates a working file when it shows it to the person.
- **Researcher notes: primary sources and disagreement (2026-11-21):** a researcher note keeps its two forms (`- <claim> · <source URL> · "<quote>"` and `- Not found: …`), so the Merge form check and the Verify quote check stay as they are; the rules below fit inside them. (1) Before it finishes, the researcher re-quotes every item cited to a blog post, aggregator, forum or encyclopedia page from the primary source behind it (official docs, a standard, original data, a peer-reviewed paper); with none found it keeps the item and adds `- Not found: a primary source for <claim>`. It then checks each item against the page it fetched (the quote is word for word on the page, the claim says no more than the quote supports) and fixes or drops what fails. The pass is bounded to one search and one fetch for each secondary-sourced item, because two `partial` stops of a unit go to E (4.8). (2) Sources that disagree each get an item, each claim attributed to its own source and worded so that its own page supports it; the researcher writes no item that says the sources disagree and picks none silently. In the research profile's 3B Merge the writer keeps both and marks them `To confirm`, as before. (3) A quote comes from a page the researcher opened, not from a search snippet, and a figure carries its unit and date.
- **effort:** Fixed with `effort:` in definition file frontmatter. Judging and design (L2) are high, because mistakes there are costly to undo; fact gathering (explorer) is low; the other workers are medium. gate-analyst (L2) is high too (2026-10-27; first set to medium as decision interpretation, then raised).
  - Priority: environment variable `CLAUDE_CODE_EFFORT_LEVEL` > the `effort` argument given at the call (v2.1.292 or later) > definition file `effort:` > session effort (sub-agents docs "Choose an effort level").
  - Presets (2026-11-02, plugin 0.7.0): the table above holds the definition values. A task may use a named preset from the data-folder file `agent-models.json`; a preset sets `model` and `effort` per agent, and an entry that omits one keeps the definition value. A call passes the `model` and `effort` arguments only for the fields where the preset differs from the definition file (the `pass=` column of `agent-models.py show`), and none without a preset. The retry on opus beats the preset's model and still passes an effort that differs. The `CLAUDE_CODE_EFFORT_LEVEL` order above is unchanged.
  - Codex presets (2026-11-03, plugin 0.10.0): `agent-models.json` takes a top-level `codex` section with the same nesting (`codex.<profile>.<preset>.<agent>`), whose `model` is one of the Codex models (`CODEX_MODELS` in `lib/ma_models.py`: `gpt-6-luna`, `gpt-5.6-terra`, `gpt-5.6-luna`, `gpt-6.1-sol`, `gpt-6.1-terra`) and whose `effort` is passed as `reasoning_effort`. On Codex `agent-models.py` prints the values of that section and `pass=` has the same meaning: the spawn `model` and `reasoning_effort` arguments carry only the fields that are set and differ; a role without a model value inherits the main session's model. The Claude sections are unchanged and the example file `docs/agent-models.example.json` has the `codex` section for every profile and preset.
  - **File format:** `{"<profile>": {"<preset>": {"<agent>": {"model": "…", "effort": "…"}}}}`. Models are the `ma_schema.FAMILY` names (opus, sonnet, haiku, fable), efforts are low, medium, high, xhigh, max. A missing, empty or `{}` file means no change. An unknown profile, agent (the main session `main` has no entry), model or effort, or an entry that is not a dictionary, rejects the whole file (exit 1, one stderr line). The shipped example is `docs/agent-models.example.json` (`standard`, `economy`, `max` per profile).
  - **Script:** `l4-tools-guards/scripts/agent-models.py` (`presets --profile`, `show --profile --preset`, `show --plan <plan.md>`; logic in `lib/ma_models.py`). After G1-B approval L1 reads the `## Models` rows of `plan.md`, not the file.
  - L1 (the main session) stays on opus and has no preset entry.
  - L1 (the my-agent skill) has no `effort:` and follows the session effort.
  - Allowed values differ by model. What happens if a definition file's value is not valid for that model is checked during the build [unverified].
- **Inline roles (plugin 0.11.0):** an entry `{"model": "inline"}` in a preset (any profile, and the `codex` section) marks that role as one the main session runs itself.
  - **Why a model value:** the preset file, `agent-models.py` and the `## Models` rows of `plan.md` already carry the per-role choice, so a role is made inline in the same place a model is chosen and no new setting exists. `agent-models.py` prints `model=inline effort=- pass=inline`; an `effort` on an inline entry and an entry for `main` are rejected (exit 1); a file without an `inline` value prints the 0.10.0 output byte for byte. The `plan.md` row reads `| architect | inline | - | |`.
  - **Shipped preset:** `docs/agent-models.example.json` has an `inline` preset in every profile. On Claude Code all ten roles run inline. On Codex `reviewer`, `plan-reviewer`, `scope-reviewer` and `explorer` run as subagents and the other six roles run inline. Judge/author separation stays the default of the shipped presets: `standard`, `economy` and `max` run every role as an agent.
  - **What L1 does:** the SKILL.md rule `**Inline role:**` says not to start that agent. Where the phase file or the plan hands work to it, L1 reads the definition file, follows it in the main session with the inputs the hand-off names, writes the result file where the agent would and stays inside its write scope, then records the line `inline: agent= unit= file= result= model=` with `run-log.py inline` (4.7.2). A role the phase does not start (explorer when `explore.md` says `Skipped:`) has no inline run and no line.
  - **What an inline run loses:** it has no subagent context of its own, so it works in the main session's context, including what the author explained in it. The definition's `tools`, `maxTurns`, `model` and `effort` do not apply; the main session's model runs it. scope-guard's role checks do not judge it, because its calls carry no `agent_type`. plan-approved-check and verdict-fresh-check judge its calls as the main session's. subagent-log writes no `call`, `start` or `stop` lines for it; the `inline` line replaces them.
- **`maxTurns`:** Set on every L3 worker. If it hits the limit and returns only a partial result (partial), that counts as "worker stopped once" (4.8).
- **Measured duration and time limit (2026-11-24, plugin 0.30.0):** each result line of an explorer `## Check commands` entry ends with the wall-clock time of that one run in whole seconds, rounded up (`pass (123 s)`, `fail: <failing tests> (41 s)`); the duration is measured, not estimated: the explorer takes the time before and after the run or uses the run time the command itself prints; a `cannot run:` result has no duration, and nested project lines carry the same form. L1 passes the coder the duration of each check command (`build.md`): `<command>: <n> s`; for a command narrowed only with its own options (`-p <file>`) the duration of the explorer command it is derived from, as an upper bound (`<n> s (upper bound, from <explorer command>)`); `no measured duration` for a command derived from no measured line. The coder sets the time limit of each check command to at least twice the carried duration, within the longest limit the command tool accepts (with no duration, or when twice the duration is above it, the longest limit), runs it in the foreground, and reports a run that still passes its limit instead of moving it to the background. Reason: without the measured duration a coder cannot size the time limit of a long suite, and a run cut off by a short limit was moved to the background.
- **coder process hygiene (2026-10-30):** coder stops every process it starts before the final report, uses no port from 8765 to 8775 (the monitor's range, 4.7.4), and writes no shared state outside its own unit copy (or the main tree when it runs there). In a unit copy it passes each check command with the task-location prefix replaced by the copy path, and creates, copies or installs no ignored file (a check it cannot run is reported as `Not run in copy:`).
- **Rules added 2026-11-01 (feedback items 3, 7, 9, 15, 16, 22, 33, 39, 49, 51):**
  - **coder:** the report's `Test first` line quotes the failing test output (the failing assertion and the run's fail count) seen before the implementation, or says `not applicable: <reason>`. Long commands (test suites, builds) run in the foreground with an explicit Bash timeout; `run_in_background` is not used.
  - **writer:** a negative claim (`none`, `only X`, `no other`) is searched with Grep (hence the tool) and the search is cited next to the claim. Once `plan.md` has an `Approved` line, the `To confirm` lines copied from the Mock-up are dropped and the approved value is written.
  - **reviewer:** each NITPICK line ends with `(new)` or `(carried)`, judged against the previous `review.md` that L1 passes (the latest `archive/<ts>-run<N>/review.md`); with no previous review every NITPICK is `(new)`. 2026-11-26, plugin 0.33.0: the reviewer marks a finding `[plan]` (exact lower-case token) when fixing it needs a change to the approach of `plan.md`, to its set of work units or to its target files (`Files to change`), and leaves a finding that can be fixed inside the plan unmarked; any severity, every profile. A file added by a `Scope change:` line under `## Approval` of `plan.md` counts as a target file. The mark stands right before `[criterion …]` on a BLOCKER or SHOULD-FIX line and right before `(new)`/`(carried)` on a NITPICK line; both stay on the line. It changes what the reviewer judges and the `review.md` line format, and L1 asks how to change course before such a fix (4.8.1 "Plan findings (Review)").
  - **plan-reviewer:** the Mock-up check compares colours, states and labels with the existing UI files (Grep), a mismatch being a SHOULD-FIX; after writing `plan-review.md` it reads the file back and prints the count per severity from the file, not from memory.
  - **Check command form (2026-11-24, plugin 0.29.1):** architect gives each unit a check command taken from `explore.md` `## Check commands`, run from the same folder and narrowed only with its own options: `python3 -m unittest discover -s tests -p <file>`, never `python3 -m unittest tests.<module>`; with no narrowing option the whole command. plan-reviewer judges a unit's check command not derived that way as a SHOULD-FIX (SHOULD-FIX because the verifier still runs the explorer's commands); with no runnable check command in `explore.md` the rule adds nothing.
  - **plan-reviewer, test coverage (dev, 2026-11-19, Q32):** it judges the tests to add against the scope, not only that each unit has some. architect writes each test as its test file, what it checks and what it covers (`(criterion <n>)` or `(exception: <case>)`). A `[check: command]` criterion with no test to add and no named non-test check command (build, lint) that shows it is a BLOCKER; the `(criterion <n>)` mark itself is enforced by the plan lint and the G1-B approval hook (4.4), not restated by plan-reviewer (0.25.1). An exception case of the scope without a test, an existing test that asserts changed behavior in a file no unit changes, and a test entry too vague to judge are each a SHOULD-FIX. It runs nothing: this is coverage of the scope by the planned tests, not line coverage, which only exists after Execute.
  - **architect:** the files a coder changes stay inside the task location; no one-off script in the session scratchpad or another folder outside the coder's write scope.
  - **Bash agents (coder, explorer, verifier, reviewer):** absolute paths in Bash commands, no reliance on an earlier `cd`; the scope-guard `guard:` line records the received `cwd` (4.7.2).
- **Rules added 2026-11-22 (plugin 0.25.0; feedback items 12, 66, 67, 68, 82, 93, 101, 108, 109, 110, 113, 116):** each rule is one sentence or one list line, placed in the section of the definition where the agent reads it.
  - **coder:** after editing a hand-maintained HTML file, it runs a syntax check of it before it reports (#12, the rule L1 already follows for its own edits). After a write-guard deny it stops and reports `PARTIAL` with the denied path, and never retries that write through another tool or an interpreter (#93; with 4.12 "Inline interpreter code" the interpreter route is judged by the guard too).
  - **verifier and explorer:** each command runs in the foreground, and when the output is filtered the summary lines (`Ran …`, `OK` / `FAILED`) are kept (#67, #68, #109: a background run could not be read back through the guard, and a filtered run hid the summary).
  - **writer (blueprint update):** `blueprint-format.md` says paths are relative to the repository root, never absolute or `~` paths (#82). The writer never invents a task ID: a line the passed files give no source for is left as it is and named in its report (#108).
  - **Gate report:** (writer, 2026-11-25, plugin 0.31.0) with the line `Gate report: G1-B` or `Gate report: G3` and no `Work unit:` line, the writer reads the task folder files (G1-B: `scope.md`, `plan.md`, `plan-review.md`; G3: also `verify.md`, `review.md`, `changed-files.md`) and writes `report/G1-B.md` or `report/G3.md` (`### Overview`, `### Takeaway`, the `| Item | Value |` table) in the request language, plus the `report-ko.json` keys for a Korean request; no findings table, pointer line, cost or dev `Commit message`/`Diff` rows (4.4 "Gate report calls").
  - **architect, scope-reviewer, plan-reviewer and L1:** a criterion only L1 can meet after G3 (the final save path, the blueprint update) is not a Verify criterion. architect writes none; scope-reviewer and plan-reviewer flag one as SHOULD-FIX; L1, where it writes `scope.md` (`phases/define.md`), writes none and names that work in the scope as done by L1 after G3 (#101, #113).
  - **reviewer:** an observation with nothing to fix is not a finding line (#110: it was carried as a NITPICK into a second round, so the open count could not reach 0).
  - **plan-reviewer:** a criterion over all files of the repository is checked against a scan of the tree (Glob or Grep), not a sample (#116).
  - **architect:** list a generated file under the work unit that changes its source (#66; the changed-file map, 4.4, maps nothing by source).
- **coder notes (2026-11-18):** the coder's final report may end with a notes part (the line `Notes for later units:` and at most 10 lines), and the coder reads `coder-notes.md` when L1 passes its path as data, the plan winning where they disagree (4.7.6).
- **coder's copy (plugin 0.36.0):** the definition file fixes no worktree and L1 passes no `isolation` argument. When a parallel group has 2 or more coder units, L1 makes one copy of the task location per unit with `worktree.py create` (4.6 "Parallel coders in unit copies") and passes each coder the line `Worktree: <copy path>` as the second line of its prompt, under `Work unit:`. The coder then writes only inside that copy. A coder that runs in the main tree (a single unit, a unit with a kept copy, a group that fell back to sequential, an inline coder role) has no `Worktree:` line. The earlier rule (a harness worktree with `isolation: "worktree"` for the first parallel group only, F12 and F19) is gone for coder units; F19 still describes the `agent-<id>` worktrees an older run can leave and a probe agent can use.
- **read and write path limits:** `tools` alone cannot limit which paths can be read or written. So a PreToolUse hook keyed on `agent_type` (`scope-guard.py`) is a plugin hook that blocks read and write paths per level. The rules are built in this order: level defaults (L2: read the task location, write only its own result file, read and check Bash, no web / L3: read the task location, no writes), then role rules on top (web for verifier, read and write scopes of researcher · writer · coder, the narrow read scope of gate-analyst) (v0.27, review D2). The researcher writes only to the task folder's `background/` before plan approval, and to `work/` and `background/` after it (a background question repeated after approval) (2026-11-24, Q45). Read scopes are in 4.12: besides the task location, every agent except gate-analyst reads the data folder, the plugin folder, this session's scratchpad and the plan's reference files (2026-10-31). The coder's `git mv` inside its write root is a write with named targets, so it passes the write scope for a main-tree coder and a F19 `agent-<id>` coder; a coder in its own unit copy is refused `git mv` and every git command except the read forms (below, "Which copy is the coder's own"), because a copy's index and config live in the store or in the location's `.git`. (F9) The project blueprint folder (4.7.5) is the writer's: `docs/blueprint/` in the task location is one of its write roots and is denied to the coder (2026-11-17).
  - **Where it applies:** Plugin hooks run in every session and project that has the plugin on (F18). So the guard checks only when `agent_type` starts with `my-agent:` and passes everything else at once; with no `.active` it passes a my-agent agent too (4.4 "When the hooks and the permission rules apply"). It does not affect other sessions or other skills.
  - **gate-analyst's scope (2026-10-26):** It does not use the judges' read scope (the whole task location); it is registered separately. It reads only `gate-tally.md` and `gate-report.md` in the task folder (the report file is included because the Write tool requires a Read before rewriting). It writes only `gate-report.md`. No Bash writes, no web. So it cannot read sources such as run-log or `plan.md` and receives only the L4 tally. It is not on the pre-approval allow list (4.4) (the retrospective happens only after approval).
  - **Bash for L2 judges:** The guard allows only read and check commands (tests, lint, `git diff`, `git status`, `grep`, etc.). Commands that change files are blocked. For git, only subcommands on the read list pass (v0.24).
  - **Where coder cannot write (v0.24):** `<task_dir>/` (the resolved records folder), `.git/`, `.claude/` (also inside its own unit copy, where the guard additionally denies `docs/blueprint/`, because `merge` would carry a change there into the main tree). `.git/hooks`, `.git/config` and `.claude/settings.json` run in L1's `git commit` · `git status` or in the next session (final review I2).

  - **Which copy is the coder's own (plugin 0.36.0):** the guard reads the coder's first prompt from its transcript (`ma_subagent.first_prompt`; it finds `agent-<id>.jsonl` under `*/<session>/subagents/`, then under `*/*/subagents/`, and waits up to 2 s only while the state file `<task folder>/unit-copies.json` lists a running unit). The `Work unit:` line must be the prompt's first line and the `Worktree:` line the line directly under it; the same text elsewhere in the prompt is not read as the line. The table is total and checked top to bottom (a missing state file means no unit runs; a state file that cannot be read counts as a unit running that cannot be named):

    | # | Prompt read? | `Work unit:` | `Worktree:` line | Copy / `running` | Verdict |
    |---|---|---|---|---|---|
    | 1 | no (no agent id, no `session_id`, no transcript, no user entry yet) | – | – | any unit running | **Refused**: every write denied, reads allowed |
    | 2 | no | – | – | no unit running | **Main tree** (today's rules) |
    | 3 | yes | none | none | any unit running | **Refused** |
    | 4 | yes | none | none | no unit running | **Main tree** |
    | 5 | yes | u<n> | none | u<n> running | **Refused** (its copy is the only place it may write and the prompt does not name it) |
    | 6 | yes | u<n> | none | u<n> not running | **Main tree**: the rerun of a unit with a kept copy; the main-tree rules deny `.claude/`, so every copy is refused |
    | 7 | yes | u<n> | the copy path of u<n> | that path is a linked worktree of the location's repository or of the store (`ma_active.common_dir`) and u<n> is running | **Own copy**: writes only inside that copy |
    | 8 | yes | u<n> | the copy path of u<n> | the path is missing or not such a worktree, or u<n> is not running | **Refused** |
    | 9 | yes | any | any other path | any | **Refused** |
    | 10 | yes | none | any path | any | **Refused** |

    Own copy (row 7) denies writes into `<copy>/<task_dir>`, `<copy>/.git`, `<copy>/.claude`, `<copy>/docs/blueprint`, the records folder (the store included) and the main tree's blueprint folder, and every git command except the read forms of `write_targets(read_git_only=True)`: the `GIT_READ` subcommands, `stash list`/`show`, listing `branch` and `tag`, `config --get`/`--get-all`/`--list`, `worktree list`, bare `remote` and `remote -v`, each with only `-C`/`--no-pager` as global options and no `GIT_*` variable (read-only git commands stay allowed, `scope.md:36`; `git mv`, `git add` and the option-only write forms such as `branch --set-upstream-to=` are refused). A bare `git config <name>`, `remote show <name>`, `submodule` forms and listings with other options stay "cannot tell" for a copy coder. The refusal reason of every Refused row is `Cannot tell this coder's work unit (<cause>); writes are refused while unit copies run`. A copy that merely exists never becomes a write root (rows 6 and 8). A hook call from inside a store-backed copy finds its task through `ma_active.find_active` (4.8.2 "The order in which hooks find `.active`"). The guard below describes the `agent-<id>` rule that main-tree and F19 coders keep.

  - **Which worktree is the coder's own, F19 (2026-11-20):** a coder's write root is a worktree only when the hook input's `cwd` is in a linked worktree of the task location whose folder is `agent-<agent_id>`, the input's own `agent_id` (F19). A coder called without `isolation` inherits the session's folder; when that folder is another coder's worktree (the session was moved there), the guard gives it the main-tree rules: it writes the task location, and `.claude/` stays denied, so it cannot write into that worktree. Relative paths still resolve against the input's `cwd`, as the shell does, so such a coder reaches the main tree only by absolute paths. Before this rule the guard took any worktree that held the `cwd` as the coder's own and denied every write to the main tree.
  - **Block on failure:** The guard also has `"onFailure": "block"`. If `agent_type` does not start with `my-agent:`, it ends first thing with exit 0, so a guard bug does not block other sessions.
- **How they are loaded:** 4.5.1. Nothing is installed in `~/.claude/agents/`.
- **architect's plan revisions:** When the person requests changes at G1-B, L1 archives the task folder, leaves a `revision: … before=G1-B` line, takes the request and calls architect again (4.8.1). If the change request alters the confirmed scope (WHAT/WHY) or comes in after approval, it goes through the in-flight revision procedure (4.8.1).
- **Naming rules:** Definition file names and frontmatter `name` use the role only, such as `architect`, `gate-analyst`. The plugin name is prefixed and they are called `my-agent:architect`, which satisfies the `my-` prefix rule (CLAUDE.md). The new agent `gate-analyst` also gets no separate `my-` (same as the existing 8, and a test checks that the name and file name match). Frontmatter `name` contains no `:`.

### 4.5.1 Loading as a plugin (decision Q12) [proposed]

**Why a plugin**

- Agent definitions are not linked into `~/.claude/agents/`; they are called while they stay in the level folders (Q12).
- Of the places Claude Code reads agents from, only a plugin can point to files in an arbitrary folder (F16).
  - Reading the definition file and passing it to `general-purpose` turns the fixed tools · model · `maxTurns` into instructions, and hooks cannot tell agents apart by `agent_type`, which weakens principle 2.
  - Opening with `--add-dir` per session leaves sessions started by automatic invocation without the agents.
- The plugin folder is `~/dev/my-plugins/plugins/my-agent`, and the repository `~/dev/my-plugins` is a local marketplace holding personal plugins (moved in v0.26). Plugins in a local marketplace are read in place (F17), so the repository files are the installed copy. Relative paths in a marketplace can point only inside the marketplace folder (no `..`; symlinks pointing outside are not read), so the plugin sits inside it.

**Plugin manifest (`.claude-plugin/plugin.json`)**

```json
{
  "name": "my-agent",
  "version": "0.1.0",
  "description": "HITL multi-agent orchestration skill with level-based agents and guard hooks",
  "agents": [
    "./l2-design-judge/agents/architect.md",
    "./l2-design-judge/agents/plan-reviewer.md",
    "./l2-design-judge/agents/verifier.md",
    "./l2-design-judge/agents/reviewer.md",
    "./l2-design-judge/agents/gate-analyst.md",
    "./l3-workers/agents/explorer.md",
    "./l3-workers/agents/researcher.md",
    "./l3-workers/agents/writer.md",
    "./l3-workers/agents/coder.md"
  ],
  "hooks": "./l4-tools-guards/hooks/hooks.json"
}
```

- Files listed in `agents` are called `my-agent:<name>` without the subfolder name. When files are listed, the default `agents/` folder is not read.
- `version` is set to `"0.1.0"` because `claude plugin validate --strict` blocks with a warning when it is missing. A plugin read in place reads the current files every session regardless of version (F17), so it is not bumped on each edit.
- Skills (plugin 0.11.0): there are three skills and the manifest has no `skills` key (F18).
  - They come from the `skills/` folder scan: `skills/my-agent/` (`/my-agent:my-agent`, also called as `/my-agent`), `skills/monitor/` (`/my-agent:monitor`, 4.7.4) and `skills/mock-up/`. The frontmatter `name` of the first is `my-agent`.
  - Before 0.11.0 the top-level `SKILL.md` was read through the `skills` key with `./`; Codex lists no plugin-root `SKILL.md`, so the file moved into the folder both hosts scan.
  - After `claude plugin validate --strict`, `tools/claude-skill-check.py` (4.13) runs a short `claude -p` session against the plugin folder and checks that all three skills are listed and that my-agent is loaded from one folder only.
- `hooks`: points to the file in the L4 folder instead of the default location (`hooks/hooks.json`).

**Marketplace file (`~/dev/my-plugins/.claude-plugin/marketplace.json`)**

```json
{
  "name": "my-plugins",
  "owner": { "name": "minpple" },
  "plugins": [
    { "name": "my-agent", "source": "./plugins/my-agent" }
  ]
}
```

- `"source"` is a path relative to the marketplace folder (`~/dev/my-plugins`). Other plugins are added as `plugins/<name>`.
- The marketplace entry name and the manifest `name` both are `my-agent`. If they differ, install cannot find it.

**Plugin hooks (`l4-tools-guards/hooks/hooks.json`)**

| Event | matcher | Script | On failure |
|---|---|---|---|
| `PreToolUse` | all tools | `scope-guard.py` (4.5, 4.12): per-role read and write roots; the researcher's write root is `background/` before plan approval, `work/` and `background/` after it (Q45) | blocks (`onFailure: block`) |
| `PreToolUse` | `Agent` | `subagent-log.py call`: records call arguments, with `unit=u<n>` from `Work unit: u<n>` or `unit=b<n>` from `Background question: b<n>` (4.7.2) | passes |
| `PreToolUse` | `Agent\|Workflow\|Edit\|Write\|NotebookEdit\|Bash` | `plan-approved-check.py`: G1-B hard gate (4.4), with the conditional passes for the prototype writer and the Background research researcher (Q45) | blocks (`onFailure: block`) |
| `PreToolUse` | `Bash\|Edit\|Write\|NotebookEdit` | `verdict-fresh-check.py`: verdict freshness (4.4 G3) | blocks (`onFailure: block`) |
| `PreToolUse` | `Bash` | `git-guard.py`: force push and hook skipping (4.4) | blocks (`onFailure: block`) |
| `PreToolUse` | `Bash\|Read\|Grep\|Glob\|mcp__.*` | `permission-guard.py`: the `ask` and `deny` list during a task (4.4) | blocks (`onFailure: block`) |
| `PreToolUse` | `AskUserQuestion` | `g3-answer.py pre`: records a G3 popup before it is shown (4.4 "Permission guard", Q49); Claude Code only, a task's main session only | passes (timeout 10, no `onFailure: block`) |
| `PostToolUse` | `AskUserQuestion` | `g3-answer.py post`: fills the recorded answer from `tool_response.answers` (4.4 "Permission guard", Q49) | passes (timeout 10, no `onFailure: block`) |
| `SubagentStart`, `SubagentStop` | `^my-agent:` | `subagent-log.py start` / `stop` (4.7.2; the stop line keeps the call's `unit=u<n>` or `unit=b<n>`) | passes |
| `SessionStart` | `startup\|resume\|clear\|compact\|fork` | `.active` notice (4.8.2) | passes |

- Commands take the form `"python3 \"${CLAUDE_PLUGIN_ROOT}\"/l4-tools-guards/hooks/scope-guard.py"`. `${CLAUDE_PLUGIN_ROOT}` points to `~/dev/my-plugins/plugins/my-agent` (F17).
- These hooks run in every session that has the plugin on (F18). So each one first looks at `agent_type` or `.active`, and if none applies, it ends at once: the hooks apply only while a task is active (4.4 "When the hooks and the permission rules apply").
- The plan approval hook and the verdict freshness hook are plugin hooks since 2026-10-29 (F35, Q21), because skill hooks get no plugin settings and the hooks need the data folder. So that they do not block other sessions of the same project, they apply only to the session in `.active` `session:` and skip calls with `agent_id` (4.4 "When the hook applies"). Effects of the move: 4.4, 4.11.

**What stays in settings (`~/.claude/settings.json`)**

- Not the ask/deny lists (4.4, 4.12) since plugin 0.26.0: plugin settings accept only `agent` and `subagentStatusLine`, so permission rules cannot go in the plugin, and rules in the user settings would act in every session. `permission-guard.py` applies the list as a plugin hook, during a task only (4.4).
- `worktree.baseRef: "head"` (Q9, set at install on 2026-10-25): since plugin 0.36.0 coder units no longer use harness worktrees, so nothing in my-agent relies on it; it stays in a user's file harmlessly and affects the person's other worktree use, and a new install does not need it.
- `my-agent@my-plugins` in `enabledPlugins`: written by the install command.
- This file is outside `~/dev`, so under the CLAUDE.md rules **each edit needs user approval**. Back up the original before editing, and write how to revert as a line in `docs/blueprint/decisions.md`.

**Install (once, with user approval)**

```bash
claude plugin validate --strict ~/dev/my-plugins
claude plugin validate --strict ~/dev/my-plugins/plugins/my-agent
claude plugin marketplace add ~/dev/my-plugins
claude plugin install my-agent@my-plugins
```

- Install leaves records in `~/.claude/plugins/` and `~/.claude/settings.json`. These are outside `~/dev`, so user approval is needed.
- After install, edits to repository files take effect at the next session start or on `/reload-plugins` (F17). No reinstall. When a work unit adds or renames an agent, skill or hook, architect writes `- Plugin reload: needed (<what>)` in that unit and L1 says at G1-B that `/reload-plugins` (or a new session) is needed after it.
- The deliverable location (general) and save path (research) are absolute paths: no `~`, no relative path.
- Tests before install load the plugin for that session only with `claude --plugin-dir ~/dev/my-plugins/plugins/my-agent` (4.13). After install, do not use `--plugin-dir`, so the same name is not loaded twice.
- Revert: `claude plugin uninstall my-agent@my-plugins`, `claude plugin marketplace remove my-plugins`. Repository files stay.

**What is not created**

- Symlinks under `~/.claude/agents/`
- A `~/.claude/skills/my-agent` symlink: the skill is loaded through the plugin too, so with the symlink the same skill would show twice and `/my-agent` would call the personal skill instead of the plugin one.

**What is lost and how it is handled**

- Plugin agents ignore `hooks`, `permissionMode`, `mcpServers` in their definition files (F16). The current design writes none of these in definition files. If a per-agent hook is needed, it goes in plugin hooks with matcher `^my-agent:<name>$`.
- Cloud sessions do not load plugins enabled only in user settings. my-agent covers local runs only.
- **Load failures pass silently:**
  - An agent file whose frontmatter cannot be read is still loaded, and then every field is ignored (plugins/components "Frontmatter fields in plugin agents"). For example, a typo in `coder.md` makes it run without tool limits, model pinning or `maxTurns`, and with no warning.
  - If the `hooks.json` or manifest path is wrong, the plugin hooks are not registered at all. Unregistered hooks get no `onFailure: block` either, so scope-guard, subagent-log and the `SessionStart` notice all go missing together.
  - Handling: run `claude plugin validate --strict ~/dev/my-plugins/plugins/my-agent` every time agent definitions, `hooks.json` or the manifest change (included in the hook unit tests of 4.13). Load errors show in the **Errors** tab of `/plugin`, not in `/hooks`, so that goes in the L4 diagnosis locations (4.11).
