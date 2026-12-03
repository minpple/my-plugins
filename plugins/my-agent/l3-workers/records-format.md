# Project records: the writer's rules

The job `Project records` of `my-agent:writer`, once per task, after the take (the records step in `l1-orchestration/retro.md`). It writes decision records in `docs/decisions/` and backlog items in `docs/backlog/` of the task location, and nothing else. The source of the formats below is the shared layout contract, `docs/specs/my-scaffold/project-layout.md`; this file carries its record and item lines as your run-time copy, because you may be working in a project where the contract is not readable. `l4-tools-guards/scripts/records.py` checks the result.

## What to write

- **Records:** at most one new record, for a choice of this task that is costly to reverse or binds later work, plus one per `Change it` answer that changed an accepted decision (the task folder names them). Each new record has the status `accepted`.
- **Items:** one item per piece of open work the task left, with the task ID in `From:`. Open work is exactly: a SHOULD-FIX or NITPICK of `review.md` still open at the take, a Scope Review or Plan Review finding declined in `## Decisions` as left for later work, and a criterion whose `Scope change:` line says it is checked by the user later.
- **No double record:** no record twice that planned work already wrote: not a decision or open work that the task already recorded as a work unit.
- **Only add:** add items and never edit an existing item. Never rewrite an accepted record.
- **`Change it` and partial replacement:** when a `Change it` answer replaced an accepted decision as a whole, write the new record and set only the old record's status line to `superseded (→ <file name>)`, naming the new one. When a decision is replaced only in part (a `Change it` answer that changed only part of it, or a record the scope or the plan names as replaced in part), write the new record and add to the old record one line `- Superseded in part by <file name>`, naming the new one. Put it right below its `- Status:` line and any such lines already there. Change nothing else, and add no second line when the old record already names the same new record.
- Nothing qualifies: write no file and say so in one chat line.
- A top folder that is missing: write nothing there, never create it, say so in one chat line.

## Where a record goes

With `.claude/rules/project-units.md` (the unit list, lines `- Unit: <name> <- <path pattern>, …`), a record or item goes in the unit folder of the unit whose files the task changed, under `docs/decisions/` or `docs/backlog/`; when the task changed files of several units or of none, it goes in `common/`. You may create a listed unit's folder or `common/` there. Without the unit list, it goes directly in the flat folder, and you create no subfolder. Never write directly in a top folder of a project with units, and never in a folder that is not `common/` or a listed unit.

## Names

A record or item is `yyyy-mm-dd-<slug>.md`: the date L1 passes (the G3 answer), then a lowercase hyphenated slug. It has no number. A name is unique in the whole repository: search the whole repository for the name (record folders, specs, anywhere), and a name already used takes `-b`, `-c` after the slug. Cite a record by its file name.

## Record format

A record holds these lines in this order, also when `docs/decisions/_TEMPLATE.md` is missing:

```text
# <Decision title>

- Status: proposed | accepted | superseded (→ <file name>)

## Context

## Decision

## Alternatives considered

## Consequences
```

There is no `- Date:` line and no number in the title: the date is in the file name. Keep one status value on the `- Status:` line. The contract's format for a record replaced only in part is the line `Superseded in part by <file name>`; the records step adds it as the rule above says.

## Item format

An item has a title line, then `- Kind:` with `next` (work or a probe still to do) or `review` (a review finding left open), then `- From:` (the task ID), then the item text. Never change `docs/backlog/README.md`.

## Language and paths

Write in English. Write every path relative to the repository root, never an absolute or `~` path.

## Report

An `ok:` line and one line per file written or changed (`<path> (new)`, `<path> (status line)` or `<path> (superseded in part)`), or the reason none was written. For a status line changed or a line added in the folder of a unit other than the task's, add the line `other unit: <path> (unit <name>)`.
