# Remove the web monitor

- Status: accepted

## Context

my-agent shipped a read-only web monitor: a local server, a web page with a task list, a timeline and a Report tab, a starter that could run at Intake and at `continue`, the `/my-agent:monitor` skill, settings in the data folder's monitor configuration file, and a pointer line at each gate that linked the Report tab. The person no longer uses it, and it cost upkeep: its own suite, page, fixtures, design file, README and rules that mentioned it. The menu bar app that used it was removed earlier (`2026-12-02-remove-the-menu-bar-app.md`). The same folder held the small opener that shows the local HTML prototype at G1-A and G1-B (261204-remove-web-monitor).

## Decision

- The monitor is removed completely: server, page, readers, starter, tools, tests, the `/my-agent:monitor` skill, the autostart at Intake and at `continue` (Intake prints no monitor line), the Report tab pointer and its options, and the monitor settings. The plugin no longer reads or writes the old monitor files in the data folder; they stay there as they are.
- The prototype opener lives in the L4 tools folder (`l4-tools-guards/lib/ma_opener.py`, `l4-tools-guards/scripts/open-html.py`) with its own tests. It opens a local HTML file in the default browser, prints one line (`opened <path>` or `failed: <reason>`), exits 0, never fails the task, and needs no server or configuration file.
- The gate pointer line shows the local path of the gate's report file (`report/<gate>.md` at G1-B and G3, `scope.md` at G1-A), with ` (missing)` when that file does not exist.
- The monitor design file, README, shortcuts review and the backlog items that concerned only the monitor moved byte-identical to `docs/archive/monitor/`. L4 library code that only the monitor used was removed after a caller search; a caller in `tools/` (the repository's generators) counts as a caller.
- The Korean copy step (`report-ko.py`, `report-ko.json`) stays, although nothing displays the copy now; whether to drop it is the open item `docs/backlog/my-agent/2026-12-04-korean-copy-step-has-no-reader.md`.
- This supersedes `2026-11-30-monitor-and-tray.md` as a whole. Its lines that still hold are restated here:
  - Inside a step circle under a phase heading (the architecture page rail and step cards) the letter shows alone (`A`); standalone text shows the full label (`3A Execute`); a step outside 1-8 shows its raw number (261120-tray-step-letters).
  - `ma_schema.step_index` reads both forms of run-log step line and gives the index 1-8; the gate tally prints the lettered label (`3A Execute`) for old and new lines (261125-reduce-l1-cost).
  - The architecture template's letter table (`STEP_CODE`) is an explicit literal, not a formula, and is compared by tests with `ma_schema.STEP_IDS` and the name table; the two must not drift (261120-tray-step-letters).
  - The template's step tables have no Background-research entry (261124-monitor-background-research).
  - The opener's last macOS step opens the file with a plain `open <path-as-file-URL>`, so a local HTML file may open in the `.html` handler instead of a browser; accepted (direct-261127-maintenance-split).
- This also replaces in part `2026-12-02-remove-the-menu-bar-app.md`: its decision that the monitor keeps every behavior no longer holds.

## Alternatives considered

- Keep the monitor and drop only its autostart: rejected, the suite, page and docs would still need upkeep and nobody uses it.
- Keep the Report tab pointer as a URL that may point to nothing: rejected, a gate report should be findable without a web page, so the line shows the local file path.
- Keep the opener inside the monitor folder: rejected, it would keep the folder, its suite and its configuration file alive for one small script.

## Consequences

- Gate reports are read from the files under `<task folder>/report/` and from chat; there is no replacement UI.
- Run-logs written while the monitor existed are still read by `status`, `continue`, the gate tally and the cost lines.
- Records that name the monitor in passing are not rewritten; `docs/archive/monitor/` keeps its documents as they were.
- A search of the tracked files for the monitor outside `docs/archive/`, `docs/decisions/` and `docs/backlog/` finds only worker progress-monitoring wording, recorded probe data, tests that assert a monitor term is absent, and generic wording.
