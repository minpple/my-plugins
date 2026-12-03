# The check-command reader refuses a `cd` prefix and a `...` placeholder

- Status: accepted

## Context

Task 261203-recurring-feedback-bundle. Explorers wrote check commands with `...` or a `cd` prefix that L1 had to rewrite.

## Decision

- The explorer writes each check command in full: no `...` or `…` placeholder, no `cd <folder> &&` prefix (it uses `in <folder>`).
- The reader does not run a command that starts with `cd ` or holds `...` or `…` as a word of its own. It prints a `not a command, not run:` line naming the file, line and reason, writes no record line and does not change the exit code. `...` inside a word (a git range `a...b`) is no placeholder.

## Alternatives considered

- A new record line kind: rejected, the record line format is closed.

## Consequences

- L1 sees the refusal only in the printed line.
