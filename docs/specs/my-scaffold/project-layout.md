# Project layout

### Summary

- This file is the shared layout contract: the paths and formats of a scaffolded project that a tool working in the project may rely on. my-scaffold creates them; any other tool reads and writes them only as stated here.
- my-scaffold names no such tool. A tool that relies on the layout follows this file, and a project without one of these folders works without it.
- A change to a path or format here is a change for every tool that relies on it.

### Specs folder

- `docs/specs/` holds the feature specs, one file per feature, named by the one scheme chosen for the project (`created-files.md`, "Rule files").

### Decision records

- `docs/decisions/` holds one decision per file, named `NNN-slug.md`: a three-digit number and a lowercase hyphenated slug.
- A new record takes the next number after the highest number in the folder. Numbers are never reused.
- A record starts from `docs/decisions/_TEMPLATE.md`, which holds these lines in this order: the title line `# NNN: <Decision title>`, `- Date: YYYY-MM-DD`, `- Status: proposed | accepted | superseded (→ NNN)`, then the headings `## Context`, `## Decision`, `## Alternatives considered` and `## Consequences`. A written record keeps one status value.
- An accepted record is not rewritten. A changed decision is a new record, and the old record's status becomes `superseded (→ NNN)`, naming the new one.

### Backlog

- `docs/backlog/` holds the open work, one item per file, named `NNN-slug.md` like a decision record.
- `docs/backlog/README.md` states the numbering in the line `The highest number used so far is NNN.` A new item takes the number after it, and the line is updated in the same change. A number is not reused after its file is deleted. When the line is missing, the next number is the highest file number in the folder plus one, and the line is written.
- An item file has a title line, then `- Kind:` with `next` (work or a probe still to do) or `review` (a review finding left open), then `- From:` (the work that left it open), then the item text.
- Delete the file when the item is settled. What was done is in the project's history, not in the folder.

### Commands

- `CLAUDE.md` has a `## Commands` section with the commands to install, run, test (all tests and a single test) and lint the project. A command that is not known is left out.

Detail: `plugins/my-scaffold/skills/my-scaffold/SKILL.md`
