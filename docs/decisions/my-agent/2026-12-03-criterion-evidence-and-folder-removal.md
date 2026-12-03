# A criterion's evidence is never a report; a coder removes folders with rm

- Status: accepted
- Superseded in part by 2026-12-04-base-run-evidence-for-pinned-tests.md

## Context

The verifier judges a criterion from a command result, a file location, a fetched page or, for a person check, the `Scope change:` line; it gets no worker report. Two tasks (261130-memory-notes-are-data, 261202-remove-tray-plugin) named a report as a criterion's evidence, and Verify failed on it until L1 wrote the evidence under the task folder's `work/`. No rule said where such evidence lives or who writes it, and a coder cannot write under the task folder. Separately, scope-guard refuses a coder's `git rm -r <folder>` ("Cannot tell where this command writes"), because it allows only the read forms of git and the exact `git mv`, and it reads no unit file list; a plain `rm -r` inside the coder's write area already passes (261203-report-evidence-git-rm).

## Decision

- A criterion's evidence is what the verifier receives: a command result, a file in the task location, a fetched page, the `Scope change:` line, or a `work/` file the plan names. A worker's final report and a later report (a gate report, the final report) are not evidence.
- Evidence that only exists during the task goes to a plan-named `work/` file, written by L1 or a writer unit, never by a coder. The plan names it on a `- Evidence file:` line next to the criterion.
- From a coder's final report, L1 copies only the verbatim command and result lines of a run the verifier cannot reproduce after the change (such as a failing run from before it), right after the unit and before Verify. A judge still never gets a coder's notes, explanations or judgment. This narrows the line "a judge must not get the author's account" of 2026-12-01-coder-notes-name-failed-approaches.md for that case only.
- The verifier judges a missing or empty plan-named `work/` file as FAIL. A report that lacks a failing run from before the change fails the criterion; the rework makes the run from the code before the change, and when it cannot, the person decides through E (`Change scope`).
- The scope reviewer flags a criterion that rests on a report as a SHOULD-FIX and names the fix. The plan reviewer flags a criterion that needs saved evidence with no `work/` file named, and a coder unit planned to write under the task folder, as BLOCKERs.
- A coder removes files and folders with `rm`, in any option form, on paths in its unit's files to change (a unit may list a folder), and never runs `git rm`, which changes the index; the commit after G3 stages the removal. scope-guard keeps refusing a coder's `git rm` in every form, now with a message that names `rm -r`. It reads no plan file list and judges `rm` by the write area alone. `rm -rf` stays an ask of the permission guard.

## Alternatives considered

- Only flag report-based criteria: rejected, because L1 would have no place to point the criterion to.
- Only name the place, with no flag: rejected, because such a criterion would pass the scope review unnoticed.
- Allow `git rm` on the unit's file list: rejected, because the guard would have to learn the plan's file lists (it reads none) and a coder would change the index.
- Give every folder removal to L1: rejected, because it moves deliverable work to L1.

## Consequences

- Passing the verbatim run lines to the verifier is the one exception to "a judge never gets the author's account"; nothing checks at run time that L1 copies only such lines.
- Files removed under a folder that a unit lists show as `unmapped` rows in the changed-file map, so `Re-judge:` becomes `all` and Verify judges every criterion.
- A coder's `rm -r` with a variable or a command substitution stays refused; a glob is judged by its literal path, so `rm -r src/*` inside the write area passes.
- Reading session transcripts, the other part of the feedback item L4-53, stays open.
