# Coder rules: Edit and Write only, one plain command per call, size cuts keep meaning

- Status: accepted

## Context

Task 261203-recurring-feedback-bundle. Coders edited files with heredocs and ran compound commands the guard denies, ended PARTIAL on a denied read-only check after finished work, simulated a before state by switching new code off, and cut wording for a size limit in ways that changed meaning or joined two list lines.

## Decision

- A coder changes files only with Edit and Write and runs one plain command per Bash call with absolute paths (no `cd`, `;`, `&&`, `|`, variable assignment or command substitution). In a unit copy it uses the copy's absolute paths; a command that depends on its working folder and has no `in <folder>` mark counts as `in <copy path>`.
- A read-only check denied after the unit's work is done is rerun as plain commands; that denial alone is no `PARTIAL`.
- A cut to fit a size limit keeps each sentence's meaning (a reason clause is dropped first), never joins two lines, and is re-read and quoted, before and after, on the `Size cuts:` report line.
- Removal with `rm` stays as in 2026-12-03-criterion-evidence-and-folder-removal.md.

## Alternatives considered

- Teach the guard more compound forms: rejected, it widens what a coder can write.

## Consequences

- A check command that needs its folder has no coder form other than `Not run` with the reason; L1's check run runs it.
