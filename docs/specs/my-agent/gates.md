# HITL gates

### HITL gates

The gates are the points where a task waits for the person. Two more files belong to gates.md: `gates-guards.md` (G2 and the guards) and `gates-g3.md` (G3 and delivery).

| Gate | When | Enforcement | What the person sees | Choices |
|---|---|---|---|---|
| **G1-A Scope confirmation** | When Scope ends | Step condition: `## Confirmation` in `scope.md` | The gate report in chat, written by L1, and the Report tab: the scope summary, criteria count and non-goals. | Confirm / Revise / Abort |
| **G1-B Plan approval** | When Plan Review ends (after the prototype, if one was made) | **Hard gate hook** (below) | The gate report in chat and the Report tab: the plan summary, work units, estimate, `Models` rows and a link to the prototype | Approve / Request changes / Abort |
| **G2 Risky action** | Right before the tool is called | The `ask` and `deny` list, applied by `permission-guard.py`, and the other gate hooks, only while a task is active (F9, F18). On Codex a gate hook's ask stops the call and L1's own popup asks (hosts.md) | Tool, arguments, requesting agent | Allow once / Deny |
| **G3 Final acceptance** | Verify ALL PASS, Review BLOCKER 0 | Step condition + verdict freshness hook | The gate report in chat and the Report tab: the Verify and Review results, the found and fixed counts and each open SHOULD-FIX and NITPICK item. The dev profile adds the `Commit message` and `Diff` rows, the others the `Save path` row | Accept / Rework / Abort. The dev profile: Commit / Rework / Abort. With open review items a fourth choice, `Rework: fix all open items`. The dev profile may offer a remote take |
| **E Escalation** | 3 FAILs in a row in Verify, the same work unit stopped twice (same `unit=`), a workflow ends in error, a merge conflict exposes a plan error | Step rules | The overview table (its "Approving" row says what is stuck), then `### Details`: where it is stuck and what was tried | Give direction / Change scope / Abort |

- **Who answers:** the person. L1 answers only under delegated approval or for a settled popup (below), and never G2 or E.
- **E `Give direction`:** when it changes a unit's approach, L1 adds `Scope change: u<n> <new approach>` under `## Approval` of `plan.md` and a `fix` line.

Detail (under `plugins/my-agent/`): `skills/my-agent/SKILL.md`, `l1-orchestration/gates.md`, `l1-orchestration/recorder.md`, `l1-orchestration/phases/*.md`, `l1-orchestration/profiles/*.md`, `l2-design-judge/agents/*.md`, `l4-tools-guards/hooks/plan-approved-check.py`, `l4-tools-guards/lib/ma_schema.py`, `l4-tools-guards/scripts/pre-gate.py`, `findings.py`, `plan-lint.py`, `report-ko.py`

**Delegated approval**

- **On:** by the `--auto` flag at Intake, or by a message such as "go ahead without asking me" that the person confirms once. The state is the latest `delegate` line of the run-log, so it holds after compaction and `continue`.
- **What L1 answers:** G1-A, G1-B and every other popup that has a recommended choice, with that choice. It writes `ask` and `answer … by=L1` and shows one chat line `<question> → <choice> (answered by L1)`.
- **Always the person:** G2 and E, the G1-A or G1-B popup after the third `REVISE`, a popup without a recommended choice, the Intake popups and the flag popups.
- **G3:** L1 answers from the open counts of `review.md`. No open item: Accept (dev: Commit); open risks are listed in the chat and do not stop the take. Open items: `Rework: fix all open items`, without a popup. A `findings: FAIL` line sends G3 to the person. L1 never answers with a remote take.
- **Caps:** the G3 fix loop has 3 rounds; with open items after the third, L1 goes to E. Every other loop (Scope Review `REVISE`, Plan Review `REVISE`, Verify FAIL, Review BLOCKER) goes to E before a 6th round. Rounds are counted from the latest `delegate state=on` line or E answer.
- **Limits of delegation:** the hard gate opens only on the approval line written after a G1-B answer, and the commit after a G3 that L1 answered still raises the G2 dialog.
- **Off:** by a take-back message (`delegate state=off how=person`), or at G3 acceptance or Abort (`how=end`).

**Popups after Intake**

- **Settled popup:** after Intake, a non-gate popup whose answer follows from the request, the files or an earlier answer of the person in this task is not asked: L1 answers it with the recommended choice (`answer … by=L1`) and shows the `(answered by L1)` line.
- **Always asked:** G1-A, G1-B, G3, G2, E, every Intake popup, a popup without a recommended choice, and a popup the person earlier answered against the recommendation or with a question back.
- **Stand-alone popup:** the person can answer every popup without the chat text: it names what it asks about by content and says what each option leads to.
- **Label line:** every popup L1 asks starts with `[<step ID>] <step name> · <gate>`, the gate being `G1-A`, `G1-B`, `G3`, `E`, or `Q` for a non-gate popup, and the step name the English name of the step table in steps-and-profiles.md.
- **Layout:** after the label comes the short question; every later part is one `- ` line of at most two sentences; the last is `- Next: …`. A popup has at most 4 choices (overview.md).
- **Gate popup text (G1-A, G1-B, G3):** the short question, the counts line `BLOCKER · <n> / SHOULD-FIX · <n> / NITPICK · <n>` (open counts of the latest round; capitals in every language), one plain line for each term the person may not know, each open item on its own line (at most 10, then `… and <k> more`), then what happens next.
- **Person's-choice mark:** a `scope.md` line settled by the person's own answer in the Scope interview ends with `(the person's choice)`; an answer L1 gave gets no mark. scope-reviewer does not report such a line as unsettled.
- **Finding mark `[ask person]`:** scope-reviewer and plan-reviewer mark a finding that must go to the person: one that changes a criterion, non-goal, constraint or `(the person's choice)` line, or one that needs the person's answer. Any severity can carry it; the mark does not change how a finding is counted.
- **Findings after a judgment:** after every Scope Review and Plan Review judgment L1 shows all findings in one chat table that says who decides each. Unmarked findings are handled without a popup (an unmarked SHOULD-FIX is applied; only an unmarked Plan Review NITPICK may be declined); marked ones are asked in one popup (`Apply all (Recommended)` / `Confirm without applying` or `Approve without applying` / `Pick myself`). A BLOCKER is always fixed.

**Gate report calls**

- **Chat report:** at G1-A, G1-B and G3 the chat report is the full gate report: `### Overview`, `### Takeaway`, the `| Item | Value |` table of 5–8 rows, the findings table and one pointer line to the Report tab. Only E has `### Details`. No gate starts the monitor.
- **Who writes it:** L1 at G1-A, because no writer runs before the scope is confirmed; `my-agent:writer` at G1-B and G3 (`report/`, below). L1 shows the writer's text unchanged and adds only the dev `Commit message` and `Diff` rows and the cost.
- **Pre-gate call:** right before the G1-A, G1-B and G3 popups, in every profile, L1 runs `pre-gate.py`. It writes the `cost` line (G3) and the `ask` line and prints the report text, the findings table and the pointer line. It opens the Report tab only when `report_open` is on, and never stops the gate.
- **Findings table:** `findings.py` prints `Severity | Found | Fixed | Open` with one row per severity. The counts cover every round of the current revision, each cell showing the rounds joined by `/`; Open is what the latest round leaves open. The Report tab counts through the same `ma_schema` functions, and the judges write the per-round counts in a `## Counts` table of their file.
- **Plan Review decisions:** L1, not architect, writes the `## Decisions` lines of `plan-review.md`.

**Gate report files (`report/`)**

- `<task_dir>/<task-id>/report/G1-B.md` and `report/G3.md` hold the writer's gate report prose (`### Overview`, `### Takeaway`, the `| Item | Value |` table) in the request language. `report-ko.json` in the task folder holds the Korean copy of the Report texts.
- Only `my-agent:writer` writes the report files: scope-guard lets the writer write `work/`, `prototype/`, `report/` and `report-ko.json` in the task folder.
- The G1-B report is written before the plan is approved, so the hard gate lets the writer through for it on a condition (below).

**G1-B hard gate**

- **Mechanism:** the plugin `PreToolUse` hook `plan-approved-check.py`. With `onFailure: block`, a hook that fails blocks the call.
- **When the hook applies:** while a task is active (`<task_dir>/.active` is found, resume-and-task-location.md) and its `plan.md` has no `Approved` line under `## Approval`, whatever the phase. It judges only the main session that owns the task (`session:` in `.active`); scope-guard covers the subagents. Without `.active`, or in another session, the hook passes.
- **What is denied:** `Agent` and `Workflow` calls. No delegation goes down before approval, except to the allow list.
- **What is asked:** an `Edit`, `Write`, `NotebookEdit` or Bash command that writes or changes git outside the active task folder, or whose write target cannot be told. The person allows it only for their own request.
- **Allow list:** `my-agent:explorer`, `my-agent:scope-reviewer`, `my-agent:architect` and `my-agent:plan-reviewer`, by the `subagent_type` of the call.
- **Writes that pass:** the active task folder, the records folder's `.active`, and `active-index.json` and `projects.txt` in the data folder. A sibling task folder is asked.
- **Writer exception:** `my-agent:writer` passes for a prototype when the `## Prototype` section of `plan.md` (or of `scope.md`, at G1-A) has the line `Prototype: requested`, and for the G1-B report when its prompt has the line `Gate report: G1-B` and the task folder has `plan-review.md`.
- **Researcher exception:** `my-agent:researcher` passes only for Background research: the profile is not research, the scope is confirmed, `scope.md` has `## Background research`, and the prompt names a `Background question: b<n>` listed there.
- **Who writes the lines:** only L1 writes the approval line and the `Prototype: requested` line. scope-guard blocks an architect write that adds either or changes `## Revisions`.
- **Plan gaps:** the plan cannot be approved while a format check fails: a completion criterion without a check tag; in the dev profile a `[check: command]` criterion that no work unit marks `(criterion <n>)`; a `Files to change` path in the task records folder; a `(background b<n>)` mark that names no question of the scope. L1 runs `plan-lint.py` at the start of 2B, and the hook denies an Edit or Write that puts the `Approved` line into a plan with a gap.
- **Blocking again:** when a change request moves the task back, L1 empties `## Approval` and the gate holds again.
- **`.active`:** L1 writes it at Intake and deletes it after the retrospective, on abort, or when it switches to another task. A broken one passes with a one-line warning.
- **remaining risk:** the Bash checks do not catch every write ("Accepted limits" in `gates-guards.md`).

**What G1-B shows: mock-up and prototype**

| Item | Rule |
|---|---|
| **mock-up** | Required in every profile. architect writes it in `## Mock-up` of `plan.md`: the normal and the exception cases of the scope, each tagged with its criterion number. It adds no requirement. |
| **prototype** | Optional, for work that must be seen to be judged. architect says in `## Prototype` whether one is needed; the person decides (`Make a prototype (Recommended)` / `Mock-up is enough` / `Plan change`). |
| **prototype form** | One HTML file, `<task_dir>/<task-id>/prototype/index.html`, built by the writer with the plugin's `mock-up` skill, checked by L1 and opened locally by `open-html.py`. Nothing is published. |
| **Prototype at G1-A** | The Scope interview asks once for a UI task, and a G1-A `Revise` may ask for one; L1 writes `Prototype: requested` into `scope.md`. The G1-B prototype is remade only if the mock-up changed. |
| **What a prototype is** | Material for checking the plan, not a deliverable. Build reuses its code only when a work unit says so. |

**actions G2 asks about**

- **`ask` rules:** `git commit` and `git push` (also with git options before the subcommand), `rm -rf`, package installs (`npm i`, `npm install`, `pip install`, `pip3 install`, `brew install`), and the MCP tools that send outward (Slack send and schedule, GitHub pull request, file write and push, Vercel deploy).
- **Writes outside the working directory:** after G1-B approval `plan-approved-check.py` asks about a write outside the task location, the data folder and the path the scope declares (`- Deliverable location:` or `- Save path:`). The retrospective copy folder (`<data folder>/gate-report/`, or `$MA_GATE_REPORT_DIR`) passes.
- **`deny` rules:** 21 `Read` rules for secret files: `.env` and its environment variants (not the template files), `*.pem`, `*.key`, `*.p12`, `~/.ssh`, `~/.aws`, `~/.gnupg`, `~/.kube`, `~/.config/gh`, `~/.config/gcloud`, `~/.docker/config.json`, `~/.netrc`, `~/.npmrc`, `~/.pypirc` and `~/.git-credentials`.
- **Who answers:** the person, always; delegated approval never answers G2. A risky action is allowed once, never for the session (F3).
- **One exception:** in the dev profile the person's own G3 `Commit` answer approves the one task commit that follows it, on Claude Code only (`gates-g3.md`). Every push still asks.
- **On Codex:** a gate hook's ask stops the call; L1 asks in a G2 popup (`Allow once` / `Deny`) that it never answers itself, and one answer releases one call (hosts.md).
- **Install:** the list is `permissions/permissions.json`, read only by `permission-guard.py`; nothing is merged into the user settings. The git guard and the verdict freshness hook add their own asks and denies.

**Storing the deliverable after G3 (general, research · docs profiles)**

The dev profile does not use this table: the commit is the deliverable.

| Item | Rule |
|---|---|
| Location | The save path is in the deliverable format of `scope.md` and is confirmed at G1-A. Without one it is the task folder's `deliverable/`. |
| File name | English, lowercase, hyphen-separated (CLAUDE.md naming rule). |
| Overwriting | A file with the same name is not overwritten; the new file gets `-2`. If the work edits an existing file, the scope names that path and G3 shows the diff. |
| Who, when | After `Accept` at G3, L1 copies the final version from the task folder to that location. Workers do not write outside the task folder (scope-guard). |
| Approval | The G3 report shows the exact path to save to, so `Accept` also approves a write outside the working directory. |
| Record | The saved path goes into `intake.md` as `Delivered: <path>` and into the run-log as a `deliver` line. Follow-up tasks (`Follows:`) find the earlier deliverable by it. |
