# 012: Testing and documents-only rounds

- Date: 2026-11-30
- Status: accepted

## Context

These lines were kept from the earlier single decision list when it was split into records by topic. Each line ends with the task that set it. A rule that a design file in `docs/specs/` states is not repeated here.

## Decision

- The Codex investigation tool `tools/codex-probe/probe.py` keeps only `snapshot` and `check install` (the install check the design document names); `test_every_function_and_constant_is_reachable` and `test_every_fixture_is_named_by_a_test` keep unreachable code and unused fixtures from coming back — the person chose all four cleanup groups at Scope (261122-prune-tests-blueprint-en)
- A test is removed or merged only when another named test asserts the same thing, when it cannot fail, or when it only confirms that wording retired from the runtime files is absent; absence checks that guard a rule in force (author-machine paths, the retired skill-folder variable, home paths, banned profile and fallback wording, the generator mark on hand-kept pages) stay — Scope criterion 3 (261122-prune-tests-blueprint-en)
- Every test file ends with its direct-run call as the last statement, so all test classes run under discovery and when the file is run directly; names of finished tasks or past versions are not kept as if current (261122-prune-tests-blueprint-en)
- Judge-fixture runs call a real model and need no popup or approval item, also inside my-agent tasks, under the owner's standing instruction (the budget cap `--max-budget-usd` stays; `git push` and `git tag` are not covered); the `before` run comes before the verifier rules change and the `after` run after, one fixture per call with `run-judge-check.sh --out <file> <name>`; folder fixtures (`checks-stale`, `checks-log-mismatch`) pass only when the verifier ran the suite itself or failed the related criterion (261128-judge-check-consent)
- In this repository the narrowing gives: a record document (`docs/decisions/`, `docs/backlog/`) → no test file; a design file (`docs/specs/*.md`) → `test_arch_doc`, with `test_agents` or `test_blueprint` for the files they read by name (plugin suite), and `test_build_docs` (root suite); `docs/index.html` and `docs/index-ko.html` → `test_feature_pages` and `test_step_labels`; a path under a `tests` folder is not a document; `test_readers.py` `RealSources` pins these sets against the real test sources, and they govern where they differ from the CLAUDE.md "Which tests a change needs" table (261127-docs-only-rounds)
- `test_arch_doc` keeps only tests that compare the design with a source of truth (`hooks.json`, the manifests, `permissions.json`, `ma_schema`, SKILL.md, files on disk) or guard an anchor the generator cuts by, plus short phrases the design alone owns: 65 tests that pinned only wording dropped as execution detail were removed and 34 were repointed (116 → 51) — the wording of a runtime rule file is pinned by that file's own tests (direct-261130-docs-rules)

## Alternatives considered

Not done, by decision:

- None recorded.

## Consequences

What later work must keep:

- No behaviour of the plugin changes in a test cleanup: the blueprint language rule is the only runtime change of 261122-prune-tests-blueprint-en, the capability table file `tools/codex-probe/capabilities.json` stays because the design document cites it, and a test removed as a duplicate names the remaining test that asserts the same thing (261122-prune-tests-blueprint-en)
