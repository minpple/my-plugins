# Coder notes name the approaches that failed

- Status: accepted
- Superseded in part by 2026-12-03-criterion-evidence-and-folder-removal.md

## Context

A coder starts fresh. When a unit tried an approach for a completion criterion and dropped it because it did not work, the next coder of the task (a later unit, or the rerun after a Verify FAIL) did not know and could try the same approach again. The coder notes had no place for it (261201-coder-notes-failed-approach).

## Decision

- For each approach a unit tried for a completion criterion and dropped because it did not work, the notes part holds one line `criterion <n>: <approach tried> → <why it failed>`. An approach tried for several criteria is one line that names their numbers.
- These lines come first in the notes part. L1 still appends the notes as received and cuts after 10 lines, so the lines written first are the ones kept; no L1 rule changed.
- An approach dropped for another reason (slower, against the plan) or for no criterion stays an ordinary note line.
- Tests pin the line form and the "come first" rule in the design file and in the coder definition.

## Alternatives considered

- L1 sorts or filters the note lines: rejected, because L1 would then read and judge notes, and `build.md` is near its size limit.
- A separate file for failed approaches: rejected; the notes file already reaches exactly the coders that need it.
- Passing the notes to the verifier or the reviewer: rejected; a judge must not get the author's account.

## Consequences

- Nothing checks the form of a note line at run time; a coder that writes it differently loses nothing but the convention.
- A line keeps the criterion number it was written with; after a change request that renumbers the criteria, the entry label `## rev<rev> u<n> <name>` shows which numbering it uses.
