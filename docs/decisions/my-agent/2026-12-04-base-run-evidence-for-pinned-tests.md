# L1 makes the failing run of a design-changed test with `base-run.py`

- Status: accepted

## Context

Task 261203-recurring-feedback-bundle. A test changed because the design changed pins text the change replaces. A coder cannot run it on the old text, and L1 copied failing runs by hand, which cost three G3 rounds in an earlier task.

## Decision

- `l4-tools-guards/scripts/base-run.py` runs named test files, taken from the working tree, against a temporary copy of the task location at the base commit (a shallow shared clone). Every other file comes from the base commit.
- It exits 0 when the tests ran, passed or not; 1 on a time-out (600 s); 2 on missing or invalid input; 3 when the copy cannot be made or the command cannot start (the owner decides through E). It appends the command and the unedited output to a plan-named `work/` file and removes the copy on every path. A dirty recorded base is said in the output.
- A test changed by a design change, and a test of a unit whose report says its change was already in the tree, has its failing run made by L1 with this script, after the unit and before Verify. The plan marks such a test `(base run by L1)`.
- A coder whose change is already in the tree says so and never switches new code off to simulate the before state.
- This replaces in part 2026-12-03-criterion-evidence-and-folder-removal.md: its "for example L1 runs the new test against the base commit" becomes this script, and its rework rule gets this case.

## Alternatives considered

- Wording alone: rejected, the hand copying stays.
- `git archive` for the copy: rejected, no `.git` in it, so tests that call git fail for the wrong reason.
- `git worktree add`: rejected, it writes under the repository's `.git/worktrees/`.

## Consequences

- The script writes only under the task folder's `work/` and its own copy; the verifier judges a base run that passes.
- Exit code 3 is beyond the three the scope named.
