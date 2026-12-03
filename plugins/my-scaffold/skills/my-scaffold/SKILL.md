---
name: "my-scaffold"
description: "Use to set up a project's Claude Code working structure (CLAUDE.md, .claude/rules, specs, decisions, backlog, ref sources, library, tests). Triggers: /my-scaffold, Claude Code 구조 세팅, 뼈대 만들어줘. Not for generating app code or initializing a framework."
---

# my-scaffold

Create the structure below in the current project. Principle: **keep what always loads short; let everything else be read on demand.**

This skill sets up the Claude Code working structure only. It does not generate application code, run framework initializers (create-next-app, cargo new, ...), or install dependencies. If the user wants those, say so and do only the structure.

```
project/
├── CLAUDE.md                # index, under 200 lines
├── CLAUDE.local.md          # personal notes (gitignored)
├── .claude/
│   ├── rules/
│   │   ├── project-units.md # the unit list (the areas); always loaded, no paths
│   │   ├── common/
│   │   │   ├── workflow.md  # always loaded
│   │   │   ├── testing.md   # paths: test files
│   │   │   ├── specs.md     # paths: docs/specs/**, docs/decisions/**
│   │   │   └── library.md   # paths: ref/**, docs/library/**
│   │   └── <unit>/<unit>.md # paths: that unit's area (e.g. frontend/frontend.md)
│   ├── skills/              # not split per unit
│   └── agents/              # not split per unit
├── ref/                     # raw external documents and sources, kept as received
│   └── INDEX.md             # where each source came from, and what it was refined into
├── docs/
│   ├── specs/_TEMPLATE.md   # spec files go in common/ or <unit>/
│   ├── decisions/_TEMPLATE.md   # records go in common/ or <unit>/
│   ├── backlog/README.md    # open work: item format; items go in common/ or <unit>/
│   └── library/             # refined knowledge; this is what gets read during work
│       ├── INDEX.md
│       ├── domain/          # business and domain knowledge
│       └── external/        # external systems, APIs, libraries, standards
└── tests/ (follows stack conventions)
```

The two knowledge folders have different jobs. `ref/` holds sources exactly as they arrived (vendor docs, API references, PDFs, exported pages, sample code); nothing in it is edited. `docs/library/` holds what was refined out of those sources for this project: short, organized, and traceable back to `ref/`. Day-to-day work reads the library, not `ref/`.

## Procedure

1. **Inspect before writing**
   - Check what already exists: `CLAUDE.md`, `AGENTS.md`, `.claude/` (read every file in `.claude/rules/`), `ref/`, `docs/`, `tests/`, `.gitignore`.
   - Read package.json, pyproject.toml, go.mod, Cargo.toml, build.gradle, etc. to find the language, framework, build/test/lint commands, and test framework.
   - Look at the source tree to identify areas (frontend, API, DB, ...) and their paths.
   - If the project is empty and the stack can't be determined, ask the user once: main language/framework and test tool. If there is no answer, leave TODOs and continue.

2. **Decide before creating anything**
   - **Test layout**: follow the stack's convention. If a test layout already exists, keep it.
     - JS/TS: unit tests next to source (`*.test.ts(x)`), E2E in `tests/e2e/`.
     - Python: `tests/unit/`, `tests/integration/`, `tests/fixtures/`.
     - Go: `*_test.go` next to source, integration tests in `tests/integration/`.
     - Java/Kotlin: the build tool's standard (`src/test/...`).
     - Otherwise: `tests/unit/`, `tests/integration/`, `tests/fixtures/`.
   - **Test data location**: where fixtures live in that layout (e.g. `tests/fixtures/`, `__fixtures__/` next to the test, `testdata/` in Go).
   - **Areas**: the list of areas and the real path of each. They are the units of the project and are written as the unit list `.claude/rules/project-units.md` (step 4). If there are no distinct areas, there are none and no unit list: the folders stay flat.
   - **Spec file naming**: `yyyy-mm-dd-<slug>.md` (e.g. 2026-12-03-login.md), the date the spec is written. A name already used anywhere in the repository takes `-b`, `-c` after the slug.
   - **Existing source material**: if the project already keeps external documents somewhere (`references/`, `vendor-docs/`, `docs/external/`, ...), do not move them. Point `library.md`'s `paths` and CLAUDE.md's Layout at that folder instead of creating `ref/`, and say so in the report.
   - **Monorepo**: scaffold the repository root only. Do not create per-package CLAUDE.md files; list the packages in the final report so the user can decide.

3. **Protect existing files**
   - Never overwrite an existing file. If CLAUDE.md already exists, keep its content and ask the user before appending only the missing parts (pointers to rules, specs, ref, library).
   - **AGENTS.md**: Claude Code reads CLAUDE.md, not AGENTS.md. If AGENTS.md exists, do not copy its content. When creating CLAUDE.md, put `@AGENTS.md` at the top and add only what AGENTS.md doesn't cover. If CLAUDE.md also exists and doesn't import it, mention that in the report instead of changing it.
   - **Existing rules**: if a file in `.claude/rules/` already covers the same topic under another name (e.g. `tests.md`, `spec-rules.md`), do not create the corresponding new file. Report it as skipped and name the existing file.

4. **Create files** from the templates below, filled in with the real commands, paths, and stack from steps 1–2.
   - Stamp the version: the CLAUDE.md this skill creates carries the comment `<!-- scaffolded by my-scaffold vX.Y.Z on YYYY-MM-DD -->`, with this skill's current version (the `version` in this plugin's `.claude-plugin/plugin.json`, two folders above this SKILL.md's folder) and today's date. When appending to an existing CLAUDE.md (with the user's approval), add the same comment next to the appended part.
   - No angle-bracket placeholders may remain in a created file. For a value you can't determine, either drop the line or write `TODO: what is missing`. In CLAUDE.md's Commands section, drop unknown commands rather than leaving a placeholder.
   - The `_TEMPLATE.md` files and the example rows in the two INDEX.md files are the exception: they keep their placeholders.
   - With areas decided in step 2, create `.claude/rules/project-units.md` (template below) and, for each area, `.claude/rules/<unit>/<unit>.md` with `paths` set to its real path. The four common rule files go in `.claude/rules/common/`; without areas they go flat in `.claude/rules/`.
   - Put a `.gitkeep` in folders that would otherwise be empty (`.claude/skills/`, `.claude/agents/`, `docs/library/domain/`, `docs/library/external/`, new test subfolders).
   - Do not refine anything during scaffolding, even if `ref/` already has files. List them in `ref/INDEX.md` with `Refined into` left as `-` and mention them in the report.

5. **.gitignore**: add `CLAUDE.local.md` and `.claude/settings.local.json` if missing. Do not add `ref/`; whether raw sources are committed is the user's call (see the report).

6. **Finish**: do not commit. Report briefly to the user, in the user's language:
   - files created, and files skipped because they already existed (with the reason)
   - remaining TODOs
   - monorepo packages left unscaffolded, if any
   - `ref/`: how to use it (drop a source in, then say "refine this into the library"), any existing sources not yet refined, and one question to decide later: sources that are large, licensed, or confidential may be better gitignored, in which case their `ref/INDEX.md` row still records where to get them
   - how to verify loading: always-loaded files show up in `/memory` right away; path-scoped rules load only after Claude touches a matching file, so open a test file (or a spec) first and then check `/memory`. If a path-scoped rule doesn't appear, its `paths` pattern needs fixing
   - next step: say "let's write the first feature spec together" and Claude will interview them using `docs/specs/_TEMPLATE.md`

## Templates

The rule-file headings below show the file name only. With areas the file is in `.claude/rules/common/`; without areas it is directly in `.claude/rules/`.

### CLAUDE.md

~~~markdown
# <Project name>

<!-- Maintainer note: keep this file under 200 lines. Put detailed rules in .claude/rules/. -->
<!-- scaffolded by my-scaffold vX.Y.Z on YYYY-MM-DD -->

## Overview
<2–3 lines on what the project does>

## Stack
- <language / framework / key libraries>

## Commands
- Install: `<command>`
- Dev server: `<command>`
- All tests: `<command>`
- Single test: `<command>`
- Lint/format: `<command>`

## Layout
- `src/` — <description>
- `tests/` — tests (rules: .claude/rules/common/testing.md)
- `docs/specs/` — feature specs. Always read the relevant spec before implementing a feature
- `docs/decisions/` — architecture decision records (ADRs)
- `docs/backlog/` — open work, one item per file (item format: `docs/backlog/README.md`)
- `docs/library/` — refined domain and external knowledge. When needed, start from `docs/library/INDEX.md`
- `ref/` — raw external documents and sources. Not for everyday reading; the library is refined from these
~~~

Without areas, write the path as `.claude/rules/testing.md`.

Note: never `@`-import library or ref files or other large docs; mention their paths in backticks as above (an import loads the whole file every session). `@AGENTS.md` is the one allowed import.

### CLAUDE.local.md

Heading only. This file loads every session, so don't fill it with placeholder text.

~~~markdown
# Personal notes (not committed)
~~~

### .claude/rules/project-units.md (no paths, always loaded)

~~~markdown
# Project units

- Unit: <name> <- <path pattern>, <path pattern>
~~~

One line per area decided in step 2: the unit name (lowercase English, digits, hyphens; not `common`) and the area's real path patterns. Names no owner; ownership belongs in CODEOWNERS. Records, specs and rule files of the project go in `common/` or in the folder of the unit whose files the work changed (`common/` when it changed several units or none). Without areas, skip this file.

### .claude/rules/workflow.md (no paths, always loaded)

~~~markdown
# Workflow

## Specs
- New features and behavior changes start only when a spec exists in docs/specs/. If none exists, propose writing one together first
- Bug fixes, typos, and behavior-preserving refactors may proceed without a spec
- Don't invent behavior the spec doesn't define; ask instead

## Implementation
- One acceptance criterion (AC) at a time: write the test first → confirm it fails → implement → confirm it passes
- Before finishing, run the full test suite and lint, and confirm they pass
- Include the spec ID in commit messages (e.g. "LOGIN-R2: add lockout")

## Knowledge
- For domain or external knowledge, read docs/library/ first, starting from docs/library/INDEX.md
- ref/ holds the raw sources the library is refined from. Open it only when the library doesn't answer the question or when asked to refine a source; then put what you learned into the library rather than leaving it in the conversation
- Never edit files in ref/

## Records
- Write a decision record in docs/decisions/ when a choice is costly to reverse or constrains later work: adopting or replacing a library or framework, changing the data model or a public API, choosing an architecture pattern, a deliberate trade-off (e.g. speed over consistency). Routine implementation choices don't need one
- Open work left for later (a deferred fix, a check still to do, a review finding left open) goes to docs/backlog/ as one item file, following docs/backlog/README.md. Delete the item when it is settled
- Add domain knowledge learned during implementation to docs/library/domain/ and register it in INDEX.md with one line
- If the implementation diverges from the spec, update the spec
- If a spec and a decision record conflict, don't pick one. Stop and ask the user, then update whichever is outdated: fix the spec, or write a new decision record that supersedes the old one

## Keeping docs current
- docs/library/ and CLAUDE.md describe the present. When you find content there that no longer matches the code or its source (a command, a path, a domain fact), fix it in the same piece of work and tell the user what changed. Remove a library file that no longer applies, along with its INDEX.md row
- Decision records are the exception: they are history, so never edit or delete them to tidy up. Only their status changes, when a new record supersedes them
~~~

### .claude/rules/testing.md

~~~markdown
---
paths:
  - "tests/**"
  - "**/*.test.*"
  - "**/*.spec.*"
  - "**/*_test.*"
---
# Testing rules
- Framework: <test tool>
- Put the acceptance criterion ID in the test name: `LOGIN-AC2: locks after 5 failed attempts`
- Each test verifies one behavior
- Use mocks only at external boundaries (network, time, external APIs)
- Test data lives in <test data location decided in step 2>
- Never delete or skip a failing test to make the suite pass
~~~

Reduce `paths` to the patterns this project actually uses, and write the real test data location.

### .claude/rules/specs.md

~~~markdown
---
paths:
  - "docs/specs/**"
  - "docs/decisions/**"
---
# Spec writing rules
- File name: `yyyy-mm-dd-<slug>.md` (e.g. 2026-12-03-login.md), in the unit folder or `common/`. The name is unique in the whole repository: check it, and add `-b`, `-c` after the slug when it is taken
- Each spec has an uppercase prefix (e.g. LOGIN)
- Requirement IDs: `<PREFIX>-R<n>`; acceptance criterion IDs: `<PREFIX>-AC<n>`
- Each acceptance criterion lists its related requirement IDs in parentheses
- **Never renumber.** Don't delete retired items; keep them as `~~LOGIN-R3~~ (retired: reason)`
- New items take the next number after the last one
- Status values: draft | confirmed | in progress | done

# Decision record rules
- File name: `yyyy-mm-dd-<slug>.md` (e.g. 2026-12-03-use-postgres.md), in the folder of the unit whose files the task changed, or `common/` for several units or none. The name is unique in the whole repository: check it, and add `-b`, `-c` after the slug when it is taken. Cite a record by its file name. Without areas, the file sits directly in docs/decisions/
- One decision per file. Start from docs/decisions/_TEMPLATE.md
- An accepted record is not rewritten. When a decision changes, write a new record, and change only the old one's status to `superseded (→ <file name>)` pointing at the new one; a record replaced only in part gets the line `Superseded in part by <file name>`
- A task that changes the status line of a record in another unit's folder names that record in its final report
- Alternatives considered must say why each was rejected
- Before accepting a record, check it against existing specs; if it changes specified behavior, update the spec first
~~~

Without areas, `specs.md` goes flat in `.claude/rules/` and the name rules drop the unit folder.

### .claude/rules/library.md

~~~markdown
---
paths:
  - "ref/**"
  - "docs/library/**"
---
# ref/ (raw sources)
- Files stay exactly as received. Don't edit, reformat, or summarize them in place
- When a source is added, register it in ref/INDEX.md: file, origin (URL or who provided it), version or date retrieved
- A newer version of a source goes in as a new file (e.g. `payments-api-v3.pdf` next to `payments-api-v2.pdf`). Remove the old one only after the library files built on it have been re-refined
- Group by origin when the folder grows: `ref/<vendor-or-system>/...`

# Refining ref/ into docs/library/
- Refine for this project, not for completeness: keep what the code and specs here need, leave out the rest
- Organize by topic, not by source. One library file may draw on several sources, and one source may feed several library files
- Write in your own words and structure. Keep exact only what must be exact: API signatures, field names, limits, error codes, numbers, and wording a requirement depends on
- Put domain and business knowledge in `domain/`; external systems, APIs, libraries, and standards in `external/`
- Every library file refined from a source starts with a source line:
  `Source: ref/<file> (<version or date>), refined YYYY-MM-DD`
  List each source if there are several. Knowledge that came from implementation work instead has `Source: implementation` and names the spec or code it came from
- If the source is unclear or contradicts itself, say so in the library file under `Open points` instead of guessing
- After refining, update both indexes: add or update the row in docs/library/INDEX.md, and fill `Refined into` in ref/INDEX.md

# When they disagree
- The source is the authority on what the external party says; the library is the authority on what this project relies on. If a library file contradicts its source, the library file is wrong: fix it and tell the user
- When a source is replaced by a newer version, re-refine the library files listed against it in ref/INDEX.md and update their source lines
~~~

If step 2 found an existing source folder, use its path instead of `ref/` throughout this file.

### .claude/rules/<unit>/<unit>.md (e.g. frontend/frontend.md)

~~~markdown
---
paths:
  - "<area path>/**"
---
# <Area> rules
- <framework and language>
- <styling approach>
- <state management / data access approach>
- <file and folder conventions>
~~~

Fill these from conventions actually used in the codebase. Drop lines you can't confirm or mark them `TODO:`.

### ref/INDEX.md

~~~markdown
# Source index

Raw external documents and sources, kept as received. Don't edit them.
Every file here has a row. `Refined into` lists the library files built from it; `-` means not refined yet.
A source that is not stored in the repository (too large, licensed, confidential) still gets a row, with where to obtain it in `Origin`.

| File | Origin | Version / retrieved | Refined into |
|---|---|---|---|
| <file> | <URL or provider> | <version or YYYY-MM-DD> | docs/library/external/<file>.md |
~~~

### docs/specs/_TEMPLATE.md

~~~markdown
# <Title>

- Status: draft
- Prefix: <PREFIX>

## Background / Goal
<why it's needed, what it achieves>

## Scope
- In:
- Out:

## Requirements
- <PREFIX>-R1:

## Acceptance criteria
- <PREFIX>-AC1: <verifiable statement> (R1) → test: <file path>

## Open questions
-
~~~

### docs/decisions/_TEMPLATE.md

~~~markdown
# <Decision title>

- Status: proposed | accepted | superseded (→ <file name>)

## Context
## Decision
## Alternatives considered
## Consequences
~~~

### docs/backlog/README.md

~~~markdown
# Backlog

Open work, one item per file.

- File name: `yyyy-mm-dd-<slug>.md`, the date it is written, in `common/` or the folder of the unit whose files the work changed. The name is unique in the whole repository; a taken name gets `-b`, `-c` after the slug. Without areas, the file sits directly in this folder.
- The file has a title line, `- Kind:` (`next`: work or a check still to do; `review`: a review finding left open) and `- From:` (the work that left it open), then the item text.
- Delete the file when the item is settled. What was done is in git.
~~~

### docs/library/INDEX.md

~~~markdown
# Library index

Refined knowledge for this project. Read only the files you need. When adding a file, register it here with one line.
Keep each file under 40,000 characters; split by topic if it grows larger.
If a file is out of date, fix it; if it no longer applies, delete it and its row here.
Raw sources are in `ref/` (see `ref/INDEX.md`); each file here names its source on its first line.

| File | Contents |
|---|---|
| domain/<file>.md | <one-line description> |
| external/<file>.md | <one-line description> |
~~~

## Changelog

When this skill is changed, raise the `version` in this plugin's `.claude-plugin/plugin.json` (the only place the version is kept; the stamp reads it from there), and add one line here, newest first. Patch (0.0.x): wording or fixes that don't change what gets created. Minor (0.x.0): a new or changed file, folder, or rule. Before 1.0.0 a change that makes projects scaffolded by earlier versions need migration also raises the minor part; from 1.0.0 on it raises the major part (x.0.0).

- 0.3.0 (2026-12-03): areas become units in `.claude/rules/project-units.md`; rules, specs, decisions and backlog items go in `common/` or a unit folder; specs, decisions and backlog items are named `yyyy-mm-dd-<slug>.md`, unique in the repository with `-b`, `-c`, and cited by file name; the numbering line, the record number and the `- Date:` line are gone; partial supersede lines. Projects scaffolded by 0.2.0 need migration.
- 0.2.0 (2026-12-02): docs/backlog/ with a README that holds the item format and the numbering line; CLAUDE.md Layout and the workflow rule name it. The paths and formats other tools may rely on follow the shared project layout.
- 0.1.0 (2026-11-30): first release as the my-scaffold plugin. CLAUDE.md index, rules (workflow, testing, specs, library, area), specs and decisions templates, ref/ raw sources refined into docs/library/.