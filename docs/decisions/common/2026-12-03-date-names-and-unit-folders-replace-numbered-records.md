# Date names and unit folders replace numbered records

- Status: accepted

## Context

The records of a project were kept as flat folders of numbered files: `docs/decisions/` and `docs/backlog/` held files named with a running number and a slug, the backlog README carried a numbering line, and a superseded record named its replacement by number. Concurrent branches can take the same next number, and a record could not be told apart by unit.

## Decision

This record replaces in part the records named below. In place of numbered names, the numbering line and the numbered superseded forms, the layout uses:

- file names `yyyy-mm-dd-<slug>.md`, unique in the whole repository, with `-b`, `-c` after the slug for a name already used;
- one folder per unit plus `common/`, under `docs/decisions/` and `docs/backlog/`;
- citation of a record by its file name;
- the status `superseded (→ <file name>)` and the line `Superseded in part by <file name>`.

The backlog README holds no numbering line. The records it replaces in part are `2026-11-30-decision-records-replace-the-blueprint.md`, `2026-12-02-shared-project-layout-contract.md` and `2026-12-02-my-agent-writes-records-not-a-blueprint.md`; each states the old forms, and the rest of each stays accepted.

## Alternatives considered

- Keeping the running number and adding the date: rejected, because two branches still pick the same number and the file name would carry two keys.
- Date-only names without a repository-wide uniqueness rule: rejected, because a citation by file name must find one file.
- A single flat folder with a unit prefix in the name: rejected, because the unit folders let a tool read one unit's records alone.

## Consequences

- A citation names a file and finds it with a path search.
- A new record never needs the next number, so parallel work does not collide.
- The three records above carry the line pointing here and are otherwise unchanged.
