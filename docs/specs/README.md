# Design

How my-agent is designed to work, one topic per file. Read them in this order; a section number (`4.4`, `4.7.2`) names the same section wherever another file or a test cites it.

A change to my-agent's behavior changes the design file here first, then the runtime rule files (`plugins/my-agent/skills/`, `l1-orchestration/`, the agent definitions, the hooks). The word "rule file" elsewhere in this repository means a runtime rule file of the plugin, not a file in this folder.

| File | Sections | Topic |
|---|---|---|
| `overview.md` | 0, 4.1, 4.1.1, 4.2 | Summary, principles, the four levels |
| `platform-facts.md` | 2 | The platform facts (`F<n>`) the design rests on |
| `steps-and-profiles.md` | 4.3 | The common steps and the three profiles |
| `gates.md` | 4.4 | The HITL gates, popups, gate reports, the G1-B hard gate, G2 actions, storing the deliverable |
| `gates-guards.md` | 4.4 | The guard hooks, the permission and git guards, accepted limits |
| `gates-g3.md` | 4.4 | G3 choices, verdict freshness, the commit after G3, task branch cleanup |
| `agents.md` | 4.5, 4.5.1 | Agent definitions, loading as a plugin |
| `delegation.md` | 4.6 | Choosing a delegation method, unit copies |
| `file-layout.md` | 4.7 | Plugin and task-folder files |
| `skill-layout.md` | 4.7.1 | `SKILL.md`, arguments, profile flags |
| `run-log.md` | 4.7.2, 4.7.3 | Run-log records, task IDs |
| `monitor.md` | 4.7.4 | Running the monitor |
| `blueprint-and-coder-notes.md` | 4.7.5, 4.7.6 | The project blueprint, coder notes |
| `failure-handling.md` | 4.8 | Failure handling |
| `change-requests.md` | 4.8.1 | Change requests during a task |
| `resume-and-task-location.md` | 4.8.2, 4.9, 4.10 | Resume, concurrent tasks, abort, task location, asynchronous HITL, an example run |
| `maintenance.md` | 4.11 | Maintenance interventions |
| `security.md` | 4.12 | Security |
| `testing.md` | 4.13 | Testing of the plugin |
| `hosts.md` | 4.14, 4.15 | The Codex and Antigravity host layers |
| `out-of-scope.md` | 5 | What the design leaves out |

Each file states the standard and names, on a `Detail:` line, the runtime file or code that owns the execution detail. `F<n>` names a platform fact in `platform-facts.md`.

A new, renamed or removed file changes this table, `DESIGN_FILES` in `tools/build-docs.py` and `FILES` in `plugins/my-agent/tests/test_arch_doc.py` together; `test_arch_doc` compares them.
