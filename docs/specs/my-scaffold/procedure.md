# Procedure

### Inspect

- Before anything is written, the skill checks what exists: `CLAUDE.md`, `AGENTS.md`, `.claude/` (every file in the rules folder is read), the raw-sources folder, `docs/`, the tests folder and `.gitignore`.
- It reads the build files of the stack (package, project and module files) to find the language, the framework, the build, test and lint commands, and the test framework.
- It looks at the source tree to find the areas (frontend, API, database and so on) and their paths.
- When the project is empty and the stack cannot be determined, it asks the person once: the main language or framework and the test tool. Without an answer it leaves TODOs and continues.

### Decide

Everything below is decided before a file is created.

- **Test layout:** it follows the convention of the stack. An existing test layout is kept.
- **Test data location:** where fixtures live in that layout.
- **Areas:** the list of areas and the real path of each. They are written as the unit list file `.claude/rules/project-units.md` (`project-layout.md`, "Units"). A project with no distinct areas has none, and no unit list.
- **Spec naming:** `yyyy-mm-dd-<slug>.md`, the one form of the layout contract (`project-layout.md`, "Names").
- **Existing source material:** when the project already keeps external documents in a folder, they are not moved. The library rule file and the Layout of `CLAUDE.md` point at that folder instead of a new raw-sources folder, and the report says so.
- **Monorepo:** only the repository root is scaffolded. No per-package `CLAUDE.md` is created; the packages are listed in the final report so the person can decide.

### Protect existing files

- An existing file is never overwritten.
- An existing `CLAUDE.md` keeps its content; the skill asks the person before appending only the missing parts (pointers to the rules, specs, raw sources and library).
- `AGENTS.md` is not copied. A new `CLAUDE.md` imports it at the top and adds only what `AGENTS.md` does not cover. An existing `CLAUDE.md` that does not import it is named in the final report, not changed.
- A rule file that already covers a topic under another name means the matching new rule file is not created; the final report names the existing file as the reason for skipping.

### Create

- Files are created from the templates, with the real commands, paths and stack found in the first two steps.
- The created `CLAUDE.md` carries the version stamp; see `created-files.md`, "CLAUDE.md".
- An angle-bracket placeholder never remains in a created file; see `created-files.md`, "Placeholders".
- The decided areas are written as the unit list file, and each gets its own rule file in its unit folder, scoped to its real path. The four common rule files go in `.claude/rules/common/`.
- A folder that would otherwise be empty gets an empty keep file that keeps it in version control.
- Files already in the raw-sources folder are listed in its index as not refined yet, and the report mentions them.

### Ignore list

- The personal notes file and the local settings file of Claude Code are added to the ignore list when missing.
- The raw-sources folder is not added: whether raw sources are committed is the person's decision.

### Final report

The skill does not commit. It reports briefly, in the person's language:

- the files created, and the files skipped because they already existed, each with the reason;
- the remaining TODOs;
- the monorepo packages left unscaffolded, if any;
- how to use the raw-sources folder (drop a source in, then ask for it to be refined into the library), the existing sources not yet refined, and one open question for later: sources that are large, licensed or confidential may be better ignored, and their index row then still records where to get them;
- how to verify loading: always-loaded files show up in the memory view right away, path-scoped rules load only after a matching file is touched, and a path-scoped rule that does not appear needs its path pattern fixed;
- the next step: writing the first feature spec together, from the spec template.

Detail: `plugins/my-scaffold/skills/my-scaffold/SKILL.md`
