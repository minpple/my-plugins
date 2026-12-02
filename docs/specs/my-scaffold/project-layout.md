# Project layout

### Summary

- This file is the shared layout contract: the paths and formats of a scaffolded project that a tool working in the project may rely on. my-scaffold creates them; any other tool reads and writes them only as stated here.
- my-scaffold names no such tool. A tool that relies on the layout follows this file, and a project without one of these folders works without it.
- A change to a path or format here is a change for every tool that relies on it.

### Units

- `docs/specs/`, `docs/decisions/`, `docs/backlog/` and `.claude/rules/` each hold one folder per unit plus `common/`. Only the unit list file `.claude/rules/project-units.md` sits directly in `.claude/rules/`; `docs/decisions/_TEMPLATE.md` and `docs/backlog/README.md` sit directly in their folders.
- `.claude/skills/` and `.claude/agents/` are not split.
- A project without the unit list keeps the flat folders.
- The unit list is always loaded (no `paths`). It has one line per unit, in the form `- Unit: <name> <- <path pattern>, <path pattern>`. It names no owner: ownership belongs in CODEOWNERS.
- A unit is an area of my-scaffold: the unit list is the list of decided areas. A unit name is lowercase English, digits and hyphens, and is not `common`.

### Specs folder

- `docs/specs/` holds the feature specs, one file per feature, in the unit folder or `common/` (flat without the unit list), named as in "Names".
- A spec starts from the spec template, whose title line is `# <Title>`.

### Names

- Decision records, backlog items and spec files are named `yyyy-mm-dd-<slug>.md`: the date the file is written, then a lowercase hyphenated slug. There is no number.
- A name is unique in the whole repository; a shared date prefix is fine. A name already used anywhere in the repository takes `-b`, `-c` after the slug.
- Whoever writes a new record, item or spec checks the whole repository for the name.
- A record is cited by its file name.

### Decision records

- `docs/decisions/` holds one decision per file.
- A record starts from `docs/decisions/_TEMPLATE.md`, which holds these lines in this order: the title line `# <Decision title>`, `- Status: proposed | accepted | superseded (→ <file name>)`, then the headings `## Context`, `## Decision`, `## Alternatives considered` and `## Consequences`. There is no `- Date:` line: the date is in the file name. A written record keeps one status value.
- An accepted record is not rewritten. A changed decision is a new record, and the old record's status becomes `superseded (→ <file name>)`, naming the new one. A record replaced only in part keeps its status and gets the line `Superseded in part by <file name>`.

### Backlog

- `docs/backlog/` holds the open work, one item per file.
- `docs/backlog/README.md` states the item format and holds no numbering line.
- An item file has a title line, then `- Kind:` with `next` (work or a probe still to do) or `review` (a review finding left open), then `- From:` (the work that left it open), then the item text.
- Delete the file when the item is settled. What was done is in the project's history, not in the folder.

### Where a record goes

- A record, item or spec goes in the folder of the unit whose files the task changed. A task that changed files of several units, or of none, puts it in `common/`. A project without the unit list puts it directly in the flat folder.
- A task that changes the status line of a record in another unit's folder names that record in its final report, for that unit's owner.

### Commands

- `CLAUDE.md` has a `## Commands` section with the commands to install, run, test (all tests and a single test) and lint the project. A command that is not known is left out.

Detail: `plugins/my-scaffold/skills/my-scaffold/SKILL.md`
