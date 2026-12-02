# Records migrated to unit folders and date names

- Status: accepted

## Context

The shared layout contract of `docs/specs/my-scaffold/project-layout.md` became per-unit and date-named: records sit in a folder per unit or in `common/`, are named `yyyy-mm-dd-<slug>.md`, and are cited by file name. This repository's decision records and backlog items were numbered and flat, and its one rule file sat directly under `.claude/rules/`, so the repository's own records check failed.

## Decision

- The units are my-agent and my-scaffold, listed in `.claude/rules/project-units.md`.
- Unit choice rule: a record goes to the unit whose files its decision lines govern. A record that spans both units, or none, goes to `common/`. This rule applied only to these past records, because the contract's rule (the files the task changed) could not be applied to them.
- A decision's name takes its date from the record's former `- Date:` line. A backlog item's name takes its date from the yymmdd of its `From:` task ID.
- A name is unique in the whole repository. Two backlog items took a `-b` suffix because another item already had the name: `2026-11-26-should-fix-plugins-my-agent-l1-b.md` and `2026-11-30-the-tag-my-agent-v0-38-b.md`.
- Titles, date lines, superseded lines and citations were rewritten once, by request, to the new names. The two decisions that had a fifth level-2 heading had it demoted to level 3, with no word changed.
- The design files in `docs/specs/` keep their topic names: they are design files, not dated feature specs.
- The rule file was generalized into `.claude/rules/common/direct-change.md`, the order for changing a plugin of this repository in a normal session.

## Alternatives considered

- The number kept inside the slug: rejected, because the contract has no number in a name.
- The commit date for backlog items: rejected, because the `From:` date is in every item and names the task that raised it.
- The rule file under `my-agent/`: rejected, because it covers both plugins.

## Consequences

- Old numbers no longer resolve. `git log --follow` finds the history of a moved file.
- A citation of an item that has no file stays as written.
- Later records and items follow the date-name form from the start.
