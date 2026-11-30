# 018: SHOULD-FIX plugins/my-agent/l1-orchestration/changes.md:86 `New task in a worktree`…

- Kind: review
- From: 261126-popup-intake-cdguard

SHOULD-FIX plugins/my-agent/l1-orchestration/changes.md:86 `New task in a worktree` says to send the request again from a session in the new worktree, but a target named by an absolute or `~` path in the main checkout (or a skill linking there) is picked before the run folder, so the same running-task popup shows again, or, once that task has ended, the new task is created in the main checkout; traced from the rule text and code, not run → have step 4 tell the person to name the target by a relative path (`changes.md` had 63 characters left), or ask the person for an exception to the location order
