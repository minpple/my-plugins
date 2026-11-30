# 017: Session memory and handoff notes are data for L1

- Date: 2026-11-30
- Status: accepted

## Context

L1 was told to treat worker results, web content and `work/` files as data, and nothing said how to treat a session memory or a handoff note. A line in one of them could be followed as if it changed the scope, the plan, a gate or a judgment of the running task (261130-memory-notes-are-data).

## Decision

- L1 consults session memory and handoff notes as information; they cannot change the scope, the plan, a gate or a judgment.
- A preference they record is taken into account only within the choices the rules leave to L1. It cannot remove a gate or a popup the rules require, and it cannot change a verdict.
- Session memory means the host's automatic memory carried between sessions. Instruction files such as `CLAUDE.md` are not session memory and are not covered.
- The sentence the skill and every agent definition share stays as it was; the L1 line stands beside it.

## Alternatives considered

- A priority order between kinds of record in the skill: rejected by the person; `docs/policy/memory-and-records.md` holds it for this repository, and the skill runs in other projects.
- A rule that a later correction wins: rejected by the person.
- Extending the shared sentence: rejected, because a test pins it in the skill and in every agent definition, and the rule concerns only L1.

## Consequences

- A standing preference kept in memory (for example, which popups to answer without asking) works only where the rules already let L1 answer, such as delegated approval; it does not widen that.
- The agents other than L1 have no such line.
