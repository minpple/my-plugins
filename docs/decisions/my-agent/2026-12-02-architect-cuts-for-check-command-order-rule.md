# Architect definition cuts that made room for the check-command order rule

- Status: accepted

## Context

Task 261202-check-commands-plan-order added a planner line to `plugins/my-agent/l2-design-judge/agents/architect.md` (name each generated output and the tests that read it, and resolve a check command that is certain to fail because of the plan's own order). The architect definition is pinned at 10,981 characters (record 2026-11-30-size-limits-and-rule-placement.md), and the file had 177 characters of room for a line of about 356. Record 2026-11-30-size-limits-and-rule-placement.md requires each cut of an agent definition to be listed in a record.

## Decision

Reword the lines below shorter with the same meaning. No rule is dropped. The size went from 10,804 to 10,971 of 10,981. Each entry is old line → new line (abridged where the middle is unchanged).

1. "Under it, `- ` lines with the agent that takes it (…), files to read, and for a coder the files to change, or for a writer or researcher the result path (…), the parallel group … and the matching completion criterion number." → "Under it, `- ` lines with the agent (…), files to read, the files to change (coder) or the result path `<task_dir>/<task-id>/work/…` (writer, researcher), the parallel group … and the matching completion criterion number."
2. "In the general and research profiles, writer and researcher results are under `<task_dir>/<task-id>/work/`; L1 copies them to the `scope.md` location after G3." → "In the general and research profiles, L1 copies the `work/` results to the `scope.md` location after G3."
3. "L1 does not make the deliverable, so in 6 Merge it hands off that unit and only checks it." → "L1 hands that unit off in 6 Merge and only checks it."
4. The two `## Models` lines "Every difference from the passed preset lines …" and "Without a recommendation the Note cells are empty …" → one line joined with "; without one, the Note cells are empty and there is no `Recommendation:` line."
5. "…, as a bare DNS name. L1 checks them before G1-B, so name every one." → "…, as a bare DNS name; L1 checks every one before G1-B."
6. "…a lead paragraph (one or two sentences on what the plan builds, not a `Profile:` line or a pointer to the criteria), which the G1-B Report view shows as the plan summary." → "…a lead paragraph (the G1-B plan summary: one or two sentences on what the plan builds, not a `Profile:` line or a pointer to the criteria)."
7. "the last unit is one where `my-agent:writer` combines" → "the last unit: `my-agent:writer` combines"; "The last unit is one where writer places" → "The last unit: writer places".
8. "with its tests to add and check commands (tests, lint)." → "with its tests to add and check commands."
9. "2. `## Completion criteria` (only when there is no `scope.md`: a small task): a numbered list" → "2. `## Completion criteria` (same condition): a numbered list"
10. "Do not add requirements that are not in the scope document." → "Do not add requirements outside the scope document."
11. "must not change the same files. If they overlap, split them into different groups." → "must not change the same files; if they overlap, split them into different groups."
12. "in the matching section of `plan.md`." → "in the matching section."
13. "preset lines L1 passes (`agent-models.py show` output)." → "preset lines L1 passes." (the Input section still names `agent-models.py show`)

## Alternatives considered

- Raise the 10,981 pin: rejected, because record 2026-11-30-size-limits-and-rule-placement.md keeps it and existing text is shortened without dropping a rule when new rules do not fit.
- Put the new planner rule only in the design file and the plan judge: rejected, because the planner is the one that writes the plan and needs the rule in its own definition.

## Consequences

- The architect definition stays at or under 10,981 characters; it measures 10,971, so the next added line needs another cut.
- Each reworded line keeps the phrases the tests pin (check command form, `(criterion <n>)` and `(exception: <case>)`, lead paragraph, plan summary, `- Needs host: <host name>`).
- The new planner line and its rule are stated in `docs/specs/my-agent/steps-and-profiles.md` (the bullet "Check commands and plan order (dev profile)"), `architect.md`, `plan-reviewer.md`, `coder.md` and `phases/build.md`.
