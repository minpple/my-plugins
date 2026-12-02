# One shared project layout contract, owned by my-scaffold

- Status: accepted
- Superseded in part by 2026-12-03-date-names-and-unit-folders-replace-numbered-records.md

## Context

my-scaffold creates a project's specs and decisions folders, and my-agent is about to write decision records and backlog items in place of `docs/blueprint/` (backlog 055). For that to work, both plugins have to agree on the paths and formats. Before this, my-scaffold created no backlog folder, and the formats were stated only in this repository's own CLAUDE.md and in my-scaffold's templates.

## Decision

- `docs/specs/my-scaffold/project-layout.md` is the one place that states the paths and formats a tool working in a scaffolded project may rely on: the specs folder, decision records (`NNN-slug.md`, the template lines, the status rules), the backlog (`NNN-slug.md`, the numbering line in `docs/backlog/README.md`, the `Kind:` and `From:` lines) and the `## Commands` section of `CLAUDE.md`.
- Dependency direction: my-scaffold states the layout and names no tool that uses it. my-agent follows the contract. A project without one of the folders still works, and only what relies on that folder is left out.
- my-scaffold creates `docs/backlog/README.md` (0.2.0), so a scaffolded project has every folder the contract names.
- `tests/test_project_layout.py` checks that the contract states each path and format, and that my-scaffold's templates write the same ones.

## Alternatives considered

- A shared folder `docs/specs/shared/`: rejected. my-scaffold creates the layout, so its design folder is where the layout belongs, and a new folder would also need its own index and citation checks.
- my-agent stating the formats itself: rejected. That makes two statements of one layout, which can drift apart, and it ties my-scaffold to my-agent.
- my-agent creating the backlog folder when it is missing: rejected. A tool that relies on the layout does not change the project's structure, so the folder comes from my-scaffold or from the person.

## Consequences

- A change to a path or format in the contract changes my-scaffold's templates and every tool that follows it, in the same change.
- The my-agent task that closes backlog 055 cites this contract instead of stating the formats again.
