# G3 and delivery

Part of gates.md. At G3 the person takes the deliverable (Accept, in the dev profile Commit), sends it back (Rework) or aborts. Storing a deliverable that is not a commit is in gates.md, "Storing the deliverable after G3".

**G3 choices**

- **Open items** are the SHOULD-FIX and NITPICK lines of `review.md` that `## Applied after review` does not list. They set the choices and the recommended one in every profile.
- **G3 recommendation:** with no open item, `<Take> (Recommended)` / `Rework` / `Abort`. With open items, `Rework: fix all open items (Recommended)` / `<Take>` / `Rework` / `Abort`, at every G3 of the task. L1 gives the same answer under delegated approval, up to 3 rounds.
- **Rework:** the task goes back to Execute when the criteria stay the same, takes the NITPICK-only path (no rerun of either judge) when every item sent back is a NITPICK, takes the light path (L1 fixes, only Review runs again) when a picked SHOULD-FIX is fixed by a documents-only small fix, and is an in-flight revision when the criteria change (change-requests.md). An open `[plan]` finding gets the plan-finding popup of change-requests.md before any fix.
- **After a NITPICK-only round:** G3 after the fix shows the Applied lines in the findings table. Under delegated approval that G3 has no open item, so L1 answers it as it answers any G3 with no open item; the round counts as one of the 3 G3 fix rounds, and the G2 rule for the commit is unchanged.
- **Wording:** the G3 popup's plain line and the report row on `Rework: fix all open items` say, for an all-NITPICK open set, that L1 fixes them, runs the checks and returns to G3 without Verify or Review.
- **Labels:** the take labels `Commit`, `Commit and push` and `Commit and merge into <branch>` stay in English in every request language, because the commit permission compares them exactly.
- **Small adjustments after G3:** adjustments asked for after the G3 report are collected into one `Scope change:` round, judged once.
- **Unexpected changes:** before the verifier call and at the dev G3 report, L1 compares the changed paths with the coder reports and its `fix` lines and shows unexpected paths in the "Open risks" row. No extra popup.

**Verdict freshness**

- `verdict-fresh-check.py` lets a commit or a deliver through only on fresh verdicts: `verify.md` starts with `Verdict: ALL PASS` and `review.md` with `BLOCKER 0`, and neither is older than the newest changed file.
- **What counts as changed:** git changes outside `<task_dir>/` and the task folder's `work/`. A file the records step wrote or changed is exempt by content (records-and-coder-notes.md, "Project records"): a file it added does not count and a file it changed counts with its mtime from before the step, while its sha256 still equals the one in `records-step.json`. A `verify.md` older than a change is accepted when `review.md` is newer than every change and has `## Applied after review`. When no reviewer call in the run-log is newer than the newest changed file, an Applied line that matches a BLOCKER or SHOULD-FIX finding of the same `review.md` voids the exception: the commit is asked and a deliver denied, naming the line and the finding. It matches by the location rules of `findings.py`: a file-only line matches every finding in that file; a `<path>:<line>` line does not match another line of the file.
- **Limit of that check:** a fix no Applied line names, or one listed under another finding's location, cannot be caught mechanically.
- **What it watches:** `git commit`; any write into the task folder's `deliverable/`; a `cp`, `mv` or `rsync` from the task folder's `work/` or `deliverable/` to a place outside `<task_dir>/`.
- **Verdicts:** a commit on a stale judgment is asked, naming the judgment, so the person can still commit. A stale deliver is denied. A commit-shaped command that cannot be parsed is asked.
- It judges the main session only.

**Verify and Review scope**

- **Changed-files map:** before the verifier call L1 writes `changed-files.md` with `changed-files.py` and hands it to both judges. Its `Re-judge:` line names the criteria to judge again (`all` when an unmapped or shared file changed, or a sent-back finding has no valid tag). After a Review BLOCKER it also names the criteria tagged on the BLOCKER lines of the archived review; after a G3 `Rework`, the criteria the person names and those tagged on the picked SHOULD-FIX lines.
- **Check record:** `check-commands.py` runs the check commands once per round, in 3B, writing `checks.md` and `checks/`. Before 4A, L1 runs it again when the map says the record is stale, is missing because this round's 3B did not run it, or a documents-only round is due a run; no second rerun. The verifier reuses the record when the map says `Checks: current` and, in a documents-only round, trusts it without running a command; otherwise it alone runs the commands. Which commands a run narrows or skips: "Check run".
- **Verdict file:** the verifier writes `verify.md` once, after judging every criterion, and does not rewrite it.
- **Reruns:** the verifier judges again the failed criteria and those on the `Re-judge:` line, on new evidence, and carries the other PASS lines.
- **Review reruns:** with a previous Review of the current revision, the reviewer looks for new findings only in the parts changed since it and checks each of its BLOCKER and SHOULD-FIX findings again, listing one still present and dropping one that is gone. The first Review, and a rerun that cannot tell what changed, judge the whole deliverable.
- **Criterion tags:** the reviewer tags every BLOCKER and SHOULD-FIX with `[criterion <n>]` or `[criterion none]`; a `[plan]` mark stands right before the tag.
- **Together:** the verifier and the reviewer start in one message when a check record exists or the task has no check commands; with check commands and no record they run one after the other.
- **Outcome:** ALL PASS and BLOCKER 0 goes to G3. A BLOCKER that fits the small fix is fixed by L1: after a documents-only small fix only Review runs again (with a light verifier judgment when a fixed document maps to a criterion); after any other small fix both judges run again. Otherwise the task goes back to Execute, where the coders fix the failed criteria and the BLOCKERs only; SHOULD-FIX and NITPICK wait for G3.

**Check run**

- **Common document set:** a path counts as a document when it is `CLAUDE.md` or `README*.md` at the project root, or has a `docs` folder segment and no `tests` folder segment. A `CLAUDE.md` or README below the project root is not in the common set.
- **Settings file:** `.claude/my-agent/checks.json` is optional. It is a JSON object with one key, `documents`, a non-empty list of path patterns relative to the project root: no leading `/` or `~`, no backslash, no empty, `.` or `..` segment, no trailing `/`. `**` is any number of folders, `*` stays within one folder level, `?` is one character, and every other character is literal. A pattern makes a path a document only for a `.md` or `.toml` file outside test folders (no `tests` folder segment), so program source never counts. One bad entry voids the file.
- **Missing or bad file:** a missing file is silent and only the common set counts. An empty, invalid or unreadable file leaves only the common set and is named in the output of `check-commands.py` (second line) in every run while the problem lasts.
- **When a run narrows:** in any round (the check after Back to Execute, a small fix, the NITPICK-only path), when a passing record of the same HEAD exists and every changed path is a document of the current set. It runs every command in full for any other changed path, the first check of a task, a failed base record, a moved HEAD, a deleted or renamed document, and a change to the settings file (the file is always part of the fingerprint, also when git ignores it). Nothing else decides: not the round kind and not the verdict files.
- **Rerun set:** for a changed document the unittest files the reader analysis finds read it. For a changed root file or a path the settings file names, also every test file whose source holds the file name, and every test file that lists files (a call of `git ls-files` with its `cwd`, `os.walk`, `os.listdir`, `Path.iterdir`, `glob` or `rglob` whose target the reader analysis resolves inside the repository; a listing of a temporary folder or of an unresolved target does not count; the analysis also resolves `str(<path>)` and `os.path.join(str(<path>), …)`; a test file that does not parse counts as listing). Only the test file's own source is read for these two. Other recognised unittest commands are carried; non-unittest commands (generator `--check`, plugin validate) run in full.
- **Covered single-file commands (full run only):** a unittest command that loads one test file is skipped when a wider discover command of the run (same interpreter, no `-k`, run here) loads that file and at least one more. Among single-file commands that load the same file with the same interpreter and no wider cover, the first in record order runs and the later ones are skipped. A command in an unrecognised form, with `-k` or chained with `&&` is never skipped and never covers. The record lists each skipped command on its own line naming its cover: `skipped: covered by <nn>`.
- **A skipped line counts** as passed only when its covering command passed. When the cover fails or times out, the line shows `not run: covered by <nn>` and says which, and the record is not a passing base for a later narrowing. A cover that cannot be started ends the run with no record, like any command that cannot start.
- **Skipped base lines in a narrowed run:** a base line `skipped: covered by <nn>` whose cover passed is handled like any unittest command: carried from the cover's base line when no test file of its own reads a changed document, else narrowed. A narrowed run skips nothing.
- **Summary:** the record's `Result:` line and the script's first printed line count the skipped commands (`, <s> skipped`) only when there are some, and never as run.

**Commit after G3**

- **Permission guard, the person's G3 commit:** the one exception to "every `git commit` asks". In the dev profile the person's own `Commit` or remote-take answer in the G3 popup approves the one task commit that follows it, with no G2 dialog.
- **What the permission rests on:** a record of the popup answer that a hook wrote (`g3-answer.json`, by `g3-answer.py`), never a run-log `answer` line, whoever writes it.
- **Evidence, all of it:** Claude Code; the main session that owns the task; not `bypassPermissions`; a record of this task and session with a counted take label, not prefilled by the model and not used; and the transcript check.
- **The transcript check:** the session transcript, which Claude Code writes, must show the popup call, the person's answer to it, no later G3 popup and no commit attempt after the answer.
- **Qualifying commit:** `git commit` with `-m` options only, as one simple command without substitution.
- **One answer, one commit:** the first commit attempt after the answer uses it up, allowed or asked.
- **Still asked (on Claude Code):** every `git push`; a commit under delegated approval (no popup answer exists); a second commit; a commit after `Rework`, `Abort` or a typed answer that is no take label; a subagent's commit; any other commit form. Under `bypassPermissions` the commit is denied.
- **Failure is an ask:** an unreadable record, an unconfirming transcript or an error inside the check makes the commit ask, never block or allow. The git guard and the freshness check judge the allowed commit too.
- **Record deny for the G3 answer:** only `g3-answer.py` and the guard's use-up step write `g3-answer.json`. `verdict-fresh-check.py` and `scope-guard.py` deny, for the main session and every subagent, a write of the file and a run of the hook by hand. While an answer is unused, a Bash command whose write targets cannot be told is denied too (`git add` and the commit itself pass).
- **Hosts:** Claude Code only. On Codex and Antigravity the permission guard asks about the first commit after the G3 answer like any other commit, and neither reads nor uses up the G3 record (hosts.md). It depends on Claude Code letting a hook `allow` skip the dialog (security.md).

**Remote take at G3**

- In the dev profile the G3 popup offers a second take after `Commit` when `origin` has a default branch: `Commit and push` on that branch, `Commit and merge into <default branch>` on any other.
- L1 pushes only when the remote branch has no commit the task's commit lacks, so the push is a fast-forward to the commit Verify and Review judged. Otherwise it does not push and says so: merging would put unjudged code on the default branch.
- The push raises the G2 dialog like any push. L1 never forces a push and pushes to no other branch or remote. A denied or rejected push does not undo the commit.
- The remote take is never recommended, and L1 never answers with it under delegated approval.
- With open review items the remote take stands in place of plain `Rework` (a popup holds four choices); shortfalls typed in Other are the `Rework` answer.
- A remote (cloud) session offers no remote take: it may push only to its own branch.

**Task branch cleanup after the commit**

- The work branch `my-agent-task/<task-id>` that Intake made (skill-layout.md) and the task worktree the person chose (delegation.md) are cleaned up once the task commit is on the branch they came from.
- **Record:** the task ID, the base branch and the worktree path are kept in the repository's git config on the work branch itself, so the record goes with the branch.
- **When:** `task-branch.py cleanup` runs last of all in a dev task, after the retrospective and the deletion of `.active`, also on a `continue` of a finished task. It acts on every host.
- **Only its own branch:** it acts only when `intake.md` has `Delivered: commit:<sha>`, the checked-out branch is the recorded one, and its tip is that commit. A branch the person made or switched to is not touched.
- **Never forced:** the base moves forward by fast-forward only; no push, no forced form, no forced branch deletion.
- **Kept:** on uncommitted changes outside the task folder, commits after the task commit (not judged), a base with commits the task commit lacks, or a task worktree whose records are not yet copied to the main checkout. Each kept case is one chat line with the reason; the commit is never undone.

Detail (under `plugins/my-agent/`): `l1-orchestration/gates.md`, `retro.md`, `changes.md`, `phases/accept.md`, `profiles/dev.md`; `l2-design-judge/agents/verifier.md`, `reviewer.md`; `l4-tools-guards/hooks/verdict-fresh-check.py`, `permission-guard.py`, `g3-answer.py`; `l4-tools-guards/lib/ma_g3.py`, `ma_checks.py`, `ma_readers.py`; `l4-tools-guards/scripts/changed-files.py`, `check-commands.py`, `task-branch.py`, `intake.py`
