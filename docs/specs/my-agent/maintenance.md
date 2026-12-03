# Maintenance

### Maintenance interventions

The person maintains the system. A symptom points to one level, and the fix is made in that level's files.

| Symptom | Level | Where to look | What to fix |
|---|---|---|---|
| A phase was skipped, too many or too few questions, wrong profile chosen | **L1** | Phase order in the run-log, popup records | `SKILL.md`, `l1-orchestration/` |
| The plan is sloppy, verdicts are too loose or too strict | **L2** | Verdict files, the judge's transcript | `l2-design-judge/agents/*.md` |
| Low deliverable quality, edits outside the scope, the same failure again and again | **L3** | The worker's transcript, the diff | `l3-workers/agents/*.md` |
| Fails to block what it should, blocks the wrong thing, wrong records | **L4** | Hook output, `/hooks`, the Errors tab of `/plugin`, `claude plugin validate --strict`, `claude --debug` logs | `l4-tools-guards/` (including tests) |

**Maintenance records and when to step in**

- **Decision records and backlog (`docs/decisions/`, `docs/backlog/`):** a dependence on external behavior, a point to watch or an accepted limit is written in a decision record; an open risk or a probe still to run is a `next` item in the backlog.
- **Feedback file:** improvement points are kept with their level in `<data folder>/feedback.md`, written only through `feedback.py`. It has the sections `## Open` and `## Done`, one line per item: `- [open|done] L<1-4> <YYYY-MM-DD> <task-id>: <text>`. An open item may end with ` (again: <task-id>, <task-id>)`, the tasks it recurred in; a line without it is an item met in one task. Closing an item moves it to `## Done` with what fixed it.
- **Filing:** before it files a point (a `clear` suggestion of the gate report, another improvement of the task, a missing-call improvement), the retrospective reads the open items of that point's level. A new problem becomes a new item; a problem an open item already describes gets no new line, and the task ID is recorded on that item; a suggestion that asks for no change is not filed. L1 judges whether two points are the same problem: it records a recurrence only when the open item clearly describes the same problem and files a new item when in doubt. The script never merges by likeness of text. A `clear` point that L1 also found itself is filed once.
- **Signal:** an open item met in 3 or more tasks (the task that filed it and 2 or more recurrences) is shown to the person by the Recorder. The count of open items per level is not a signal. Nothing closes, deletes or expires an item by itself; the person sees the closings before they run.
- A component that caught nothing over several tasks is a candidate for removal (overview.md, "Principles").

**Retrospective**

Every task ends with a retrospective in ④ Accept, after the G3 take, in every profile. An aborted task has none.

| Order | What | Who |
|---|---|---|
| 1 | The `Delivered` and `deliver` records, then `Status: done` in `intake.md` | L1 |
| 2 | An end-of-task `cost:` line, then the tally of the gate decisions and metrics into `gate-tally.md` | L4 `run-log.py cost`, `gate-report.py tally` |
| 3 | Interpretation into `gate-report.md`: a 3-line summary, the decision table, 3–5 tendencies, suggested improvements | L2 `my-agent:gate-analyst` |
| 4 | The check before anything leaves (security.md), then the copy to `<data folder>/gate-report/<task-id>.md`; the two paths and the summary are shown in the chat | L1, L4 `gate-report.py copy` |
| 5 | Feedback: each suggestion marked `clear` (L1), other improvement points of the task at their level, each filed as a new item, recorded as a recurrence on an open item, or not filed; and one L2 item when `Judge misses` is above 0, always filed with `add L2` | L1, `feedback.py` |
| 6 | Count of open feedback items per level and the open items met in 3 or more tasks | L4 `feedback.py count` |
| 7 | Missing-call check and mode check (run-log.md); each missing call is filed as in row 5, at L4 | L4 `gate-report.py check` |
| 8 | Snapshot of the main session's tokens per step and its L1 call counts over the step windows: calls, calls with a single tool use, tool uses per tool kind, shell calls that run the run-log script (resume-and-task-location.md, "Usage snapshot") | L4 `usage-snapshot.py` |
| 9 | In a task worktree: the task log is copied to the main checkout (delegation.md) | L4 `task-log-copy.py` |
| 10 | Cleanup: the `Cd(...)` rule (delegation.md), `.active` and the task's line in `active-index.json`; in the dev profile, last of all, the task branch cleanup (gates-g3.md) | L1, L4 |

- **Why this order:** the tally must find the running task, and scope-guard blocks my-agent agents without `.active`, so the retrospective comes before `.active` is deleted. `Status: done` comes first so that `continue` does not redo G3 after a cut-off.
- **Split:** L4 only counts and does not interpret. L2 gate-analyst interprets and writes the report, and reads nothing but the tally. L1 writes neither; it copies the report with the script, never with `cp`, which the verdict freshness hook would block.
- **Profile:** L1 passes the profile in the prompt. The tally does not carry it, gate-analyst cannot read `intake.md`, and the gates differ by profile (in dev, G3 is commit approval).
- **Popup tendencies:** for each clear tendency, gate-analyst proposes a popup-side action: in popups of the same kind, if the recommended option is always picked, skip that popup's question or keep its default; if another option is always picked, adjust the recommendation (default).
- **Judge misses:** a verifier `Verdict: ALL PASS` followed, with no Verify in between, by a G3 `Rework`. The answer `Rework: fix all open items` is not a miss and is counted apart. The L2 item names the criterion the person sent back.
- **The copy** never overwrites: a name that exists gets `-2`, `-3`.
- **A failed step never undoes the take.** When the tally, the report or the copy fails, L1 says the cause in one line and goes on. Without a report the `clear` items are not filed; the other items are.
- **Cut off:** when the session ends during the retrospective, `continue` only does the cleanup of row 10. The retrospective is not redone.

**`gate-tally.md` format**

| Section | Content |
|---|---|
| `## Decision table` | `\| # \| Gate \| Question \| Recommended \| Choice \| Picked recommended \| Note \|`; without decisions, one line `No decisions …` |
| `## Metrics` | `\| Item \| Value \|` |
| `## Cost and tokens per stretch` | `\| Stretch \| Steps \| Cost USD (approx.) \| Subagent tokens \|` |

- Picked recommended is `yes`, `no`, `delegated`, `in advance`, `prose reply`, `typed (Other)`, `none` or `unknown`. Only `yes` and `no` count toward the share.
- gate-analyst copies four columns into `gate-report.md`: Gate, Question, Choice, Picked recommended.
- The metrics count runs of the verifier, the scope-reviewer and the plan-reviewer, subagents, judge misses, model mismatches, L1 small fixes, adjustments within the approved scope, plan rewrites before approval, in-flight revisions and calls raised to opus, and list the reasons of each return to Execute.
- A judge's runs are counted from its `start:` and `inline:` lines, not from step lines.
- A stretch is cut at `cost:` lines. Its cost is an approximation (failure-handling.md), and `not recorded` without `cost:` lines and for the stretch before a session's first one. The retrospective writes a `cost:` line right before the tally, so the last stretch has an end and a cost; without a readable cost it stays `not recorded`.

**How to fix the system**

- my-agent is fixed through its own dev profile, so a fix passes G1-B (plan approval) and G3 (commit approval).
- When the person fixes it directly in a normal session, a decision the change makes is written as a decision record and open work as a backlog item, with the ID `direct-<yymmdd>-<slug>`.

**Not locking itself out (self-modification)**

- The plugin reads the repository in place (F17), so a coder that fixes my-agent edits hook scripts that are running.
- A broken gate hook blocks, because of `onFailure: block`, and not only in the session of the task: plugin hooks run in every session that has the plugin on. A broken plan approval or verdict freshness hook blocks writes and delegation, a broken scope-guard blocks my-agent agents, and a broken permission-guard blocks Bash, Read, Grep, Glob and MCP tools on Claude Code and Codex, and every tool call on Antigravity.
- **Prevention:** a work unit that changes `l4-tools-guards/hooks/` is merged only after that hook's unit tests and `claude plugin validate --strict` pass. The plan states this condition.
- **Way out:** in a normal terminal, `claude plugin disable my-agent@my-plugins` removes all plugin hooks. Restore the file with `git checkout -- <file>`, then `claude plugin enable my-agent@my-plugins`. Disabling is the only way out, because a new session has the hooks too.

Detail (under `plugins/my-agent/`): `l1-orchestration/retro.md`, `l1-orchestration/resume.md`, `l1-orchestration/recorder.md`, `l1-orchestration/phases/accept.md`, `l1-orchestration/profiles/dev.md`, `l2-design-judge/agents/gate-analyst.md`, `l4-tools-guards/scripts/feedback.py`, `l4-tools-guards/scripts/gate-report.py`, `l4-tools-guards/scripts/usage-snapshot.py`, `l4-tools-guards/scripts/task-log-copy.py`, `l4-tools-guards/scripts/task-branch.py`, `l4-tools-guards/lib/ma_gate_report.py`, `l4-tools-guards/hooks/hooks.json`
