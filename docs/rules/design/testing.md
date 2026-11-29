# Testing

### 4.13 Testing

| Stage | What it does | Where |
|---|---|---|
| **Probes (implementation step 0)** | Temporary hooks that only write their input to a file check the [unverified] items for real. Confirmed results are added to chapter 2 as facts, and only then are the real hooks built. | `tests/probe/` |
| **Hook unit tests** | Each hook has input JSON cases that check allow/deny/pass. Real inputs collected by the probes serve as cases. First, `claude plugin validate --strict` confirms that the manifest, agent frontmatter and `hooks.json` all load (4.5.1). | `tests/` |
| **Practice project** | The plugin is not installed; it is loaded only in sessions started with `claude --plugin-dir ~/dev/my-plugins/plugins/my-agent` in a practice project. The ask/deny list is tested in the practice project's `.claude/settings.json`. After the scenarios pass, the plugin is installed and ask/deny is moved to `~/.claude/settings.json` (user approval). This keeps a bug in an `onFailure: block` hook from blocking other work. | `~/dev/labs/my-agent-sandbox/` |
| **scenarios** | One small sample task per profile, 3 in all, run from start to end. They are rerun whenever L1 or L2 files (SKILL.md, phase rules, agent definitions) change; a failure or an unlisted popup goes into `docs/blueprint/backlog.md` as a `[next]` line. | `tests/scenarios/` |
| **judge checks** | 2–3 deliberately broken deliverables (a note that breaks one criterion, a note with a broken quote, a note with instructions mixed in), and two dev fixtures for the check record (a record whose fingerprint does not match, a record whose summary disagrees with its log); three more for docs-only rounds (a document-only change that the light judgment may trust, a document plus a code change, a README-only change), so five dev fixtures plus the four notes make nine in all; the runner keys `project`, `line`, `reused` and `previous` select the fixture project, the expected line start, the command text that must be reused and the previous `verify.md`. Whenever verifier or reviewer changes, check that it catches them. `run-judge-check.sh` runs one fixture per call (`run-judge-check.sh --out <file> <name>`; `--out` appends each result to a file in the task's `work/`), so each call stays within a host's command time limit. | `tests/judge-fixtures/` |

**Tests for the gate-report retrospective feature** (`tests/`)

- `test_gate_report.py`: decision table (`yes`, `no`, `unknown`, `typed (Other)`, unpaired lines, G2 lines left out), number of metrics, main session mismatch (from step lines), cost and tokens per stretch, `not recorded`, no decisions (exit 0), no `.active` (exit 1), saving `gate-tally.md`, not reading another task's run-log, `copy` (creating the folder, `-2`, `-3`, no report exit 1), an old run-log fixture. Every test points `MA_GATE_REPORT_DIR` and `MA_DATA_DIR` at temporary folders.
- `test_plan_approved_check.py`: for an approved task, Write, `mkdir -p`, `cp` and `gate-report.py copy` under `report_dir()` are not asked, a sibling folder gets `ask`, and a task before approval is asked for writes, denied for delegation.
- `test_scope_guard.py`: gate-analyst reads only `gate-tally.md` and `gate-report.md` and writes only `gate-report.md`; any other read or write, Bash writes and WebFetch are denied.
- `test_agents.py`: the manifest and the definition files agree on 10 agents (L2: 6, L3: 4), and gate-analyst's model, effort, tools and first line match the table. It also checks that the count and names in section 4.5 of the design match the manifest.
- `test_skill_md.py`: every `ask gate=` notation has `rec=`, the `other=1` rule, the in-flight revision rule text, the retrospective order (`tally` → `gate-analyst` → `copy` → paths and summary → `feedback.py add L1`) comes before deleting `.active`, and the `Status: done` cleanup rule of `continue`.

**[unverified] items to check with probes** (results: `tests/probe/results.md`. Remaining: 6 and 9 are interactive manual procedures)

6. Whether background subagents end together with the session (4.8.2) — cannot be checked with `-p`; interactive procedure
9. Whether the status line `cost.total_cost_usd` includes subagent cost. Compare the difference in value before and after running one subagent with that subagent's tokens × list price (4.8) — manual procedure

**Skill listing checks**

- **Claude Code:** `python3 tools/claude-skill-check.py run <work folder> --plugin <plugin folder>` starts one short `claude -p` session in a throwaway folder with only that plugin loaded (installed copies disabled), reads the plugin and skill lists of the `system init` event and runs `claude plugin validate`. It prints `Outcome: listed` (exit 0) when `my-agent:my-agent`, `my-agent:monitor` and `my-agent:mock-up` are all listed and my-agent is loaded from one folder; `Outcome: problem` (exit 1) names what is missing or doubled; `Outcome: not run <cause>` (exit 3, one line) for one of these causes: no `claude` binary, timeout, `claude` refused to start, no init event, the init event lacks `plugins`, its `plugins` is not a list, or it lacks both `skills` and `slash_commands`. `claude` is started with no stdin. `tests/test_claude_skill_check.py` pins the parsing and the timeout path.
- **Codex:** `tools/codex-probe/probe.py check install <work folder> --root <repository> --version <version>` lists the skills of the installed plugin through Codex and requires `my-agent:my-agent` exactly once beside `my-agent:monitor`.

**Record documents**

- **Rule:** tests do not pin the wording of record documents: the blueprint (`docs/blueprint/`) and the handoff notes (`docs/handoff/`), because those records change after every task. The tests that pin the specification (the design, read by `test_arch_doc.py`, `test_agents.py` and `test_blueprint.py`) stay. A new pin that must match architecture text quotes the literal sentence in the test instead of reading a `docs/` file through a path.
