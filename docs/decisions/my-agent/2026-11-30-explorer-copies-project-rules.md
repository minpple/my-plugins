# 016: explorer copies the project rules into explore.md

- Date: 2026-11-30
- Status: accepted

## Context

The architect, scope-reviewer and plan-reviewer judge from `explore.md`, not from the project's files. explorer was told to copy only the project blueprint; nothing made the rule files a project's `CLAUDE.md` or `.claude/rules/` name for a kind of work reach `explore.md`, so a plan could miss them (direct-261130-explorer-project-rules).

## Decision

- explorer reads `CLAUDE.md`, `.claude/rules/` and the rule files they name for the work the request involves, and copies the lines that apply, as written with `path:line`, under a new `## Project rules` section. It does not judge them.
- The architect keeps these lines. Scope Review and Plan Review judge a criterion or work unit against one as a BLOCKER unless the scope says the line changes, the same level as a blueprint line.
- Project rules alone do not make Explore run where a profile skips it.

## Alternatives considered

- Put the lines under the existing `## Constraints`: rejected, because that section holds facts explorer found in the code, and a judge can check "every line of this section is kept" only when the copied rule lines have a section of their own.
- Run explorer in every profile whenever the project has a `CLAUDE.md`, as the blueprint does: rejected, because nearly every project has one, so the skip for a request that is enough by itself would never apply; the coder and the reviewer already start with `CLAUDE.md` in context.

## Consequences

- A task whose Explore is skipped (`Skipped: <reason>`) has no `## Project rules` section; the plan then relies on the agents' own `CLAUDE.md` context.
- explorer decides which rule lines apply. A line it leaves out is not checked by the judges.
