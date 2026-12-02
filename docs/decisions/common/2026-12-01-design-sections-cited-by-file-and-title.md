# Design sections are cited by file and title

- Status: accepted
- Superseded in part by 2026-12-01-design-files-per-plugin-folder.md

## Context

The design files in `docs/specs/` were cut from one architecture document and kept its section numbers in their headings (`### 4.11 Maintenance`). Other design files, docstrings, rule files, tests, the page generator and the public pages cited a design section by that number (`architecture 4.11`, `(4.4)`). A number did not say which file held the section, and a citation of a number that no file had any more was not noticed (261201-spec-section-numbers-removed).

## Decision

- No heading of a design file carries a section number, and no tracked file outside the record folders cites a design section by number.
- A citation names the file, and the section title when one titled part is meant:
  - inside `docs/specs/`: `<file>.md`, `<file>.md, "<section title>"`, or `"<section title>"` for a part of the same file;
  - outside `docs/specs/`: `docs/specs/<file>.md` or `docs/specs/<file>.md, "<section title>"`.
- A section title is the text of a Markdown heading of the file, or a bold label that opens a paragraph, list item or table row. A cited title matches the full title, or the title without a trailing parenthesised part and a trailing `:` or `.`; the match is case-sensitive and the start of a title alone does not match.
- `test_design_citations` holds both rules: it fails when a numbered heading or a number citation comes back, and when a citation names a design file that does not exist or a title that is not in the file it names.
- The record documents (`docs/decisions/`, `docs/backlog/`, `docs/archive/`) keep their old number citations. The table below reads them.

### Old section numbers

| Old number | Now |
|---|---|
| 0 | `overview.md`, "Summary" |
| 2 | `platform-facts.md` |
| 4.1 | `overview.md`, "Principles" |
| 4.1.1 | `overview.md`, "The four-unit principle" |
| 4.2 | `overview.md`, "Structure: four levels" |
| 4.3 | `steps-and-profiles.md` |
| 4.4 | `gates.md`; the guards and accepted limits are in `gates-guards.md`, G3, verdict freshness, the commit and branch cleanup in `gates-g3.md` |
| 4.5 | `agents.md`, "Agent definitions" |
| 4.5.1 | `agents.md`, "Loading as a plugin" |
| 4.6 | `delegation.md` |
| 4.7 | `file-layout.md` |
| 4.7.1 | `skill-layout.md` |
| 4.7.2 | `run-log.md` |
| 4.7.3 | `run-log.md`, "Task ID rules" |
| 4.7.4 | `monitor.md` |
| 4.7.5 | `blueprint-and-coder-notes.md`, "Project blueprint" |
| 4.7.6 | `blueprint-and-coder-notes.md`, "Coder notes" |
| 4.8 | `failure-handling.md` |
| 4.8.1 | `change-requests.md` |
| 4.8.2 | `resume-and-task-location.md` |
| 4.9 | `resume-and-task-location.md`, "Asynchronous HITL" |
| 4.10 | `resume-and-task-location.md`, "Example run" |
| 4.11 | `maintenance.md` |
| 4.12 | `security.md` |
| 4.13 | `testing.md` |
| 4.14 | `hosts.md`, "Host layer (Codex)" |
| 4.15 | `hosts.md`, "Host layer (Antigravity)" |
| 5 | `out-of-scope.md` |

## Alternatives considered

- Keeping the numbers and adding the file name beside each: rejected; two names for one section can disagree, and the number still has to be looked up.
- New numbers per file: rejected; a number again says nothing about the content and shifts when a section is added.
- A full path for citations inside `docs/specs/`: rejected; five design files are within 10 characters of the 15,000 limit, and the folder is already known there.
- Rewriting the record documents: rejected; an accepted record is not rewritten, and the archive is kept as it was.

## Consequences

- A citation is longer than a number. Where a design file reached its size limit, a repeated cross-reference or a reason clause was removed; four design files have under 10 characters of room (`agents.md`, `gates.md`, `resume-and-task-location.md`, `run-log.md`), so the next addition to one of them needs a cut or a split.
- Renaming a heading or a bold label that is cited breaks `test_design_citations` until the citations follow.
- The title check skips `plugins/my-scaffold/`: the `docs/specs/` paths there name the folder of the project that skill sets up.
- The identifiers `Q<n>`, `P<n>` and `C<n>` in code comments and the numbers of the archived monitor specification are not design section numbers and stay.
- The page generator cuts design sections by title at heading level 3, because several files repeat the section title in their `#` title.
