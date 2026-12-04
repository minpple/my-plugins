# Remove the menu bar app (my-agent-tray)

- Status: accepted
- Superseded in part by 2026-12-04-remove-the-web-monitor.md

## Context

The repository shipped a third plugin, `my-agent-tray`, a macOS menu bar app (with a Windows placeholder) that showed the monitor's task list and opened its pages. The person no longer uses it, and it cost upkeep: its own test suite and CI step, version rows, install lines, a step-letter table shared with the monitor page, and a page-to-app contract in the monitor page (261202-remove-tray-plugin).

## Decision

- The plugin folder, its marketplace entry, its tests, its CI step and its mentions in the READMEs, feature pages, design files and `CLAUDE.md` are removed. The marketplace offers only `my-agent` and `my-scaffold`.
- The monitor keeps every behavior it has without the app: the server and its API (including the `elapsed` field of the task list), the starter's no-open option, the port file and health answer, the `#task=<key>&tab=<tab>` link and the theme button. Only code that ran inside the app is removed from the monitor page; the browser Components window stays.
- This supersedes in part `2026-11-30-monitor-and-tray.md`, which gets a `Superseded in part by 2026-12-02-remove-the-menu-bar-app.md` line. Its lines on the tray no longer hold: the tray's window behaviour having no GUI test, the tray mini window List and the Windows tray, the Swift `stepCodes` and `stepNames` tables, the tray Detail view in the chart-room line, the menu bar app in the Background-research table line, and the tray List pulse. Its other lines still hold, and the letter tables of the web page and the architecture template are still compared by tests.

## Alternatives considered

- Keep a short uninstall note in the READMEs for a reader who already installed the app: rejected, the request was to remove every reference.
- Keep the app's code and drop only its mentions: rejected, nothing would use the code and it would still need tests and upkeep.

## Consequences

- Uninstalling the installed plugin from the person's machine is not part of the repository change.
- `docs/archive/` and the records `2026-11-30-gates-and-popups.md`, `2026-11-30-run-log-and-records.md`, `2026-11-30-repository-docs-and-versioning.md` and `2026-12-02-delegated-approval-covers-more-popups.md` that name the app only in passing are not rewritten.
- A search of the tracked files for the app's name outside `docs/archive/`, `docs/decisions/` and `docs/backlog/` finds only four test strings that use `my-agent-tray` as a sample of a `my-agent-` prefix or of probe output.
