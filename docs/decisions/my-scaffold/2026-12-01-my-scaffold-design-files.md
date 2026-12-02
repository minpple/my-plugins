# my-scaffold has design files that are changed first

- Status: accepted

## Context

my-agent has design files in `docs/specs/my-agent/`, and a change to a standard changes the design file before the rules. my-scaffold had only its skill document and its manifest, so what the skill guarantees and asks was written only in the skill text itself (261201-my-scaffold-specs).

## Decision

- The my-scaffold design files in `docs/specs/my-scaffold/` are the standard of the plugin. A change to a standard changes the design file first, then the skill document or the manifest.
- The design files hold the standard only, written from the current skill: what the skill sets up, what it asks and what it never does. They hold no history, dates or alternatives.
- `docs/specs/my-scaffold/README.md` is the file table of the folder. Its form and citations follow records 2026-12-01-design-sections-cited-by-file-and-title.md and 2026-12-01-design-files-per-plugin-folder.md: inside the folder `<file>.md, "<section title>"`, outside it `docs/specs/my-scaffold/<file>.md, "<section title>"`.
- The files are checked by `tests/test_scaffold_design.py` in the root suite: the table matches the folder, each file has a `Detail:` line, each file is at most 15,000 characters, and the citations inside and outside the folder resolve. `test_design_citations` in the plugin suite checks the citations made from other files, such as `CLAUDE.md`.

## Alternatives considered

- Leaving the skill document as the only standard: rejected; a change to the standard and a change to its wording cannot be told apart, and no test pins the standard.
- Putting the design in the plugin folder, `plugins/my-scaffold/`: rejected; record 2026-12-01-design-files-per-plugin-folder.md puts design files under `docs/specs/<plugin>/`, and the plugin folder is what gets installed.
- Reusing the my-agent checks for these files: rejected; they are tied to my-agent's file list and its generated page, so a separate test keeps the two folders independent.

## Consequences

- A change to how my-scaffold behaves starts in `docs/specs/my-scaffold/`.
- A new, renamed or removed design file also changes the table in `docs/specs/my-scaffold/README.md`.
- The skill document and the manifest can be changed without a design change only when no standard changes.
- The skill document keeps one changelog line per version, the owner's choice: it is the exception to "no version in SKILL.md" and "no separate change log", and the design files state the rule without entries.
- Non-goals: the architecture page stays my-agent only, my-scaffold is not added to the Codex marketplace, and no test checks the skill's own behavior (it has no code).
