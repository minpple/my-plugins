# 008: Agent definitions and models

- Date: 2026-11-30
- Status: accepted

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- A format rule that the plan lint and the G1-B approval hook enforce in code (a check tag with one of four values on every criterion, a criterion mark on a command-checked criterion in a dev work unit, no coder file in the task records folder) is not restated in the plan-reviewer definition; plan-reviewer keeps the plan's-copy tag check, the coverage judgment, the General check-command check and the format rules the lint does not read — the person asked for it (261122-reduce-agent-prompt-size)
- The plan-reviewer's exemption for tasks whose criteria carry no tag was dropped because the code has no such exemption; the verifier still judges a criterion with no tag as before (261122-reduce-agent-prompt-size)
- A generated file is listed in the plan under the work unit that changes its source (a planner rule, not a change in the changed-files script) — the person chose it at Scope (261122-triage-open-feedback)
- The researcher's "Before you finish" pass is bounded per item, never by a turn count — the body is copied verbatim to the Codex and Antigravity agents, which have no maxTurns (direct-261127-maintenance-split)

## Alternatives considered

Not done, by decision:

- The researcher takes no decomposition, synthesis or confidence-and-gaps section from the deep-research template it was compared with — decomposition is the architect's job and synthesis the writer's (direct-261127-maintenance-split)

## Consequences

What later work must keep:

- Each L2 definition keeps a General, a Research and a Dev section, and the headings, profile headings and verdict lines that tests, scripts and the architecture page generator read stay as they are (261122-reduce-agent-prompt-size)
