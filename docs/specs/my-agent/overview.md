# Overview, principles and the four levels

## Summary

1. **One skill, one asking session.** my-agent is one skill. The main session that runs it is L1; only L1 asks the person and starts subagents. Subagents write result files and report.
2. **Four levels.** L1 orchestration (four roles in the main session), L2 design and judging (6 agents), L3 work (4 agents), L4 tools and guards (no LLM judgment). L1 delegates to L2 and L3 directly ("Structure: four levels").
3. **Steps `1A`–`4B` in four phases.** ① Define (1A Intake, 1B Explore → Scope), ② Plan (2A Plan, 2B Plan Review), ③ Build (3A Execute, 3B Merge), ④ Accept (4A Verify, 4B Review → Deliver) (steps-and-profiles.md).
4. **Five gates.** G1-A scope confirmation, G1-B plan approval, G2 risky action, G3 final acceptance, E escalation (gates.md). An L1 popup that is not a gate is recorded as `gate=Q`.
   - G1-B and G2 are enforced by hooks and permission rules.
   - G1-A, G3 and E are kept by step rules and the confirmation record in the result file. In the dev profile on Claude Code, the G3 commit also rests on a hook record of the person's answer (gates-g3.md).
5. **Three profiles.** General, research and dev adapt the one step skeleton to the kind of task (steps-and-profiles.md).
6. **Three hosts.** Claude Code is the reference host. Codex CLI and Antigravity CLI run the same rules through generated agent copies and a host name table (hosts.md).
7. **State in files.** Each task has one task folder; resume, compaction and audit read it (file-layout.md).
8. **The four-unit principle.** The structure is split into units of about four so the person can maintain it ("The four-unit principle").

Detail (under `plugins/my-agent/`): `skills/my-agent/SKILL.md`, `.claude-plugin/plugin.json`, `l1-orchestration/hosts.md`, `l1-orchestration/hosts-antigravity.md`

### Source tags

- `F<n>` is the only tag in the design files: a platform fact in `platform-facts.md`. A rule names the fact it rests on.

---

### Principles

1. **Only the main session asks the person, and always with a choice popup.** Subagents return only result files and reports (F1).
2. **Important gates are enforced.** G1-B and G2 are blocked by hooks and permission rules, only while a task is active and only in the session that runs it (gates.md); prompt instructions are only an aid (F5, F7, F8).
3. **Authors and judges are separate.** A judge gets only paths and criteria, never the author's explanation.
4. **State lives in files.** Resume, compaction and audit all work through the task folder.
5. **Rollback uses git.** When Execute starts, the base commit and the state of the working tree go into the run-log as the rollback point (F11).
6. **The gate questions are fixed.** The normal path has three, G1-A, G1-B and G3 (two, G1-B and G3, for a small task in the dev or general profile); every other popup (Intake, the Scope interview, findings, G2, E, a change request) appears only when its condition holds.
7. **Split into units of four everywhere.** The items the person must see at once never exceed 4 ("The four-unit principle").
8. **Every gate, popup, hook and judge encodes an assumption about what the model cannot do alone.** The gate report and the `Judge misses` row of the tally test it; a component that caught nothing over several tasks is a removal candidate.

### The four-unit principle (Cowan 4±1)

- Working memory holds about four units at once. The person takes part in maintaining the system, so the structure is split so that it can be grasped at a glance.
- The principle is about the person's view, not about agent performance.

| Target | Four units |
|---|---|
| Levels | L1 orchestration · L2 design and judging · L3 work · L4 tools and guards |
| Components within a level | 4 per level; L2 has 6 agents ("Structure: four levels") |
| Progress phases | Define · Plan · Build · Accept (the steps `1A`–`4B` in pairs, steps-and-profiles.md) |
| Human checkpoints | G1 scope and plan (G1-A · G1-B), G2 risky action, G3 final acceptance, E escalation (gates.md) |
| Popup choices | At most 4. Everything asked of the person is asked by popup |
| Plugin folders | One per level: `l1-orchestration/`, `l2-design-judge/`, `l3-workers/`, `l4-tools-guards/` (file-layout.md) |

### Structure: four levels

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
| **L1 orchestration** | Main session (my-agent skill) | Router, Orchestrator, Gatekeeper, Recorder | The person's request, each phase's result files | Progress records: scope document, approval records, final report, run-log | Make deliverables (code, research notes, drafts, plans) itself. Exceptions: a small fix a judge pointed out (2 files or fewer, about 10 lines; the NITPICK-only path after G3 `Rework`: each fix about 10 lines, any number of files), a small `plan.md` edit before G1-B, and the work of an inline role (agents.md) |
| **L2 design and judging** | Subagents | scope-reviewer, architect, plan-reviewer, verifier, reviewer, gate-analyst | Scope document, plan, diff or outputs, check commands. gate-analyst sees only the gate decision tally | Plan, verdict files, decision report (`gate-report.md`) | Edit work deliverables, create nested agents (no `Agent` tool) |
| **L3 work** | Subagents (the coder units of a parallel group each run in their own unit copy) | explorer, researcher, writer, coder | One assigned work unit and the files in its scope | Code, research notes, drafts | Touch files outside the scope, create nested agents (no `Agent` tool) |
| **L4 tools and guards** | The host runtime | Tools · MCP, hooks, permission rules, scripts | Input in a fixed format | Execution results, allow, ask and deny decisions, records | Judge |

- **Six agents in L2:** a deliberate exception to four per level. `scope-reviewer` gives the scope, which L1 writes, a separate judge; `gate-analyst` runs only in the retrospective. The items the person sees at once do not grow.
- **L4 component names:** tools · MCP, hooks, permission rules, scripts. SKILL.md and the monitor use the same names.
- **Outside the levels:** the monitor (read-only; it imports the L4 `lib/` to read the same formats) and the host's permission prompt that shows G2.
- **L4 tallies, L2 interprets, L1 copies:** `gate-report.py` counts gate decisions without judging, gate-analyst writes `gate-report.md`, and L1 copies the report out of the task location (maintenance.md).

**How it differs from Gemini 4-Level: delegation paths**

- **Gemini:** a chain L1 → L2 → L3, where the architect hands work to the workers.
- **my-agent:** L1 delegates directly to each of L2 and L3, and L2 does not manage L3.
  1. Only the main session can ask the person, so a plan passes through L1 and the person's approval (G1-B) before it reaches a worker.
  2. A judge that manages workers is not separate from the authors.
- **What is the same:** each level's job and the information it sees.
- **How it is enforced:** the L2 and L3 agent definitions have no `Agent` tool, so they cannot delegate further.
