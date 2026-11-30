# 017: SHOULD-FIX plugins/my-agent/l1-orchestration/resume.md:7 The `Continue it` rule…

- Kind: review
- From: 261126-popup-intake-cdguard

SHOULD-FIX plugins/my-agent/l1-orchestration/resume.md:7 The `Continue it` rule (`new-task.md:20`) tells the person to run `/my-agent continue` from that task's folder, but status item 1 has no step for the run folder itself outside git, so a shown task in a non-git folder (not the data folder, no index line for it) is not found; design line `my-agent-architecture.md:1452` repeats this order while `:1484-1487` also looks in the launch folder and its parents; traced from the files, not run → add "outside git, the folder you ran in and its parents" to status item 1, make `:1452` say the same and pin it in a test
