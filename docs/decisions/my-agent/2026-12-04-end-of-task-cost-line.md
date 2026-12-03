# The retrospective writes a cost line right before the gate tally

- Status: accepted

## Context

Task 261203-recurring-feedback-bundle. The gate tally's cost table always ended with a "not recorded" stretch, because the last cost line was written before the final G3.

## Decision

- The retrospective writes a `cost:` line right before the tally, so the last stretch has an end and a cost. When no cost can be read, the stretch stays `not recorded`. The Abort path is unchanged.

## Alternatives considered

- Change the tally code: rejected, a stretch with no step line, tokens or cost already adds no row, so text alone settles it.

## Consequences

- The tally tests pin current behaviour; the fix rests on the retrospective rule.
