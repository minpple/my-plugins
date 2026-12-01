# Monitor

### Running the monitor

The monitor is a local web page that shows every my-agent task. It lives in `monitor/` inside the plugin, because it reads the run-log line format (run-log.md), the task file formats (file-layout.md) and `projects.txt`: one commit changes a format and its reader. It uses only the Python standard library and the plugin is read in place (F17), so it needs no install. A task never needs the monitor.

**Read-only**

- The server and the page only read. They never write to a task folder, a transcript, a project or the data folder, and every endpoint answers `GET` only.
- The server listens on `127.0.0.1` only.
- The starter `monitor-up.py` writes only the monitor's own files in the data folder: `monitor.json`, `monitor.log` and the `browser` key of `monitor-config.json`. `open-html.py` writes nothing.
- A task's prototype page is served sandboxed, in an origin apart from the monitor page.
- The monitor writes no run-log line.

**What starts it, and when**

| Starter | When | Rule |
|---|---|---|
| The Intake create call (`intake.py create`) and `continue` | A task starts or resumes | Starts the monitor only with `"autostart": true` in `<data folder>/monitor-config.json`. Autostart is off by default: a missing or broken file, a missing key or any other value starts nothing and prints `monitor: not started (…)`. |
| `/my-agent:monitor` | By hand; the person only (the model cannot invoke the skill) | Always starts and opens the monitor, whatever `autostart` says. `status` reports without starting. `stop` ends the server and deletes `monitor.json`. |
| The menu bar app (`my-agent-tray` plugin, not part of the core) | By the person | Its own background launch follows `autostart`; opening one task always starts and opens. |

- The starter prints one line and always exits 0. L1 shows it as `Monitor: <line>` in the Intake report (`continue`: in the chat), with any note the line carries.
- A failed start never blocks the task: the line reads `Monitor: not started (<reason>)` and the task goes on.
- One server serves every session and task, and keeps running after the session ends. It reads files only when the page asks.
- The server uses the first free port of 8765–8775. A port holds our monitor only when `GET /api/health` answers `app` = `my-agent-monitor` and this plugin's monitor folder as `root`. A port of another program is skipped, and `stop` never ends another program.
- A running monitor is reused. The starter opens the browser only when it started the server just now; `--open` always opens and `--no-open` never does.
- The data folder is `$MA_DATA_DIR`, else the setting `data_dir`, else `~/.my-agent-data` (file-layout.md). The server keeps the data folder and the `task_dir` it started with. When a running server lists another `task_dir` than the setting, the starter says so in its line and changes nothing; the person stops and starts the monitor.
- `monitor-config.json` holds four keys: `autostart` (default off), `report_open` (default off), `open` (`window`, the default, or `tab`) and `browser` (`default`, `safari`, `chrome`). A missing or broken value means the default.
- A shell (the menu bar app) finds the monitor through `port` in `monitor.json`, then the port range, and accepts only the health answer above. It launches the starter from the `root` of that answer, else from `root` in `monitor.json`.

**What it shows**

| Tab | Purpose |
|---|---|
| Dashboard | Every listed task: profile, status, current step, waiting popup, elapsed time, and the cost per step and per model. |
| Architecture | The four levels with the agents and hooks of the selected task. The hooks component lists the `guard:` lines as `<hook> <decision> · <tool>` with the reason. |
| Deliverables | The files of the task folder. |
| Log | A replay of the run-log, step by step. |
| Report | One page for the selected task, and the gate view (below). |

- Status colors are the same on every tab and in the menu bar app: running, waiting for an answer, done, stopped.
- The page shows cost in USD only; token counts stay in the run-log and `main-usage.json`.
- The page polls the server; a running task updates without a reload.

**Report tab and `open-html.py`**

- The Report tab shows, for one task: a banner, Overview (background and purpose), Key Takeaway (scope, delivered, next), then the completion criteria, the work units, the phase timeline, the follow-up and the decisions, review findings and cost.
- The banner is the verdict of a done task, the reason of an aborted task, or for a running task the waiting gate, else the current phase and step. A gate waits when an `ask:` line of G1-A, G1-B or G3 has no later `answer:` of that gate.
- As the gate view it shows what the chat report of that gate shows (gates.md): the scope at G1-A, the plan and the prototype link at G1-B, the Verify and Review results at G3.
- The phase timeline marks each return to an earlier step (a `step … back=` or a `revision:` line) on the row of the step the task left.
- Background research shows as the `1B Background research` row of the timeline, as a row of the G1-A and G1-B overview, and as one line per `b<n>` question with its state.
- A G3 answered by L1 under delegated approval (`by=L1`) is shown as delegated.
- The data is one JSON object from `GET /api/tasks/<key>/report`, where the key is `<hash>/<task-id>`. A part whose source file does not exist yet is `null`, and the page says `Not written yet: <file>`.
- `GET /api/tasks/<key>/prototype` serves the task's `prototype/index.html`.
- The hash `#task=<key>&tab=report` selects the task and the tab.
- At G1-A, G1-B and G3 the pre-gate call (`pre-gate.py`) runs `open-html.py --report <task folder> --pointer`. It never starts the monitor. It opens the Report tab only with `"report_open": true`, and prints the pointer line `Report: …`, which carries the URL into the chat or says why there is none.
- `open-html.py <file>` opens a local HTML file with the monitor's opener (the `open` and `browser` settings). L1 uses it for the prototype (gates.md). `report_open` does not apply to it.
- `open-html.py` prints one line, always exits 0 and uses nothing specific to one host.

**Data it reads**

| Data | Source |
|---|---|
| Which projects to list | `<data folder>/projects.txt` (resume-and-task-location.md) |
| Tasks | `<task_dir>/*/` of each project: the run-log, parsed with `ma_schema.split_line`, and the task files, with the parsers of `ma_schema` |
| Main-session usage | `main-usage.json` in the task folder when it exists, else the Claude Code transcript or the Codex session record of the `step:` lines' session |
| Subagent usage | The `stop:` lines of the run-log |

**Price table**

- The default is `l4-tools-guards/lib/prices.json`. When `<data folder>/prices.json` exists, that one is used, so a price edit stays out of the plugin files.
- The monitor and `usage-snapshot.py` both read it through `l4-tools-guards/lib/ma_prices.py`, so both apply the same rates and the same override.

**Accepted limits**

- A G2 denial has no run-log line (run-log.md); the monitor infers it and shows "not run".
- The host deletes old transcripts. A finished task without `main-usage.json` then shows `–` for its main session.
- A model with no price row is costed as `–`.
- The sized window exists on macOS for Safari and Chrome-family browsers only. Any other browser or platform gets one tab.
- After `stop` there is no `monitor.json`, so a shell cannot start the monitor until `/my-agent:monitor` runs once.
- Tasks moved to `<task_dir>/.archived/` leave the list (resume-and-task-location.md).

Detail (under `plugins/my-agent/`): `monitor/README.md`, `monitor/monitor-up.py`, `monitor/open-html.py`, `monitor/server.py`, `monitor/monitor/*.py`, `monitor/web/index.html`, `skills/monitor/SKILL.md`, `l1-orchestration/new-task.md`, `l1-orchestration/resume.md`, `l1-orchestration/gates.md`, `l4-tools-guards/scripts/intake.py`, `l4-tools-guards/scripts/pre-gate.py`, `l4-tools-guards/lib/ma_prices.py`. The menu bar app: `plugins/my-agent-tray/README.md`.
