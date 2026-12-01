# 055: The my-agent plugin still writes `docs/blueprint/`

- Kind: next
- From: direct-261130-decision-records

This repository replaced `docs/blueprint/` with `docs/decisions/` and `docs/backlog/` (`docs/decisions/015-decision-records-replace-the-blueprint.md`), but the plugin's blueprint feature is unchanged: the explorer reads `docs/blueprint/` at the start of a task and the writer updates it after G3, at a fixed path (`docs/specs/my-agent/blueprint-and-coder-notes.md`) → decide in a my-agent task whether the plugin drops the feature, writes decision records and backlog items instead, or makes the place a setting; until then a task run here creates the folder again
