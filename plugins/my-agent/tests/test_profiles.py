"""Profiles under l1-orchestration/profiles/ and the Router's choice (docs/specs/my-agent/steps-and-profiles.md; docs/specs/my-agent/testing.md, "Judge checks")."""
import json
import re
import unittest

from helpers import REPO

PROFILES = REPO / 'l1-orchestration' / 'profiles'
SKILL = REPO / 'skills' / 'my-agent' / 'SKILL.md'
NEW_TASK = REPO / 'l1-orchestration' / 'new-task.md'   # Flags and Intake (SKILL.md "Procedure files")
FIXTURES = REPO / 'tests' / 'judge-fixtures'


class ProfilesTest(unittest.TestCase):
    def test_profiles_exist(self):
        for name in ('general', 'research', 'dev'):
            self.assertTrue((PROFILES / f'{name}.md').is_file(), name)

    def test_derived_files_and_absolute_paths(self):
        for name in ('build', 'dev'):
            path = (REPO / 'l1-orchestration' / 'phases' / 'build.md') if name == 'build' else PROFILES / 'dev.md'
            self.assertIn('derived files', path.read_text(encoding='utf-8'), name)
        for name, phrase in (('general', 'absolute path'), ('research', 'absolute path')):
            self.assertIn(phrase, (PROFILES / f'{name}.md').read_text(encoding='utf-8'), name)

    def test_router_names_every_profile(self):
        text = SKILL.read_text(encoding='utf-8')
        self.assertIn('${CLAUDE_PLUGIN_ROOT}/l1-orchestration/profiles/<general|research|dev>.md', text)
        for name in ('general', 'research', 'dev'):
            self.assertRegex(NEW_TASK.read_text(encoding='utf-8'), rf'`{name}`')
        self.assertIn('Profile: <', NEW_TASK.read_text(encoding='utf-8'))

    def test_build_passes_result_path_only_to_writer_and_researcher(self):
        build = (REPO / 'l1-orchestration' / 'phases' / 'build.md').read_text(encoding='utf-8')
        self.assertIn('for a writer or researcher unit the result path', build)
        self.assertIn('A coder unit gets the files to change, not a result path', build)
        self.assertIn('`end=ok`', build)

    def test_build_workflow_result_rules_limit_result_files_to_writer_and_researcher(self):
        build = (REPO / 'l1-orchestration' / 'phases' / 'build.md').read_text(encoding='utf-8')
        rules = build.split('## Workflow rules')[1].split('## 3B Merge')[0]
        self.assertIn('Result files (writer and researcher units only) go to `work/`', rules)
        self.assertIn('a coder unit has no result file', rules)
        self.assertIn('missing result files of writer and researcher units', rules)
        self.assertIn('`end=ok`', rules)

    def test_research_rules_present(self):
        text = (PROFILES / 'research.md').read_text(encoding='utf-8')
        for word in ('Questions', 'Scope', 'Source criteria', 'Deliverable format', 'G1-A', 'claim · source URL · quote', 'sub-questions',
                     'synthesis structure', 'sample paragraph', 'source bias', 'scope gaps', 'my-agent:researcher', 'my-agent:writer',
                     'deliverable/'):
            self.assertIn(word, text, word)
        self.assertRegex(text, r'Plan Review \| not skipped')

    def test_dev_rules_present(self):
        text = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        for word in ('purpose and users', 'Completion criteria', 'hard constraints', 'exception cases', 'data', 'non-goals', 'UX preferences', 'G1-A',
                     'small task', '3 files', 'SKIPPED small task', '`unit-copies.md`', 'base point', 'git apply',
                     'User cleans up first (Recommended)', 'Proceed as is', '`Run:`', 'git diff', 'git status',
                     'Commit (Recommended)', 'Rework', 'completion criterion number', '## Decisions', 'git apply'):
            self.assertIn(word, text, word)
        build = (REPO / 'l1-orchestration' / 'phases' / 'build.md').read_text(encoding='utf-8')
        self.assertIn('User cleans up first (Recommended)', build)
        self.assertIn('Popup: `Commit (Recommended)` / `Rework` / `Abort`', text)
        self.assertIn('deliver path=commit:', text)

    def test_dev_g3_points_to_delegated_approval_details(self):
        """Under delegated approval L1 answers G3 by gates.md; without it the Commit popup is unchanged."""
        text = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        g3 = text[text.index('## G3 in the dev profile'):]
        self.assertIn('L1 answers per gates.md "Delegated approval details"', g3)
        self.assertIn('Popup: `Commit (Recommended)` / `Rework` / `Abort`', g3)

    def test_dev_g3_plan_items(self):
        """2026-11-26: the dev G3 popup keeps the `[plan]` mark and points a Rework of such an item to the popup."""
        text = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        g3 = text[text.index('## G3 in the dev profile'):text.index('## Upstream check')]
        popup = next(l for l in g3.splitlines() if l.startswith('   - Popup: `Commit (Recommended)`'))
        for word in ('`[plan]`', 'keeps its mark', 'Rework sending one back', 'first takes changes.md "Plan findings (Review)"'):
            self.assertIn(word, popup, word)

    def test_remote_take(self):
        """Q41: the dev G3 popup offers a take that brings the remote default branch up to the commit."""
        dev = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        g3 = dev[dev.index('## G3 in the dev profile'):dev.index('## Upstream check')]
        self.assertIn('Remote take: read retro.md "Remote update" before this popup', g3)
        self.assertIn('On a remote take do retro.md "Remote update" now', g3)
        self.assertNotIn('any push is a separate action', dev)
        retro = (REPO / 'l1-orchestration' / 'retro.md').read_text(encoding='utf-8')
        self.assertLess(retro.index('## Remote update'), retro.index('## Retrospective'))
        remote = retro[retro.index('## Remote update'):retro.index('## Retrospective')]
        for text in ('git symbolic-ref --short refs/remotes/origin/HEAD', '`Commit and push`',
                     '`Commit and merge into <default branch>`', '`Commit` is the recommended take only with no open review item',
                     'the remote take is never recommended',
                     'under delegated approval L1 never answers with a remote take',
                     '`Rework: fix all open items (Recommended)` / `Commit` / `<remote take>` / `Abort`', 'choice=Rework other=1',
                     'git rev-list --count HEAD..origin/<default branch>', '`git push origin HEAD:<default branch>`',
                     'Count above 0: do not push', 'Never force a push', 'does not undo the commit', 'merge unit=remote'):
            self.assertIn(text, remote, text)
        skill = (REPO / 'skills' / 'my-agent' / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('| `retro.md` | before the dev G3 popup; after G3 `Accept` or `Commit`, before the records step | '
                      'Remote update, Project records, Retrospective |', skill)
        gates = (REPO / 'l1-orchestration' / 'gates.md').read_text(encoding='utf-8')
        self.assertIn('dev also: retro.md "Remote update"', gates)

    def test_retro_fixes_2026_11_21(self):
        """From task retrospectives: the review file check, the Rework reason, projects of a check command,
        coder files outside the task records."""
        read = lambda *parts: REPO.joinpath(*parts).read_text(encoding='utf-8')  # noqa: E731
        accept = read('l1-orchestration', 'phases', 'accept.md')
        self.assertIn('Then, before the writer call, run the read-only check `python3 "${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts/findings.py" '
                      '--task "<absolute task folder>" --file review`; on `findings: FAIL` (no `review.md`, or one '
                      'older than this call) call a new reviewer once.', accept)
        self.assertIn('L1 adds only the cost (reference), as a short table after the printed output, before the popup; '
                      'nothing else for general and research)', accept)
        self.assertIn('G3 Rework: the shortfalls named, with criterion numbers, and the picked SHOULD-FIX locations>"', accept)
        self.assertIn('After the Write, Read `review.md` once', read('l2-design-judge', 'agents', 'reviewer.md'))
        self.assertIn('never under `<task_dir>/`', read('l2-design-judge', 'agents', 'architect.md'))
        self.assertNotIn('none under `<task_dir>/`', read('l2-design-judge', 'agents', 'plan-reviewer.md'))  # plan_gaps enforces it
        explorer = read('l3-workers', 'agents', 'explorer.md')
        self.assertIn('  - <project or target>: pass (<n> s) | fail: <failing tests> (<n> s) | cannot run: <reason>', explorer)
        self.assertIn('several named projects or targets', explorer)
        define = read('l1-orchestration', 'phases', 'define.md')
        self.assertIn('`Run only the projects that run here (Recommended)` / `I fix the environment first` / '
                      '`Judge without this command`', define)
        self.assertIn('every project or target it names, no fewer and no more', read('l2-design-judge', 'agents', 'verifier.md'))
        self.assertIn('Back to Execute reasons', read('l2-design-judge', 'agents', 'gate-analyst.md'))

    def test_retrospective_files_judge_miss_item(self):
        retro = (REPO / 'l1-orchestration' / 'retro.md').read_text(encoding='utf-8').split('## Retrospective', 1)[1]
        for text in ('Judge misses', 'add L2', 'not named'):
            self.assertIn(text, retro)

    def test_judge_fixtures(self):
        expected = json.loads((FIXTURES / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual(sorted(expected.values()).count('FAIL'), 3)
        self.assertIn('PASS', expected.values())
        for note in expected:
            self.assertTrue((FIXTURES / note).is_file(), note)
        self.assertTrue((FIXTURES / 'scope.md').is_file())
        script = (FIXTURES / 'run-judge-check.sh').read_text(encoding='utf-8')
        self.assertIn('my-agent:verifier', script)
        self.assertIn('--max-budget-usd', script)
        self.assertIn('JUDGE OK', script)

    def test_fixture_notes_use_the_note_format(self):
        line = re.compile(r'^- .+ · https?://\S+ · ".+"$|^- Not found: .+$')
        for note in ('note-good.md', 'note-criterion-miss.md', 'note-broken-citation.md'):
            items = [ln for ln in (FIXTURES / note).read_text(encoding='utf-8').splitlines() if ln.startswith('- ')]
            self.assertTrue(items, note)
            for ln in items:
                self.assertRegex(ln, line, note)


    def test_result_location_line_format(self):
        """plan-approved-check reads `- Deliverable location: `<path>`` / `- Save path: `<path>`` to let the deliver write through."""
        general = (PROFILES / 'general.md').read_text(encoding='utf-8')
        research = (PROFILES / 'research.md').read_text(encoding='utf-8')
        self.assertIn('`- Deliverable location: `', general)
        self.assertIn('`- Save path: `', research)

    def test_argument_hint_matches_profiles_and_phases(self):
        text = SKILL.read_text(encoding='utf-8')
        m = re.search(r'^argument-hint: (.+)$', text, re.M)
        self.assertIsNotNone(m)
        hint = m.group(1).strip().strip('\'"')
        flags = set(re.findall(r'--([a-z]+)', hint))
        self.assertEqual(flags, {p.stem for p in PROFILES.glob('*.md')} | {'auto'})
        for phase in (p.stem for p in (REPO / 'l1-orchestration' / 'phases').glob('*.md')):
            self.assertIn(phase, hint)
        self.assertIn('continue', hint)
        self.assertIn('status [all]', hint)

    def test_arguments_table_names_every_flag(self):
        text = SKILL.read_text(encoding='utf-8')
        new_task = NEW_TASK.read_text(encoding='utf-8')
        args = text[text.index('## Arguments'):]
        flags = new_task[new_task.index('## Flags'):new_task.index('## Intake')]
        for p in PROFILES.glob('*.md'):
            self.assertIn(f'--{p.stem}', args)
            self.assertIn(f'--{p.stem}', flags)
        self.assertIn('"Flags" in `new-task.md`', args)
        self.assertIn('Let the Router pick (Recommended)', flags)
        self.assertIn('`Let the Router pick (Recommended)` / `Abort`', flags)
        self.assertIn('`Type the request in Other (Recommended)` / `Abort`', flags)
        intake = new_task[new_task.index('## Intake'):]
        self.assertIn('`Proceed as general (Recommended)` / `Abort`', intake)
        self.assertIn('the flag is ignored', intake)
        self.assertIn('keeps `--dev` as its first word', intake)

    def test_findings_popup_lives_in_plan_phase(self):
        """Plan Review findings are handled the same in every profile: the popup text is in phases/plan.md, not only dev.md."""
        plan = (REPO / 'l1-orchestration' / 'phases' / 'plan.md').read_text(encoding='utf-8')
        self.assertIn('`Apply all (Recommended)` / `Approve without applying` / `Pick myself`', plan)
        dev = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        self.assertNotIn('Apply all (Recommended)', dev)
        for name in ('dev', 'general', 'research'):
            row = next(l for l in (PROFILES / f'{name}.md').read_text(encoding='utf-8').splitlines() if l.startswith('| 2B Plan Review'))
            if name == 'dev':
                self.assertIn('Not skipped (except for a small task)', row)
            else:
                self.assertIn('`plan.md` step 2B', row)


    def test_scope_review_before_g1a(self):
        """scope-reviewer judges scope.md in the profiles with G1-A, before the Person-check and G1-A popups."""
        define = (REPO / 'l1-orchestration' / 'phases' / 'define.md').read_text(encoding='utf-8')
        section = define.split('## Scope Review')[1]
        self.assertIn('`my-agent:scope-reviewer`', section)
        self.assertIn('before the Person-check popups and the G1-A popup', section)
        self.assertIn('Not when the profile skips the interview and G1-A', section)
        self.assertIn('`Apply all (Recommended)` / `Confirm without applying` / `Pick myself`', section)
        self.assertIn('third `REVISE`', section)
        self.assertIn('do "Scope Review" below', define.split('4. **Confirm the scope:**')[1])
        for name in ('dev', 'research'):
            text = (PROFILES / f'{name}.md').read_text(encoding='utf-8')
            self.assertIn('`define.md` "Scope Review"', text, name)
            self.assertIn('| `my-agent:scope-reviewer` | 1B (before G1-A', text, name)
        self.assertIn('skip the Scope interview, Scope Review and G1-A', (PROFILES / 'dev.md').read_text(encoding='utf-8'))
        general = (PROFILES / 'general.md').read_text(encoding='utf-8')
        self.assertIn('`define.md` "Scope Review"', general)
        self.assertIn('| `my-agent:scope-reviewer` | 1B (before G1-A)', general)
        self.assertNotIn('no Scope Review', general)
        # the small-task exception is shared with dev (Q38)
        self.assertIn('| Small task exception |', general)
        self.assertIn('skip the Scope interview, Scope Review and G1-A', general)
        self.assertIn('`SKIPPED small task`', general)
        self.assertIn('2 times: G1-B, G3', general)

    def test_merge_copies_new_files_before_apply(self):
        """New files are copied before `git apply`, then the worktree is removed."""
        dev = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        row = next(l for l in dev.splitlines() if l.startswith('| 3B Merge'))
        a = row.index('ls-files --others --exclude-standard')
        b = row.index('git apply')
        c = row.index('git worktree remove --force')
        self.assertLess(a, b)
        self.assertLess(b, c)

    def test_merge_removes_worktree_after_compare(self):
        """Criterion 6: each moved file is compared with its worktree copy before the worktree is removed; a difference keeps it."""
        dev = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        row = next(l for l in dev.splitlines() if l.startswith('| 3B Merge'))
        cmp_ = row.index('compare each moved file with its worktree copy (`cmp`, one call each)')
        branch = row.index('`git -C <worktree> branch --show-current`')
        remove = row.index('`git worktree remove --force <worktree>`')
        delete = row.index('`git branch -D <branch>`')
        self.assertLess(cmp_, branch)
        self.assertLess(branch, remove)
        self.assertLess(remove, delete)
        self.assertNotIn('git worktree remove <worktree>', row)   # the plain command refuses an uncommitted diff
        # exception: a difference found by the compare keeps the worktree
        diff = row[delete:]
        for word in ('a difference: keep the worktree', 'name the files in one chat line', '"Open risks" row of G3', 'no popup'):
            self.assertIn(word, diff, word)

    def test_merge_keeps_worktree_when_removal_is_refused(self):
        """Criterion 6: a refused worktree removal gets one attempt, then the worktree and branch are kept."""
        dev = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        row = next(l for l in dev.splitlines() if l.startswith('| 3B Merge'))
        remove = row.index('`git worktree remove --force <worktree>`')
        delete = row.index('`git branch -D <branch>`')
        tail = row[delete:]
        self.assertIn('removal is refused', tail)
        for word in ('one attempt only per worktree', 'keep that worktree and its branch', 'no `git branch -D`',
                     'one chat line', '"Open risks" row of G3', 'Ask no popup', 'go on with the next worktree'):
            self.assertIn(word, tail, word)
        after = row[remove:]
        self.assertNotIn('git worktree unlock', after.replace('no `git worktree unlock`', ''))
        self.assertIn('no `git worktree unlock`', after)
        self.assertIn('kill', after)

    def test_merge_refusal_is_per_worktree(self):
        """Exception: several worktrees refuse removal; each is handled on its own."""
        dev = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        row = next(l for l in dev.splitlines() if l.startswith('| 3B Merge'))
        for word in ('the path of each kept worktree', 'Each worktree is handled on its own', 'the others are removed as usual'):
            self.assertIn(word, row, word)

    def test_no_remote_take_in_remote_session(self):
        """Criterion 7: a remote (cloud) session is offered no remote take."""
        retro = (REPO / 'l1-orchestration' / 'retro.md').read_text(encoding='utf-8')
        offer = next(l for l in retro.splitlines() if l.startswith('- **Offer'))
        for word in ('printenv CLAUDE_CODE_REMOTE', '`true`', 'offer no remote take',
                     '`Commit` / `Rework` / `Abort`', '`Rework: fix all open items (Recommended)` / `Commit` / `Rework` / `Abort`'):
            self.assertIn(word, offer, word)

    def test_remote_take_offer_unchanged_without_remote_flag(self):
        """Exception: the variable unset or another value (or another host) keeps the existing offer."""
        retro = (REPO / 'l1-orchestration' / 'retro.md').read_text(encoding='utf-8')
        offer = next(l for l in retro.splitlines() if l.startswith('- **Offer'))
        self.assertIn('unset or has any other value, the offer below applies', offer)
        self.assertIn('Commit and push', offer)

    def test_check_tags_in_scope_rules(self):
        """Every criterion line gets one check tag; four tag values are named."""
        tags = ('[check: command]', '[check: file]', '[check: URL]', '[check: person]')
        define = (REPO / 'l1-orchestration' / 'phases' / 'define.md').read_text(encoding='utf-8')
        for t in tags:
            self.assertIn(t, define)
        self.assertIn('one check tag', define)
        for name in ('dev', 'general', 'research'):
            row = next(l for l in (PROFILES / f'{name}.md').read_text(encoding='utf-8').splitlines() if l.startswith('| 1B Explore'))
            for t in tags:
                self.assertIn(t, row, name)
            self.assertIn('one check tag', row, name)
        plan = (REPO / 'l1-orchestration' / 'phases' / 'plan.md').read_text(encoding='utf-8')
        line = next(l for l in plan.splitlines() if '`## Completion criteria`' in l)
        self.assertIn('check tag', line)

    def test_person_check_popup(self):
        """One popup per [check: person] criterion; Scope change lines; G3 lists later ones."""
        phases = REPO / 'l1-orchestration' / 'phases'
        define = (phases / 'define.md').read_text(encoding='utf-8')
        self.assertIn('I check it before G3 and tell you', define)
        self.assertIn('[check: person]', define)
        self.assertIn('The question names the criterion number and text', define)
        self.assertNotIn('How criterion <n> is checked', define)   # the popup hook records the popup question
        accept = (phases / 'accept.md').read_text(encoding='utf-8')
        verify = accept[accept.index('## 4A Verify'):accept.index('## Back to Execute')]
        self.assertIn('Scope change: criterion <n> checked by the person', verify)
        self.assertIn('checked by the user later', verify)
        review = accept[accept.index('## 4B Review'):]
        devp = (REPO / 'l1-orchestration' / 'profiles' / 'dev.md').read_text(encoding='utf-8')
        dev = devp[devp.index('## G3 in the dev profile'):devp.index('## Agents used')]
        for sec in (review, dev):
            self.assertIn('checked by the user later', sec)

    def test_rerun_is_a_new_worker_call_never_a_resume(self):
        """Where units are handed out and sent back, a rerun is a new call, never a resume."""
        phases = REPO / 'l1-orchestration' / 'phases'
        build = (phases / 'build.md').read_text(encoding='utf-8')
        item = build.split('## 3A Execute')[1].split('## Workflow rules')[0]
        self.assertIn('new worker call, never a resume', item)
        self.assertIn('archive/<ts>-run<N>/verify.md', item)
        self.assertIn('failed criterion numbers', item)
        merge = build.split('## 3B Merge')[1]
        self.assertIn('new worker call', merge)
        accept = (phases / 'accept.md').read_text(encoding='utf-8')
        sec = accept.split('## Back to Execute')[1].split('\n## ')[0]
        self.assertIn('new worker call, never a resume', sec)
        self.assertIn('archive folder', sec)
        self.assertIn('failed criterion numbers', sec)

    def test_define_plan_gate_reports_and_prototype(self):
        phases = REPO / 'l1-orchestration' / 'phases'
        define = (phases / 'define.md').read_text(encoding='utf-8')
        plan = (phases / 'plan.md').read_text(encoding='utf-8')
        g1a = define.split('4. **Confirm the scope:**')[1]
        self.assertIn('Gate reports', g1a)
        self.assertNotIn('### Details', g1a)
        interview = define.split('3. **Scope interview:**')[1].split('4. **Confirm the scope:**')[0]
        self.assertIn('Question rules', interview)
        self.assertIn('screen behavior', interview)
        self.assertIn('Prototype before G1-A', interview)
        self.assertIn('Prototype: requested', define)
        self.assertIn('`## Prototype`', define)
        g1b = plan.split('## G1-B plan approval')[1].split('2. If `## Prototype`')[0]
        self.assertIn('Gate reports', g1b)
        self.assertNotIn('### Details', g1b)
        self.assertIn('remake it only if the mock-up changed', plan)
        step4 = plan.split('## 2B Plan Review')[1].split('## G1-B plan approval')[0]
        self.assertIn('L1 writes the `## Decisions` lines in `plan-review.md`; architect does not write that file', step4)
        self.assertGreaterEqual(plan.count('Tool choice'), 3)
        # prototype: opened locally by the plugin script, not published
        stale = ('publishes it', 'private artifact', 'artifact link', 'claude.ai')
        proto3 = define.split('**G1-A prototype:**')[1].split('4. **Confirm the scope:**')[0]
        item2 = plan.split('2. If `## Prototype`')[1].split('3. **Hosts:**')[0]
        for sec in (proto3, item2):
            self.assertIn('open-html.py', sec)
            self.assertIn('local path', sec)
            self.assertIn('skills/mock-up', sec)
            self.assertIn('capture.sh', sec)
            for phrase in stale:
                self.assertNotIn(phrase, sec)
        for word in ('templates/canvas.html', 'references', 'index.png'):
            self.assertIn(word, item2)
        self.assertNotIn('artifact-design', item2)
        self.assertIn('failed:', item2)
        self.assertNotIn('--data-dir', item2[item2.index('open-html.py'):item2.index('open-html.py') + 200])
        self.assertIn('l4-tools-guards/scripts/open-html.py', item2)
        self.assertNotIn('Check before anything leaves', item2)
        self.assertIn('Nothing is published', item2)
        # G1-A / G1-B chat reports open with Overview and Takeaway; the chat report ends with the pointer line before the popup
        self.assertIn('### Overview', g1a)
        self.assertIn('### Takeaway', g1a)
        self.assertIn('scope summary', g1a.split('### Takeaway')[1].split('###')[0] + g1a)
        self.assertIn('`Prototype` row', g1a)
        g1b_item1 = g1b
        self.assertIn('### Overview', g1b_item1)
        self.assertIn('### Takeaway', g1b_item1)
        self.assertIn('`Models` row', g1b_item1)
        self.assertIn('`Prototype` row', g1b_item1)
        item3 = plan.split('4. Order:')[1].split('5. **Approve:**')[0]
        self.assertIn('pointer line', g1a)
        for gate, sec in (('G1-A', g1a), ('G1-B', item3)):
            for word in ('pre-gate.py', 'Gate reports'):
                self.assertIn(word, sec)
            self.assertNotIn('--url', sec)
            self.assertNotIn('--pointer', sec)   # `pre-gate.py` runs the pointer call itself (criterion 1)
            self.assertNotIn('ask gate=%s' % gate, sec)   # and writes the `ask` line itself
            self.assertNotIn('answer gate=%s' % gate, sec)   # the popup hook writes the `answer` line

    def test_plan_lead_paragraph_required(self):
        plan = (REPO / 'l1-orchestration' / 'phases' / 'plan.md').read_text(encoding='utf-8')
        sec = plan.split('3. Sections `plan.md` must have')[1].split('4. If work units in the same parallel group')[0]
        for word in ('lead paragraph', '# Plan:', 'Profile:'):
            self.assertIn(word, sec)
        self.assertLess(sec.index('lead paragraph'), sec.index('## Scope summary'))
        arch = (REPO / 'l2-design-judge' / 'agents' / 'architect.md').read_text(encoding='utf-8')
        head = arch.split('## `plan.md` sections')[1].split('\n1. ')[0]
        for word in ('lead paragraph', 'plan summary'):
            self.assertIn(word, head)

    def test_scope_purpose_labels(self):
        for name in ('dev', 'research'):
            text = (REPO / 'l1-orchestration' / 'profiles' / ('%s.md' % name)).read_text(encoding='utf-8')
            self.assertIn('## Purpose and users', text)
            self.assertIn('Background:', text)
            self.assertIn('Purpose:', text)

    def test_plan_models_section_and_approval(self):
        phases = REPO / 'l1-orchestration' / 'phases'
        plan = (phases / 'plan.md').read_text(encoding='utf-8')
        step3 = plan.split('## 2A Plan')[1].split('## 2B Plan Review')[0]
        self.assertIn('agent-models.py', step3.split('2. Hand it')[1].split('3. Sections')[0])
        self.assertIn('`## Models`', step3.split('3. Sections')[1])
        step4 = plan.split('## 2B Plan Review')[1].split('## G1-B plan approval')[0]
        self.assertIn('agent-models.py', step4.split('3. Hand it')[1].split('4. Handle')[0])
        approve = plan.split('5. **Approve:**')[1].split('6. **Request changes:**')[0]
        self.assertIn('`## Models`', approve)
        self.assertIn('Request changes', approve)
        self.assertIn('refuses', approve)

    def test_build_preset_rule(self):
        build = (REPO / 'l1-orchestration' / 'phases' / 'build.md').read_text(encoding='utf-8')
        self.assertNotIn('never pass `effort`', build)
        self.assertNotIn('The model follows the definition file', build)
        item3 = build.split('3. Hand out')[1].split('4. When a result')[0]
        self.assertIn('show --plan', item3)
        self.assertIn('pass=', item3)
        self.assertIn('Models:', item3)
        self.assertIn('model: "opus"', item3)
        rules = build.split('## Workflow rules')[1].split('## 3B Merge')[0]
        self.assertIn('definition values', rules)

    def test_general_g1b_shows_the_scope_confirmed_at_g1a(self):
        g = (REPO / 'l1-orchestration' / 'profiles' / 'general.md').read_text(encoding='utf-8')
        row = [l for l in g.splitlines() if l.startswith('| G1-B')][0]
        self.assertIn('confirmed at G1-A, so do not ask again', row)


    def test_verify_and_review_scope(self):
        """L1 writes the changed-file map, the verifier gets it (and the previous verify.md on a rerun),
        the archive keeps it, and the reviewer gets verify.md instead of running the suites again."""
        phases = REPO / 'l1-orchestration' / 'phases'
        accept = (phases / 'accept.md').read_text(encoding='utf-8')
        self.assertIn('Verify and Review are never skipped', accept)
        verify = accept[accept.index('## 4A Verify'):accept.index('## Back to Execute')]
        self.assertIn('l4-tools-guards/scripts/changed-files.py" --task', verify)
        self.assertIn('--previous', verify)
        self.assertIn('the previous `verify.md` path', verify)
        self.assertIn('PASS (carried from Run <m>)', verify)
        self.assertIn('\n3. Hand it to `my-agent:verifier`. Pass:', verify)   # the handoff is its own item
        self.assertIn('When only Review is redone, without Verify, do both:', accept)
        self.assertIn('(on a rerun, a carried criterion is `- <n>. PASS (carried from Run <m>) <evidence>`, read as PASS)', verify)   # item 4 names the carried form
        back = accept.split('## Back to Execute')[1].split('\n## ')[0]
        self.assertIn('back-execute.py" --task "<absolute task folder>" --units', back)   # the script archives
        self.assertNotIn('cp -p', back)
        self.assertIn('archive.py" --task "<absolute task folder>" --name run<Run: value of verify.md> '
                      '--only verify.md review.md changed-files.md', accept[accept.index('## 4B Review'):])   # small fix
        review = accept[accept.index('## 4B Review'):]
        self.assertIn('the `changed-files.md` path', review)
        self.assertIn('Pass `verify.md` only in the sequential case', review)
        self.assertIn('instead of running the suites again', review)
        self.assertIn('the list of files L1 fixed', review)
        profiles = REPO / 'l1-orchestration' / 'profiles'
        dev = (profiles / 'dev.md').read_text(encoding='utf-8')
        self.assertIn('changed-file map', dev)
        self.assertIn('instead of running the suites again', dev)
        for name in ('general.md', 'research.md'):
            self.assertIn('changed-file map', (profiles / name).read_text(encoding='utf-8'), name)

class CoderNotesRulesTest(unittest.TestCase):
    """Execute rules for coder-notes.md: save, cut and pass."""

    def setUp(self):
        self.build = (REPO / 'l1-orchestration' / 'phases' / 'build.md').read_text(encoding='utf-8')

    def test_item4_saves_notes_with_label_and_cut_line(self):
        item4 = self.build.split('4. When a result')[1].split('5. If a worker')[0]
        for text in ('coder-notes.md', 'Notes for later units:', '## rev<current rev> u<n> <name>',
                     '(cut: <k> more lines not saved)', 'first 10', 'without blank lines', '`PARTIAL <reason>`'):
            self.assertIn(text, item4, text)

    def test_item3_passes_notes_file_to_later_coder_calls_only(self):
        item3 = self.build.split('3. Hand out')[1].split('4. When a result')[0]
        for text in ('coder-notes.md', 'later parallel groups', 'retry of a stopped unit', '3B Merge', 'Back to Execute',
                     "each other's notes", 'Only coder calls get it', 'scope-reviewer', 'verifier',
                     'nothing is passed or created'):
            self.assertIn(text, item3, text)

    def test_other_units_results_rule_is_reworded(self):
        self.assertNotIn("Do not pass other units' results", self.build)
        item3 = self.build.split('3. Hand out')[1].split('4. When a result')[0]
        self.assertIn('only through the notes file', item3)

    def test_merge_rerun_passes_notes_file(self):
        merge = self.build.split('## 3B Merge')[1]
        self.assertIn('notes file path', merge)

    def test_workflow_return_value_holds_notes_part(self):
        rules = self.build.split('## Workflow rules')[1].split('## 3B Merge')[0]
        self.assertIn('notes part', rules)
        self.assertIn('Notes for later units:', rules)
        self.assertIn('definition values', rules)

    def test_only_coder_names_the_notes_file(self):
        for path in sorted((REPO / 'l2-design-judge' / 'agents').glob('*.md')):
            self.assertNotIn('coder-notes.md', path.read_text(encoding='utf-8'), path.name)
        for name in ('explorer.md', 'researcher.md', 'writer.md'):
            self.assertNotIn('coder-notes.md', (REPO / 'l3-workers' / 'agents' / name).read_text(encoding='utf-8'), name)
        self.assertIn('coder-notes.md', (REPO / 'l3-workers' / 'agents' / 'coder.md').read_text(encoding='utf-8'))


class EnvironmentAndUpstreamRulesTest(unittest.TestCase):
    """Environment check before the gates (Q36) and the upstream check in 3B Merge (Q37)."""

    def read(self, *parts):
        return REPO.joinpath(*parts).read_text(encoding='utf-8')

    def test_explorer_runs_check_commands_once(self):
        explorer = self.read('l3-workers', 'agents', 'explorer.md')
        self.assertIn('→ pass (<n> s) | fail: <failing tests> (<n> s) | cannot run: <reason>', explorer)
        self.assertIn('Run each check command once', explorer)
        self.assertIn('install nothing', explorer)

    def test_scope_interview_asks_about_environment_lines(self):
        define = self.read('l1-orchestration', 'phases', 'define.md')
        for phrase in ('**Environment:**', '`I fix the environment first (Recommended)` / `Judge without this command`',
                       '`Failures from before this task do not count (Recommended)` / `Fix them in this task`',
                       '`- Environment: <command> — '):
            self.assertIn(phrase, define)
        verifier = self.read('l2-design-judge', 'agents', 'verifier.md')
        for phrase in ('`- Environment:` lines', 'not run (scope: Environment)', '`replaced by`'):
            self.assertIn(phrase, verifier)

    def test_hosts_are_checked_before_g1b(self):
        self.assertIn('`- Needs host: <host name>`', self.read('l2-design-judge', 'agents', 'architect.md'))
        plan = self.read('l1-orchestration', 'phases', 'plan.md')
        self.assertIn('3. **Hosts:** for each `- Needs host: <name>` line', plan)
        self.assertIn('`I allow the hosts first (Recommended)` / `Plan change` / `Go on as is`', plan)
        self.assertLess(plan.index('**Hosts:**'), plan.index('Popup: `Approve (Recommended)`'))
        self.assertIn('`Plan change` is the same as item 6, Request changes', plan)
        self.assertIn('6. **Request changes:**', plan)

    def test_dev_merge_checks_upstream_before_verify(self):
        dev = self.read('l1-orchestration', 'profiles', 'dev.md')
        for phrase in ('## Upstream check (3B Merge)', 'git rev-list --count HEAD..<ref>', 'git merge --autostash <ref>',
                       '`Bring them in now (Recommended)` / `Go on without them`', '`git merge --abort`',
                       'merge unit=upstream'):
            self.assertIn(phrase, dev)
        self.assertIn('do "Upstream check" below, then run the check script', dev)
        self.assertIn('"Upstream check" comes before the check script',
                      self.read('l1-orchestration', 'phases', 'build.md'))
        for name in ('general.md', 'research.md'):
            self.assertNotIn('Upstream check', self.read('l1-orchestration', 'profiles', name))


class SessionFolderCheck(unittest.TestCase):
    """L1 checks the session's folder before a main-tree hand-out; the person answers, also under delegation."""

    def test_build_names_the_check_and_the_popup(self):
        build = (REPO / 'l1-orchestration' / 'phases' / 'build.md').read_text(encoding='utf-8')
        line = next(l for l in build.splitlines() if l.lstrip().startswith('- Session folder check'))
        self.assertNotIn('isolation', line)
        for part in ('`git rev-parse --show-toplevel`', 'before every hand-out and at the start of 3B Merge',
                     'also under delegated approval', '`I moved the session back (Recommended)` / `Abort`',
                     '`/cd <task location>`', '`/my-agent continue`', 'run the check again'):
            self.assertIn(part, line)

    def test_build_adds_the_cd_rule_before_the_first_group(self):
        build = (REPO / 'l1-orchestration' / 'phases' / 'build.md').read_text(encoding='utf-8')
        lines = build.splitlines()
        i = next(k for k, l in enumerate(lines) if 'l4-tools-guards/scripts/cd-guard.py" --location "<task location>"' in l)
        self.assertIn('--task "<absolute task folder>"', lines[i])
        self.assertIn('`.claude/settings.local.json`', lines[i])
        self.assertIn('`added`, `taken over` or `not added` (or `present`)', lines[i])
        self.assertIn('info/exclude', lines[i - 1])
        self.assertLess(i, next(k for k, l in enumerate(lines) if l.startswith('3. Hand out the work units')))
        self.assertTrue((REPO / 'l4-tools-guards' / 'scripts' / 'cd-guard.py').is_file())

    def test_cd_rule_added_only_in_the_dev_build_step(self):
        # a dev task that ends before its build step, and a task of another profile, neither adds nor takes over
        l1 = REPO / 'l1-orchestration'
        add = 'cd-guard.py" --location'   # the removal calls put `--remove` before `--location`
        hits = [(p.relative_to(l1).as_posix(), line) for p in sorted(l1.rglob('*.md'))
                for line in p.read_text(encoding='utf-8').splitlines() for _ in range(line.count(add))]
        self.assertEqual([name for name, _ in hits], ['phases/build.md'])
        lines = (l1 / 'phases' / 'build.md').read_text(encoding='utf-8').splitlines()
        i = lines.index(hits[0][1])
        head = max(k for k in range(i) if re.match(r'\d+\. ', lines[k]))
        self.assertLess(next(k for k, l in enumerate(lines) if l == '## 3A Execute'), head)
        self.assertTrue(lines[head].startswith('2. In the dev profile, '), lines[head])
        self.assertNotIn(add, SKILL.read_text(encoding='utf-8'))

    def test_cd_rule_removed_before_active_is_deleted(self):
        # criterion 4: every path that deletes `.active` removes the `Cd(...)` rule first, in the same item
        l1 = REPO / 'l1-orchestration'
        accept = (l1 / 'phases' / 'accept.md').read_text(encoding='utf-8')
        dev = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        changes = (l1 / 'changes.md').read_text(encoding='utf-8')
        resume = (l1 / 'resume.md').read_text(encoding='utf-8')
        items = {
            'accept': (next(l for l in accept.splitlines() if 'do its "Retrospective"' in l), 'delete `.active`'),
            'dev': (next(l for l in dev.splitlines() if 'do its "Retrospective"' in l), 'delete `.active`'),
            'abort': (next(l for l in changes[changes.index('## Abort'):].splitlines() if l.startswith('3. ')), 'Delete `.active`'),
            'continue': (next(l for l in resume[resume.index('## continue'):].splitlines() if l.startswith('1. ')), 'delete `.active`'),
        }
        # 2026-11-27: `worktree.py cleanup` runs `cd-guard.py --remove` itself, so it replaces the direct call on every path
        remove = 'worktree.py" cleanup --location "<task location>" --task "<absolute task folder>"'
        for name, (item, deletion) in items.items():
            self.assertIn(remove, item, name)
            self.assertNotIn('cd-guard.py" --remove', item, name)
            self.assertIn(deletion, item, name)
            self.assertLess(item.index(remove), item.index(deletion), name)

    def test_task_branch_cleanup_comes_after_the_active_deletion(self):
        # Q49, criterion 10: `.active` lives inside a task worktree, so the branch cleanup is last, on both paths that end a dev task
        l1 = REPO / 'l1-orchestration'
        dev = (PROFILES / 'dev.md').read_text(encoding='utf-8')
        resume = (l1 / 'resume.md').read_text(encoding='utf-8')
        items = {
            'dev': next(l for l in dev.splitlines() if 'do its "Retrospective"' in l),
            'continue': next(l for l in resume[resume.index('## continue'):].splitlines() if l.startswith('1. ')),
        }
        for name, item in items.items():
            self.assertIn('retro.md "Task branch"', item, name)
            self.assertLess(item.index('delete `.active`'), item.index('retro.md "Task branch"'), name)
        retro = (l1 / 'retro.md').read_text(encoding='utf-8')
        self.assertIn('task-branch.py" cleanup', retro[retro.index('### Task branch'):])


class UnitCopiesProfilesTest(unittest.TestCase):
    """2026-11-27: coder units of a parallel group run in per-unit copies in every profile (`unit-copies.md`)."""

    def read(self, *parts):
        return (REPO / 'l1-orchestration').joinpath(*parts).read_text(encoding='utf-8')

    def row(self, profile, name):
        return next(l for l in self.read('profiles', f'{profile}.md').splitlines() if l.startswith(f'| {name}'))

    def test_dev_3a_and_3b_rows_point_to_build_and_unit_copies(self):
        """Criterion 3."""
        a, b = self.row('dev', '3A Execute'), self.row('dev', '3B Merge')
        for row in (a, b):
            self.assertIn('`build.md`', row)
            self.assertIn('`unit-copies.md`', row)
        self.assertIn('base point', a)
        self.assertIn('uncommitted changes', a)
        self.assertIn('"Merge"', b)
        for profile in ('dev', 'general', 'research'):
            self.assertNotIn('isolation: "worktree"', self.read('profiles', f'{profile}.md'))

    def test_dev_3b_keeps_the_harness_worktree_steps(self):
        """Criterion 13: a leftover `agent-<id>` worktree is moved by the old steps, under a lead that names it."""
        row = self.row('dev', '3B Merge')
        self.assertIn('leftover harness `agent-<id>` worktree', row)
        self.assertIn('resume.md', row)
        for part in ('ls-files --others --exclude-standard', 'diff --binary HEAD --output=', 'git apply', '`cmp`',
                     '`git worktree remove --force <worktree>`', '`git branch -D <branch>`', 'one attempt only per worktree',
                     'no `git worktree unlock`', '`cp -p`'):
            self.assertIn(part, row, part)
        self.assertLess(row.index('leftover harness'), row.index('ls-files --others'))

    def test_general_3a_allows_copies_and_3b_merges_them_first(self):
        """Criterion 3."""
        a, b = self.row('general', '3A Execute'), self.row('general', '3B Merge')
        self.assertNotIn('parallel group of its own', a)
        self.assertNotIn('one after another', a)
        for part in ('run at the same time, each in its own copy', '`build.md` step 3A item 3', '`unit-copies.md`',
                     'does not commit'):
            self.assertIn(part, a, part)
        self.assertIn('Coder copy results are merged first (`unit-copies.md` "Merge"), then the check script runs in the main tree', b)
        self.assertNotIn("units' check commands run in the main tree", b)

    def test_cd_guard_bullet_names_every_folder_under_worktrees(self):
        """Criteria 15 and 16."""
        build = self.read('phases', 'build.md')
        line = next(l for l in build.splitlines() if 'l4-tools-guards/scripts/cd-guard.py" --location' in l)
        self.assertIn('into any folder under `.claude/worktrees/`', line)
        self.assertNotIn('a coder worktree', line)
        upstream = self.read('profiles', 'dev.md').split('## Upstream check (3B Merge)')[1].split('\n\n')[1]
        self.assertNotIn('after the worktree results are moved', upstream)
        self.assertIn('copy groups in 3A', upstream)
        self.assertIn('before the check script', upstream)

    def test_copy_coder_notes_go_to_the_main_tree(self):
        """Criterion 3."""
        build = self.read('phases', 'build.md')
        self.assertIn("A copy coder's notes go to the main tree's task folder", build)
        self.assertNotIn("A worktree coder's notes", build)
        self.assertIn('This holds for every coder call of the task', build)   # one rule for every profile, in item 4


class AcceptLightPathTest(unittest.TestCase):
    """A G3 Rework with only NITPICK lines takes the NITPICK-only path (no judge); a documents-only SHOULD-FIX fix keeps the light path."""

    def item7(self):
        accept = (REPO / 'l1-orchestration' / 'phases' / 'accept.md').read_text(encoding='utf-8')
        return accept[accept.index('7. **Rework:**'):accept.index('8. **Abort:**')]

    def test_light_path_text(self):
        item = self.item7()
        # design changed (NITPICK-only path): the NITPICK round no longer reruns Review or archives
        for word in ('NITPICK-only path', 'light path', 'NITPICK', '`fix` line', '## Applied after review',
                     'counts as one G3 Rework round', 'the check script'):
            self.assertIn(word, item, word)
        self.assertIn('No archive, no Verify, no Review, no Back to Execute', item)
        self.assertNotIn('archive.py', item)

    def test_documents_only_case_and_other_cases(self):
        item = self.item7()   # exception: a picked SHOULD-FIX that touches another file, or a larger fix
        self.assertNotIn('Take the light path in two cases', item)
        self.assertIn("A picked SHOULD-FIX (alone or mixed with NITPICKs) takes item 3's documents-only route (light path) when every picked item is fixed by a documents-only small fix, else \"Back to Execute\"", item)
        self.assertNotIn('An open SHOULD-FIX or a larger fix', item)
        # the NITPICK-only path wins also on a documents-only NITPICK fix
        self.assertIn('wins also when every changed file is a document', item)
        self.assertLess(item.index('NITPICK-only path'), item.index('documents-only route'))

    def test_new_blocker_in_the_rerun_takes_blocker_handling(self):
        item = self.item7()   # exception: a new BLOCKER in the Review rerun
        self.assertIn('a new BLOCKER in the Review rerun', item)   # kept by the NITPICK-only design
        self.assertIn('item 3', item)


class AcceptReviewReworkInputTest(unittest.TestCase):
    """The Accept phase hands the review and the G3 Rework input to the map step."""

    def test_accept_passes_the_review_and_rework_input(self):
        """2026-11-24: the map step gets --previous and --review on every rerun and the G3 Rework input."""
        accept = (REPO / 'l1-orchestration' / 'phases' / 'accept.md').read_text(encoding='utf-8')
        verify = accept[accept.index('## 4A Verify'):accept.index('## Back to Execute')]
        for token in ('--previous', '--review', '--rework-criterion "<n>: <shortfall>"',
                      '--rework-finding "<path>:<line>"', 'Verify FAIL', 'Review BLOCKER', 'G3 `Rework`', 'exit 2'):
            self.assertIn(token, verify, token)
        self.assertIn('the picked SHOULD-FIX locations', accept)
        self.assertIn('When only Review is redone, without Verify, do both:', accept)
        self.assertLess(len(accept), 15000)


class CheckScriptRowsTest(unittest.TestCase):
    """2026-11-27 (plugin 0.37.0, Q47): the 3B rows run the check script; 4A reuses its record and 4B starts with 4A."""

    def row(self, profile, name):
        text = (REPO / 'l1-orchestration' / 'profiles' / f'{profile}.md').read_text(encoding='utf-8')
        return next(l for l in text.splitlines() if l.startswith(f'| {name}'))

    def test_3b_rows_run_the_check_script(self):
        """Criterion 2."""
        dev, general = self.row('dev', '3B Merge'), self.row('general', '3B Merge')
        self.assertIn('check script (`build.md` 3B item 5)', dev)
        self.assertNotIn('run the check commands (tests, lint) from `explore.md`', dev)
        self.assertIn('check script runs in the main tree when the plan has a coder unit (`build.md` 3B item 5)', general)
        self.assertNotIn("units' check commands run", general)

    def test_4a_and_4b_rows_name_the_record_and_the_parallel_start(self):
        """Criteria 2 and 7."""
        for profile in ('dev', 'general'):
            a, b = self.row(profile, '4A Verify'), self.row(profile, '4B Review')
            self.assertIn('`checks.md`', a, profile)
            self.assertIn('reuses the current check record', a, profile)
            self.assertNotIn('alone runs the tests', a, profile)
            self.assertIn('`checks.md`', b, profile)
            self.assertIn('together with the verifier (`accept.md`)', b, profile)
        self.assertIn('otherwise runs the command itself', self.row('general', '4A Verify'))
        research = (REPO / 'l1-orchestration' / 'profiles' / 'research.md').read_text(encoding='utf-8')
        self.assertNotIn('checks.md', research)

    def test_rows_name_the_docs_only_round_and_the_light_judgment(self):
        """Q48 criteria 4 and 6: 3B names the narrowing, 4A the light judgment, 4B the narrowed lines."""
        self.assertIn('in a docs-only round only the unittest files selected for the changed documents', self.row('dev', '3B Merge'))
        for profile in ('dev', 'general'):
            a, b = self.row(profile, '4A Verify'), self.row(profile, '4B Review')
            self.assertIn('docs-only round', a, profile)
            self.assertIn('the unittest files selected for the changed documents', a, profile)
            self.assertIn('Q48', a, profile)
            self.assertIn('narrowed', b, profile)
        self.assertIn('judges the touched and failed criteria without running anything for the carried ones', self.row('dev', '4A Verify'))
        self.assertIn('runs nothing for the carried criteria', self.row('general', '4A Verify'))


if __name__ == '__main__':
    unittest.main()
