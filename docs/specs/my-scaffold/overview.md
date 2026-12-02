# Overview

### Summary

my-scaffold sets up a project's Claude Code working structure in the current project: `CLAUDE.md`, `.claude/rules`, specs, decisions, the backlog, ref sources, the library and tests.

- **Principle:** keep what always loads short, and let everything else be read on demand.
- The skill creates structure only. What it creates is in `created-files.md`; how a run goes is in `procedure.md`.
- The skill is triggered by the command `/my-scaffold` or by a request to set up the structure or a skeleton for Claude Code.

### What the skill does not do

- It generates no application code.
- It runs no framework initializer (for example `create-next-app` or `cargo new`).
- It installs no dependencies.
- If the person wants any of these, the skill says so and does only the structure.
- It does not commit.
- It refines nothing during scaffolding, even when the raw-sources folder already holds files.
- In a monorepo it creates no `CLAUDE.md` per package.

### Target structure

The created tree, with the root of the project as the top:

```
project/
├── CLAUDE.md                # index, under 200 lines
├── CLAUDE.local.md          # personal notes (gitignored)
├── .claude/
│   ├── rules/
│   │   ├── project-units.md # the unit list, always loaded
│   │   ├── common/          # workflow, testing, specs, library
│   │   └── <unit>/          # one rule file per area
│   ├── skills/
│   └── agents/
├── ref/                     # raw sources, kept as received
│   └── INDEX.md
├── docs/
│   ├── specs/               # with the spec template; common/ and one folder per unit
│   ├── decisions/           # with the decision-record template; the same folders
│   ├── backlog/             # open work, with its README; the same folders
│   └── library/             # refined knowledge
│       ├── INDEX.md
│       ├── domain/
│       └── external/
└── tests/                   # follows the stack's convention
```

- The tree shows a project with areas. A project without areas keeps flat folders: no `project-units.md`, no `common/` or unit folders.
- The test folder follows the convention of the stack, or the layout that exists.
- Each area rule file exists only for an area that the project has.
- An existing source folder replaces `ref/`; see `procedure.md`, "Decide".
- The paths and formats of the specs, decisions and backlog folders that other tools may rely on are in `project-layout.md`.

### The two knowledge folders

- **Raw sources:** the folder `ref/` holds sources exactly as they arrived (vendor documents, API references, PDFs, exported pages, sample code). Nothing in it is edited.
- **Library:** the folder `docs/library/` holds what was refined out of those sources for this project: short, organized and traceable back to the raw sources.
- Day-to-day work reads the library, not the raw sources. The raw sources are opened only when the library does not answer, or to refine a source.
- The two indexes and the rule file that tie them together are in `created-files.md`, "Knowledge indexes", "Rule files".

### Versioning

- The version of my-scaffold is kept only in the plugin manifest. The version stamp of a created `CLAUDE.md` reads it there.
- A change that does not alter what gets created (wording, a fix) raises the patch part.
- A new or changed file, folder or rule raises the minor part.
- Before 1.0.0 a change that makes projects scaffolded by earlier versions need migration raises the minor part. From 1.0.0 on it raises the major part.
- The old numbered format is not supported.
- The skill document keeps one changelog line per version, newest first. The design files hold no entries.

Detail: `plugins/my-scaffold/skills/my-scaffold/SKILL.md`, `plugins/my-scaffold/.claude-plugin/plugin.json`
