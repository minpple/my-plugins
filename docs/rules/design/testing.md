# Testing

### 4.13 Testing [proposed]

| Stage | What it does | Where |
|---|---|---|
| **Probes (implementation step 0)** | Temporary hooks that only write their input to a file check the [unverified] items for real. Confirmed results are added to chapter 2 as facts from F19 on, and only then are the real hooks built. | `tests/probe/` |
| **Hook unit tests** | Each hook has input JSON cases that check allow/deny/pass. Real inputs collected by the probes serve as cases. First, `claude plugin validate --strict` confirms that the manifest, agent frontmatter and `hooks.json` all load (4.5.1). | `tests/` |
| **Practice project** | The plugin is not installed; it is loaded only in sessions started with `claude --plugin-dir ~/dev/my-plugins/plugins/my-agent` in a practice project. The ask/deny list is tested in the practice project's `.claude/settings.json`. After the scenarios pass, the plugin is installed and ask/deny is moved to `~/.claude/settings.json` (user approval). This keeps a bug in an `onFailure: block` hook from blocking other work. | `~/dev/labs/my-agent-sandbox/` |
| **scenarios** | One small sample task per profile, 3 in all, run from start to end. They are rerun whenever L1 or L2 files (SKILL.md, phase rules, agent definitions) change; a failure or an unlisted popup goes into `docs/blueprint/backlog.md` as a `[next]` line. | `tests/scenarios/` |
| **judge checks** | 2–3 deliberately broken deliverables (a note that breaks one criterion, a note with a broken quote, a note with instructions mixed in), and since plugin 0.37.0 two dev fixtures for the check record (a record whose fingerprint does not match, a record whose summary disagrees with its log); since plugin 0.37.1 (Q48) three more for docs-only rounds (a document-only change that the light judgment may trust, a document plus a code change, a README-only change), so five dev fixtures plus the four notes make nine in all; the runner keys `project`, `line`, `reused` and `previous` select the fixture project, the expected line start, the command text that must be reused and the previous `verify.md`; the before run (the six old fixtures) comes after the first group is merged and the after run (all nine) after the rule files are merged. Whenever verifier or reviewer changes, check that it catches them. `run-judge-check.sh` runs one fixture per call (`run-judge-check.sh --out <file> <name>`; `--out` appends each result to a file in the task's `work/`), so each call stays within a host's command time limit. | `tests/judge-fixtures/` |

**Tests for the gate-report retrospective feature (2026-10-26)** (`tests/`)

- `test_gate_report.py`: decision table (`yes`, `no`, `unknown`, `typed (Other)`, unpaired lines, G2 lines left out), number of metrics, main session mismatch (from step lines), cost and tokens per stretch, `not recorded`, no decisions (exit 0), no `.active` (exit 1), saving `gate-tally.md`, not reading another task's run-log, `copy` (creating the folder, `-2`, `-3`, no report exit 1), an old run-log fixture. Every test points `MA_GATE_REPORT_DIR` and `MA_DATA_DIR` at temporary folders.
- `test_plan_approved_check.py`: for an approved task, Write, `mkdir -p`, `cp` and `gate-report.py copy` under `report_dir()` are not asked, a sibling folder gets `ask`, and a task before approval is asked for writes, denied for delegation.
- `test_scope_guard.py`: gate-analyst reads only `gate-tally.md` and `gate-report.md` and writes only `gate-report.md`; any other read or write, Bash writes and WebFetch are denied.
- `test_agents.py`: the manifest and the definition files agree on 10 agents (L2: 6, L3: 4), and gate-analyst's model, effort, tools and first line match the table. It also checks that the count and names in section 4.5 of this document match the manifest.
- `test_skill_md.py`: every `ask gate=` notation has `rec=`, the `other=1` rule, the in-flight revision rule text, the retrospective order (`tally` → `gate-analyst` → `copy` → paths and summary → `feedback.py add L1`) comes before deleting `.active`, and the `Status: done` cleanup rule of `continue`.

**[unverified] items to check with probes** (results: `tests/probe/results.md`. Remaining: 6, 7 and 9 are interactive manual procedures)

1. ~~Whether the plugin's `SubagentStart`/`SubagentStop` run for the plugin agents (`my-agent:*`)~~ → yes (probe r1)
2. ~~The hook input `cwd` when a coder running in a worktree ends~~ → the worktree path (F19)
3. ~~Whether agents inside a workflow raise these events (4.7.2)~~ → yes, when `agentType` is given (F29)
4. ~~Whether skill hooks also run inside subagents~~ → no (F20)
5. ~~Whether `isolation: "worktree"` given as a call argument applies to custom agents~~ → yes (F19)
6. Whether background subagents end together with the session (4.8.2) — cannot be checked with `-p`; interactive procedure
7. ~~Whether G1 and G3 popups (`AskUserQuestion`) raise `claude-sessions` notifications (4.9)~~ → yes, `permission_prompt` (F34)
8. ~~Whether `${CLAUDE_PLUGIN_ROOT}` is expanded in a plugin skill's frontmatter hook command~~ → it comes in as an environment variable (F21)
9. Whether the status line `cost.total_cost_usd` includes subagent cost. Compare the difference in value before and after running one subagent with that subagent's tokens × list price (4.8) — manual procedure
10. ~~Whether a plugin agent such as `my-agent:researcher` can be named in `agent()` of a workflow script, and what the hook input `agent_type` is then (4.6)~~ → yes, the `agentType` option; `agent_type` is `my-agent:<name>` (F29)
11. ~~Whether both `/my-agent` (top-level `SKILL.md`) and `/my-agent:monitor` show up with `"skills": ["./"]` and `skills/monitor/` together~~ → yes (F26); since 0.11.0 the folder scan alone is checked by `tools/claude-skill-check.py` (below)

**Skill listing checks (plugin 0.11.0)**

- **Claude Code:** `python3 tools/claude-skill-check.py run <work folder> --plugin <plugin folder>` starts one short `claude -p` session in a throwaway folder with only that plugin loaded (installed copies disabled), reads the plugin and skill lists of the `system init` event and runs `claude plugin validate`. It prints `Outcome: listed` (exit 0) when `my-agent:my-agent`, `my-agent:monitor` and `my-agent:mock-up` are all listed and my-agent is loaded from one folder; `Outcome: problem` (exit 1) names what is missing or doubled; `Outcome: not run <cause>` (exit 3, one line) for one of these causes: no `claude` binary, timeout, `claude` refused to start, no init event, the init event lacks `plugins`, its `plugins` is not a list, or it lacks both `skills` and `slash_commands`. `claude` is started with no stdin. `tests/test_claude_skill_check.py` pins the parsing and the timeout path.
- **Codex:** `tools/codex-probe/probe.py check install <work folder> --root <repository> --version <version>` lists the skills of the installed plugin through Codex and now requires `my-agent:my-agent` exactly once beside `my-agent:monitor`; the earlier expected-gap line for the main skill is gone.

**Record documents (2026-11-28, plugin 0.37.1, Q48)**

- **Rule:** tests do not pin the wording of record documents: the blueprint (`docs/blueprint/`) and the handoff notes (`docs/handoff/`), because those records change after every task and a test that read them would run in every docs-only round for no design reason. The tests that pin the specification (this architecture document, read by `test_arch_doc.py`, `test_agents.py` and `test_blueprint.py`) stay. A new pin that must match architecture text quotes the literal sentence in the test instead of reading a `docs/` file through a path.
