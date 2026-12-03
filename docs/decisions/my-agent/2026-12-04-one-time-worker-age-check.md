# L1 checks a background worker's output age once, when the person asks

- Status: accepted

## Context

Task 261203-recurring-feedback-bundle. A background worker stopped making progress for hours while L1 reported it as running. The owner forbids progress monitoring of workers.

## Decision

- When the person asks about a running background worker, L1 checks once the modification time of the worker's output file (the file the host names for the background call) and reports its age.
- At 15 minutes or more L1 asks in a popup whether to stop it and rerun it as a new call, `Stop and rerun` recommended; under delegated approval L1 answers it like the other non-gate popups. With no output file found, L1 says so and asks nothing more.
- No monitor, interval check or background wait.

## Alternatives considered

- Periodic checks by L1: rejected, they are progress monitoring.

## Consequences

- A stalled worker is found only when the person asks. The 15-minute limit is a judgment, not a measure of progress.
