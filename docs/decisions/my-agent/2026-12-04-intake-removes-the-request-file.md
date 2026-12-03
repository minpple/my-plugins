# The Intake create call removes the request file it read

- Status: accepted

## Context

Task 261203-recurring-feedback-bundle. The Intake create call read a stale `request.txt` left in the data folder by an earlier task.

## Decision

- A request file inside the data folder that the create call read is removed after a successful create. A failed create (any non-zero exit) leaves it, and a file outside the data folder is never removed.

## Alternatives considered

- Refuse a file by its age: rejected, a slow first popup could cross the time threshold.

## Consequences

- A request file that does not exist makes the create call fail as before and removes nothing.
