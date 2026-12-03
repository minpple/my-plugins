# The explorer lists touched files and replaced records; the plan reviewer flags what the plan skips

- Status: accepted

## Context

Task 261203-recurring-feedback-bundle. Plans missed files that describe the changed behaviour (a feature page, a rule file), found only at G3.

## Decision

- For a request that changes behaviour, the explorer lists the files that describe or cite it as `describes:` under `## Related files`, and marks each accepted record the request replaces, in whole or in part, under `## Records`.
- The plan reviewer flags as a SHOULD-FIX a unit that changes the behaviour while a listed file is neither in a unit's files to change nor named as unchanged with a reason, and a plan that does not name each marked record for the records step.

## Alternatives considered

- A guard that reads the plan's file lists: rejected, the guard reads none of them.

## Consequences

- The list depends on the explorer finding the files; the flag adds nothing when no `describes:` line exists.
