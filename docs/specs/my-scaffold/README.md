# Design

How my-scaffold is designed to work, one topic per file. Read them in this order. A part of a design file is cited by place: inside this folder, a bare file name with the quoted section title, as in `overview.md, "Summary"`; from outside this folder, the folder path form, `docs/specs/my-scaffold/overview.md` for a whole file and `docs/specs/my-scaffold/overview.md, "Summary"` for one titled part. A section title is a heading, or a bold label that opens a paragraph, list item or table row; a cited title equals it, or equals it without a trailing parenthesised part, `:` or `.`.

A change to my-scaffold's behavior changes the design file here first, then the skill document and the manifest (`plugins/my-scaffold/`). The skill document is the execution detail; these files state the standard.

| File | Sections | Topic |
|---|---|---|
| `overview.md` | Summary, What the skill does not do, Target structure, The two knowledge folders, Versioning | Purpose, limits, the created tree, the two knowledge folders, versioning |
| `procedure.md` | Inspect, Decide, Protect existing files, Create, Ignore list, Final report | The steps of a run and the questions to the person |
| `created-files.md` | CLAUDE.md, Personal notes file, Rule files, Knowledge indexes, Templates, Placeholders, Caps | What each created file must hold, and the caps |
| `project-layout.md` | Summary, Units, Specs folder, Names, Decision records, Backlog, Where a record goes, Commands | The shared layout contract: the paths and formats other tools may rely on |

Each topic file names the file that owns the execution detail on a `Detail:` line at its end. A new, renamed or removed file changes this table; `tests/test_scaffold_design.py` compares the table with the folder.
