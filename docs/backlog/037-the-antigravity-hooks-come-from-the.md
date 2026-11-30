# 037: The Antigravity hooks come from the `ANTIGRAVITY_HOOKS` table in…

- Kind: next
- From: direct-261128-claude-md-review

The Antigravity hooks come from the `ANTIGRAVITY_HOOKS` table in `build-antigravity.py`, not from `l4-tools-guards/hooks/hooks.json`, and no comparison of the two was found in the generator or its tests, so a hook added to the source can be missing on Antigravity with nothing failing → add a test that each source hook has a table entry or is listed as left out
