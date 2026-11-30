# 003: Guard hooks, permission rules and the git guard

- Date: 2026-11-30
- Status: accepted

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- The `deny` list of `permissions.json` is 21 `Read(...)` rules and no Bash pattern; the force-push and hook-skipping patterns (16) were removed by commit 2739361 and the git guard judges those forms during a task. Whether the person approved that removal at a G1-B is not recorded in the task files — To confirm (261123-policy-scope-review)
- `ma_bash` treats `#` as a comment only at the start of a word, so `${#D}` and `a#b` stay part of the command and the text after them is still judged — a mid-word `#` once hid `; rm x` from the guard (direct-261127-maintenance-split)
- The unparsed-commit shape check removes quotes, escapes and backslash-newlines from each segment before looking for `git … commit`, so `git "c"ommit -m "$(x)"` is still asked as a possible commit (direct-261127-maintenance-split)
- The G1-B approval-line check (`plan-approved-check.py` `approval_gaps`) reads only a Write's content or an Edit's `old_string`/`new_string`, so an edit without them (a Codex patch hunk) is not checked — L1 writes the approval line with Edit, so this stays an L1 rule (direct-261127-maintenance-split)
- A new hook `g3-answer.py` (PreToolUse and PostToolUse, matcher `AskUserQuestion`, timeout 10) writes `<task folder>/g3-answer.json` (task, session, tool-use ID, question, `prefilled`, answer, `used`) through a temporary file and a rename; the record is live only with a counted answer (`Commit`, `Commit and push`, `Commit and merge into <branch>`, typed in Other too, ` (Recommended)` stripped), `prefilled` false and `used` null; a newer G3 popup replaces it, a `Rework` or `Abort` answer is never live; the `ANTIGRAVITY_HOOKS` table does not register `g3-answer.py` (it registers `permission-guard.py` for every tool since 261130-permission-guard-other-hosts) — architecture 4.4, Q49 (261128-g3-commit-branch-return)
- Telling a hook record from a forged one: permission-guard counts a record only when the session transcript (`transcript_path`) shows the popup call with no answers, a result with the recorded answer, no later G3 popup and no earlier commit-shaped Bash call after the result (the replay check); a missing or lagging transcript means the commit is asked, with no retry; alternatives not taken: L1's run-log answer as evidence (the model writes it), record deny alone, use-up in the record alone (a rewritten record replays), a retry on a lagging transcript (delays every commit) — Q49 (261128-g3-commit-branch-return)
- The commit exception rests on Claude Code treating a hook `allow` as skipping the dialog while settings `ask` and `deny` rules still apply (precedence `deny` > `defer` > `ask` > `allow`) and on one probe (Claude Code 2.1.332, auto mode, one run: a PostToolUse hook sees the chosen G3 label, popup answers the model puts in are visible before the popup); other permission modes, multi-select popups and other versions were not probed; this is a dependence on external behavior, not a tested fact (261128-g3-commit-branch-return)
- The task commit form is `git commit -m '<first line>' -m 'criteria: …'`, single-quoted with no `'` in the message; a double-quoted message with a backtick is a substitution and is asked (261128-g3-commit-branch-return)

## Alternatives considered

Not done, by decision:

- The inline interpreter reading does not follow a node destructure with a rename (`const {writeFileSync: w} = require('fs')` gives no write), fails closed on a heredoc inside a `bash -c` string, and takes both the start and the target folder for a `cd` inside a `bash -c` or `eval` string — accepted limits of `ma_bash.interpreter_writes` (direct-261127-maintenance-split)

## Consequences

What later work must keep:

- Only the build step of a dev task, or the first `worktree.py create` of another profile, adds or takes over the `Cd(...)` rule; `cd-guard.py` creates a missing settings file and keeps it out of git, leaves an invalid settings file unchanged with one line and an error exit, does nothing on Windows, keeps its record format (the settings file and the rule), and the rule is removed on the same paths as before, now through `worktree.py cleanup`, which runs `cd-guard.py --remove` first — the guard's other behaviour was a hard constraint of the take-over change 261126-popup-intake-cdguard; the removal through `worktree.py cleanup` was added by 261126-parallel-coder-copies (261126-parallel-coder-copies)
- The coder cannot change the temporary store or anything else in the task's records folder; read-only git commands stay allowed for a copy coder, and git's own refresh of a copy's index is not counted (261126-parallel-coder-copies)
- The `permissions.json` rules and `plugins/my-agent/tests/test_permissions.py` change together — the test reads the file and pins each ask and deny rule (direct-261127-maintenance-split)
- `git-guard.py` gets no early return on a missing `git` substring — quoted and escaped spellings (`g''it`, `\git`, `$'\x67it'`) contain no such substring and would pass unjudged, so the tokenizer decides (direct-261127-maintenance-split)
