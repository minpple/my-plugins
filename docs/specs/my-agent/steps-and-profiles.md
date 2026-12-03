# Steps and profiles

### Common steps and profiles

The 8 steps run in pairs as 4 phases. Each phase ends at a gate. The three profiles (general, research, dev) share the steps and differ only in the cells of the table.

```text
 ① Define              ② Plan                  ③ Build                 ④ Accept
 Intake → Explore      Plan → Plan Review      Execute → Merge         Verify → Review·Deliver
 → Scope ──[G1-A]──►   ──[G1-B]──►             (G2: exceptions during run) ──►  ──[G3]──► done
                                                 E: hand to the person from any phase when failures repeat
```

| phase | Step | Level in charge | What it does | General | Research · docs | Dev |
|---|---|---|---|---|---|---|
| **① Define** | 1A Intake | L1 Router | Classifies the request and sets the profile (the person's profile flag if given, otherwise the Router's recommendation, confirmed by the person in a popup) and task ID (run-log.md, "Task ID rules") | ← | ← | ← |
| | 1B Explore → Scope **(G1-A)** → Background research | L3 explorer → L1 → L2 scope-reviewer → L1 → (L3 researcher) | Gathers facts, then interviews for WHAT/WHY, Scope Review judges `scope.md` against the request (profiles with G1-A), and the person confirms; right after G1-A `Confirm`, one researcher per confirmed `b<n>` question writes a note to `background/` before ② Plan (skipped when the scope lists no question) | Purpose and users, completion criteria, non-goals, deliverable location; Background research questions | Questions, scope, source criteria, deliverable format; no Background research | Purpose and users, completion criteria, hard constraints, exception cases, data, non-goals, UX preferences; Background research questions |
| **② Plan** | 2A Plan | L2 architect | HOW, work split, parallel or not, number of subagents, **mock-up (required)**, whether a prototype is needed | Work units by kind (writer, researcher, coder) + mock-up: a sample deliverable | Sub-questions → research units → synthesis structure + mock-up: note outline and 1 sample paragraph | Work units (`### u<n>`, one piece of code each, with files, tests and check commands) and parallel groups + mock-up: the behavior after the change (command output, response, screen) |
| | 2B Plan Review → (prototype) **(G1-B)** | L2 plan-reviewer → (L3 writer) → L1 | Independent verdict → findings handled by L1 (small edit) or architect, the same in every profile → a prototype if needed → the person approves | Plan Review can be skipped | Scope gaps, source bias | Not skipped (except a small task); test coverage of the criteria and exception cases |
| **③ Build** | 3A Execute | L3 workers | Runs the approved work units | subagents | **workflow** or parallel subagents | The coder units of every parallel group run in unit copies and are merged after the group, before the next group is handed out |
| | 3B Merge · self-check | L1 Orchestrator | Combines results and runs basic checks (conflict handling in failure-handling.md). For document deliverables, the last writer work unit L1 delegates in this step combines them, and L1 only checks | Check `work/final.md` combined by the last writer unit | Place notes in the synthesis structure | Merge unit copies (in 3A, after each group) → upstream check → tests · lint |
| **④ Accept** | 4A Verify (with 4B Review, started together) | L2 verifier | Verdict against the completion criteria; it reuses the check record `checks.md` of 3B while the tree is unchanged and runs the commands itself otherwise | PASS/FAIL per criterion | Cross-check claims and quotes | PASS/FAIL per criterion from the changed-file map, the diff and the check command results |
| | 4B Review → Deliver **(G3)** | L2 reviewer → L1 | Quality verdict (started together with the verifier when a check record exists or the task has no check commands), then the person accepts | Result summary | Document quality → saved at the location set in the scope document (gates.md, "Storing the deliverable after G3") | Code Review → Commit approval |

- **Step IDs:** the steps are `1A` Intake, `1B` Explore → Scope, `2A` Plan, `2B` Plan Review, `3A` Execute, `3B` Merge, `4A` Verify, `4B` Review → Deliver, in capitals.
  - The phases are ①–④ and the `.active` `phase:` digit is 1–4.
  - The IDs are the only form written: run-log `step n=` values, rule-file headings and step references. `ma_schema` (`STEPS`, `STEP_IDS`) is the one table.
  - Background research runs inside `1B` and logs `step n=1B name=Background-research`.
  - The gates are G1-A (scope confirmation), G1-B (plan approval), G2, G3 and E.
  - Readers accept the old numeric form (`n=1`…`n=8`), also in a mixed log, and the old lowercase gate names: such lines are still read with the right step labels.
- **Rules for skipping and combining:**

  | Profile | Scope confirmation (G1-A) | Scope interview | Scope Review | Plan Review | Verify · Review |
  |---|---|---|---|---|---|
  | General | Confirmed separately | Skipped if the request already states purpose, criteria, non-goals and the deliverable location (G1-A is still asked); skipped with G1-A for a small task (fewer than 3 files and all four stated) | Always (not for a small task) | Can be skipped if fewer than 3 files (always for a small task) | **Not skipped** |
  | Research · docs | Confirmed separately | Always | Always | Always | **Not skipped** |
  | Dev | Confirmed separately | Always (skipped with G1-A for a small task: fewer than 3 files to change, and the request states purpose and users, criteria and non-goals) | Always (not for a small task) | Always (not for a small task) | **Not skipped** |
- **Small task:** it starts at G1-B. L1 passes a 5-line scope summary to architect, `plan-review.md` holds `SKIPPED small task`, and L1 states the decision and its reason in one line after the Intake report. The research profile has no small task.
- **Background research:** web research before the plan, for facts a plan choice depends on.
  - A question qualifies only when its answer changes a plan choice, the task location, its records too, and the reference files cannot answer it, and it is not the deliverable's own content.
  - Cap: 4 questions, `b1`–`b4`, each ID used once, under `## Background research` in `scope.md`. Past 4, L1 keeps the 4 that change the plan most and passes the rest to architect as `To confirm` items. With no question there is no section.
  - The person confirms the questions with the scope at G1-A; they have no popup of their own.
  - Right after G1-A `Confirm`, before `.active` moves to phase 2, L1 calls one `my-agent:researcher` per question. Each writes one note `background/<slug>.md` in the claim · source URL · quote form, and L1 checks the form.
  - A missing or malformed note and a `PARTIAL` count as a stopped worker (failure-handling.md); the same `b<n>` stopping twice goes to E.
  - A note that contradicts the scope reopens G1-A with `Revise`; the plan does not start.
  - architect marks a choice that rests on a note with `(background b<n>)` and raises a `Not found` answer as a `To confirm` item. plan-reviewer checks the marks against the notes, and the verifier gives facts taken from the notes the research quote check.
  - The questions decide the plan, never the deliverable's content: that stays with researcher units after G1-B.
  - Not run in the research profile (its researcher units are the work itself), for a small task, or on Codex (no web tools; architect writes `To confirm`). On Antigravity `search_web` serves it.
  - Before approval the G1-B hard gate lets `my-agent:researcher` through only for a `b<n>` listed in a confirmed `scope.md` (gates.md), and scope-guard limits its writes to `background/` (agents.md).
- **Check tags:** each completion criterion line ends with one check tag: `[check: command]`, `[check: file]`, `[check: URL]` or `[check: person]`.
  - A missing or unknown tag is a plan gap (gates.md, "Plan gaps"): the plan lint and the G1-B approval hook require a tag on every criterion.
  - Every `[check: command]` criterion names its command, in the criterion or in a unit that carries it.
  - For each `[check: person]` criterion L1 asks one popup in Define: `I check it before G3 and tell you (Recommended)` / `I check it after G3`. There is no "decide at G3" choice.
  - `I check it after G3` adds the line `Scope change: criterion <n> is checked by the user later` right after the G1-B approval. The verifier cites it as the evidence and the G3 report lists the criterion.
- **Criterion evidence:** a criterion's evidence is what the verifier receives: a command result, a file in the task location, a fetched page, the `Scope change:` line, or a `work/` file the plan names. A worker's final report and a later report (a gate report, the final report to the person) are not evidence. scope-reviewer flags a criterion that rests on one as a SHOULD-FIX and names the fix. Evidence that only exists during the task goes to a plan-named `work/` file (records-and-coder-notes.md, "Coder notes").
- **Environment check before the gates:** what the environment cannot do is found before G1-A and G1-B, not in Execute or Verify.
  - explorer runs each check command once and reports `pass`, `fail` or `cannot run`; it installs and fixes nothing.
  - L1 asks one popup per failing or unrunnable command and writes the answer as an `- Environment:` line in `scope.md`. The verifier follows these lines.
  - architect names each host a coder unit fetches from (`- Needs host: <name>`), and L1 checks each before the G1-B popup.
- **Check commands and plan order (dev profile):** a unit's check command is never certain to fail because of the plan's own order, and the plan text alone decides it.
  - An output is a file a generator or a build makes from other files (a generated page, generated copies), not every file a unit writes.
  - Each unit that produces or regenerates an output names it and the tests the plan knows read it (`- Generated output: <path> (read by <tests>)`). When the plan knows no test that reads the output, the unit writes `(read by none)`, which needs no resolution. A plan with no output needs nothing more.
  - A unit whose check command runs one of those tests, while a unit producing that output comes later or sits in the same parallel group (the order inside a group is not fixed), carries one of three resolutions: the command narrowed so that test does not run, an expected failure naming the test (`- Expected failure: <test>`), or the producing unit ordered first. None is needed when the producer is in an earlier group, or when the unit regenerates the output itself, even when another unit (later or in the same group) also produces it.
  - plan-reviewer flags a missing resolution, and a producing unit without the naming, each as a SHOULD-FIX. A test that reads an output the plan does not name is outside its judgment.
  - A coder whose check command fails only on its unit's expected failures does not end `PARTIAL` for them and lists them as expected. An expected failure that passes counts as passed, and the report says it did not happen. Any other failure is handled as before.
  - The check run after the merge exempts no test.
- **Project rules:** when explorer runs, it reads the task location's `CLAUDE.md` and `.claude/rules/`, and the rule files they tell a session to read before work the request involves. It copies the lines that apply to the request as written, each with `path:line`, under `## Project rules` of `explore.md`, and does not judge them. The architect keeps these lines, and Scope Review and Plan Review judge a criterion or work unit against one as a BLOCKER unless the scope says the line changes. Project rules alone do not make Explore run where a profile skips it.
- **Explore result:** the explorer writes the whole file `explore.md` in the task folder, in the format of the explorer definition's `## Report format`, and never adds to an existing file. It returns only its first line, the path and a summary of at most 10 lines; L1 does not save the report.
  - Before each explorer call L1 removes an `explore.md` left by an earlier run.
  - After the call L1 checks that the file exists, that its first line is `DONE` or `PARTIAL <reason>`, and that it has `## Check commands`. Anything else counts as "worker stopped once" (failure-handling.md). The file's first line counts when the final message says otherwise.
  - L1 reads the file for the small-task judgement, the Environment popups and the Scope interview.
  - L1 writes `explore.md` itself in three cases only: the `Skipped: <reason>` line, an inline explorer, and a host whose guard cannot limit the explorer to that file.
- **Scope width:** the Scope interview opens with one scope-width popup, `Only what was asked (Recommended)` / `Related things too` / `The richer result`. Every later scope or design popup offers the richer option second, or first as recommended after `The richer result`.
- **Review findings:** Scope Review and Plan Review findings are handled the same way in every profile.
  - A `REVISE` (any BLOCKER) is fixed and judged again. Without delegated approval the third `REVISE` goes to the person in the gate popup. With it, L1 fixes and has the judge run again until the loop cap.
  - After `READY` there is no further review round: unmarked findings are handled without a popup (an unmarked SHOULD-FIX is applied; only an unmarked Plan Review NITPICK may be declined), and one popup asks about the findings marked `[ask person]` (gates.md).
  - A small fix (2 task files or fewer, about 10 lines) is an edit by L1; a larger BLOCKER or SHOULD-FIX plan fix goes to architect. L1 makes every `scope.md` fix itself, as its author.
  - A Plan Review NITPICK is never handed to architect on its own: architect is called only for BLOCKER and SHOULD-FIX findings, and NITPICKs may ride along in such a rewrite. L1 fixes each NITPICK, or declines it with a one-line reason only when its own fix is larger than about 10 lines; the G1-B Takeaway lists the declined NITPICKs with the applied findings.
  - A Review finding whose fix needs a change to the approved plan carries `[plan]`, and L1 asks before any fix (change-requests.md).

Detail (under plugins/my-agent/): l1-orchestration/new-task.md, l1-orchestration/phases/define.md, l1-orchestration/phases/plan.md, l1-orchestration/phases/build.md, l1-orchestration/phases/accept.md, l1-orchestration/profiles/general.md, l1-orchestration/profiles/research.md, l1-orchestration/profiles/dev.md, l1-orchestration/hosts.md, l1-orchestration/hosts-antigravity.md, l2-design-judge/agents/scope-reviewer.md, l2-design-judge/agents/architect.md, l2-design-judge/agents/plan-reviewer.md, l2-design-judge/agents/verifier.md, l3-workers/agents/coder.md, l4-tools-guards/hooks/plan-approved-check.py, l4-tools-guards/hooks/scope-guard.py, l4-tools-guards/scripts/plan-lint.py, l4-tools-guards/lib/ma_schema.py
