# 014: Retrospective, feedback and usage

- Date: 2026-11-30
- Status: accepted

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- The usage measurement counts L1 calls as distinct main-session assistant message IDs from the first `step:` line to 1 s after the last log line, over every session of the task, sidechain skipped, with single-tool calls counted by `tool_use` ID; a Codex session adds no counts (`calls not counted for Codex session <id>`). The baseline for later comparison is the script's count on 261130-permission-guard-other-hosts: 174 calls (single tool 72, run-log 54, Bash 151), not the request's 170/71/52/144; the cause of the difference was not confirmed because the earlier analysis's method is not recorded and the coder may not read transcripts — the person chose this wording at the E answer `Change scope` (261130-l1-call-reduction)

## Alternatives considered

Not done, by decision:

- The `--verbose` option, shortening the rule files and capping worker report length are not done to cut L1 calls — the person decided against them (261130-l1-call-reduction)

## Consequences

What later work must keep:

- The feedback file in the data folder changes only through the feedback script, and the person sees the closings before they run (261122-triage-open-feedback)
