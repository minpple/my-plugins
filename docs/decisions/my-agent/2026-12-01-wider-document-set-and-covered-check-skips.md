# A wider document set and covered single-file checks that are skipped

- Status: accepted
- Superseded in part by 2026-12-03-check-run-kept-lines-and-time-limits.md

## Context

A check round costs about 5 minutes. The plugin halves (`test_[a-h]*.py`, `test_[i-z]*.py`) take about 80 s and about 200 s, and the root suite about 12 s. In the three check records of 261201-coder-notes-failed-approach, 261201-my-scaffold-specs and 261201-nitpick-fix-check-only, the single-file unittest commands that a wider unittest command covered cost 9 to 33 s per full run. A one-line NITPICK fix in a file outside a `docs` folder (a root `CLAUDE.md`, a `README`, a rule file) was not a document by the old definition, so the whole check ran again.

## Decision

- Common document set: a path counts as a document when it is `CLAUDE.md` or a `README*.md` at the project root, or when it has a `docs` folder segment and no `tests` segment (as before). A `CLAUDE.md` or README below the root is not in the common set.
- Project settings file `.claude/my-agent/checks.json`: a JSON object with exactly one key, `documents`, a non-empty list of path patterns. Patterns are anchored at the project root and compared segment by segment, case-sensitive; `**` matches zero or more whole segments, `*` and `?` match inside one segment, and a pattern starts with neither `/` nor `~`, holds no backslash and no empty, `.` or `..` segment, and does not end in `/`. A pattern makes only `.md` and `.toml` files documents, and never a file below a `tests` folder. A missing file is silent. A bad file (empty, invalid JSON, unreadable, wrong shape, an unknown key, an empty list, a bad entry) is ignored as a whole, and the check script names the problem in its output. The file is always in the tree fingerprint, also when git ignores it, so a change to it gives a full run.
- Rerun rule for the added files: a changed root or project-named document selects, besides the test files the reader analysis already finds, the test files whose own source contains the document's file name and the test files that list files. A test file counts as listing only when a listing call (`git ls-files` with its `cwd`, `os.walk`, `os.listdir`, `Path.iterdir`, `glob`, `rglob`) targets a folder the reader analysis resolves inside the repository (the analysis also resolves `str(<path>)` and `os.path.join(str(<path>), …)`); a listing of a temporary folder or of an unresolved target does not count. A test file that does not parse still counts. The `docs` documents keep their pinned sets.
- The narrowing decision reads only the changed paths: the round kind, `verify.md`, `review.md` and the task archive do not enter it.
- A run narrows only when every differing path is a document of the current set and none is deleted or renamed away. A deleted or renamed document, a change to the settings file, any non-document path, the first check, a failed base and a moved HEAD give the full run.
- In a full run a single-file unittest command that a wider unittest command of the record covers is skipped, with the line `skipped: covered by <nn>` (or `not run: covered by <nn>, which failed` or `timed out`). A cover that cannot be started ends the run with no record, as any command that cannot start. Among single-file commands that load the same file with the same interpreter word, the first runs and the later ones are skipped. Skipped lines are counted apart from run and not-run lines in the record and in the printed summary. A skipped line passes only when its covering line passed. A narrowed run skips nothing and uses the cover's base line.
- The verifier writes `verify.md` once, after judging every criterion, and does not rewrite it.

## Alternatives considered

- A new argument or mode for `check-commands.py`: rejected; callers and docs would change, and the script already decides by itself from the tree and the records.
- Counting every Markdown file or agent definition as a document: rejected; it is a non-goal of the scope, and many tests read those files.
- A hop through helper modules for the file-listing rule: rejected; it would select almost every test file through `helpers.py`.
- Counting every listing call, temporary folders included: rejected; it selected the four slowest test files (they list temporary folders), which removed most of the saving in the `[i-z]` half (about 200 s down to only about 181 s).

## Consequences

- Still run in full: any code or test change, generator `--check`, plugin validate and other non-unittest commands, unrecognised forms, the first check, a failed base, a moved HEAD, a deleted or renamed document and a settings change.
- The reader analysis can miss a read through a helper module, a string variable or an object attribute (`os.path.join(str(ROOT), …)` is resolved). The file-name and listing rules narrow that gap only for the added files, and only in the test file's own source. A listing whose target goes through a variable or a helper module the analysis cannot resolve is not counted, so such a test is not rerun for a root or project-named document.
- Superseded in part: 2026-11-30-accept-verify-review.md (the definition of a document). 2026-11-30-testing.md still holds for `docs` documents.
