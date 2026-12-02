# File layout

### File layout

- The plugin folder has one folder per level. Deciding which level a problem is in settles where the file to fix is.
- `tests/` checks every level and `monitor/` only reads records, so both are outside the levels.
- Task records go into the task folder, the project records into the task project, and what spans tasks into the data folder. Nothing my-agent writes goes into the plugin folder, which changes with every update.

```text
~/dev/my-plugins/plugins/my-agent/   # plugin folder, inside the marketplace ~/dev/my-plugins (agents.md, "Loading as a plugin")
├── .claude-plugin/                 # plugin.json: the 10 agents, the hooks path, the settings data_dir and task_dir
├── .codex-plugin/                  # plugin.json for Codex, generated (hosts.md)
├── .antigravity-plugin/            # plugin.json for Antigravity, generated (hosts.md)
├── hooks.json                      # the hooks in Antigravity's format, generated (hosts.md)
├── rules/AGENTS.md                 # read only by Antigravity: sends the session to hosts-antigravity.md (hosts.md)
├── codex/agents/                   # the ten agents in Codex's form, generated (hosts.md)
├── antigravity/agents/             # the ten agents in Antigravity's form, generated (hosts.md)
├── skills/                         # my-agent/SKILL.md (entry point, skill-layout.md) · monitor/ (monitor.md) · mock-up/
├── l1-orchestration/               # L1: 6 procedure files, unit-copies.md, hosts.md, hosts-antigravity.md (skill-layout.md)
│   ├── phases/                     #   4 phase files: define · plan · build · accept
│   └── profiles/                   #   3 profile files: general · research · dev
├── l2-design-judge/agents/         # L2: scope-reviewer · architect · plan-reviewer · verifier · reviewer · gate-analyst
├── l3-workers/                     # L3: agents/ (explorer · researcher · writer · coder) and records-format.md (records-and-coder-notes.md, "Project records")
├── l4-tools-guards/                # L4
│   ├── hooks/                      #   hooks.json and the hook scripts: gates, guards, records, session notice
│   ├── permissions/                #   the ask and deny list the permission guard applies during a task (gates-guards.md)
│   ├── lib/                        #   modules shared by hooks, scripts and the monitor; ma_schema is the single source of formats; ma_records (the records check)
│   └── scripts/                    #   the scripts L1 runs (records.py among them), and the generators of the host copies
├── tests/                          # tests for L1–L4: unit tests, scenarios/, judge-fixtures/, probe/ (testing.md)
├── monitor/                        # the monitor: server, web page, its own tests (monitor.md)
└── docs/                           # reference.md, agent-models.example.json; ref/ holds local copies and is not committed

<task project>/docs/decisions/  docs/backlog/  # the project records, in unit folders and common/ (flat without a unit list), written by the records step only when the top folder exists, committed (records-and-coder-notes.md, "Project records")
<task project>/.claude/my-agent/checks.json  # (optional) paths that count as documents for the check run (gates-g3.md, "Check run")

<task project>/<task_dir>/             # the setting `task_dir`, default `.my-agent`
├── .active                         # the running task: task · phase · session · started (run-log.md, "Task ID rules"); deleted when the task ends
├── .gitignore                      # decides whether the task records are committed (resume-and-task-location.md)
├── .archived/<task-id>/            # finished tasks moved out of the monitor's list by archive-tasks.py (resume-and-task-location.md)
└── <task-id>/                       # the task folder; ID rules in run-log.md, "Task ID rules"
    ├── intake.md  explore.md  scope.md  scope-review.md  plan.md  plan-review.md
    ├── background/                 # (optional) Background research notes, one per confirmed `b<n>` question (steps-and-profiles.md)
    ├── work/                       # worker results (research notes, drafts) and <unit>.patch of a merged unit copy (delegation.md)
    ├── unit-copies.json            # (parallel coder units) the running and created unit copies; written only by worktree.py (delegation.md)
    ├── copy-store/                 # (non-git location) the bare repository the unit copies are made from (delegation.md)
    ├── g3-answer.json              # (dev, Claude Code) the person's latest G3 popup answer; written only by hooks (gates-g3.md)
    ├── popup-prefill.json          # (Claude Code) `tool_use_id`s of prefilled popup calls between `pre` and `post`; written only by popup-log.py (run-log.md)
    ├── coder-notes.md              # what earlier coder units learned; L1 writes it, later coders read it (records-and-coder-notes.md, "Coder notes")
    ├── records-before.json  records-step.json  # the records step's snapshot and its allowed files; written only by records.py (records-and-coder-notes.md, "Project records")
    ├── prototype/                  # (optional) single-HTML prototype for a G1 popup
    ├── report/                     # the writer's gate report prose G1-B.md and G3.md (gates.md)
    ├── verify.md  review.md  run-log.md
    ├── gate-tally.md  gate-report.md  # retrospective: the L4 tally and gate-analyst's decision report (maintenance.md)
    ├── main-usage.json             # main session tokens per step, saved at the end of the task (resume-and-task-location.md)
    ├── deliverable/                # (optional) the final deliverable when the scope set no save location (gates.md, "Storing the deliverable after G3")
    └── archive/                    # copies made before a revision, a rewrite, a return to Execute or a judge rerun (change-requests.md)

<data folder>/                          # the setting `data_dir`, default ~/.my-agent-data
├── projects.txt                    # project list: one task location per line (resume-and-task-location.md)
├── active-index.json               # run folder → task location (resume-and-task-location.md)
├── monitor.json  monitor.log       # monitor state and output (monitor.md)
├── monitor-config.json             # how the monitor and the Report tab open (monitor.md)
├── agent-models.json               # (optional) model presets per profile and host (agents.md)
├── prices.json                     # (optional) override of the bundled price table (monitor.md)
├── feedback.md                     # improvement points from retrospectives, each with a level and a status (maintenance.md)
└── gate-report/                    # copies of the retrospective reports, <task-id>.md (maintenance.md)
```

- **Also in the task folder:** `checks.md` and `checks/`, the record and logs of the check run. Only `check-commands.py` writes them (steps-and-profiles.md).
- **Task-folder rule:** `gate-tally.md` and `gate-report.md` sit directly in the task folder, not in `work/`, because the verdict freshness hook counts a change under `work/` as a change after the verdict.
- **Settings:** the plugin has two, `data_dir` (required, default `~/.my-agent-data`) and `task_dir` (a relative path, default `.my-agent`).
- **Where the data folder comes from:** `lib/ma_data.py` decides in one place: `$MA_DATA_DIR`, then the setting, then `~/.my-agent-data`. `$MA_PROJECTS_FILE`, `$MA_FEEDBACK_FILE` and `$MA_GATE_REPORT_DIR` override one file or folder each. An empty value or an unsubstituted placeholder counts as not set.
- **How each part gets the setting:** hooks read it from their environment (F35). L1's commands do not get it, so the skill body resolves both folders with one script call and passes them to every script as `--data-dir` and `--task-dir`; L1 resolves them again each time it reads a phase file (skill-layout.md). The monitor gets the folder from the script that starts it.
- **Missing and changed:** the data folder is created on the first write and a reader treats a missing file as empty. When the setting changes, the old folder is left as it is.

**single source of formats**

- `l4-tools-guards/lib/ma_schema.py` holds the words and shapes several files share: agent names and levels, the agents that take work units, the agents allowed before G1-B approval, verdict words, status values, gate names, step IDs, model families, the run-log line reader, finding sections, the approval and prototype lines, work unit titles.
- Hooks and scripts read and compare through this module, and the monitor imports the same module.
- Agent definitions and L1 files write the words as prose. `tests/test_schema.py` checks that they use the exact words the parsers look for, and that the manifest, the schema's agent list, scope-guard and the monitor agree.
- **Read validation:** an `.active` without a `task:` line is not a task: the G1-B and verdict freshness hooks pass with a warning, and scope-guard blocks my-agent agents and says why. A run-log line that cannot be parsed is named by `run-log.py` and counted as a failure by `check-run.py`.
- **Language:** the plugin files, the file-format headings and marker lines (`## Completion criteria`, `Work unit: u1`, `Status:`) and the hook messages are fixed English. The working files (`scope.md`, `plan.md`, the judge files) are written in English.
- **Language of the person:** L1 speaks to the person in the language of the request: popups, reports and any working file it shows. Text inside the deliverable follows the request's language. One exception: the labels of the G3 take choices (`Commit`, `Commit and push`, `Commit and merge into <branch>`) stay in English, because the permission guard reads the person's G3 answer by its exact label (gates-g3.md).

**File formats the monitor reads**

- The monitor only reads the task folder and the run-log; it never writes into them. A change of one of these formats is also a change of the monitor (monitor.md).
- `## Completion criteria` in `scope.md` (in a task without `scope.md`, the scope summary at the top of `plan.md`) is a numbered list: `1.`, `2.`.
- `verify.md` has a `Verdict:` line at the top and one line per criterion: `- <n>. PASS|FAIL <evidence>`.
- The first line of `## Mock-up` in `plan.md` is `Kind: <kind>`. Only L1 writes `Prototype: requested`, inside a `## Prototype` section.
- The first `Request:` line of `intake.md` is the task title, and `Status:` (active, done, aborted) is the task state.
- The dev profile's deliverable is a commit: `Delivered: commit:<short sha>` in `intake.md` and `deliver: path=commit:<short sha>` in the run-log.

Detail (under `plugins/my-agent/`): `.claude-plugin/plugin.json`, `l4-tools-guards/lib/ma_data.py`, `l4-tools-guards/lib/ma_schema.py`, `l4-tools-guards/lib/ma_active.py`, `l4-tools-guards/scripts/data-dir.py`, `l4-tools-guards/scripts/check-commands.py`, `l4-tools-guards/hooks/hooks.json`, `skills/my-agent/SKILL.md`, `monitor/README.md`, `monitor/monitor/taskview.py`, `monitor/monitor/mdfiles.py`, `tests/test_schema.py`
