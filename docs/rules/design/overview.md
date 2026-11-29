# Overview, principles and the four levels

## 0. Summary

1. **The main session asks the person.** Only the main session that runs the my-agent skill asks the person questions and starts workflows. Subagents leave their results in files and only report. Subagents have no question tool and no workflow tool.
2. **Step layout:** One common step skeleton, adapted by three profiles (General / Research · docs / Dev) to the kind of task.
3. **Human checkpoints:** Four: scope and plan approval (G1), risky action approval (G2), final acceptance (G3), escalation (E). G1 splits into two popups, scope confirmation (G1-A) and plan approval (G1-B), so the table in 4.4 has five rows. L1 popups that are not gates are recorded in run-log as `gate=Q`.
   - G1-B (plan approval) and G2 are **enforced** by hooks and permission rules.
   - G1-A (scope confirmation), G3 and E are kept by step rules (the confirmation record in the result file).
4. **What my-agent takes from my-dev:** my-agent is a new skill and does not run my-dev. It is written anew with reference to my-dev's file deliverables, judges separate from the author, popup questions, escalation and recording. Section 3 checks each pattern against the official docs and decides to keep, change or discard it.
5. **The four-unit principle:** The person takes part in maintenance directly, so Cowan's 4±1 principle applies to the whole structure (4.1.1).
   - 4 levels (L1 orchestration · L2 design and judging · L3 work · L4 tools and guards)
   - 4 components per level
   - 4 progress phases
   - 4 gates (G1 = G1-A · G1-B)
   - At most 4 popup choices

### Source tags

| Tag | Meaning |
|---|---|
| **[official]** | `docs/claude-code-*.md` (original text from code.claude.com) |
| **[article]** | `docs/ref/effective-context-engineering.md` (Anthropic engineering post) |
| **[my-dev]** | SKILL.md, references, maintenance-notes in `~/dev/my-dev` |
| **[Gemini]** | `docs/gemini-*.md`. For reference; not verified |
| **[proposed]** | A design this document newly proposes. Needs a decision |
| **[unverified]** | No source document yet, or the docs do not cover it |

---

### 4.1 Principles

1. **Only the main session asks the person, and always with a choice popup.** No written questions (P3). Subagents return only result files and reports. (F1)
2. **Important gates are enforced.** G1-B (plan approval) and G2 are blocked by hooks and permission rules. Both apply only while a task is active, to the session that runs it (4.4 "When the hooks and the permission rules apply"). G1-A and G3 use the confirmation record in the result file as the start condition of the next step. Prompt instructions are only an aid. (F5, F7, F8)
3. **Authors and judges are separate.** Judges get only paths and criteria. (P2)
4. **State lives in files.** Resume, compaction and audit all work through files. (P1)
5. **Rollback uses git.** When Execute starts, the base commit and `git status` go into run-log as the rollback point (4.8). (F11)
6. **The number of questions to the person is fixed.** Per task, the normal path has 3: G1-A · G1-B · G3 (a small task in the dev or general profile has 2: G1-B · G3; the general profile asked 2 for every task until 2026-11-20 (Q35) and has the small-task exception since Q38). The question asked only the first time, `.gitignore`, does not count. G2, E and the revision-type popup occur only on exception paths. 2026-11-22 (plugin 0.25.0): this task adds no gate and no popup kind. The Intake Git check popup is now also shown for a branch that is behind `origin`'s default branch (4.8.2), and the settled-popup rule (4.4) lowers the number of questions asked after Intake. 2026-11-26 (plugin 0.33.0): one popup is added, the plan-finding popup (4.8.1 "Plan findings (Review)"), on an exception path: it is asked only when a round sends back a `[plan]` review finding. No gate is added, and the normal path keeps its number of questions. [proposed]
7. **Split into units of four everywhere.** Items the person must see at once never exceed 4 (4.1.1). [proposed]
8. **Every gate, popup, hook and judge encodes an assumption about what the model cannot do alone.** The assumption is tested by the gate report's "recommendation always won" tendency and by the `Judge misses` row of the tally. A component that caught nothing over several tasks is a removal candidate, reviewed at the feedback review. The first case is the token estimate removal (v0.34). [proposed]

### 4.1.1 The four-unit principle (Cowan 4±1)

**Why follow this principle?**

- It is the theory that working memory holds about 4 units at once (Cowan). [Gemini]
- The theory is about human memory, not evidence about agent performance.
- Still, **the person takes part in maintaining** this system, so it is applied to let the person grasp the structure at a glance. [proposed]

**Where things are split into four**

| Target                       | Four units                                                                                                           |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| Layers                       | L1 orchestration · L2 design and judging · L3 work · L4 tools and guards                                             |
| Components within a level    | 4 per level (4.2)                                                                                                    |
| Progress phases              | Define · Plan · Build · Accept (the 8 steps in pairs, 4.3)                                                           |
| Human checkpoints            | G1 scope and plan (G1-A · G1-B), G2 risky action, G3 final acceptance, E escalation (4.4)                             |
| Popup choices                | At most 4 (`AskUserQuestion` also takes only 2~4 choices). **Everything** asked of the person is asked by popup (P3) |
| Repository top-level folders | One per level: `l1-orchestration/`, `l2-design-judge/`, `l3-workers/`, `l4-tools-guards/` (4.7)                      |

### 4.2 Structure: four levels

```mermaid
flowchart TD
    U["The person (user · maintainer)"]

    subgraph L1["L1 orchestration · main session (opus)"]
        R["Router<br/>profile choice"]
        O["Orchestrator<br/>phase progress · delegation · merge"]
        G["Gatekeeper<br/>every question by popup · gate checks"]
        RC["Recorder<br/>run-log · feedback"]
    end

    subgraph L2["L2 design · judging (writes only its own result file, Bash for reading and checking only)"]
        SR["scope-reviewer<br/>judges the scope (before G1-A)"]
        AR["architect<br/>writes the plan"]
        PR["plan-reviewer"]
        VF["verifier"]
        RV["reviewer"]
        GA["gate-analyst<br/>interprets decisions (retrospective)"]
    end

    subgraph L3["L3 work (sees only its assigned scope)"]
        EX["explorer"]
        RS["researcher"]
        WR["writer"]
        CD["coder<br/>(worktree)"]
    end

    subgraph L4["L4 tools · guards (no LLM judgment)"]
        T["built-in tools · MCP"]
        HK["hooks<br/>(G1 hard gate · verdict freshness · scope limits · call records)"]
        PM["permission rules<br/>(G2 ask · deny)"]
        SC["scripts<br/>(run-log · feedback · gate-report)"]
    end

    U <-->|"G1 · G3 · E popups / maintenance interventions"| G
    L1 -->|"delegation: paths and criteria only"| L2
    L1 -->|"delegation: work units of the approved plan"| L3
    L2 -. "result files" .-> L1
    L3 -. "result files" .-> L1
    L2 & L3 -->|"calls"| L4
    L4 -. "G2 permission request (shown in the main session)" .-> U
```

| Level | Runs in | Components (4) | Information it sees | Output | What it cannot do |
|---|---|---|---|---|---|
| **L1 orchestration** | Main session (my-agent skill) | Router, Orchestrator, Gatekeeper, Recorder | The person's request, each phase's result files | Progress records: scope document, approval records, final report, run-log | Does not make deliverables (code, research notes, drafts, plans) itself. Exception: small fixes flagged in judging (2 files or fewer, about 10 lines) L1 may make, as in the my-dev rules |
| **L2 design and judging** | Subagents | scope-reviewer, architect, plan-reviewer, verifier, reviewer, gate-analyst | Scope document, plan, diff or outputs, check commands. gate-analyst sees only the gate decision tally file | Plan, verdict files, decision report (`gate-report.md`) | Editing work deliverables, creating nested agents (no `Agent`) |
| **L3 work** | Subagents (the coder units of a parallel group each run in their own unit copy) | explorer, researcher, writer, coder | One assigned work unit and the files in its scope | Code, research notes, drafts | Files outside the scope, creating nested agents (no `Agent`) |
| **L4 tools and guards** | Claude Code runtime | Tools · MCP, hooks, permission rules, scripts | Input in a fixed format | Execution results, allow/deny decisions | (no judgment) |

- **The 5th agent in L2 (2026-10-26):** Under the component unit of 4 per level (4.1.1), only L2 has 5. `gate-analyst` is a helper called only in the ④ Accept retrospective, so it is counted apart from the judges of the phase flow (architect, plan-reviewer, verifier, reviewer). The items the person sees at once (gates, popup choices) do not grow.
- **The 6th agent in L2 (2026-11-17, Q30):** `scope-reviewer` makes L2 six, five of them in the phase flow. It is a deliberate exception to the four-unit principle: it closes the one place where an author had no separate judge (L1 writes `scope.md`, and before it only the person checked it at G1-A). The items the person sees at once (gates, popup choices) still do not grow: its findings reach the person as one popup, like Plan Review findings.
- **Names of the L4 components (v0.27, review D6):** Four: tools · MCP, hooks, permission rules, scripts. The level table in SKILL.md and the monitor design doc use these names too.
- **Outside the levels (v0.27):** The monitor (`monitor/`, a read-only local web page) and the Claude Code permission prompt (which shows G2) belong to no level. The monitor imports L4 `lib/` to read the same formats and only reads (4.7); the permission prompt is shown by the Claude Code runtime.
- **L4 only tallies, L2 interprets, L1 copies:** `scripts/gate-report.py` (L4), which counts gate decisions, does not judge; gate-analyst (L2) interprets tendencies and writes `gate-report.md`; L1 copies the report outside the task location (4.11).

**How it differs from Gemini 4-Level: delegation paths** [proposed]

- **Gemini:** A chain going down L1 → L2 → L3. The Architect hands work directly to Workers.
- **my-agent:** L1 delegates **directly to each** of L2 and L3, and L2 does not manage L3. Two reasons:
  1. Only the main session (L1) can ask the person (F1). A plan architect writes must pass through L1 and get the person's approval (G1-B) before it can reach workers.
  2. If a judge (L2) manages workers (L3), separating authors and judges loses its meaning (P2).
- **What is the same:** Each level's job and the information it sees match Gemini.
- **How it is enforced:** The L2 and L3 agent definitions drop the `Agent` tool, so they cannot delegate further down (F2).
