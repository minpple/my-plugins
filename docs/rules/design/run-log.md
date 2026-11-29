# Run log and task IDs

### 4.7.2 run-log records: hooks record subagent calls automatically [proposed]

**Problem**

- my-dev records subagent calls through an instruction: "when a subagent returns, run `run-log.py --agent-id`".
- Because it is an instruction, a call is missing from the run-log when the main session forgets it. This does not fit principle 2 (enforce what matters; prompt instructions are only a backup).

**who records what**

| Record | Written by | How |
|---|---|---|
| Phase entry, step entry (`step:`), popup question (`ask:`) and choice (`answer:`), merge conflict handling, small fixes | L1 Recorder | Instruction: run `run-log.py` (includes the main session model MISMATCH check, P9). `ask:` is written just before the popup shows, `answer:` after the answer comes back. For the recommended option and the typed-in marker, see "Popup records" below. |
| G2 permission request and grant | L4 hook | `PermissionRequest` → `permission-log.py ask`, `PostToolUse` → `permission-log.py answer` (see "G2 records" below). On Codex the gate hook writes the `ask` and `release` lines and L1 writes the `answer` (see "Codex G2 lines") |
| A role run in the main session (`inline`, plugin 0.11.0) | L1 Recorder | Instruction: `run-log.py inline` after the result file is written (see "Inline lines" below) |
| Subagent call arguments | L4 hook | Main session `PreToolUse`(`Agent`) → `subagent-log.py call` |
| Subagent start | L4 hook | `SubagentStart` → `subagent-log.py start` |
| Subagent stop | L4 hook | `SubagentStop` → `subagent-log.py stop` |
| Guard deny (2026-11-01) | L4 hook | `scope-guard.py` / `plan-approved-check.py` → a `guard:` line (see "Guard lines" below) |

**line format (v0.19)**

- One record per line: `<YYYY-MM-DD HH:MM:SS> <kind>: <key=value ...>`. A value with spaces is wrapped in double quotes.
- A value with double quotes is also wrapped in double quotes, with `"` inside written as `\"` and `\` as `\\` (shell quoting rules, read with Python `shlex`). Values hold no line breaks; each is replaced by one space. This matters most for values that copy a command as is, such as `q=` in the G2 hook. The monitor cannot read a line that breaks this rule and skips it.
- A line without rev takes the rev of the latest `revision:` line (rev0 if there is none).
- A `step:` line is written on every entry into a step (1–8), with the step number, name, rev and the current session ID. The monitor uses the time and session ID of this line to count tokens per step in the main session transcript.

  ```text
  2026-10-24 15:56:02 step: n=3A name=Execute rev=0 session=4f2a…
  2026-10-24 15:56:10 call: agent=my-agent:coder model=- effort=- isolation=worktree background=true unit=u1
  2026-10-24 15:56:11 start: agent=my-agent:coder id=a81c… configured=sonnet effort=medium session=4f2a…
  2026-10-24 16:04:40 stop: id=a81c… unit=u1 actual=claude-sonnet-5-5 tokens=84213 in=61020 out=9870 cw=8113 cr=5210 secs=509 result=DONE end=ok mode=auto effort=medium
  2026-10-24 16:01:15 ask: gate=G2 agent=my-agent:coder id=a81c… tool=Bash q="npm i fast-json-stable-stringify"
  2026-10-24 16:01:30 answer: gate=G2 id=a81c… result=allowed
  ```

- Lines added 2026-10-29: `delegate: state=on|off how=flag|message|person|end` (delegated approval; the latest line is the state), `answer: … by=L1` (answered by the main session during delegated approval, or, since 2026-11-22, for a settled popup, 4.4), `profile: from=<old> to=<new> back=<1|2|-> archive=<folder or ->` (profile change at the first gate), and `fix: what="…" files=plan.md before=G1-B archive=<folder>` (a small `plan.md` edit by L1 before approval; architect rewrites keep the `revision … before=G1-B` line, so the tally's "plan rewrites before approval" counts architect rewrites only). The monitor shows them as phase items, with `answered by L1` beside the choice. Line added 2026-11-02: the `models:` line, `models: preset=<name> source=file` (the task's model preset, written at Intake and after a profile change at the first gate only when `Models:` is written; `run-log.py` needs `preset=` and `source=`).
- The existing lines (`cost:`, `revision:`, `stale:`, `base:`, `fix:`, `merge:`, `abort`, `deliver`, `resume`, `rules-changed`, `log-error`) use the same format. Examples of revision and back-to-Execute lines (4.8.1):

  ```text
  2026-10-24 15:20:00 revision: rev=0 before=G1-B why="split u2 in two" archive=archive/261024-152000-rev0-draft
  2026-10-24 16:50:00 step: n=3A name=Execute rev=0 session=4f2a… back="Verify FAIL 2" archive=archive/261024-165000-run1
  2026-10-24 17:02:10 fix: what="Scope change: criterion 3 is checked by the user later" files=plan.md
  2026-10-24 17:09:50 stale: id=a81c… rev=1
  2026-10-24 17:10:00 revision: rev=1 why="add --json to the output" archive=archive/261024-171000-rev1 to=2 invalidated=plan-review.md,verify.md,review.md keep="keep work/" state=pending
  2026-10-24 17:11:00 revision: rev=1 state=done
  ```

**Popup records: recommended option `rec=` and typed-in answer `other=1` (2026-10-26)**

- For every popup L1 shows (G1-A, G1-B, G3, E, Q), the end of the `ask:` line records the recommended choice as `rec=<label>`. The `(Recommended)` suffix is dropped and the label is written the same way as `choice=`. A popup with no recommended option gets `rec=-`. When the tally (`gate-report.py`) decides whether the recommended option was picked, it compares `choice` and `rec` after stripping ` (Recommended)` from the end of both (case inside the parentheses ignored), and the decision table also shows the stripped values. Old run-logs with the suffix still count the same way.
- If the person typed an answer through Other instead of picking a choice, `other=1` is added at the end of the `answer:` line. Writing the whole choice list into `ask:` breaks easily when a label holds `/` or quotes, and L1 knows whether the answer was typed in the moment it receives it, so the marker goes in `answer:`.

  ```text
  2026-10-27 00:41:10 ask: gate=G3 q="Commit approval: 261026-gate-report-feedback" rec=Commit
  2026-10-27 00:41:52 answer: gate=G3 choice=Commit
  2026-10-26 23:10:03 ask: gate=Q q="Which profile should this task use?" rec=dev
  2026-10-26 23:10:40 answer: gate=Q choice="dev, but skip the small-task exception" other=1
  ```

- **Old lines:** an old `ask:` line without `rec=` is still read, and the tally counts its recommended-pick as `unknown` (the recommended column shows `(not recorded)`). The line format is unchanged and only fields were added, so the monitor and existing scripts pass over `rec` and `other` as unknown key=value pairs.
- **Recommended-pick result (tally):** `by=L1` gives `delegated`, `pre=1` gives `in advance`, `prose=1` gives `prose reply` and `other=1` gives `typed (Other)` (checked in this order; the first three are left out of the yes/no share); after those four, `rec=-` gives `none` (a popup offered no recommendation; shown also when the popup has no answer; left out of the yes/no share; 2026-11-22, #27) and no `rec=` field at all (an old line) gives `unknown`; the recommended column shows `none` for `rec=-` and `(not recorded)` for an old line; `choice` equal to `rec` gives `yes`, otherwise `no`. A settled popup (4.4 "Popups after Intake") is an `ask` plus `answer … by=L1`, so it is counted with the L1 answers as `delegated`. `ask:` and `answer:` are paired on the key (gate, session, qn), each part taken from the line when present (2026-10-30; a popup with several questions has `qn=1`, `qn=2`, ... and sessions can interleave at one gate); lines without `session=` and `qn=` (old run-logs) are paired per gate in time order; an unpaired line gets `no answer`, `answer only` or `answered twice` in the note column, and the tally goes on. G2 lines are not put in the decision table.
- **Question key, session, prose and advance answers (2026-10-30):** `run-log.py` fills `session=` on `ask:` and `answer:` lines like on `step:` (`$CLAUDE_CODE_SESSION_ID`, else `.active`), unless given; `permission-log.py` adds `session=<session_id>` to G2 lines when the input has it. A popup with several questions gets one `ask` per question with `qn=1`, `qn=2`, ... and each `answer` repeats its `qn=`; a single question has no `qn=`. A prose reply sent while a popup is pending is `answer … prose=1` (a reply typed in the Other field keeps `other=1`); an answer given in advance is `pre=1`; `by=L1` is unchanged. Old lines without these fields are still read.
- **`cost:` moments and `ask` fields (2026-11-01):** `run-log.py step n=1A` also writes a second line `cost: session=<sid> usd=<value> baseline=1` when the statusline file gives a value and the run-log has no `cost:` line yet; nothing is written or printed otherwise. Since 2026-11-16 a `step` line that opens a phase (`n=2A`, `n=3A`, also with `back=`, and `n=4A`; `n=3`, `n=5` and `n=7` in an old run-log) is followed by the `cost` line of that moment, written by the same call; steps 1B, 2B, 3B and 4B write none. The baseline is no cut between tally stretches: it only gives its session the value the next cost line is measured against, so the stretch holding `1A Intake` has a cost (an older run-log shows `not recorded` there). L1 itself runs `cost` only before the G3 popup (4.8); until 2026-11-16 it also ran it at each phase change and at the start of Verify. `cost` refuses `baseline=`. `run-log.py ask` rejects `prose=`, `other=` and `pre=` with one stderr line and exit 1, writing nothing: they belong on the `answer` line.
- Later kind: the `guard:` line below (2026-11-01).

**Guard lines (2026-11-01)**

- `scope-guard.py` and `plan-approved-check.py` write one `guard:` line when they **deny** a call while a task is active. The fields, in this order (`ma_schema.GUARD_FIELDS`): `hook=` (`scope-guard` or `plan-approved-check`), `agent=` (the `agent_type`; `main` for the plan gate, which only sees the main session), `id=` (the `agent_id`, `-` when none), `tool=`, `decision=` (`deny`), `why=` (the reason as printed) and `cwd=` (the `cwd` of the hook input, `-` when it has none; added 2026-11-01 so a deny can be traced to the folder the call ran in; older lines end at `why=`). Example:

  ```text
  2026-11-01 02:40:11 guard: hook=scope-guard agent=my-agent:coder id=a81c… tool=Bash decision=deny why="my-agent scope-guard: coder may not read the environment (printenv)" cwd=/Users/me/dev/project
  ```

- Asks write no `guard:` line (a G2 ask has its own `ask:` line), and neither do allows. With no active task there is no run-log and no line. The hooks write through `ma_logline.log_guard`, which swallows any error: a failed write never changes the decision.
- The monitor shows the line as a `note` item under the hooks component; the run check and the tally accept the kind. Old run-logs without it read as before.

**G2 records (v0.19)**

- Claude Code shows the G2 confirmation window, so the Recorder cannot record it. The plugin hook `permission-log.py` records it.
- `PermissionRequest`: runs just before the confirmation window shows (hooks docs). The `ask: gate=G2` line records the requesting agent, the tool and a summary of the input.
- `PostToolUse`: writes `answer: gate=G2 result=allowed` only when the tool and input match the latest unanswered G2 `ask:`. For any other tool call it reads one file and ends.
- A G2 denial has no event that reports it, so it is not recorded as a G2 line. The monitor infers it and shows "not run". (A deny by scope-guard or the plan gate is different: those hooks write a `guard:` line, see above.)
- Finding `.active`, recording only `my-agent` tasks, and never blocking on failure (exit 0) work as in subagent-log.
- When a subagent requested the permission, the input carries `agent_id` and `agent_type` (F24). Without `agent_id` the ask is the main session's: the line is `agent=main id=-`. The hook never guesses a running subagent (2026-11-01; the earlier guess could attribute a main-session prompt to whichever subagent was running).

**Codex G2 lines (plugin 0.11.0)**

- On Codex a gate hook's ask is an exit-2 stop (4.14). The hook writes the ask itself, L1 writes the answer after its popup, and the hook writes a `release` when it lets the answered call through:

  ```text
  2026-11-04 14:02:11 ask: gate=G2 agent=main id=- tool=apply_patch q=/Users/x/notes/todo.md key=5c1e09a4b7d2f388 hook=plan-approved-check session=019a…
  2026-11-04 14:02:40 answer: gate=G2 tool=apply_patch q=/Users/x/notes/todo.md key=5c1e09a4b7d2f388 result=allowed session=019a…
  2026-11-04 14:02:41 release: gate=G2 hook=plan-approved-check tool=apply_patch key=5c1e09a4b7d2f388 session=019a…
  ```

- `key=` is 16 hex digits over the tool and the target; `q=` is the readable target (shell-quoted when it holds spaces or quotes) and is not compared. The answer is used once: the same call again after the release is a new ask. An answer with no key, a key that is not 16 hex digits, no `tool=` or `result=maybe` is not used and the reason says so; `result=denied` closes the ask and releases nothing.
- **How the readers class them:** L1's Codex `answer gate=G2` is a G2 hook line for the tally, so the decision table has no G2 row; `release` is a hook line too. The gate-report header counts `release` as a hook line and the ask and the answer as G2 lines. The monitor shows one G2 item per asking hook; when two hooks ask on the same call (same tool and key), each adds an item, and one keyed answer with no id closes every open item with that `key=` with the result of that answer (`allowed`, or `denied` for a denied one; the monitor's `events.py` does it so), while an answer with an id closes only its item. It shows nothing for `release`. On Claude Code nothing changes: `permission-log.py` writes the `ask` and `answer`, and the gate hooks write no run-log line for an ask.

**Inline lines (plugin 0.11.0)**

- `run-log.py inline agent=my-agent:<role> unit=<u|-> file=<result file|-> [result=…]` records a role the main session ran itself (4.5 "Inline roles"). The fields are `agent unit file result model`; `result=` is the first non-empty line of the result file (cut to 200 characters), and for `my-agent:coder` with `file=-` it is given as `result=`. A file of only blank lines gives `-`. A result file that is missing is refused (`run-log: inline needs the result file <path> (missing)`, exit 1, nothing written), and `agent=my-agent:main` is refused (exit 2).

  ```text
  2026-11-04 15:10:02 inline: agent=my-agent:verifier unit=- file=/Users/x/dev/my-plugins/.my-agent/261104-x/verify.md result="Verdict: ALL PASS" model=claude-opus-5-5
  ```

- **Readers:** the tally counts an `inline` line as one run of its role: `Verify runs`, `Scope Review runs` and `Plan Review runs` include the inline verifier, scope-reviewer and plan-reviewer, and `Subagents` reads `n (inline k)` when there is any (`| Subagents | 5 |` without). The monitor shows each as a finished agent item, for example `verifier · inline`. Without `inline` lines every reader prints what it printed in 0.10.0.

**hook design**

- **Location:** plugin hooks (`l4-tools-guards/hooks/hooks.json`) (4.5.1).
  - Plugin hooks run both in the main session and in subagents (F9).
  - `SubagentStop` in skill frontmatter never ran in my-dev, so it is not used (P12).
- **matcher:** `^my-agent:`. Only my-agent agents are recorded; subagents of other sessions and skills are left alone.
  - An empty matcher would also fire on `SubagentStop` of Claude Code's internal agents (prompt suggestions, `/btw` and so on), so it is never left empty (hooks docs).
- **Which task's run-log:** starting from the input `cwd`, the hook finds `.active` in the lookup order of 4.8.2 and reads the task ID. The `cwd` of a worktree agent is `.claude/worktrees/agent-<id>`, so the hook follows it to the main tree (F19). Without `.active` it writes nothing and lets the call pass.
- **What `PreToolUse`(`Agent`) writes:** only for calls whose `subagent_type` starts with `my-agent:`, a `call:` line with the call arguments `subagent_type`, `model`, `effort`, `isolation` and `run_in_background`. If the prompt has a `Work unit: u<n> …` line at the start of a line, it also writes `unit=u<n>` (v0.27, 4.8.2); a prompt that starts with `Background question: b<n> …` gives `unit=b<n>` in the same way (2026-11-24, Q45).
  - A `model` argument given in the call takes precedence over `model:` in the definition file (sub-agents docs "Choose a model"). Examples: rerunning coder with opus (4.8), and a task preset that changes a model (4.5). With a preset the `call:` line carries the preset's `model` and `effort` for the fields that differ from the definition file (`-` for the others), and `start:` and `stop:` show the effort. The MISMATCH check still compares the actual model with the call model, so a preset is checked like any call argument.
  - The `isolation` argument is recorded too, which gives the data for probe 5 (whether a worktree given as a call argument is applied).
- **What `SubagentStart` writes:** start time, `agent_type`, `agent_id`, expected model (Configured), expected effort, and the main session ID (`session=`, which the sweep uses to find the meta file). The input has no `permission_mode`, so the permission mode goes on the `stop:` line (F23).
  - **Expected effort:** decided in the same order as the model: `effort` on the `call:` line → `effort:` in the definition file. If the environment variable `CLAUDE_CODE_EFFORT_LEVEL` is set, its value is written with `env` added. Effort gets no MISMATCH check.
  - **Expected model:** the `model` on the latest `call:` line for the same `agent_type` if present, otherwise `model:` in the definition file.
  - **Finding the definition file:** strip `my-agent:` from `agent_type` (`my-agent:architect`) and find the path in the `agents` list of `plugin.json` whose file name is `architect.md`. The definition files live in the level folders (4.5.1), so `~/.claude/agents/` is not checked. If none is found, Configured is written as `unknown` and a `log-error` line is added.
  - With parallel calls, `call:` lines cannot be matched exactly to start events. The L1 rule of never calling the same `agent_type` with different models at the same time avoids this.
- **What `SubagentStop` fills in:**
  - From `agent_transcript_path` it reads the model that actually answered (Actual), the tokens and the run time. This works like my-dev `agent-log.py`.
  - The first line of `last_assistant_message` is recorded as the result. Examples: `READY FOR APPROVAL`, `Verdict: ALL PASS`.
  - `unit=`: read from the first user entry of the transcript (the delegation prompt) the same way as for `call:`. The `stop:` the sweep writes does the same (v0.27).
  - The input `permission_mode` and `effort.level` are recorded as `mode=` and `effort=` (F23). If the same `agent_id` already has as many `stop:` lines as `start:` lines, nothing is written (the same event came twice).
  - **Agents called again (v0.25, F33):** an agent called again with `SendMessage` gets a new `start:` with the same id. From the second one on, `stop:` reads only the transcript entries after the time of that id's last `start:` minus 2 seconds to count tokens, model, time and the SubagentHandback result.
  - The sweep looks only at ids that have no `stop:` at all. While an agent is called again, its meta file keeps `"finished": true` from the first run, so a sweep that closed a running worker as `partial` would skew the E count. Remaining risk: if a run called again ends on maxTurns, no `stop:` is written (the missing-call check shows it).
  - How the run ended is recorded as `end=ok|partial|error`. E's "a work unit stopped twice" counts `partial` and `error` of workers (researcher, writer, coder) with the same rev and the same `unit=`, a `b<n>` ID included (4.8). Lines without `unit=` (calls that are not a work unit, such as the prototype writer, and old lines) are separate jobs, so they are counted per agent id.
  - **The two meanings of `PARTIAL` (review D4):** `PARTIAL <reason>`, which a worker writes itself on the first line of its result (it could not finish its job; kept in `result=`), and a run that ended without a final answer (`end=partial`, maxTurns). L1 treats both as "worker stopped" (4.8); the monitor's E indicator counts only `end=`.
- **Agents ended by `maxTurns` (sweep):** in this case `SubagentStop` does not arrive (F22). When `run-log.py` writes an L1 line and when the `SubagentStart`/`SubagentStop` hooks run, the meta file (`<session>/subagents/agent-<id>.meta.json`) is checked for each `start:` line that has no `stop:` yet.
  - If `"finished": true` and the `stop_reason` of the last assistant entry in the transcript is not `end_turn`, a `stop: … end=partial` line is written. Tokens, model and time come from the transcript; effort is that entry's `effort`.
  - `run-log.py` then prints `PARTIAL: <agent> <id> unit=<u…|b…> stopped before its final reply (maxTurns?)` once (`unit=` only when present). L1 passes this line to the person.
  - If it is `end_turn`, `SubagentStop` will write the line, so the sweep leaves it alone. An old `start:` line without `session=` is searched for in every session folder.
  - If Configured and Actual differ, `MISMATCH` is written (model aliases are turned into real model IDs before comparing), and the person is told in one line at the next L1 record.
- **never blocks on failure:** recording hooks always end with exit 0 and have no `onFailure`. If recording fails, a `log-error` line goes into the run-log and the task goes on.
- **Missing-call check:** the Recorder checks in the ④ Accept phase with `gate-report.py check` (2026-11-01). The task's sessions are the `.active` `session:` and every `session=` of a `start:` line; the transcripts are `<claude projects>/*/<session>/subagents/agent-<id>.jsonl` and the agent type is `agentType` in the sibling `agent-<id>.meta.json`. A transcript of a `my-agent:` agent is compared with the `id`s of the `start:` lines and each one without a line prints `missing start: id=… agent=… transcript=…`; another agent type is counted as `other`; a missing, unreadable or typeless meta key is compared as `agent=unknown` and counted as `untyped`. The check also prints a `mode not auto:` line per `stop:` line whose `mode=` is present and not `auto`, then a `summary:` line. A transcript last written before the first run-log line of the task belongs to an earlier task of the same session; it is counted as `earlier` in the summary and not compared (2026-11-19: a session that had run several tasks reported 249 of 314 transcripts as missing). It writes no file and exits 0 with findings, 1 with no active task. Each missing call is raised in the retrospective as an L4 improvement point.

**Confirmed by probes** (`tests/probe/results.md`)

1. `SubagentStart`/`SubagentStop` in the plugin run for the plugin agents (`my-agent:*`) (probe r1).
2. The `cwd` of an agent with `isolation: worktree` is the worktree. The hook follows the `.git` file to the task whose location contains the worktree (the nearest containing checkout of the same repository), then to `.active` in the main checkout (F19; 2026-10-31).
3. Whether agents inside a workflow raise these events is not known yet. It is checked in step 6 (workflow) together with probe 10. If they do not, L1 records them from the agent list in the workflow result.
4. The actual effort is in the `SubagentStop` input and the transcript. It is recorded as `effort=` on the `stop:` line (F23).

### 4.7.3 Task ID rules [proposed]

- **Format:** `<YYMMDD>-<slug>`. Examples: `261024-hooks-notify-note`, `261024-cli-json-output`
  - `YYMMDD`: the Intake date. The `intake.py facts` call prints it (`date:`, local time) and the `intake.py create` call uses the same format for the ID.
  - `slug`: 2–4 English words for the request in kebab-case. Only lowercase letters, digits and hyphens, at most 30 characters (CLAUDE.md naming rule). A Korean request is rendered in English by meaning.
- **Who sets it:** the L1 Router, at Intake, chooses the slug; the `intake.py create` call adds the date. It is not asked separately; the task ID is shown in the first gate popup (G1-A; G1-B in a small task).
- **Duplicates:** if `<task_dir>/` already has a folder with the same name, the create call adds `-b`, `-c` (the facts `ids:` line lists the day's IDs). Never write into an existing folder.
- **Never changes:** the task ID stays the same until the task ends. An in-flight revision (4.8.1) does not change it; revisions are told apart as `rev1`, `rev2`.
- **Follow-up tasks:** a follow-up request after G3 acceptance gets a new task ID, and `intake.md` gets `Follows: <previous task ID>`.
- **Where it is used:** the task folder name, the `task:` line of `.active`, the run-log title, archive folder paths, paths passed to subagents
- **`.active` format:** four lines. The hooks, `subagent-log.py`, the `SessionStart` notice and `continue` read this format.

  ```text
  task: 261024-hooks-notify-note
  phase: 2
  session: <session ID>
  started: 2026-10-24 15:30
  ```
