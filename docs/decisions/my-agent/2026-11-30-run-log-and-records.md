# Run-log, task records and the project blueprint

- Status: accepted
- Superseded in part by 2026-12-02-delegated-approval-covers-more-popups.md

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- The blueprint keep-or-change popup lists first, as recommended, the choice L1 judges right and says why in the question, one popup per conflicting line: `Change it` when the request cannot be met while the line stays or L1 judges a change better, `Keep it` when the request can be met with the line kept and a change is not judged better (for example an incidental conflict); the run record names the same choice, so a settled or delegated answer follows it — the person chose it at Scope; other popups whose recommendation is written as fixed were not reviewed (261126-popup-intake-cdguard)
- Only the explorer reads the blueprint files at step 1B and copies the entries the request touches into `explore.md`; L1 only checks with Glob that a file exists — so a long blueprint costs explorer tokens, not L1 context (direct-261127-maintenance-split)
- The sweep's `end=partial` depends on Claude Code's `subagents/agent-<id>.meta.json` `finished` field and the transcript's last `stop_reason`, and it counts every end other than `end_turn` as partial (so a cut for another reason also counts toward E's "a work unit stopped twice") — no finer signal exists; if that format changes, workers stopped by maxTurns get no stop line (probe r4, r7) (direct-261127-maintenance-split)
- On Claude Code `popup-log.py` (PreToolUse and PostToolUse, matcher `AskUserQuestion`, timeout 10) writes the `ask` before and the `answer` after each popup the main session of the owning task shows; its post output gives L1 the written lines as `additionalContext`, from which the approval minute is read (else the last `answer` line of `run-log.md`); L1 still writes `by=L1`, `prose=1` and `pre=1` lines, the lines of a popup it asks in a session that does not own `.active`, and every popup line on Codex and Antigravity; the G1-A, G1-B and G3 `ask` stays with `pre-gate.py` — the person chose Claude Code only and the gate `ask` kept with the pre-gate step (261130-l1-call-reduction)
- A record call (`step` and the other run-log lines) goes in the same message as the next call that does not need its output; a value a plugin script needs is found by the script (`run-log.py base` takes `commit` and `dirty` itself, `-` when it cannot), while a value that goes into an agent call's arguments or a chat report row is still fetched by L1 — the person chose this width (261130-l1-call-reduction)

## Alternatives considered

Not done, by decision:

- Task folders from before the English file formats of 2026-10-28 (Korean headings) are not read by the hooks, scripts or monitor — no reader for the old format is kept (direct-261127-maintenance-split)

## Consequences

What later work must keep:

- The step IDs (`1A` Intake, `1B` Explore → Scope with Background research inside it, `2A` Plan, `2B` Plan Review, `3A` Execute, `3B` Merge, `4A` Verify, `4B` Review → Deliver) are used in run-log step lines, rule-file headings and references, the design doc and the generated architecture page, the scripts and their tests; the letter scheme, the ①–④ phase display and the step names do not change; old run-log step lines carry only the numbers 1–8 and stay readable, also in a log that mixes old and new lines; old task records are not rewritten (261125-reduce-l1-cost)
- The run-log line kinds and their fields stay as they are, so existing task records stay readable by the tally, the monitor and the tray app (261120-g3-findings-auto)
- The record markers the rules write (`- Approved <YYYY-MM-DD HH:MM> G1-B` under `## Approval`, `Confirmed …` under `## Confirmation`, the numbered `## Completion criteria` list, `Status:`/`Location:`/`Profile:`/`Request:` in `intake.md`) match the shared parser in `plugins/my-agent/l4-tools-guards/lib/ma_schema.py` that the hooks and the monitor use — a marker and its parser change together (direct-261127-maintenance-split)
