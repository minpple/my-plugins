# 011: Size limits and where rules are placed

- Date: 2026-11-30
- Status: accepted

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- A size limit is raised only when a file of its class is over it after the change, to the largest such file's size rounded up to the next 100, counted in decoded characters; `test_antigravity.py` keeps 11,500 for `hosts-antigravity.md`; the architect definition keeps its 10,981 pin and existing text is shortened without dropping a rule when new rules do not fit (261124-background-research-q45)
- Within the L2 definitions a rule repeated across the common part and the profiles is stated once; a rule shared by two profiles is stated once only when it stays limited to those two, otherwise it stays in both; the measured saving is 960 characters (2.2%) of the six definitions, below the survey's 15-20%, and is reported as measured (261122-reduce-agent-prompt-size)
- The `Scope change:` files clause of a coder call stays in `build.md` step 3A item 3, not only in `changes.md` — a rerun after compaction or `continue` may not read `changes.md` again (direct-261127-maintenance-split)

## Alternatives considered

Not done, by decision:

- None recorded.

## Consequences

What later work must keep:

- SKILL.md stays under 15,000 characters and each rule file L1 reads at once stays under 15,000 characters — tests enforce this; raised from 12,700 on 2026-11-27 (earlier from 12,500 and 11,500) because rules are placed in the file whose purpose they serve, not by the room left; 15,000 characters is about 6,465 tokens at 2.32 characters per token on Codex and about 5,769 at 2.6 on Opus 5.5, so a file at the limit does not fit a 5,000-token read; the person chose the limit (261127-accept-speedup)
- A size cut of an agent definition never drops a rule: a rule is moved, merged with an identical one or reworded shorter with the same meaning, and a reason is dropped only when the agent's action stays the same; each cut is listed in a record next to the place or code that still states it (261122-reduce-agent-prompt-size)
- The architect definition stays at or under 10,981 decoded characters, pinned by `test_architect_edit_rule_and_size` (261122-architect-edit-tool)
