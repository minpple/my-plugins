# The check run keeps lines on an equal fingerprint and sets time limits from measured durations

- Status: accepted

## Context

Recent tasks lost time to the check run. Backticked prose on a check-commands line ran as a command. A command whose folder was given in prose merged with the same text at the repository root. A command in a fenced block, or under a header with a parenthetical, was skipped. A run on an unchanged tree (after a fix to the plan or the explore report only) reran every command, about 6 minutes each time. A command with no duration of its own got twice the longest other duration as its limit and timed out, which forced a full rerun.

## Decision

- Standards of the check run are stated in their own design file, `docs/specs/my-agent/check-run.md`; the gate design file points to it.
- On a check-commands line the first backticked span is the command; later spans are prose, are not run, and are named in the script's output. A command followed by `in <folder>` runs in that folder, and command text plus folder identify the command. A missing folder or one outside the task location is a failed line, never a guessed place. Fenced blocks and headers with a parenthetical are read.
- On an equal fingerprint (head and files) the run keeps the passing lines of the record present at the start, also after a failed record, and runs only the commands without a passing line. A kept line is written in the carried form and keeps its first origin. It is kept only for the same tree, the same command text and folder, and a readable log. A command marked `fails before` keeps its failed line, except a timeout, which runs again. The verifier and reviewer accept a kept line as evidence like a carried line.
- Time limit of the check script: twice the measured duration in the record present at the start, else twice the explore line's duration, else a fixed 600 s, never a value derived from other commands. A command that timed out gets twice its earlier limit, at least 600 s. Bounds are 60 s and 1200 s. A carried line that names a narrowed run gives no measured duration.
- No new argument or mode for the check script.

## Alternatives considered

- A new argument or mode for the script: rejected, as in 2026-12-01-wider-document-set-and-covered-check-skips.md; the script decides from the tree and the records.
- Taking the default limit from the other commands' durations: rejected; it caused the timeout this task fixes.
- Letting an Environment line name a folder: rejected in Plan Review; the scope states the folder rule only for plan and explore lines, so an Environment line matches by text in every folder.

## Consequences

- Superseded in part: 2026-12-01-wider-document-set-and-covered-check-skips.md (a failed base with an equal fingerprint no longer gives a full run; covered skips apply in this run as in a full run) and 2026-11-30-accept-verify-review.md (a kept line, narrowed and carried ones included, counts as evidence on an equal fingerprint outside a documents-only round, also after a failed record). The rest of both still holds.
- Any word after `in` right after a command is read as a folder, so prose such as "`cmd` in CI" gives a visible `failed: folder does not exist` line; writers must not put other text starting with `in` after a command.
- A command with neither a measured nor an explored duration gets 600 s, which is slow to fail for a hung command.
