# Decision records and a backlog folder replace the project blueprint

- Status: accepted
- Superseded in part by 2026-12-02-my-agent-writes-records-not-a-blueprint.md
- Superseded in part by 2026-12-03-date-names-and-unit-folders-replace-numbered-records.md

## Context

The record of this repository was `docs/blueprint/`: `features.md` (37 entries, 312 criteria, about 147,000 characters), `decisions.md` (270 lines, about 93,000 characters) and `backlog.md` (54 items). The two large files could not be read in part, and most of their lines repeated what the design files state.

## Decision

- `docs/decisions/` holds decision records in the format of the my-scaffold skill: `NNN-slug.md`, with date, status, context, decision, alternatives considered and consequences. The 270 lines were grouped by topic into records 001 to 014; a line that a design file already states (112) or that only reported a finished task (19) was left out, and 139 were kept.
- `docs/backlog/` holds one file per open item.
- `features.md` is not kept. Of its 312 criteria, five that were current standards no design file stated were added to `docs/specs/` (`blueprint-and-coder-notes.md`, `steps-and-profiles.md`, `delegation.md`, `gates-g3.md`); the others repeated a design file (159), were evidence or records (143), disagreed with a design file (4), or did not fit the size limit of `agents.md` (1).
- The principles for writing a test are in `CLAUDE.md` "Conventions", because a subagent starts with `CLAUDE.md` in its context but reads no file outside its work unit.
- The design files moved from `docs/rules/design/` to `docs/specs/`, and the policy file from `docs/rules/policy/` to `docs/policy/`.

All are the person's choices (direct-261130-decision-records).

## Alternatives considered

- One record per line of `decisions.md`: rejected, 270 files with mostly empty context and alternatives.
- Records only for choices that are costly to reverse: rejected, it drops the most lines.
- Changing the my-agent plugin in the same change: rejected, the plugin's blueprint feature touches the design, the rule files, the tests and the version, and goes through its own my-agent task.

## Consequences

- The my-agent plugin still writes `docs/blueprint/` in the task location after G3. Until the plugin is changed, a my-agent task run in this repository creates that folder again; its content is moved into a decision record or backlog items and the folder deleted before the commit (`docs/backlog/055-blueprint-feature-of-the-plugin.md`).
- Records 001 to 014 are grouped lists, not single decisions. A change to one line is a new record, and the old record gets a `Superseded in part by NNN` line.
