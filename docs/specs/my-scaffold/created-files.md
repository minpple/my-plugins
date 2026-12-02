# Created files

### CLAUDE.md

- It is an index and stays under 200 lines. The template carries a comment that says so, and that comment is itself the standard of the created file.
- It holds the project name, an overview, the stack, the commands (install, dev server, all tests, single test, lint and format) and the layout. The layout names the source folder, the tests with their rule file, the specs, the decisions, the backlog, the library (starting from its index) and the raw sources (not for everyday reading).
- A command that cannot be determined is dropped, not left as a placeholder.
- It carries a version stamp: a comment with the current version of the skill and the date of the run. The version is read from the plugin manifest. When parts are appended to an existing `CLAUDE.md` with the person's approval, the same comment is added next to the appended part.
- It never imports the library, the raw sources or any other large file with `@`: an import loads the whole file every session, so their paths are written in backticks. The import of `AGENTS.md` is the only import allowed.

### Personal notes file

- `CLAUDE.local.md` holds a heading only. It loads every session, so it carries no placeholder text.

### Rule files

- **Folders:** in a project with units (`project-layout.md`, "Units"), `workflow.md`, `testing.md`, `specs.md` and `library.md` go in `.claude/rules/common/`, and each unit's rule file goes in `.claude/rules/<unit>/<unit>.md`. The unit list `.claude/rules/project-units.md` is created with them. Without units, the rule files sit flat in `.claude/rules/`.
- **workflow:** no path scope, always loaded. It holds the rules for specs (a new feature or behavior change starts only when a spec exists; no invented behavior), implementation (one acceptance criterion at a time, test first, full suite and lint before finishing, spec ID in commit messages), knowledge (read the library first, open the raw sources only when needed, never edit them), records (when a decision record is written, open work left for later goes to the backlog, domain knowledge goes to the library, a spec that diverges is updated, a conflict between a spec and a record is asked, not decided) and keeping documents current (the library and `CLAUDE.md` describe the present; decision records are history and only their status changes).
- **testing:** scoped to the test files of the project, reduced to the patterns the project uses. It holds the framework, the acceptance criterion ID in the test name, one behavior per test, mocks only at external boundaries, the real test data location, and the rule never to delete or skip a failing test to make the suite pass.
- **specs:** scoped to the specs and decisions folders. It holds the spec rules (the name `yyyy-mm-dd-<slug>.md` with an example, an uppercase prefix, requirement and acceptance criterion IDs, never renumber, status values) and the decision-record rules (date names unique in the repository, one decision per file, an accepted record is not rewritten, alternatives with the reason each was rejected, a check against existing specs before accepting).
- **library:** scoped to the raw-sources folder and the library folder. It holds the rules for the raw sources (kept as received, each registered in the index, a newer version as a new file), for refining into the library (for this project, by topic, in own words with exact values kept, a source line on each file, naming the spec or code for knowledge that came from implementation, open points stated), and for a disagreement between a library file and its source (the library file is fixed). When an existing source folder is used, its path replaces the raw-sources folder throughout.
- **area (unit):** one file per decided area, scoped to that area's real path. It holds the conventions actually used in the codebase; a line that cannot be confirmed is dropped or marked as a TODO.
- An existing rule file on the same topic means the matching file is not created; see `procedure.md`, "Protect existing files".

### Knowledge indexes

- **Raw-sources index:** a table of file, origin, version or retrieval date, and the library files refined from it. A dash means not refined yet. A source that is not stored in the repository still gets a row, with where to obtain it in the origin.
- **Library index:** a table of each library file and its contents. Each library file stays under 40,000 characters and is split by topic when it grows. A file that is out of date is fixed; a file that no longer applies is deleted with its row.
- The library index states that the raw sources are in the raw-sources folder, and that each library file names its source on its first line.
- Files already in the raw-sources folder get a row with the refined-into cell left as a dash.

### Templates

- **Spec template:** title, status, prefix, background and goal, scope (in and out), requirements, acceptance criteria that name the related requirements and a test file, and open questions.
- **Decision-record template:** title, status (proposed, accepted or superseded), context, decision, alternatives considered and consequences.
- **Backlog README:** the name form and the format of an item file. Both follow `project-layout.md`, "Backlog".

### Placeholders

- An angle-bracket placeholder never remains in a created file. An unknown value is dropped, or written as a TODO that says what is missing.
- The two templates and the example rows of the two indexes are the exception: they keep their placeholders.

### Caps

- The created `CLAUDE.md` stays under 200 lines.
- A library file stays under 40,000 characters.

Detail: `plugins/my-scaffold/skills/my-scaffold/SKILL.md`
