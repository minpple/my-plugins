# 009: Hosts: Codex and Antigravity

- Date: 2026-11-30
- Status: accepted

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- Antigravity token-optimization changes (no Claude Code or role/gate changes): (1) `build-antigravity.py` omits frontmatter `model` from generated `antigravity/agents/*.md` because a live probe in `agy 1.5.19` showed frontmatter `model: inherit` overrides `invoke_subagent(..., Model="flash_lite")` with the parent session model, whereas omitting `model` lets `Model` take effect (defaulting to `inherit` when omitted); (2) because Antigravity CLI lacks `grep_search`/`find_by_name` and `PreToolUse` hook payloads carry no `agentType` for `scope-guard.py` to enforce read-only Bash on L2 roles, `scope-reviewer`, `architect`, `plan-reviewer` and `writer` keep Claude Code's tool permissions (no `run_command` added) and receive an Antigravity-only `## Antigravity search scope` note instead (while `explorer`, `verifier` and `reviewer` use `run_command` for `rg`/`find`); (3) `rules/AGENTS.md` scopes itself to the main L1 session, and `hosts-antigravity.md` adds Antigravity session rules covering no `manage_subagents list` polling, no full `transcript.jsonl` reads, lazy phase loading with parallel independent calls, phase-boundary `/compact` or `/my-agent continue` plus model stability, and `--add-dir ~/.my-agent-data` for sandbox access (direct-261129-antigravity-token-opt)

## Alternatives considered

Not done, by decision:

- The guard does not work out the text after an Antigravity `multi_replace_file_content` call from its parts; the call is refused instead (261122-architect-edit-tool)

## Consequences

What later work must keep:

- Every `${user_config.*}` slot in skill text stays single-quoted (`--data-dir '${user_config.data_dir}'`) — when the slot is not substituted, a double-quoted one makes the shell stop with "bad substitution" (direct-261127-maintenance-split)
- On Codex a rule file is read through `Bash`, whose output budget defaults to 10,000 tokens (models set 5,000 in recorded sessions) and cuts what is above it — so one rule file per command, and a file puts first what L1 needs first (direct-261127-maintenance-split)
- Probe records keep the names and numbers of their day (`tools/codex-probe/capabilities.json` says `MA_TASKS_DIR`, now `MA_DATA_DIR`, and `Intake item 9`) — they are records, not settings to rename or renumber (direct-261127-maintenance-split)
