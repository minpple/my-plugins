# Design

How my-agent is designed to work, one topic per file. Read them in this order. A part of a design file is cited by place: `<file>.md` for a whole file or its only topic, `<file>.md, "<section title>"` for one titled part, and `"<section title>"` for a part of the same file; from outside this folder, `docs/specs/my-agent/<file>.md` or `docs/specs/my-agent/<file>.md, "<section title>"`. A section title is a heading, or a bold label that opens a paragraph, list item or table row; a cited title equals it, or equals it without a trailing parenthesised part, `:` or `.`.

A change to my-agent's behavior changes the design file here first, then the runtime rule files (`plugins/my-agent/skills/`, `l1-orchestration/`, the agent definitions, the hooks). The word "rule file" elsewhere in this repository means a runtime rule file of the plugin, not a file in this folder.

| File | Sections | Topic |
|---|---|---|
| `overview.md` | Summary, Source tags, Principles, The four-unit principle (Cowan 4±1), Structure: four levels | Summary, principles, the four levels |
| `platform-facts.md` | Platform facts that shape the design | The platform facts (`F<n>`) the design rests on |
| `steps-and-profiles.md` | Common steps and profiles | The common steps and the three profiles |
| `gates.md` | HITL gates | The HITL gates, popups, gate reports, the G1-B hard gate, G2 actions, storing the deliverable |
| `gates-guards.md` | G2 and the guards | The guard hooks, the permission and git guards, accepted limits |
| `gates-g3.md` | G3 and delivery | G3 choices, verdict freshness, the commit after G3, task branch cleanup |
| `check-run.md` | Check run | What a check run reads, keeps, narrows, skips and how long it lets a command run |
| `agents.md` | Agent definitions (`agents/` in the level folders), Loading as a plugin | Agent definitions, loading as a plugin |
| `delegation.md` | Choosing a delegation method | Choosing a delegation method, unit copies |
| `file-layout.md` | File layout | Plugin and task-folder files |
| `skill-layout.md` | Skill layout (`SKILL.md`) | `SKILL.md`, arguments, profile flags |
| `run-log.md` | run-log records: hooks record subagent calls automatically, Task ID rules | Run-log records, task IDs |
| `monitor.md` | Running the monitor | Running the monitor |
| `records-and-coder-notes.md` | Project records, Coder notes | The project records, coder notes |
| `failure-handling.md` | Failure handling | Failure handling |
| `change-requests.md` | Change requests during a task | Change requests during a task |
| `resume-and-task-location.md` | Resume · concurrent tasks · abort · task location, Asynchronous HITL, Example run | Resume, concurrent tasks, abort, task location, asynchronous HITL, an example run |
| `maintenance.md` | Maintenance interventions | Maintenance interventions |
| `security.md` | Security | Security |
| `testing.md` | Testing | Testing of the plugin |
| `hosts.md` | Host layer (Codex), Host layer (Antigravity) | The Codex and Antigravity host layers |
| `out-of-scope.md` | Out of scope | What the design leaves out |

Each file states the standard and names, on a `Detail:` line, the runtime file or code that owns the execution detail. `F<n>` names a platform fact in `platform-facts.md`.

A new, renamed or removed file changes this table, `DESIGN_FILES` in `tools/build-docs.py` and `FILES` in `plugins/my-agent/tests/test_arch_doc.py` together; `test_arch_doc` compares them.
