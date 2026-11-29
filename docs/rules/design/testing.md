# Testing

### 4.13 Testing

Each stage covers what the stage before it cannot. The commands, and which suite a change needs, are in the root `CLAUDE.md`; the principles for writing a test are in `docs/rules/policy/testing.md`.

| Stage | What it covers | Where | When it is rerun |
|---|---|---|---|
| **Probes** | A platform behavior the design would rest on. A temporary hook or session records the real input; a confirmed result becomes a platform fact `F<n>`, and only then is the rule or hook built on it. | `plugins/my-agent/tests/probe/`, `tools/codex-probe/` | When a new rule would rest on a behavior no `F<n>` states |
| **Unit tests** | Each hook's allow, ask and deny per input case; each script's output and exit code; the formats in `lib/`; the monitor's readers, endpoints and page. Inputs the probes collected serve as cases. | `plugins/my-agent/tests/`, `plugins/my-agent/monitor/tests/` | After every change to code, a hook or a script |
| **Text tests** | That the rule files, the agent definitions, the manifests, the host copies, the generated page and the design files state the rules the code and each other depend on. | `plugins/my-agent/tests/`, `tests/` (root) | After every change to a rule file, a definition, a design file or a page |
| **Load check** | That the manifest, the agent frontmatter and `hooks.json` load: `claude plugin validate --strict` (4.5.1). | The plugin folder and the repository root | After a change to any of the three |
| **Skill listing checks** | That a fresh session registers the plugin's skills, each exactly once: `tools/claude-skill-check.py` for Claude Code, `tools/codex-probe/probe.py` for Codex. | `tools/` | After a change to a skill, a manifest or a host copy |
| **Practice project** | A changed plugin in real sessions before it is installed: the plugin is loaded with `--plugin-dir`, so a bug in an `onFailure: block` hook cannot block other work. | `~/dev/labs/my-agent-sandbox/` | Before an install |
| **Scenarios** | One small task per profile, three in all, run from start to end with the person in the practice project. `check-run.py` on the finished task folder is the pass condition. | `plugins/my-agent/tests/scenarios/` | Whenever an L1 or L2 file changes (SKILL.md, phase and profile files, agent definitions) |
| **Judge checks** | That the verifier's verdict is right on fixed deliverables: four notes (one good, three broken) and five dev fixtures for the check record. Each run calls a real model, one fixture per call, under a budget cap. | `plugins/my-agent/tests/judge-fixtures/` | Whenever `verifier.md` or `reviewer.md` changes |

**Rules for every stage**

- A unit or text test builds its own temporary folders, the data folder included, and never touches a real task folder or `~/.my-agent-data`.
- A stage that needs a real session or a real model (probes, skill listing checks, scenarios, judge checks) is not part of a suite. It is run by hand.
- A scenario failure, or a popup the scenario file does not list, goes into `docs/blueprint/backlog.md` as a `[next]` line.
- A probe or check that could not run is reported as not run, with the cause. It is never counted as passed.

**Record documents**

- Tests do not pin the wording of record documents: the blueprint (`docs/blueprint/`) and the handoff notes (`docs/handoff/`). Those records change after every task.
- Tests may pin the specification (the design files in `docs/rules/design/`), the rule files and the generated pages.
- The documents in `docs/archive/` are not updated and not pinned.

**Open checks**

- None.

Detail: `CLAUDE.md`, `docs/rules/policy/testing.md`, and under `plugins/my-agent/`: `tests/scenarios/README.md`, `tests/judge-fixtures/run-judge-check.sh`, `tests/probe/results.md`, `l4-tools-guards/scripts/check-run.py`; `tools/claude-skill-check.py`, `tools/codex-probe/probe.py`
