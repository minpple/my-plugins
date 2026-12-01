# my-plugins

Claude Code plugin marketplace: `my-agent`, `my-agent-tray` and `my-scaffold`.

## Layout

- `plugins/my-agent/`: `skills/` (`my-agent/SKILL.md` core rules, `monitor`, `mock-up`), `l1-orchestration/` (procedures, phases, profiles, host notes), `l2-design-judge/agents/` (planner and judges), `l3-workers/agents/` (explorer, researcher, writer, coder), `l4-tools-guards/` (hooks, scripts, shared `lib/`), `codex/` and `antigravity/` (generated host copies), `monitor/` (read-only web monitor), `tests/`, `docs/` (`agent-models.example.json`, `reference.md`).
- `plugins/my-agent-tray/`: the menu bar app (macOS Swift, Windows).
- `plugins/my-scaffold/`: one skill, `skills/my-scaffold/SKILL.md`, that sets up a project's Claude Code working structure; no code or tests. Its design files are in `docs/specs/my-scaffold/`.
- `docs/`: GitHub Pages (`architecture.html` generated, `index.html` and `index-ko.html` by hand), `specs/` (the design files, one folder per plugin; `my-agent/` holds how my-agent is designed to work, `my-scaffold/` how my-scaffold is), `policy/` (principles for working here), `decisions/` (decision records), `backlog/` (open work, one file per item) and `archive/` (earlier documents, kept as they were).
- `.claude/rules/`: rules Claude Code loads by path; `direct-change.md` is the order for changing my-agent in a normal session, without a my-agent task.
- `.claude/my-agent/checks.json`: the path patterns of files that count as documents for the my-agent check run (`docs/specs/my-agent/gates-g3.md`, "Check run").
- `tools/`: `build-docs.py` and `docs-template.html` (the architecture page), `codex-probe/`, `claude-skill-check.py` (which skills a fresh session registers), `claude_mcp_server.py`. `tests/`: tests for `tools/`, the pages, the READMEs and the my-scaffold design files.

## Rules to read

`docs/specs/` and `docs/policy/` are not loaded into a session by themselves. Read the file before the work it covers.

| Before | Read |
|---|---|
| Changing how my-agent behaves (a rule file, an agent definition, a hook, a script) | The design file for the topic; `docs/specs/my-agent/README.md` lists them |
| Changing how my-scaffold behaves (its skill document or manifest) | The design file for the topic; `docs/specs/my-scaffold/README.md` lists them |
| Saving a memory, a handoff note or a record | `docs/policy/memory-and-records.md` |

## Commands

```sh
cd plugins/my-agent && python3 -m unittest discover -s tests                   # L1~L4 rules and hooks
cd plugins/my-agent/monitor && python3 -m unittest discover tests            # monitor
python3 -m unittest discover -s tests                                        # tools/ (architecture page, feature pages, READMEs), my-scaffold design files
cd plugins/my-agent-tray && python3 -m unittest discover -s tests            # menu bar app (skips without swiftc)
```

- One test file: `cd plugins/my-agent && python3 -m unittest discover -s tests -p test_skill_md.py` (`python3 -m unittest tests.test_x` fails: `helpers` is not on the path). The full plugin suite takes over 180 s; in a tool call with that limit, run it as two halves, `-p 'test_[a-h]*.py'` and `-p 'test_[i-z]*.py'`.
- The root suite prints many tool-output lines from tests of failure cases, on stdout and stderr (for example `Outcome: problem`, `refusing to run inside the repository …`, `plugin-list.txt shows version …`); they are expected. The exit code, or the `OK` or `FAILED` line after `Ran <n> tests`, decides.
- Generators: `python3 tools/build-docs.py` (`docs/architecture.html`), `python3 plugins/my-agent/l4-tools-guards/scripts/build-codex.py --write` and `python3 plugins/my-agent/l4-tools-guards/scripts/build-antigravity.py --write` (the Codex and Antigravity copies). Each takes `--check` to report a stale output.
- There is no build step (Python and static HTML). Exception: the Swift app in `plugins/my-agent-tray/macos/menubar/` is built with `sh plugins/my-agent-tray/macos/menubar/build.sh` (optional).
- Environment: the tool versions are under "Requirements" in `README.md`; do not copy them here.

## After a change

### Which tests a change needs

| Changed | Run |
|---|---|
| `docs/specs/README.md` (the index of the plugin folders) | the plugin suite (`test_design_citations` reads it) |
| `docs/specs/my-agent/*.md` | `python3 tools/build-docs.py`, then the plugin suite (`test_arch_doc`, `test_design_citations` and `test_explorer_writes_report` read every design file, `test_agents` and `test_blueprint` some) and the root suite. A new, renamed or removed design file: also the table in `docs/specs/my-agent/README.md`, `DESIGN_FILES` in `tools/build-docs.py` and `FILES` in `test_arch_doc.py` |
| `docs/specs/my-scaffold/*.md` | the root suite (`test_scaffold_design`) and the plugin suite (`test_design_citations` checks citations of these files made from other files, such as `CLAUDE.md`; the citations inside the folder are checked by `test_scaffold_design`). A new, renamed or removed file: also the table in `docs/specs/my-scaffold/README.md` |
| `docs/policy/*.md`, `docs/archive/` | nothing |
| other files under `plugins/my-agent/docs/` (`reference.md`, `agent-models.example.json`) | the plugin suite (`test_arch_doc`, `test_agent_models`) |
| `plugins/my-agent-tray/macos/menubar/README.md` | the tray suite (`test_menubar`) and the root suite |
| `plugins/my-agent-tray/README.md`, `plugins/my-agent/monitor/README.md` | the root suite |
| `plugins/my-agent/monitor/web/index.html` | the monitor, tray and root suites |
| `plugins/my-agent/l2-design-judge/agents/verifier.md` or `reviewer.md` | also `plugins/my-agent/tests/judge-fixtures/run-judge-check.sh` (it calls a real model), besides the suites and generators |
| `docs/index.html`, `docs/index-ko.html`, `README.md`, `README-ko.md` | the root suite; a README version row also `test_version_sync` in the plugin suite |
| `CLAUDE.md` | `test_skill_md` (it pins the size line) |
| `docs/decisions/`, `docs/backlog/` | nothing |
| `docs/handoff/` (not in git) | nothing |
| code, rules, agent definitions, hooks, tests | the suites that cover them, and the generators in the next table |

### Generated files and pairs

| Edit | Then |
|---|---|
| An agent definition | `build-codex.py --write` and `build-antigravity.py --write`; their `--check` fails while the copies differ |
| `plugins/my-agent/l4-tools-guards/hooks/hooks.json` | Codex reads it directly (the manifest's `hooks` path). The Antigravity plugin-root `hooks.json` comes from the `ANTIGRAVITY_HOOKS` table in `build-antigravity.py`, which `--check` does not compare with this file: for a change that applies to Antigravity, edit the table, then run `build-antigravity.py --write` |
| A manifest, agent frontmatter or a `hooks.json` | `claude plugin validate --strict` in the plugin folder and in the repository root (the marketplace) |
| A file under `plugins/my-agent/` or `docs/specs/my-agent/`, or `tools/docs-template.html` (the page reads the manifest, agent definitions, SKILL.md, phase, profile and procedure files, hooks, permissions, docstrings and the design files); `python3 tools/build-docs.py --check` tells whether the page is stale | `python3 tools/build-docs.py`; `tests/test_build_docs.py` fails while the page is out of date. A renamed heading the generator cuts by stops the build: update `ARTIFACTS`, `STEP_RULES` or `L1_SOURCES` in the generator |
| `README.md` or `README-ko.md` | the other one, with the same content (including the tool versions under requirements) |
| `docs/index.html` or `docs/index-ko.html` | the other one, with the same content; both are maintained by hand and no generator touches them |

- The pre-commit hook `.githooks/pre-commit` runs `tools/build-docs.py` on every commit and stages the page. Turn it on once per clone: `git config core.hooksPath .githooks`.
- Generated, never edited by hand: `docs/architecture.html` (`build-docs.py`); `plugins/my-agent/.codex-plugin/plugin.json` and `codex/` (`build-codex.py`); `plugins/my-agent/.antigravity-plugin/plugin.json`, `antigravity/`, `rules/AGENTS.md` and the plugin-root `hooks.json` (`build-antigravity.py`).
- `plugins/my-agent/monitor/web/index.html` is edited by hand; it has no generator.

## Conventions

- Write all documents, comments, prompts and messages in this repository in English. Exceptions: `README-ko.md` (the Korean README), `docs/index-ko.html` (the Korean feature page), the Korean UI strings of the monitor (`plugins/my-agent/monitor/web/index.html`), and Korean strings quoted as data in any file (UI text, output a rule, record or test cites, the `한국어` language links).
- File and folder names: English, lowercase, hyphen-separated (`aa-bb-cc.md`); underscores only where a tool or format requires them (Python modules, `test_*.py`). This is the "CLAUDE.md naming rule" the design files cite.
- Plugin code is Python standard library only. `tools/claude_mcp_server.py` is the exception: a local tool that needs `.venv` with `anthropic` and `mcp`.
- Write home paths in tracked files as `~/`, never as an absolute `/Users/<name>/` path (examples use `/Users/x/`).
- Write every run-log command in a rule file in full, `python3 "${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts/run-log.py" <kind> …`: `test_run_log_templates_run` runs only commands written that way.
- Keep `plugins/my-agent/skills/my-agent/SKILL.md` under 15,000 characters: it holds the core rules and the arguments only, and the procedures are in `plugins/my-agent/l1-orchestration/` (`new-task.md`, `resume.md`, `recorder.md`, `gates.md`, `retro.md`, `changes.md`). So does every file L1 reads in one go (those procedure files, the phase and profile files, `hosts.md`, `unit-copies.md`; `test_skill_md` checks both); `hosts-antigravity.md` has 11,500 (`test_antigravity`). Every design file in `docs/specs/my-agent/` has 15,000 (`test_arch_doc`) and `architect.md` has 10,981 (`test_agents`). Measure a file that has a limit before and after you edit it. Place rules by purpose, not by the room left; the reason for the limit is the size-limit line in `docs/decisions/011-size-limits-and-rule-placement.md`. Measure a size with Python `len()` on the UTF-8-decoded text; `wc -m` in a C locale counts bytes and reads high.
- my-agent must behave only as designed in `docs/specs/my-agent/`: a change to a standard (what is guaranteed, asked, denied or capped) changes the design file first, then the rules; execution detail lives in the rule files and code only. Do not put temporary exceptions or workaround wording into the runtime rules.
- my-scaffold behaves only as designed in `docs/specs/my-scaffold/`: a change to a standard (what is guaranteed, asked, denied or capped) changes the design file first, then the skill document or the manifest.
- `docs/specs/` and `docs/policy/` hold only what is a standard or a rule now, stated briefly and with every important rule kept. Nothing with the character of a record goes there: no dates, versions, change history, what a task or review found, alternatives not taken or long explanations of why. Those belong in git and `docs/decisions/`; delete them from a file there when you find them.
- Write the test first and see it fail for the expected reason before the change. When a test fails, fix the implementation: never delete, skip or loosen a test to make a suite pass; change it only when the test is wrong or the design changed, and say which in the report.
- A test checks behavior a person or a caller can observe (a hook's allow or deny, a script's output and exit code, the text of a rule file or a generated page), not how the code reaches it: no assertions on private helpers or call order. Each test stands alone: it builds its own temporary folders and leaves nothing behind for another test.
- Report a test as passed only after running it in this session, with the command and its result line. A test that was not run, or could not run, is reported as not run, with the reason; a failing test is reported with its output, not summarized away.
- Do not pin the wording of record documents (`docs/decisions/`, `docs/backlog/`, `docs/handoff/`) in tests; tests may pin the specification (`docs/specs/`), rule files and generated pages. The documents in `docs/archive/` are not updated and not pinned.
- A new plugin goes in `plugins/<name>/` with an entry in `.claude-plugin/marketplace.json`; add it to `.agents/plugins/marketplace.json` only when it ships a Codex manifest, and update `test_codex_marketplace`, which pins both lists.

## Versioning

Each plugin has its own version. When you raise one, change all these places of that plugin together, in the same commit. All these values must always match.

- my-agent: `"version"` in `plugins/my-agent/.claude-plugin/plugin.json`, in `plugins/my-agent/.codex-plugin/plugin.json` and in `plugins/my-agent/.antigravity-plugin/plugin.json` (`build-codex.py --write` and `build-antigravity.py --write` generate the Codex and Antigravity ones from the Claude one, so run both after raising the version, and after a merge that raised it), and the `my-agent` rows of the plugin tables in `README.md` and `README-ko.md`
- my-agent-tray: `"version"` in `plugins/my-agent-tray/.claude-plugin/plugin.json`, and the `my-agent-tray` rows of the plugin tables in `README.md` and `README-ko.md`
- my-scaffold: `"version"` in `plugins/my-scaffold/.claude-plugin/plugin.json`, and the `my-scaffold` rows of the plugin tables in `README.md` and `README-ko.md`; its `SKILL.md` carries no version, only one changelog line per version, added in the commit that raises it
- Not shown by the `grep` below, also in the same commit: the version literals in `plugins/my-agent/tests/test_version_sync.py` (`test_every_version_place_shows_…`); then `python3 tools/build-docs.py`.

Check that the values show the same version for each plugin:

```sh
grep -n '"version"' plugins/my-agent/.claude-plugin/plugin.json plugins/my-agent/.codex-plugin/plugin.json plugins/my-agent/.antigravity-plugin/plugin.json plugins/my-agent-tray/.claude-plugin/plugin.json plugins/my-scaffold/.claude-plugin/plugin.json
grep -n '^| `my-' README.md README-ko.md
```

Tag that commit `<plugin>-v<version>` (for example `git tag my-agent-v0.5.1`) and push the tag with the commit (`git push origin main my-agent-v0.5.1`). Tag every version on the commit that raised it; the versions tagged neither locally nor on the remote are listed in a `docs/backlog/` item. The older `v0.x` tags stay as they are.

## Records

- `docs/decisions/` holds the decision records, one topic or decision per file, `NNN-slug.md`, started from `docs/decisions/_TEMPLATE.md`; numbers are never reused. Write one when a choice is costly to reverse or binds later work: a dependence on external behavior, a point to watch, an accepted limit, a non-goal. An accepted record is not rewritten: a changed decision is a new record, and the old one only gets the status `superseded (→ NNN)`, or a `Superseded in part by NNN` line when the rest of it still holds. Alternatives are written only with the reason each was rejected.
- `docs/backlog/` holds the open work, one item per file, `NNN-slug.md` with `Kind:` (`next` or `review`) and `From:` (the task ID, or `direct-<yymmdd>-<slug>` for a change made in a normal session). Delete the file when the item is settled; the next item takes the number after the highest one ever used (`docs/backlog/README.md`).
- What the plugins do now is in `docs/specs/` and the code; there is no feature list.
- A my-agent task still writes `docs/blueprint/` after G3 (the plugin's blueprint feature): move what it wrote into a decision record or backlog items and delete the folder before the commit, until the plugin is changed (`docs/backlog/055-blueprint-feature-of-the-plugin.md`).
- There is no separate change log and no design version: what changed and when is in git. The one exception is the changelog line per version in the my-scaffold skill document (`docs/specs/my-scaffold/overview.md, "Versioning"`).

## Don't

- Commit `plugins/my-agent/docs/ref/`: it holds local copies of other people's documents and the repository is public. List each source in `plugins/my-agent/docs/reference.md` instead.
- Commit `.my-agent/` (my-agent task records), `.superpowers/` or `CLAUDE.local.md` (personal instructions); all are excluded from git.
