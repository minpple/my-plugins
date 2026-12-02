# 018: The explorer writes `explore.md` itself

- Date: 2026-12-01
- Status: accepted

## Context

The explorer returned its whole report as its last message and L1 wrote that text out again into `explore.md`. In one measured task the report was 25,084 characters and L1 spent about 10,000 output tokens only to copy it; L1's output is the most expensive part of a task (261130-explorer-writes-explore-md).

## Decision

- The explorer writes one file, `explore.md` in the task folder, as one whole file, and nothing else. Its shell use stays read-only.
- Its final message is the first line (`DONE` or `PARTIAL <reason>`), the path and a summary of at most 10 lines. The file is what L1 and the readers use; the first line of the file counts when the message says otherwise.
- L1 removes an `explore.md` left by an earlier run before the call. After the call it checks that the file exists, that its first line is `DONE` or `PARTIAL <reason>` and that it has `## Check commands`; anything else is a worker that stopped once.
- L1 writes `explore.md` itself in three cases only: the `Skipped: <reason>` line, an explorer role that runs inline, and a host where the explorer cannot be limited to the one file.
- The write guard allows the explorer the one path and refuses every other write by it, on Claude Code, Codex and Antigravity.
- The format of `explore.md` does not change.

## Alternatives considered

- L1 keeps saving the report and the explorer only shortens it: rejected, because the readers (architect, both plan-side judges, the check script) need the full sections, and the copy cost stays.
- Letting the explorer write any file in the task folder: rejected; one path is enough and keeps the role close to read-only.
- Treating Antigravity as a host that cannot limit the explorer: rejected, because its guard judges `write_file` by path as it does for the judges.

## Consequences

- On Antigravity the one-file limit rests on the same premise as every role's limit there: the hook input carries the subagent type, which `docs/specs/hosts.md` lists as not verified.
- A summary longer than 10 lines, or one that leaves an item out, needs no action.
- A new test file that reads the design files joins the reader lists in `test_readers.py` and the reader line in `CLAUDE.md`.
- `docs/specs/agents.md` is 4 characters under its limit; the next addition there needs a cut.
