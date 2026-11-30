# 013: Repository documents, plugins and versioning

- Date: 2026-11-30
- Status: accepted

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- The feature pages' walkthrough nodes keep the phase digit (two nodes per phase show the same digit); only the phase and step sentence uses the letters — chosen at Plan Review (261120-tray-step-letters)
- The step sweep covers the rule files, the hosts files, the scenario docs, the design docs and the architecture page generator; the mock-up skill is outside it because its steps are its own procedure steps (261125-reduce-l1-cost)
- A design file states the standard only (what is guaranteed, who may do what, what is asked or denied, caps, accepted limits) and names on a `Detail` line the runtime file that owns the execution detail; where the old text and the runtime disagreed, the design follows the runtime; no file exceeds 15,000 characters, and 4.4 is three files (`gates.md`, `gates-guards.md`, `gates-g3.md`) (direct-261130-docs-rules)

## Alternatives considered

Not done, by decision:

- The repository does not name other tools or their features (261117-notepads-learnings-handoff)
- A `data_dir` or `task_dir` setting value that contains a `'` is not supported — the skill passes `'${user_config.*}'` single-quoted so an unsubstituted placeholder reaches the script as text (direct-261127-maintenance-split)

## Consequences

What later work must keep:

- A release puts the feature and the version-location changes in one commit (261117-notepads-learnings-handoff)
- Push only to the branch the person named for the task; `main` only with the person's explicit permission; no pull request unless asked; version tags are reported as local commands, not pushed (261125-reduce-l1-cost)
