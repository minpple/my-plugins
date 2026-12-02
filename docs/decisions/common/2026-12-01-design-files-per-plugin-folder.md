# 022: Design files sit in one folder per plugin

- Date: 2026-12-01
- Status: accepted

## Context

The repository ships three plugins, but `docs/specs/` was one flat folder that held only my-agent's design files. A design file of another plugin would have had no place of its own, and a citation such as `docs/specs/<file>.md` did not say which plugin the file belongs to (261201-specs-per-plugin-folder).

## Decision

- The design files sit in one folder per plugin under `docs/specs/`. my-agent's 21 design files are in `docs/specs/my-agent/`.
- `docs/specs/README.md` is the index: it names each plugin folder. The file table of a plugin is the `README.md` in its folder (`docs/specs/my-agent/README.md`).
- The citation form outside the plugin folder is `docs/specs/my-agent/<file>.md` or `docs/specs/my-agent/<file>.md, "<section title>"`. Inside a plugin folder the form is unchanged (`<file>.md`, `<file>.md, "<section title>"`, `"<section title>"`). Title matching is unchanged.
- `docs/specs/README.md` as a citation outside `docs/specs/` means the index; a citation of the file table names `docs/specs/my-agent/README.md`.
- A statement about all specifications keeps the folder name `docs/specs/`; a statement about my-agent's files names `docs/specs/my-agent/`.

## Reading earlier records

Records accepted before this one keep the old paths. In them, `docs/specs/<file>.md` means `docs/specs/my-agent/<file>.md`. The same holds for `docs/backlog/` items written before this record and for `docs/archive/`, except where an item was edited with the move.

## Alternatives considered

- Keeping the flat folder and prefixing file names with the plugin name: rejected; the names get longer in every citation and the folder still mixes plugins.
- A full path inside the design files: rejected; four design files are within 10 characters of the 15,000 limit, and the folder is already known there.
- Rewriting the earlier decision records: rejected; an accepted record is not rewritten.

## Consequences

- A citation outside `docs/specs/` is nine characters longer.
- A new plugin with design files gets a folder `docs/specs/<plugin>/` with its own `README.md`, and a line in `docs/specs/README.md`.
- `test_design_citations` checks the outside form and reports a citation of a file that does not exist in the folder it names.
