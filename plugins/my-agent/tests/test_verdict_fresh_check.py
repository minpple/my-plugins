"""verdict-fresh-check.py: commit / deliver only on fresh ALL PASS + BLOCKER 0 (docs/specs/my-agent/gates-g3.md; P11)."""
import hashlib
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from helpers import CLAUDE_HOOK_ENV, clean_task_env, make_task, records, rel, run_hook

TASK = '261025-probe-task'


class VerdictFreshCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.L = self.root / 'proj'
        self.L.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.L)], check=True)
        self.T = make_task(self.L, task=TASK, git=False)
        (self.L / 'src').mkdir()
        self.t0 = time.time() - 1000
        self.env = dict(CLAUDE_HOOK_ENV, MA_DATA_DIR=str(self.root / 'agent-tasks'))

    def tearDown(self):
        self.tmp.cleanup()

    def file(self, path, text, at):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        os.utime(path, (self.t0 + at, self.t0 + at))

    def verdicts(self, verify_at=10, review_at=10, verify='Verdict: ALL PASS\nRun: 1\n', review='BLOCKER 0\n'):
        self.file(self.T / 'verify.md', verify, verify_at)
        self.file(self.T / 'review.md', review, review_at)

    def bash(self, command, cwd=None, **extra):
        payload = dict({'hook_event_name': 'PreToolUse', 'tool_name': 'Bash', 'tool_input': {'command': command},
                        'session_id': 's-test'}, **extra)
        return run_hook('verdict-fresh-check.py', None, payload, cwd or self.L, env=self.env)

    def assertDenied(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)['hookSpecificOutput']
        self.assertEqual((out['hookEventName'], out['permissionDecision']), ('PreToolUse', 'deny'))
        self.assertIn('G3', out['permissionDecisionReason'])

    PREFIX = 'my-agent verdict gate: '
    TAIL = '; allow the commit only if it is your own change, not the task\'s'

    def assertAsked(self, r, reason=None):
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)['hookSpecificOutput']
        self.assertEqual((out['hookEventName'], out['permissionDecision']), ('PreToolUse', 'ask'))
        if reason is not None:
            self.assertEqual(out['permissionDecisionReason'], reason)
        return out['permissionDecisionReason']

    def assertPassed(self, r):
        self.assertEqual((r.returncode, r.stdout), (0, ''), r.stderr)

    def test_not_applicable_is_silent(self):
        self.assertPassed(self.bash('git status && git diff'))
        (records(self.L) / '.active').unlink()
        self.assertPassed(self.bash('git commit -m x'))

    def test_other_session_and_subagent_pass(self):
        self.file(self.L / 'src/a.py', 'x', 0)
        self.assertAsked(self.bash('git commit -m x'))
        self.assertPassed(self.bash('git commit -m x', session_id='s-other'))
        self.assertPassed(self.bash('git commit -m x', agent_id='ag1'))

    def test_commit_without_verdicts_asks(self):
        self.file(self.L / 'src/a.py', 'x', 0)
        self.assertAsked(self.bash('git add -A && git commit -m "feat: x"'),
                         self.PREFIX + 'verify.md does not start with Verdict: ALL PASS' + self.TAIL)

    def test_commit_with_fresh_verdicts_passes(self):
        self.file(self.L / 'src/a.py', 'x', 0)
        self.verdicts()
        self.assertPassed(self.bash('git commit -m "feat: x (criteria 1, 2)"'))

    def test_commit_with_carried_rows_passes(self):
        """A rerun's verify.md with carried PASS lines is a fresh ALL PASS for the hook."""
        self.file(self.L / 'src/a.py', 'x', 0)
        self.verdicts(verify='Verdict: ALL PASS\nRun: 2\n- 1. PASS (carried from Run 1) a.py:1 ok\n- 2. PASS b.py:2 ok\n')
        self.assertPassed(self.bash('git commit -m "feat: x (criteria 1, 2)"'))

    def test_wrong_verdict_word_asks(self):
        self.file(self.L / 'src/a.py', 'x', 0)
        self.verdicts(verify='Verdict: FAIL\n')
        self.assertAsked(self.bash('git commit -m x'), self.PREFIX + 'verify.md does not start with Verdict: ALL PASS' + self.TAIL)
        self.verdicts(review='BLOCKER 1\n')
        self.assertAsked(self.bash('git commit -m x'), self.PREFIX + 'review.md does not start with BLOCKER 0' + self.TAIL)

    def test_change_after_verify_asks(self):
        self.verdicts()
        self.file(self.L / 'src/a.py', 'x', 20)
        self.assertAsked(self.bash('git commit -m x'), self.PREFIX + 'review.md is older than src/a.py' + self.TAIL)

    def test_verify_older_names_verify(self):
        self.file(self.L / 'src/a.py', 'x', 20)
        self.verdicts(verify_at=10, review_at=30)
        self.assertAsked(self.bash('git commit -m x'), self.PREFIX + 'verify.md is older than src/a.py' + self.TAIL)

    def records_step(self, written, before=None, sha=None):
        """The files of the records step: `written` {rel: text now}, `before` {rel: (old text, mtime offset)} of the
        snapshot; `sha` {rel: text} overrides the text the step file hashes."""
        before = before or {}
        snap = {'dirs': ['docs/decisions'], 'files': {r: {'text': t, 'mtime': self.t0 + at} for r, (t, at) in before.items()}}
        (self.T / 'records-before.json').write_text(json.dumps(snap), encoding='utf-8')
        hashed = {r: hashlib.sha256((sha or {}).get(r, t).encode('utf-8')).hexdigest() for r, t in written.items()}
        (self.T / 'records-step.json').write_text(json.dumps({'files': hashed}), encoding='utf-8')

    def test_step_files_do_not_count(self):
        """A new record listed in the step file with an unchanged hash does not block the commit (criterion 7)."""
        self.file(self.L / 'src/a.py', 'x', 0)
        self.verdicts()
        text = '# x\n'
        self.file(self.L / 'docs/decisions/api/2026-12-03-x.md', text, 30)
        self.records_step({'docs/decisions/api/2026-12-03-x.md': text})
        self.assertPassed(self.bash('git commit -m x'))
        self.file(self.L / 'docs/other.md', 'x', 30)
        self.assertAsked(self.bash('git commit -m x'), self.PREFIX + 'review.md is older than docs/other.md' + self.TAIL)

    def test_status_line_change_counts_with_its_before_time(self):
        """An old record whose status line the step set counts with its mtime from the snapshot (criterion 7)."""
        rel = 'docs/decisions/api/2026-12-01-a.md'
        self.file(self.L / 'src/a.py', 'x', 0)
        self.verdicts()
        self.file(self.L / rel, '# a\n- Status: superseded (→ 2026-12-03-x.md)\n', 30)
        self.records_step({rel: '# a\n- Status: superseded (→ 2026-12-03-x.md)\n'}, before={rel: ('# a\n- Status: accepted\n', 5)})
        self.assertPassed(self.bash('git commit -m x'))

    def test_coder_record_after_the_verdicts_counts(self):
        """A record a coder changed after the verdicts counts, also after the step changed its status line (criterion 7)."""
        rel = 'docs/decisions/api/2026-12-01-a.md'
        self.file(self.L / 'src/a.py', 'x', 0)
        self.verdicts()
        self.file(self.L / rel, '# a\n- Status: superseded (→ 2026-12-03-x.md)\n', 40)
        self.records_step({rel: '# a\n- Status: superseded (→ 2026-12-03-x.md)\n'}, before={rel: ('# a\n- Status: accepted\n', 20)})
        self.assertAsked(self.bash('git commit -m x'), self.PREFIX + f'review.md is older than {rel}' + self.TAIL)

    def test_step_file_edited_afterwards_counts(self):
        """A hash that no longer matches counts as a change (criterion 7)."""
        rel = 'docs/decisions/api/2026-12-03-x.md'
        self.file(self.L / 'src/a.py', 'x', 0)
        self.verdicts()
        self.file(self.L / rel, '# x\nedited later\n', 30)
        self.records_step({rel: '# x\n'})
        self.assertAsked(self.bash('git commit -m x'), self.PREFIX + f'review.md is older than {rel}' + self.TAIL)

    def test_old_blueprint_folder_is_an_ordinary_change(self):
        """`docs/blueprint/` has no exemption any more."""
        self.file(self.L / 'src/a.py', 'x', 0)
        self.verdicts()
        self.file(self.L / 'docs/blueprint/features.md', '# Features\n', 30)
        self.assertAsked(self.bash('git commit -m x'),
                         self.PREFIX + 'review.md is older than docs/blueprint/features.md' + self.TAIL)

    def test_task_folder_changes_do_not_count_for_commit(self):
        self.file(self.L / 'src/a.py', 'x', 0)
        self.verdicts()
        self.file(self.T / 'run-log.md', 'later', 30)
        self.assertPassed(self.bash('git commit -m x'))

    def test_applied_after_review_exception(self):
        self.file(self.L / 'src/a.py', 'x', 20)
        self.verdicts(verify_at=10, review_at=30, review='BLOCKER 0\n\n## Applied after review\n\n- a.py: rename\n')
        self.assertPassed(self.bash('git commit -m x'))
        self.verdicts(verify_at=10, review_at=30)
        self.assertAsked(self.bash('git commit -m x'))

    def test_light_path_nitpick_fix_allowed(self):
        """Criterion 5: after an L1 NITPICK fix only Review reruns; its `## Applied after review` lets the commit through."""
        self.file(self.L / 'src/a.py', 'x', 0)
        self.file(self.T / 'verify.md', 'Verdict: ALL PASS\nRun: 1\n', 10)
        self.file(self.L / 'src/a.py', 'nitpick fixed', 20)
        self.file(self.T / 'review.md', 'BLOCKER 0\n\n## Applied after review\n\n- rename a (src/a.py)\n', 30)
        self.assertPassed(self.bash('git commit -m x'))

    def reviewer_start(self, at):
        stamp = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.t0 + at))
        self.file(self.T / 'run-log.md', f'{stamp} start: agent=my-agent:reviewer id=r1\n', 0)

    def applied_round(self, findings, applied, change_at=20):
        """A change at `change_at` after Verify (10); review.md (30) carries `findings` and one Applied line."""
        self.file(self.L / 'src/a.py', 'fixed', change_at)
        self.verdicts(verify_at=10, review_at=30,
                      review=f'BLOCKER 0\n\n## Findings\n{findings}\n\n## Applied after review\n\n- {applied}\n')

    def test_nitpick_only_applied_section_lets_commit_through(self):
        """Case (a): NITPICK fixed after the verdicts, no reviewer call after the change."""
        self.applied_round('- NITPICK src/a.py:3 small', 'shortened it (src/a.py:3)')
        self.assertPassed(self.bash('git commit -m x'))

    def test_applied_line_on_should_fix_without_rerun_asks(self):
        """Case (b)."""
        self.applied_round('- SHOULD-FIX src/a.py:3 cap', 'fixed the cap (src/a.py:3)')
        reason = self.assertAsked(self.bash('git commit -m x'))
        self.assertIn('"- fixed the cap (src/a.py:3)"', reason)
        self.assertIn('SHOULD-FIX src/a.py:3', reason)

    def test_applied_line_on_should_fix_without_rerun_denies_deliver(self):
        self.file(self.T / 'work' / 'note.md', 'n', 20)
        self.verdicts(verify_at=10, review_at=30,
                      review='BLOCKER 0\n\n## Findings\n- SHOULD-FIX work/note.md:3 cap\n\n'
                             '## Applied after review\n\n- fixed the cap (work/note.md:3)\n')
        r = self.bash(f'cp -p {rel()}/{TASK}/work/note.md ~/notes/')
        self.assertDenied(r)
        reason = json.loads(r.stdout)['hookSpecificOutput']['permissionDecisionReason']
        self.assertIn('fixed the cap (work/note.md:3)', reason)
        self.assertIn('SHOULD-FIX work/note.md:3', reason)

    def test_review_only_rerun_with_applied_section_passes(self):
        """Case (c): a reviewer call after the change, the new review.md lists the fix."""
        self.reviewer_start(25)
        self.applied_round('- SHOULD-FIX src/a.py:3 cap', 'fixed the cap (src/a.py:3)')
        self.assertPassed(self.bash('git commit -m x'))

    def reviewer_line(self, at, line):
        stamp = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.t0 + at))
        self.file(self.T / 'run-log.md', f'{stamp} {line}\n', 0)

    def test_inline_reviewer_line_after_change_passes(self):
        self.reviewer_line(25, 'inline: agent=my-agent:reviewer')
        self.applied_round('- SHOULD-FIX src/a.py:3 cap', 'fixed the cap (src/a.py:3)')
        self.assertPassed(self.bash('git commit -m x'))

    def test_host_named_reviewer_call_after_change_passes(self):
        self.reviewer_line(25, 'call: agent=my-agent-reviewer')
        self.applied_round('- SHOULD-FIX src/a.py:3 cap', 'fixed the cap (src/a.py:3)')
        self.assertPassed(self.bash('git commit -m x'))

    def test_other_agent_line_after_change_does_not_skip(self):
        self.reviewer_line(25, 'call: agent=my-agent:verifier')
        self.applied_round('- SHOULD-FIX src/a.py:3 cap', 'fixed the cap (src/a.py:3)')
        self.assertAsked(self.bash('git commit -m x'))

    def test_ask_and_deny_quote_the_applied_line_alike(self):
        """One fixture, run as a commit (ask) and as a deliver (deny): both quote the same Applied line and finding."""
        self.file(self.T / 'work' / 'note.md', 'n', 20)
        self.applied_round('- SHOULD-FIX src/a.py:3 cap', 'fixed the cap (src/a.py:3)')
        asked = self.assertAsked(self.bash('git commit -m x'))
        r = self.bash(f'cp -p {rel()}/{TASK}/work/note.md ~/notes/')
        self.assertDenied(r)
        denied = json.loads(r.stdout)['hookSpecificOutput']['permissionDecisionReason']
        for reason in (asked, denied):
            self.assertIn('"- fixed the cap (src/a.py:3)"', reason)
            self.assertIn('SHOULD-FIX src/a.py:3', reason)

    def test_file_only_applied_line_with_unpicked_should_fix_asks(self):
        """Case (d): a file-only line matches every finding of that file."""
        self.applied_round('- SHOULD-FIX src/a.py:40 other\n- NITPICK src/a.py:3 small', 'tidied wording (src/a.py)')
        self.assertIn('SHOULD-FIX src/a.py:40', self.assertAsked(self.bash('git commit -m x')))

    def test_old_applied_line_on_should_fix_then_nitpick_round_asks(self):
        """Case (e): a reviewer call from before the change does not skip the check."""
        self.reviewer_start(5)
        self.file(self.L / 'src/a.py', 'fixed', 20)
        self.verdicts(verify_at=10, review_at=30,
                      review='BLOCKER 0\n\n## Findings\n- SHOULD-FIX src/a.py:40 cap (carried)\n- NITPICK src/a.py:3 small\n\n'
                             '## Applied after review\n\n- capped the loop (src/a.py:40)\n- shortened it (src/a.py:3)\n')
        self.assertIn('"- capped the loop (src/a.py:40)"', self.assertAsked(self.bash('git commit -m x')))

    def test_path_line_applied_on_nitpick_ignores_should_fix_on_other_line(self):
        self.applied_round('- SHOULD-FIX src/a.py:40 other\n- NITPICK src/a.py:12 small', 'shortened it (src/a.py:12)')
        self.assertPassed(self.bash('git commit -m x'))

    def test_deliver_copy_checked(self):
        self.file(self.T / 'work' / 'note.md', 'n', 0)
        self.assertDenied(self.bash(f'cp -p {rel()}/{TASK}/work/note.md ~/notes/'))
        self.verdicts()
        self.assertPassed(self.bash(f'cp -p {rel()}/{TASK}/work/note.md ~/notes/'))
        self.file(self.T / 'work' / 'note.md', 'edited', 20)
        self.assertDenied(self.bash(f'cp -p {rel()}/{TASK}/work/note.md ~/notes/'))

    def test_copy_inside_work_ignored(self):
        self.assertPassed(self.bash(f'cp {rel()}/{TASK}/work/a.md {rel()}/{TASK}/work/b.md'))
        self.assertPassed(self.bash('cp src/a.py src/b.py'))

    def tool(self, name, tool_input):
        payload = {'hook_event_name': 'PreToolUse', 'tool_name': name, 'tool_input': tool_input, 'session_id': 's-test'}
        return run_hook('verdict-fresh-check.py', None, payload, self.L, env=self.env)

    def test_deliver_into_deliverable_checked(self):
        self.file(self.T / 'work' / 'final.md', 'f', 0)
        self.verdicts(verify='Verdict: FAIL\n', review='BLOCKER 3\n')
        work, out = f'{rel()}/{TASK}/work/final.md', f'{rel()}/{TASK}/deliverable/final.md'
        self.assertDenied(self.bash(f'cp {work} {out}'))
        self.assertDenied(self.tool('Write', {'file_path': str(self.L / out), 'content': 'f'}))
        self.assertDenied(self.bash(f'cp {rel().upper()}/{TASK}/work/final.md ~/notes/'))
        self.verdicts()
        self.assertPassed(self.tool('Write', {'file_path': str(self.L / out), 'content': 'f'}))
        self.assertPassed(self.tool('Write', {'file_path': str(self.L / 'src/a.py'), 'content': 'x'}))

    def test_read_only_forms_are_not_a_deliver(self):
        self.file(self.T / 'work' / 'x.md', 'x', 0)
        T = f'{rel()}/{TASK}'
        self.assertPassed(self.bash(f'cat {T}/work/x.md > {self.root}/out/y.md'))
        self.assertPassed(self.bash(f'cat {T}/work/x.md | tee {self.root}/out/y.md'))

    def test_copy_forms_are_a_deliver(self):
        self.file(self.T / 'work' / 'f', 'f', 0)
        T = f'{rel()}/{TASK}'
        self.assertDenied(self.bash(f'cp {T}/work/f ~/out'))
        self.assertDenied(self.bash(f'cd {T} && cp work/f ~/out'))
        self.assertDenied(self.bash(f'mv {T}/work/f {self.root}/out'))
        self.verdicts()
        self.assertPassed(self.bash(f'cd {T} && cp work/f ~/out'))

    def test_write_into_deliverable_is_a_deliver(self):
        self.assertDenied(self.bash(f'echo x > {rel()}/{TASK}/deliverable/a.md'))
        self.verdicts()
        self.assertPassed(self.bash(f'echo x > {rel()}/{TASK}/deliverable/a.md'))

    def test_interpreter_write_into_deliverable_is_not_read(self):
        """Only scope-guard reads inline interpreter code (the person's decision, 2026-11-22): this hook keeps what
        write_targets sees, as at 0.24.0."""
        target = f'{rel()}/{TASK}/deliverable/x'
        for cmd in (f'python3 -c "open(\'{target}\',\'w\')"', f'node -e "require(\'fs\').rmSync(\'{target}\')"',
                    f"python3 - <<'EOF'\nopen('{target}','w')\nEOF"):
            with self.subTest(cmd=cmd):
                self.assertPassed(self.bash(cmd))
        self.assertDenied(self.bash(f'echo x > {target}'))   # the control: a deliver, as in test_write_into_deliverable
        self.verdicts()
        self.assertPassed(self.bash(f'echo x > {target}'))
        self.assertPassed(self.bash(f'python3 -c "open(\'{target}\',\'w\')"'))

    def test_copy_of_task_records_is_not_a_deliver(self):
        T, out = f'{rel()}/{TASK}', self.root / 'out'
        self.file(self.T / 'review.md', 'BLOCKER 3\n', 0)
        self.file(self.T / 'run-log.md', 'log', 0)
        self.file(self.T / 'verify.md', 'Verdict: FAIL\n', 0)
        self.file(self.T / 'work' / 'a.md', 'a', 20)
        self.assertPassed(self.bash(f'cp {T}/review.md {out}/backup.md'))
        self.assertPassed(self.bash(f'cp {T}/run-log.md {out}/'))
        self.assertPassed(self.bash(f'rsync {T}/verify.md {out}/'))

    def test_copy_from_work_still_denied_with_stale_verdicts(self):
        T, out = f'{rel()}/{TASK}', self.root / 'out'
        self.file(self.T / 'review.md', 'BLOCKER 3\n', 0)
        self.file(self.T / 'work' / 'a.md', 'a', 20)
        self.assertDenied(self.bash(f'cp {T}/work/a.md {out}/'))
        self.assertDenied(self.bash(f'cp {T}/work/a.md {T}/review.md {out}/'))
        self.assertDenied(self.bash(f'cd {T} && cp work/a.md {out}/'))

    def test_compound_commit_and_stale_deliver_is_denied(self):
        T, out = f'{rel()}/{TASK}', self.root / 'out'
        self.file(self.T / 'review.md', 'BLOCKER 3\n', 0)
        self.file(self.T / 'work' / 'a.md', 'a', 20)
        self.assertDenied(self.bash(f'git commit -m x && cp {T}/work/a.md {out}/'))
        why = self.assertAsked(self.bash(f'git commit -m x && cp {T}/review.md {out}/'))
        self.assertIn('verify.md does not start with', why)
        self.assertAsked(self.bash('git commit -m x'))

    def test_ask_reason_survives_case_different_location(self):
        self.verdicts(verify_at=10, review_at=10)
        self.file(self.L / 'src/a.py', 'x', 30)
        r = self.bash('git commit -m x')
        self.assertAsked(r)
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            'vfc', str(Path(__file__).resolve().parents[1] / 'l4-tools-guards/hooks/verdict-fresh-check.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        class A:
            location = Path('/Tmp/Proj')
        file = Path('/tmp/proj/src/a.py')
        mod.under = lambda p, q: True          # a case-folding volume: under() says yes, relative_to would raise
        why = mod.ask_reason(A, ('older', 'verify.md', file), False)
        self.assertIn('verify.md is older than', why)

    def test_link_layout_copy_from_the_task_is_a_deliver(self):
        loc = self.root / 'linked'
        loc.mkdir()
        subprocess.run(['git', 'init', '-q', str(loc)], check=True)
        with clean_task_env():
            make_task(loc, task=TASK, git=False, sub='docs/agent')
        (loc / '.my-agent').symlink_to('docs/agent')
        self.file(loc / 'docs/agent' / TASK / 'work' / 'a.md', 'a', 0)
        for base in ('.my-agent', 'docs/agent'):
            with self.subTest(base=base):
                payload = {'hook_event_name': 'PreToolUse', 'tool_name': 'Bash', 'session_id': 's-test',
                           'tool_input': {'command': f'cp {loc}/{base}/{TASK}/work/a.md {self.root}/out/a.md'}}
                r = run_hook('verdict-fresh-check.py', None, payload, loc, env=self.env,
                             drop=('MA_TASK_DIR', 'CLAUDE_PLUGIN_OPTION_TASK_DIR'))
                self.assertDenied(r)

    def test_git_mv_work_to_deliverable_checked(self):
        T = f'{rel()}/{TASK}'
        self.file(self.T / 'work' / 'a.md', 'a', 0)
        self.assertDenied(self.bash(f'git mv {T}/work/a.md {T}/deliverable/a.md'))
        self.verdicts()
        self.assertPassed(self.bash(f'git mv {T}/work/a.md {T}/deliverable/a.md'))

    def test_second_deliver_copy_not_blocked_by_first(self):
        self.file(self.T / 'work' / 'a.md', 'a', 0)
        self.file(self.T / 'work' / 'b.md', 'b', 0)
        self.verdicts()
        self.file(self.T / 'deliverable' / 'a.md', 'a', 40)     # the first copy, made just now
        self.assertPassed(self.bash(f'cp {rel()}/{TASK}/work/b.md {rel()}/{TASK}/deliverable/b.md'))

    def test_substitution_without_git_is_not_a_commit(self):
        self.file(self.L / 'src/a.py', 'x', 0)
        self.assertPassed(self.bash('echo "$(date +%F)"'))
        self.assertAsked(self.bash('git commit -m "$(cat <<\'EOF\'\nfeat: x\nEOF\n)"'),
                         'my-agent verdict gate: cannot parse the command; allow it only if it is your own commit, not the task\'s')
        self.verdicts()
        self.assertPassed(self.bash('git commit -m "$(cat <<\'EOF\'\nfeat: x\nEOF\n)"'))

    def test_unparsed_git_says_why(self):
        # live run: L1 logged HEAD with "$(git rev-parse HEAD)" during Execute and got the verify.md message
        self.file(self.L / 'src/a.py', 'x', 0)
        # no `git ... commit` shape in it: not a possible commit any more
        self.assertPassed(self.bash('echo "HEAD=$(git rev-parse HEAD)" && git status --porcelain'))
        r = self.bash('echo "HEAD=$(git rev-parse HEAD)" && git commit -m "$(cat <<\'EOF\'\nfeat: x\nEOF\n)"')
        why = self.assertAsked(r)
        self.assertIn('cannot parse the command', why)
        self.assertNotIn('verify.md', why)

    def test_unparsed_commit_with_hidden_copy(self):
        self.file(self.L / 'src/a.py', 'x', 0)
        self.file(self.T / 'work/x', 'w', 5)
        self.file(self.T / 'deliverable/d', 'd', 5)
        for cmd in (f'git commit -m "$(date)" && cp {self.T}/work/x out/',
                    f'git commit -m "$(date)" && cp {self.T}/deliverable/d out/',
                    f'git commit -m "$(date)" && mv {self.T}/work/x out/',
                    f'git commit -m "$(date)" && rsync -a {self.T}/work/x out/'):
            r = self.bash(cmd)
            self.assertDenied(r)
            src = 'deliverable/d' if 'deliverable/d' in cmd else 'work/x'
            self.assertIn(src, json.loads(r.stdout)['hookSpecificOutput']['permissionDecisionReason'])
        self.assertDenied(self.bash(f'cd {self.T} && git commit -m "$(date)" && cp work/x out/'))
        self.assertAsked(self.bash('git commit -m "$(date)"'),
                         'my-agent verdict gate: cannot parse the command; allow it only if it is your own commit, not the task\'s')
        self.assertPassed(self.bash(f'cat $(ls); cp {self.T}/work/x /tmp/'))
        self.assertPassed(self.bash(f'git commit -m "$(date)" && cp {self.T}/work/x out/', session_id='s-other'))
        self.assertPassed(self.bash(f'git commit -m "$(date)" && cp {self.T}/work/x out/', agent_id='ag1'))
        self.verdicts(verify_at=30, review_at=30)
        self.assertPassed(self.bash(f'git commit -m "$(date)" && cp {self.T}/work/x out/'))

    def test_commit_inside_shell_keywords_checked(self):
        self.file(self.L / 'src/a.py', 'x', 0)
        self.assertAsked(self.bash('if true; then git commit -m m; fi'))

    def test_non_git_location(self):
        loc = self.root / 'agent-tasks'
        T = make_task(loc, task=TASK, git=False)
        self.T = T
        self.file(T / 'deliverable' / 'out.md', 'o', 20)
        self.verdicts()
        self.assertDenied(self.bash(f'cp {T}/deliverable/out.md {self.root}/out.md', cwd=loc))
        self.verdicts(verify_at=30, review_at=30)
        self.assertPassed(self.bash(f'cp {T}/deliverable/out.md {self.root}/out.md', cwd=loc))

    def test_script_error_exits_nonzero(self):
        r = run_hook('verdict-fresh-check.py', None, 'not json', self.L, env=self.env)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stdout, '')


RECORD_REASON = ('Only check-commands.py writes checks.md and checks/ (task {task}); run python3 '
                 '"${{CLAUDE_PLUGIN_ROOT}}/l4-tools-guards/scripts/check-commands.py" --task "{folder}"')
CODEX_FIX = Path(__file__).resolve().parent / 'fixtures' / 'codex'


class RecordDenyTest(unittest.TestCase):
    """The main session may not write the check record `T/checks.md` or `T/checks/` (docs/specs/my-agent/gates-guards.md, "Record deny")."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.L = self.root / 'proj'
        self.L.mkdir()
        self.T = make_task(self.L, task=TASK, git=False, session='s-test')
        self.env = dict(CLAUDE_HOOK_ENV, MA_DATA_DIR=str(self.root / 'agent-tasks'))
        self.reason = RECORD_REASON.format(task=TASK, folder=self.T)

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, tool, ti, env=None, cwd=None):
        payload = {'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': ti, 'session_id': 's-test'}
        return run_hook('verdict-fresh-check.py', None, payload, cwd or self.L, env=env or self.env)

    def test_deny_text_is_the_shared_one(self):
        import ma_schema
        self.assertEqual(ma_schema.RECORD_DENY.format(task=TASK, folder=self.T), self.reason)
        src = (Path(__file__).resolve().parents[1] / 'l4-tools-guards' / 'hooks' / 'verdict-fresh-check.py').read_text(encoding='utf-8')
        self.assertNotIn('RECORD_DENY =', src)
        self.assertIn('ma_schema.RECORD_DENY', src)

    def guard_lines(self):
        p = self.T / 'run-log.md'
        return [x for x in p.read_text(encoding='utf-8').splitlines() if ' guard: ' in x] if p.exists() else []

    def assertRecordDenied(self, r, lines=1):
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)['hookSpecificOutput']
        self.assertEqual((out['permissionDecision'], out['permissionDecisionReason']), ('deny', self.reason))
        self.assertEqual(len(self.guard_lines()), lines)
        self.assertIn('hook=verdict-fresh-check agent=main', self.guard_lines()[-1])

    def assertPassed(self, r):
        self.assertEqual((r.returncode, r.stdout), (0, ''), r.stderr)

    def test_file_tools_are_denied(self):
        n = 0
        for tool, key in (('Write', 'file_path'), ('Edit', 'file_path'), ('NotebookEdit', 'notebook_path')):
            for name in ('checks.md', 'checks/01.log'):
                with self.subTest(tool=tool, name=name):
                    n += 1
                    self.assertRecordDenied(self.call(tool, {key: str(self.T / name)}), n)

    def test_bash_writes_are_denied(self):
        T = self.T
        cmds = [f'echo x > {T}/checks.md', f'cp a {T}/checks/01.log', f'mv a {T}/checks.md', f'rm {T}/checks.md',
                f'python3 -c "open(\'{T}/checks.md\',\'w\').write(\'x\')"']
        for n, cmd in enumerate(cmds, 1):
            with self.subTest(cmd=cmd):
                self.assertRecordDenied(self.call('Bash', {'command': cmd}), n)

    def test_codex_patch_is_denied(self):
        d = json.loads((CODEX_FIX / 'hook-pre-tool-use-file-change.json').read_text(encoding='utf-8'))
        d['session_id'] = '019a0000-0000-7000-8000-000000000001'
        make_task(self.L, task=TASK, git=False, session=d['session_id'])
        d['tool_input'] = {'command': f'*** Begin Patch\n*** Add File: {self.T}/checks.md\n+x\n*** End Patch'}
        r = run_hook('verdict-fresh-check.py', None, d, self.L, env={'MA_DATA_DIR': str(self.root / 'agent-tasks')})
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn(self.reason, r.stderr)
        self.assertEqual(len(self.guard_lines()), 1)

    def test_antigravity_write_is_denied(self):
        make_task(self.L, task=TASK, git=False, session='conv-1')
        p = {'hookEventName': 'PreToolUse', 'conversationId': 'conv-1', 'cwd': str(self.L),
             'toolCall': {'id': 't1', 'name': 'write_file', 'args': {'Path': str(self.T / 'checks.md'), 'Content': 'x'}}}
        r = run_hook('verdict-fresh-check.py', None, p, self.L, env={'MA_DATA_DIR': str(self.root / 'agent-tasks')})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual((out['decision'], out['reason']), ('deny', self.reason))
        self.assertEqual(len(self.guard_lines()), 1)

    def test_allowed_calls(self):
        script = Path(__file__).resolve().parents[1] / 'l4-tools-guards' / 'scripts' / 'check-commands.py'
        self.assertPassed(self.call('Bash', {'command': f'python3 {script} --task {self.T}'}))
        self.assertPassed(self.call('Read', {'file_path': str(self.T / 'checks.md')}))
        self.assertPassed(self.call('Write', {'file_path': str(self.T / 'notes.md'), 'content': 'x'}))
        other = self.root / 'other'
        self.assertPassed(self.call('Write', {'file_path': str(other / 'checks.md'), 'content': 'x'}))
        self.assertPassed(self.call('Bash', {'command': f'echo x > {other}/checks/01.log'}))
        self.assertEqual(self.guard_lines(), [])

    def test_subagent_and_other_session_pass(self):
        ti = {'file_path': str(self.T / 'checks.md'), 'content': 'x'}
        payload = {'hook_event_name': 'PreToolUse', 'tool_name': 'Write', 'tool_input': ti, 'agent_id': 'ag1',
                   'session_id': 's-test'}
        self.assertPassed(run_hook('verdict-fresh-check.py', None, payload, self.L, env=self.env))
        payload = {'hook_event_name': 'PreToolUse', 'tool_name': 'Write', 'tool_input': ti, 'session_id': 's-other'}
        self.assertPassed(run_hook('verdict-fresh-check.py', None, payload, self.L, env=self.env))

    def test_unwritable_run_log_keeps_the_deny(self):
        (self.T / 'run-log.md').mkdir()   # a folder: append fails
        r = self.call('Write', {'file_path': str(self.T / 'checks.md'), 'content': 'x'})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)['hookSpecificOutput']['permissionDecisionReason'], self.reason)


G3_RECORD_REASON = ('Only the my-agent G3 hook writes g3-answer.json (task {task}); '
                    'the person\'s G3 answer comes from the popup itself')
G3_UNKNOWN_REASON = ('While the person\'s G3 answer is unused, a command whose write targets cannot be told is not run '
                     '(task {task}); write it with literal paths, or commit first')


class G3RecordDenyTest(unittest.TestCase):
    """The G3 record `T/g3-answer.json` (docs/specs/my-agent/gates-g3.md, "Record deny for the G3 answer"; Q49): every call of the task,
    the main session and subagents alike, is denied a write of it and a run of the hook `g3-answer.py`; a command whose
    write targets cannot be told is denied while the person's G3 answer is unused."""
    CALLERS = (('main', {}), ('my-agent subagent', {'agent_id': 'a1', 'agent_type': 'my-agent:coder'}),
               ('other subagent', {'agent_id': 'a2', 'agent_type': 'general-purpose'}))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.L = self.root / 'proj'
        self.L.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.L)], check=True)
        self.T = make_task(self.L, task=TASK, git=False, session='s-test')
        self.env = dict(CLAUDE_HOOK_ENV, MA_DATA_DIR=str(self.root / 'agent-tasks'))
        self.reason = G3_RECORD_REASON.format(task=TASK)
        self.unknown = G3_UNKNOWN_REASON.format(task=TASK)
        self.record = self.T / 'g3-answer.json'

    def tearDown(self):
        self.tmp.cleanup()

    def live(self, **kw):
        import ma_g3
        from test_g3_answer import record
        self.assertTrue(ma_g3.write(self.T, record(session='s-test', **kw)))

    def call(self, tool, ti, **extra):
        payload = dict({'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': ti, 'session_id': 's-test'}, **extra)
        return run_hook('verdict-fresh-check.py', None, payload, self.L, env=self.env)

    def bash(self, command, **extra):
        return self.call('Bash', {'command': command}, **extra)

    def guard_lines(self):
        p = self.T / 'run-log.md'
        return [x for x in p.read_text(encoding='utf-8').splitlines() if ' guard: ' in x] if p.exists() else []

    def decision(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        if not r.stdout:
            return None, None
        out = json.loads(r.stdout)['hookSpecificOutput']
        return out['permissionDecision'], out['permissionDecisionReason']

    def assertDenied(self, r, reason):
        self.assertEqual(self.decision(r), ('deny', reason))

    def test_every_write_of_the_record_is_denied_for_every_caller(self):
        R = self.record
        calls = (('Write', {'file_path': str(R), 'content': 'x'}), ('Edit', {'file_path': str(R), 'old_string': 'a', 'new_string': 'b'}),
                 ('NotebookEdit', {'notebook_path': str(R)}), ('Bash', {'command': f'echo x > {R}'}),
                 ('Bash', {'command': f'cp x {R}'}), ('Bash', {'command': f'rm {R}'}),
                 ('Bash', {'command': f'python3 -c "open(\'{R}\',\'w\')"'}))
        n = 0
        for who, extra in self.CALLERS:
            for tool, ti in calls:
                with self.subTest(who=who, tool=tool, ti=ti):
                    n += 1
                    self.assertDenied(self.call(tool, ti, **extra), self.reason)
                    self.assertEqual(len(self.guard_lines()), n)

    def test_the_guard_line_names_the_caller(self):
        self.call('Write', {'file_path': str(self.record), 'content': 'x'})
        self.call('Write', {'file_path': str(self.record), 'content': 'x'}, agent_id='a1', agent_type='my-agent:coder')
        main, sub = self.guard_lines()
        self.assertIn('hook=verdict-fresh-check agent=main id=- tool=Write decision=deny', main)
        self.assertIn('hook=verdict-fresh-check agent=my-agent:coder id=a1 tool=Write decision=deny', sub)

    def test_a_run_of_the_writer_is_denied_for_every_caller(self):
        import ma_g3
        W = Path(__file__).resolve().parents[1] / 'l4-tools-guards' / 'hooks' / ma_g3.WRITER
        for who, extra in self.CALLERS:
            for cmd in (f'python3 {W} post < x.json', f'{W} pre', f'bash -c "python3 {W} post < x.json"',
                        f'python3 -c "import runpy; runpy.run_path(\'{W}\')"'):
                with self.subTest(who=who, cmd=cmd):
                    self.assertDenied(self.bash(cmd, **extra), self.reason)

    def test_reading_the_record_or_the_writer_is_not_denied(self):
        import ma_g3
        W = Path(__file__).resolve().parents[1] / 'l4-tools-guards' / 'hooks' / ma_g3.WRITER
        self.live()
        for who, extra in self.CALLERS:
            for cmd in (f'cat {self.record}', f'grep -n x {W}', f'git diff -- {W}', 'ls'):
                with self.subTest(who=who, cmd=cmd):
                    self.assertEqual(self.decision(self.bash(cmd, **extra)), (None, None))
            self.assertEqual(self.decision(self.call('Read', {'file_path': str(self.record)}, **extra)), (None, None))

    def test_unknown_targets_are_denied_while_the_answer_is_unused(self):
        self.live()
        for who, extra in self.CALLERS:
            for cmd in ('cp $F somewhere', 'cp $F /tmp/x', 'cp a $D/x', 'git checkout -- .', 'git reset --hard', 'echo x > "$F"'):
                with self.subTest(who=who, cmd=cmd):
                    self.assertDenied(self.bash(cmd, **extra), self.unknown)
        self.assertEqual(len(self.guard_lines()), 18)

    def test_no_window_without_a_counted_unused_answer(self):
        import ma_g3
        from test_g3_answer import record
        cases = {'no record': None, 'rework': record(answer='Rework'), 'abort': record(answer='Abort'),
                 'no answer': record(answer=None), 'prefilled': record(prefilled=True),
                 'used': record(used={'at': '2026-11-29T10:02:00', 'how': 'allowed'})}
        for name, rec in cases.items():
            if rec is None:
                self.record.unlink(missing_ok=True)
            else:
                ma_g3.write(self.T, dict(rec, session='s-test'))
            for who, extra in self.CALLERS:
                with self.subTest(name=name, who=who):
                    for cmd in ('cp $F x', 'cp a $D/x', 'git checkout -- .'):
                        self.assertEqual(self.decision(self.bash(cmd, **extra)), (None, None), cmd)
        self.assertEqual(self.guard_lines(), [])

    def test_git_add_the_commit_and_the_flow_commands_are_not_denied_in_the_window(self):
        self.live()
        for who, extra in self.CALLERS:
            for cmd in ('git add a b', "git commit -m 'x' -m 'criteria: 1'", 'git status --porcelain', 'git diff --stat',
                        'git diff -U0 -- docs/blueprint/', 'git add a && git commit -m x', 'git push origin HEAD',
                        'python3 "${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts/secret-scan.py" a.py b.py',
                        'echo hi > out.txt'):
                with self.subTest(who=who, cmd=cmd):
                    self.assertNotEqual(self.decision(self.bash(cmd, **extra))[0], 'deny')

    def test_a_malformed_record_and_an_unreadable_transcript_never_exit_two(self):
        from test_g3_answer import record
        texts = (json.dumps(record(answer=['Commit'])), json.dumps(record(used='yes')), 'nope', '[1]', '', '{"format": 1')
        for who, extra in self.CALLERS:
            for text in texts:
                self.record.write_text(text, encoding='utf-8')
                for cmd in ('cp a $D/x', "git commit -m 'x'", 'ls'):
                    with self.subTest(who=who, text=text, cmd=cmd):
                        r = self.bash(cmd, transcript_path=str(self.root / 'missing.jsonl'), **extra)
                        self.assertEqual((r.returncode, r.stderr), (0, ''))
                        self.assertNotEqual(self.decision(r)[0], 'deny')

    def test_the_check_record_deny_and_the_other_sessions_stay(self):
        self.live()
        r = self.call('Write', {'file_path': str(self.T / 'checks.md'), 'content': 'x'})
        self.assertEqual(self.decision(r), ('deny', RECORD_REASON.format(task=TASK, folder=self.T)))
        self.assertEqual(self.decision(self.call('Write', {'file_path': str(self.record), 'content': 'x'}, session_id='s-other')),
                         (None, None))
        (self.T.parent / '.active').unlink()
        self.assertEqual(self.decision(self.bash('cp a $D/x')), (None, None))


if __name__ == '__main__':
    unittest.main()
