# 039: Live check on Claude Code that the G2 dialog does not appear for the first commit…

- Kind: next
- From: 261128-g3-commit-branch-return

Live check on Claude Code that the G2 dialog does not appear for the first commit after the person's own G3 `Commit` answer: it must show that a live Bash PreToolUse input carries `transcript_path` (the probe's key list did not show it; without it every commit asks as before), whether the popup's result entry is already in the transcript when the commit's hook runs (the async lag; a missing entry means the commit asks), that the G3 popup has the same transcript shape as the `[2B]` popup it was read from, that a hook `allow` skips the dialog in modes other than auto, and what a subagent (sidechain) transcript holds; the tests feed hook inputs only
