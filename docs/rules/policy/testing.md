# Testing

Principles for tests in this repository. Which suite a change needs, and how to run it, is in `CLAUDE.md` ("Commands", "After a change").

## Test first

1. Write the test for the new behavior or the bug.
2. Run it and see it fail for the expected reason.
3. Write the smallest change that makes it pass.
4. Run it again, then the suites the change needs.

A test that never failed has not shown that it checks anything.

## When a test fails

- Fix the implementation. Change the test only when the test is wrong or the design changed, and say which in the report.
- Do not delete, skip or loosen a test to make a suite pass.

## What a test checks

- Behavior a person or a caller can observe: a hook's allow or deny, a script's output and exit code, the text of a rule file or a generated page.
- Not how the code reaches it: no assertions on private helpers or call order.
- Each test stands alone. It builds its own temporary folders and leaves nothing behind for another test.

## What a test may pin

`CLAUDE.md` ("Conventions") says which documents a test may read: the specification, rule files and generated pages, not record documents.

## Reporting

- Report a test as passed only after running it in this session, with the command and its result line.
- A test that was not run, or could not run, is reported as not run, with the reason.
- A failing test is reported with its output, not summarized away.
