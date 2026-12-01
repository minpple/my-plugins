# Run log and task IDs

### run-log records: hooks record subagent calls automatically

The run-log is `run-log.md` in the task folder: one append-only file per task, the single record of what ran, who answered and what it cost. L1 writes its lines only through `run-log.py` (or a script that calls it), never by a direct edit. The L4 hooks write the rest, so a subagent run is recorded even when L1 forgets.

**who records what**

| Record | Written by | How |
|---|---|---|
| Step entry (`step:`), popup question (`ask:`) and choice (`answer:`), revisions, small fixes, merge conflicts, delegation, profile and preset changes, delivery | L1 Recorder | `run-log.py`. The Intake create call writes the first lines, `pre-gate.py` the `ask:` of a G1-A, G1-B or G3 popup unless one is pending (see "No double lines"), and `back-execute.py` the Execute step line of a return. `popup-log.py` writes the popup lines it can (see "Popup records"). |
| Cost (`cost:`) | L4 script | Never typed by L1. The `step` call that opens a phase and the G3 pre-gate call write it. |
| A role run in the main session (`inline:`) | L1 Recorder | `run-log.py inline`, after the result file is written (see "Inline lines"). |
| G2 permission request and grant | L4 hook | `permission-log.py` on `PermissionRequest` and `PostToolUse` (see "G2 records"). On Codex the gate hook writes `ask` and `release`, and L1 writes `answer` (see "Codex G2 lines"). |
| Subagent call, start and stop (`call:`, `start:`, `stop:`) | L4 hook | `subagent-log.py` on the main session's `PreToolUse`(`Agent`), `SubagentStart` and `SubagentStop`. |
| Guard deny (`guard:`) | L4 hook | `scope-guard.py`, `plan-approved-check.py` and `verdict-fresh-check.py` (see "Guard lines"). |
| A failed record (`log-error:`) | L4 hook | The hook or the sweep that failed. |

**line format**

- One record per line: `<YYYY-MM-DD HH:MM:SS> <kind>: <key=value ...>`, local time.
- A value that is empty or holds whitespace, a quote or a backslash is wrapped in double quotes, with `\` written as `\\` and `"` as `\"` (readable with Python `shlex`). A line break in a value becomes one space.
- Every writer formats through `ma_logline` and every reader, the monitor included, parses with `ma_schema.split_line`. A reader skips a line it cannot parse; `run-log.py` names such lines.
- A line without `rev=` belongs to the rev of the latest `revision:` line (0 if there is none).
- A `step:` line is written on every entry into a step (`1A`–`4B`), with the session ID and the main session model. The monitor uses its time and session to count main-session tokens per step.
- Readers accept lines lacking newer fields.

| Kind | Fields |
|---|---|
| `step` | `n` `name` `rev` `session` `model`; on a return to Execute also `back` `archive` |
| `ask` (popup) | `gate` (`G1-A`, `G1-B`, `G3`, `E`, `Q`) `q` `rec` `session`, `qn` for a popup with several questions |
| `answer` (popup) | `gate` `choice` `session`, and where they apply `qn`, `other=1`, `prose=1`, `pre=1`, `by=L1` |
| `ask`, `answer` (G2) | `gate=G2` `agent` `id` `tool` `q` `session`; the answer has `id` and `result=allowed` |
| `call` | `agent` `model` `effort` `isolation` `background` `unit` |
| `start` | `agent` `id` `configured` `effort` `session` |
| `stop` | `id` `unit` `actual` `tokens` `in` `out` `cw` `cr` `secs` `result` `end` (`ok`, `partial`, `error`) `mode` `effort`, `mismatch=1` when the models differ |
| `inline` | `agent` `unit` `file` `result` `model` |
| `guard` | `hook` `agent` `id` `tool` `decision` `why` `cwd` |
| `cost` | `session` `usd`, `baseline=1` on the Intake line, `reset=1` when the value fell |
| `revision` | `rev` `why` `archive`; before approval `before=G1-B`; in flight `to` `invalidated` `keep` `state=pending`, then `rev` `state=done` |
| `fix` | `what` `files`; a plan edit by L1 before approval adds `before=G1-B` `archive` |
| `delegate` | `state` (`on`, `off`) `how` (`flag`, `message`, `person`, `end`); the latest line is the state |
| `profile` | `from` `to` `back` `archive` |
| `models` | `preset` `source=file`; written only when the task has a preset |
| `stale`, `base`, `merge`, `deliver` | `id` `rev`; `commit` `dirty`; `unit` `files` `how` `by`; `path` |
| `abort`, `resume`, `rules-changed`, `log-error` | `why`; `session`; `from` `to`; `where` `error` |
| `release` (Codex G2) | `gate=G2` `hook` `tool` `key` `session` |

- `ask`, `answer` (G2), `call`, `start`, `stop`, `guard`, `release` and `log-error` are hook lines; every other line is an L1 line. Popup `ask`/`answer` lines that `popup-log.py` writes have L1's fields and are read as popup decisions, not as hook lines.
- An architect rewrite before approval is a `revision … before=G1-B` line, an L1 plan edit a `fix … before=G1-B` line: counted apart.

**Popup records: recommended option `rec=` and typed-in answer `other=1`**

- Every popup the person sees (G1-A, G1-B, G3, E, Q) has one `ask:` and one `answer:` line. A popup with several questions has one pair per question, tied by `qn=1`, `qn=2`, ...
- `rec=` on the `ask:` line is the recommended choice (`rec=-` for none).
- The marks on the `answer:` line say how it came: `other=1` typed through Other, `prose=1` a prose reply while the popup was pending, `pre=1` given in advance, `by=L1` answered by the main session (delegated approval or a settled popup, gates.md). None goes on an `ask:` line.
- An `answer:` without `by=` is the person's.
- The tally pairs `ask:` and `answer:` on gate, session and `qn` and decides from `choice`, `rec` and the marks if the recommended option was picked. G2 lines are not popup decisions.
- A run-log `answer gate=G3` line is a record only: the G3 commit permission never rests on it (gates-g3.md).
- **Who writes (Claude Code):** while a task is active, `popup-log.py` records each popup the task's main session shows. `PreToolUse` writes one `ask` per question, `PostToolUse` one `answer` per answered question and returns the written lines to L1 as context. On Codex and Antigravity L1 writes every popup line.
- **Values:** `gate` is the label; `q` the question without its label line, cut to 120 characters; `rec` the `(Recommended)` option without the suffix, else `-`; `qn` only for several questions; `choice` the answer without ` (Recommended)`; `other=1` when the answer is no option label (multi-select: any comma-separated part).
- **No double lines:** the hook never writes the `ask` of G1-A, G1-B or G3 (`pre-gate.py` does), skips `[1A]` and writes no line for a popup call with prefilled answers (`tool_input.answers`, `pre=1`, L1 records it): `pre` notes the call's `tool_use_id` and `post` skips that id. A pending `ask` is reused, by the hook and by `run-log.py ask` for a G1-A, G1-B or G3 `ask`, only while it has no `answer` and only for the same question (same gate, session, `qn` and `q`); a different question writes a new `ask`. After a `prose=1` answer, the same popup asked again is a new decision.
- **Labels:** an unlabelled question takes the gate of the first labelled one; with none the gate is `Q` and a `log-error:` names the missing label.
- **Errors:** missing option labels or an unknown answer form give `rec=-`, no `other`, the answer cut to 120 characters and a `log-error:` line; an answered popup with no pending `ask` still gets its `answer`, with a `log-error:` naming the missing `ask`; any other failure, a `log-error:` line and no popup line.
- **L1's lines:** L1 writes `by=L1`, `prose=1` and `pre=1` answers, the `ask` of a popup it does not show, and the lines of a popup in a session that does not own `.active`.
- A `MISMATCH` or `PARTIAL` notice survives popup lines written before L1's next `run-log.py` call.
- **`base`:** `run-log.py` finds `commit` and `dirty` itself when not given, and writes `-` for a value it cannot find. `dirty` leaves out the task records folder and derived files (`*.pyc`, `__pycache__/`), like the uncommitted-change check.

**Guard lines**

- `scope-guard.py`, `plan-approved-check.py` and `verdict-fresh-check.py` each write one `guard:` line when they deny a call in an active task; the git and permission guards write none. The field order is `ma_schema.GUARD_FIELDS`; `agent=main` marks the main session and `cwd=` is the folder the call ran in.
- An ask or an allow writes no `guard:` line.
- A failed write never changes the hook's decision.

**G2 records**

- Claude Code shows the G2 window, so L1 cannot record it; `permission-log.py` does.
- The `ask:` line names the requesting agent from the hook input (F24). Without an `agent_id` the request is the main session's (`agent=main id=-`); the hook never guesses a subagent.
- The `answer:` line is written only when the tool call matches the newest unanswered G2 `ask:`.
- Accepted gap: a G2 denial has no event and is not recorded; the monitor infers it ("not run").
- The hook records only for the session that owns the active task, and never blocks.

**Codex G2 lines**

- Codex shows no permission dialog, so a gate hook's ask stops the call (hosts.md). The hook writes `ask: gate=G2 … key=<key> hook=<hook>`, L1 asks the person and writes `answer: gate=G2 tool= q= key= result=allowed|denied`, and the hook writes `release: gate=G2 hook= tool= key=` when it lets the answered call through.
- `key=` is 16 hex digits over the tool and the target. An answer matches an ask on tool and key; `q=` is for people and is not compared.
- One answer releases one call per asking hook. The same call again is a new ask. `denied` releases nothing.
- An answer that cannot be matched is ignored and the call stays blocked.
- Readers class all three as hook lines, so the decision table has no G2 row.

**Inline lines**

- An `inline:` line records a role the main session ran itself (agents.md). `result=` is the first non-empty line of the role's result file; only coder, which has no result file, gives it as an argument.
- No `inline:` line is written without the result file.
- The tally and the monitor count an `inline:` line as one finished run.

**hook design**

- **Location:** the plugin hooks (`l4-tools-guards/hooks/hooks.json`, agents.md), which run in the main session and in subagents (F9); no skill-frontmatter hooks.
- **Matcher:** `^my-agent:|^my-agent-` on `SubagentStart` and `SubagentStop`. It is never empty, because an empty matcher also fires for Claude Code's internal agents.
- **Which task:** the hook finds `.active` from the input `cwd` in the lookup order of resume-and-task-location.md, following a worktree agent's `cwd` to the main checkout (F19). Without `.active` it writes nothing.
- **Never blocks:** a recording hook always exits 0 and has no `onFailure`; a failed record becomes a `log-error:` line.
- **Unit:** `unit=u<n>` comes from the `Work unit: u<n>` line of the delegation prompt, `unit=b<n>` from `Background question: b<n>`; `call:` and `stop:` carry it.
- **Expected and actual:** `start:` records the expected model and effort (the call argument, else the definition file); `stop:` records what the transcript shows, plus the permission mode, which only the stop input has (F23).
- **MISMATCH:** when the expected and the actual model family differ, the `stop:` line gets `mismatch=1` and the next `run-log.py` call prints `MISMATCH`, which L1 passes to the person in one line. A main session that is not the configured model is reported the same way, once per task and model (F13). Effort gets no such check.
- **Limit:** parallel `call:` lines cannot be matched to their starts, so L1 never calls one agent type on different models at once.
- **Once per run:** each run gets one `stop:`; an agent called again with `SendMessage` starts a new run under the same id (F33).
- **Sweep:** an agent ended by `maxTurns` gets no `SubagentStop` (F22). `run-log.py` and the start and stop hooks then write its `stop: … end=partial`, and `run-log.py` prints one `PARTIAL:` line for the person.
- **Accepted gap:** a run called again that ends on `maxTurns` gets no `stop:`; the missing-call check shows it.
- **Two meanings of `PARTIAL`:** a worker's first result line `PARTIAL <reason>` (in `result=`) and a run that ended without a final answer (`end=partial`). L1 treats both as a stopped worker (failure-handling.md).
- **E count:** "a work unit stopped twice" counts `end=partial` and `end=error` of workers (researcher, writer, coder) with the same rev and the same `unit=`, a `b<n>` included. A line without `unit=` is counted per agent id.
- **Missing-call check:** in the retrospective, `gate-report.py check` lists each my-agent subagent transcript with no `start:` line; each is filed as an L4 improvement point.

Detail: `plugins/my-agent/l1-orchestration/recorder.md`, `plugins/my-agent/l1-orchestration/retro.md`, `plugins/my-agent/l4-tools-guards/lib/ma_schema.py`, `plugins/my-agent/l4-tools-guards/lib/ma_logline.py`, `plugins/my-agent/l4-tools-guards/lib/ma_subagent.py`, `plugins/my-agent/l4-tools-guards/lib/ma_g2.py`, `plugins/my-agent/l4-tools-guards/lib/ma_gate_report.py`, `plugins/my-agent/l4-tools-guards/scripts/run-log.py`, `plugins/my-agent/l4-tools-guards/scripts/pre-gate.py`, `plugins/my-agent/l4-tools-guards/scripts/gate-report.py`, `plugins/my-agent/l4-tools-guards/hooks/subagent-log.py`, `plugins/my-agent/l4-tools-guards/hooks/permission-log.py`, `plugins/my-agent/l4-tools-guards/hooks/hooks.json`, `plugins/my-agent/monitor/monitor/runlog.py`, `plugins/my-agent/monitor/monitor/events.py`

### Task ID rules

- **Format:** `<YYMMDD>-<slug>`. `YYMMDD` is the Intake date in local time.
- **Slug:** 2–4 English words for the request in kebab-case: lowercase letters, digits and hyphens only, at most 30 characters (CLAUDE.md naming rule). A request in another language is rendered in English by meaning.
- **Who sets it:** the L1 Router chooses the slug at Intake and the create call adds the date. The person is not asked; the first gate popup shows the ID.
- **Duplicates:** when a folder with that name exists, the create call adds `-b`, `-c`, ... An existing task folder is never written into.
- **Never changes:** the ID stays until the task ends; an in-flight revision (change-requests.md) keeps it and is told apart by `rev`.
- **Follow-up tasks:** a request after G3 acceptance, a redo of an aborted task and a profile change after G1-B approval are new tasks with a new ID, and `intake.md` gets `Follows: <previous task ID>`.
- **Used in:** the task folder name, the `task:` line of `.active`, archive paths and paths passed to subagents.
- **`.active` format:** four `key: value` lines, `task:`, `phase:` (1–4), `session:` and `started:` (`YYYY-MM-DD HH:MM`). The Intake create call writes it, L1 updates `phase:` on each phase change, and it is deleted when the task ends. The hooks, the `SessionStart` notice and `continue` read it.

Detail: `plugins/my-agent/skills/my-agent/SKILL.md`, `plugins/my-agent/l1-orchestration/new-task.md`, `plugins/my-agent/l4-tools-guards/scripts/intake.py`, `plugins/my-agent/l4-tools-guards/lib/ma_active.py`
