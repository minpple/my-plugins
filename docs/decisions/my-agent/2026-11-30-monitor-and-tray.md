# Monitor and menu bar app

- Status: superseded (→ 2026-12-04-remove-the-web-monitor.md)
- Superseded in part by 2026-12-02-remove-the-menu-bar-app.md

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- Inside a step circle under a phase heading (web Dashboard and replay step lists, architecture page rail and step cards) the letter shows alone (`A`); standalone text shows the full label (`3A Execute`); a step outside 1–8 shows its raw number — chosen at Plan Review (261120-tray-step-letters)
- The monitor API keeps `step` as the index 1–8, read from both forms of run-log step line through `ma_schema.step_index`, so the display tables (`STEP_CODE`, `stepCodes`) stay; the gate tally prints the lettered label (`3A Execute`) for old and new lines — chosen at Plan Review, revised by 261125-reduce-l1-cost (261125-reduce-l1-cost)
- The Report tab's legend for a G3 answered by L1 is English-only, like the existing wait legend — applied from plan-review NITPICK (261120-g3-findings-auto)
- A return on the Phase timeline is one orange ↵ icon with no text, drawn on the row of the step run the task left (`backs[].row`), after that row's bar; the target step code and the reason show only on hover and as the accessible name, and the legend has one general line "went back to an earlier step" — the person chose "arrow icon only" at Scope (261122-timeline-back-labels)
- Marks sit in room kept at the chart's right end, measured in pixels (`16 * n + 8`, 14 px marks 16 px apart), so the room does not depend on the window width and the tray Detail view stays inside the chart — chosen at Plan (261122-timeline-back-labels)
- A row's end is the next row's start; the last row ends at the latest G3 ask at or after its start, else at the last run-log line, never before its start; `timeline.chart_end` is the latest row end and `timeline.end` stays the first G3 ask — fixes a negative duration such as "-1213s" (261122-timeline-back-labels)
- The Phase timeline row summary (start → end, total) runs to `timeline.chart_end`, the same span as the chart; a running task's last bar ends at its last run-log line, not at the current time — applied from plan-review SHOULD-FIX (261122-timeline-back-labels)
- On the Report tab the `Not found` count of Background research is the number of lines that start with `- Not found:` in all notes of the task's `background` folder (0 without the folder), and a question's state is `pending`, `running`, `stopped` or `done` from its `call:` and `stop:` lines with `unit=b<n>` and the task status; the chat report did not define the count, so this is the monitor's rule — Scope criteria 2 and 3 (261124-monitor-background-research)
- A Background research question without a recorded stop shows `No time recorded.` / `기록된 시간이 없습니다.` in place of an empty body (261124-monitor-background-research)
- The monitor's L2 agent list (`plugins/my-agent/monitor/web/index.html`) has no gate-analyst row — left out on purpose (2026-10-26), not an omission to fix (direct-261127-maintenance-split)
- The tray's window behaviour (first click, icon toggle, scheme button, Components window) has no GUI test — after a change to `Window.swift`, `CompWindow.swift`, `main.swift` or the page-to-app contract, check it by hand (direct-261127-maintenance-split)
- On macOS the opener's last fallback is a plain `open <url>` (`plugins/my-agent/monitor/monitor/opener.py`), so when the browser commands fail a local HTML file from `open-html.py` may open in the `.html` handler instead of a browser — accepted (direct-261127-maintenance-split)

## Alternatives considered

Not done, by decision:

- The tray mini window List shows no step text and no phase display; the Windows tray is not changed — placeholder only, and not part of the request (261120-tray-step-letters)
- The monitor gets no display for the `[plan]` mark beyond showing the finding's text — the person chose it at Scope (261126-plan-finding-route)

## Consequences

What later work must keep:

- The letter tables (web `STEP_CODE`, Swift `stepCodes`, architecture template `STEP_CODE`) are explicit literals, not a formula, and are changed together with the name tables (web `STEP_NAME`, Swift `stepNames`); tests compare them — duplicated surfaces must not drift (261120-tray-step-letters)
- The report fields the Phase timeline has (`timeline.end`, `steps[].n/name/start`, `backs[].from/to/at/why`) keep their meaning; only new fields are added, and existing task records show correctly without being rewritten (261122-timeline-back-labels)
- Gate marks (G1-A, G1-B, G3), the row order and the bar colors of the Phase timeline do not change, and every new monitor UI string has an English and a Korean form (261122-timeline-back-labels)
- The Background-research timeline label is not a new entry of the step letter and step name tables (web, menu bar app, architecture template), which stay as they are (261124-monitor-background-research)
- The tray List pulse (`Views.swift`: opacity 1 → .3 → 1 every 1.4 s, off under Reduce Motion) copies the web `.dot.run` `pulse` — change both together; no test compares the timing (direct-261127-maintenance-split)
