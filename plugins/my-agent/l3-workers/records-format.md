# Project records: the writer's rules

The job `Project records` of `my-agent:writer`, once per task, after the take (the records step in `l1-orchestration/retro.md`). It writes decision records in `docs/decisions/` and backlog items in `docs/backlog/` of the task location, and nothing else. The source of the formats below is the shared layout contract, `docs/specs/my-scaffold/project-layout.md`; this file carries its record and item lines as your run-time copy, because you may be working in a project where the contract is not readable. `l4-tools-guards/scripts/records.py` checks the result.

## What to write

- **Records:** at most one new record, for a choice of this task that is costly to reverse or binds later work, plus one per `Change it` answer that changed an accepted decision (the task folder names them). Each new record has the status `accepted`.
- **Items:** one item per piece of open work the task left, with the task ID in `From:`. Open work is exactly: a SHOULD-FIX or NITPICK of `review.md` still open at the take, a Scope Review or Plan Review finding declined in `## Decisions` as left for later work, and a criterion whose `Scope change:` line says it is checked by the user later.
- **No double record:** no record twice that planned work already wrote: not a decision or open work that the task already recorded as a work unit.
- **Only add:** add items and never edit an existing item. Never rewrite an accepted record.
- **Whole `Change it`:** when a `Change it` answer replaced an accepted decision as a whole, write the new record and set only the old record's status line to `superseded (→ NNN)`, naming the new one. When it changed only part of it, write the new record only, leave the old one unchanged and say so in one chat line.
- Nothing qualifies: write no file and say so in one chat line.
- A folder that is missing: write nothing there, never create it, say so in one chat line.

## Record format

A record is `docs/decisions/NNN-slug.md`: a three-digit number and a lowercase hyphenated slug. It takes the next number after the highest number in the folder (`001` in an empty folder); a number is never reused. It holds these lines in this order, also when `docs/decisions/_TEMPLATE.md` is missing:

```text
# NNN: <Decision title>

- Date: YYYY-MM-DD
- Status: proposed | accepted | superseded (→ NNN)

## Context

## Decision

## Alternatives considered

## Consequences
```

Keep one status value on the `- Status:` line.

## Item format and numbering

An item is `docs/backlog/NNN-slug.md`: a title line, then `- Kind:` with `next` (work or a probe still to do) or `review` (a review finding left open), then `- From:` (the task ID), then the item text.

`docs/backlog/README.md` states the numbering in the line `The highest number used so far is NNN.` (it may sit inside a longer line):

1. The new item takes the number after the higher of that line and the highest item file.
2. Raise the number in that line to it in the same run, editing only the number.
3. When the line is missing, the next number is the highest file number plus one, and the line is written.
4. When there is no `docs/backlog/README.md`, do not create it: take the number after the highest item file and say in one chat line that no numbering line was written.

## Language and paths

Write in English. Write every path relative to the repository root, never an absolute or `~` path.

## Report

An `ok:` line and one line per file written or changed, or the reason none was written.
