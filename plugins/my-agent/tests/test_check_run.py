"""scripts/check-run.py: the pass condition of a scenario run (docs/specs/my-agent/testing.md, "Scenarios")."""
import tempfile
import unittest
from pathlib import Path

from helpers import CLAUDE_HOOK_ENV, L4, make_task, records, run_hook, run_script
import ma_logline

SCRIPT = L4 / 'scripts' / 'check-run.py'
SID = 's-owner'


def L(kind, **f):
    return ma_logline.format_line(kind, f.items())


def steps(*ns):
    names = {1: 'Intake', 2: 'Explore-Scope', 3: 'Plan', 4: 'Plan-Review', 5: 'Execute', 6: 'Merge', 7: 'Verify',
             8: 'Review-Deliver'}
    return [L('step', n=n, name=names[n], rev=0, session='s', model='claude-opus-5-5') for n in ns]


class CheckRunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.T = records(Path(self.tmp.name)) / '261025-scn-general'
        self.T.mkdir(parents=True)
        (self.T / 'intake.md').write_text('Status: done\nProfile: general\nTask: 261025-scn-general\n')
        (self.T / 'plan.md').write_text('# Plan\n\n## Approval\n\n- Approved 2026-10-25 10:00 G1-B\n')
        (self.T / 'plan-review.md').write_text('READY FOR APPROVAL\n')
        (self.T / 'verify.md').write_text('Verdict: ALL PASS\nRun: 1\n- 1. PASS x\n')
        (self.T / 'review.md').write_text('BLOCKER 0\n')
        self.lines = (steps(1, 2, 3)
                      + [L('call', agent='my-agent:architect'), L('start', agent='my-agent:architect', id='a1'),
                         L('stop', id='a1', result='DONE', end='ok')]
                      + steps(4) + [L('ask', gate='G1-B', q='Plan approval'), L('answer', gate='G1-B', choice='Approve')]
                      + steps(5, 6, 7, 8)
                      + [L('ask', gate='G2', agent='main', tool='Bash', q='rm -rf x'),
                         L('ask', gate='G3', q='Final acceptance'), L('answer', gate='G3', choice='Accept'),
                         L('deliver', path='/x/out.md')])

    def tearDown(self):
        self.tmp.cleanup()

    def check(self):
        (self.T / 'run-log.md').write_text('\n'.join(self.lines) + '\n', encoding='utf-8')
        return run_script(SCRIPT, str(self.T))

    def test_complete_run_passes(self):
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('info popups: 2 (general normal path: 2)', r.stdout)   # no scope.md: a small task
        (self.T / 'scope.md').write_text('# Scope\n')
        self.assertIn('info popups: 2 (general normal path: 3)', self.check().stdout)
        self.assertNotIn('FAIL', r.stdout)

    def popup_log(self, name, by_hook, *popups):
        """The run-log lines of POPUPS recorded by `popup-log.py` (`by_hook`) or by `run-log.py` commands; the `ask`
        of a G1-B or G3 popup is `pre-gate.py`'s (`run-log.py ask`) in both."""
        loc = Path(self.tmp.name) / name
        task = make_task(loc, session=SID)
        env = dict(CLAUDE_HOOK_ENV, MA_DATA_DIR=str(Path(self.tmp.name) / 'none'))

        def l1(kind, *fields):
            r = run_script(L4 / 'scripts' / 'run-log.py', kind, *fields, f'session={SID}', '--cwd', str(loc), env=env)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

        def hook(mode, qs, answers=None):
            p = {'hook_event_name': 'PostToolUse' if answers else 'PreToolUse', 'tool_name': 'AskUserQuestion',
                 'session_id': SID, 'tool_input': {'questions': qs}}
            if answers:
                p['tool_response'] = {'questions': qs, 'answers': answers}
            self.assertEqual(run_hook('popup-log.py', mode, p, loc, env=env).returncode, 0)

        for popup in popups:   # each question: (gate, summary, option labels, index of the recommended one, answer)
            qs = [{'question': f'[3A] Execute · {g}\n{q}', 'header': 'H', 'multiSelect': False,
                   'options': [{'label': l + (' (Recommended)' if i == r else ''), 'description': 'd'}
                               for i, l in enumerate(ls)]} for g, q, ls, r, _a in popup]
            if popup[0][0] in ('G1-B', 'G3'):
                l1('ask', f'gate={popup[0][0]}', f'q={popup[0][1]}', f'rec={popup[0][2][popup[0][3]]}')
            if by_hook:
                hook('pre', qs)
                hook('post', qs, {q['question']: next((o['label'] for o in q['options'] if o['label'].replace(' (Recommended)', '') == a), a)
                                  for q, (*_, a) in zip(qs, popup)})
                continue
            qn = lambda n: [f'qn={n}'] if len(popup) > 1 else []   # noqa: E731
            for n, (g, q, ls, r, _a) in enumerate(popup, 1):
                if g not in ('G1-B', 'G3'):
                    l1('ask', f'gate={g}', *qn(n), f'q={q}', f'rec={ls[r]}')
            for n, (g, _q, ls, _r, a) in enumerate(popup, 1):
                l1('answer', f'gate={g}', *qn(n), f'choice={a}', *([] if a in ls else ['other=1']))
        return (task / 'run-log.md').read_text(encoding='utf-8').splitlines()

    def test_hook_written_popup_lines_count_and_pair_like_l1_written_ones(self):
        """The same popups in a hook-written and an L1-written run-log: same popup count, G1-B and G3 `answer` found."""
        before = [[('Q', 'Which way?', ['Left', 'Right'], 0, 'Left')], [('E', 'What next?', ['Retry', 'Stop'], 1, 'Retry')],
                  [('Q', 'First?', ['A', 'B'], 0, 'A'), ('Q', 'Second?', ['C', 'D'], 1, 'typed text')],
                  [('G1-B', 'Plan approval?', ['Approve', 'Revise'], 0, 'Approve')]]
        final = [[('G3', 'Final acceptance?', ['Accept', 'Rework'], 0, 'Accept')]]
        outs = []
        base = [ln for ln in self.lines if 'gate=G1-B' not in ln and 'gate=G3' not in ln]
        i = next(i for i, ln in enumerate(base) if ln.split(' ', 2)[2].startswith('step: n=5'))
        j = next(i for i, ln in enumerate(base) if ln.split(' ', 2)[2].startswith('deliver:'))
        for name, by_hook in (('hook', True), ('l1', False)):
            first, last = self.popup_log(name + '-a', by_hook, *before), self.popup_log(name + '-b', by_hook, *final)
            self.lines = base[:i] + first + base[i:j] + last + base[j:]
            r = self.check()
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            outs.append(r.stdout)
        self.assertEqual(outs[0], outs[1])
        self.assertIn('info popups: 6 (general normal path: 2)', outs[0])
        self.assertIn('ok   gates', outs[0])
        self.assertIn('ok   approval-order', outs[0])
        self.assertIn('ok   g3', outs[0])

    def test_guard_lines_give_no_finding(self):
        self.lines.insert(5, L('guard', hook='scope-guard', agent='my-agent:coder', id='a1', tool='Bash',
                               decision='deny', why='scope-guard: Outside the read scope of coder: /etc/hosts'))
        self.lines.append(L('guard', hook='plan-approved-check', agent='main', id='-', tool='Agent',
                            decision='deny', why='x'))
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn('FAIL', r.stdout)

    def lettered(self, ln):
        for old, new in zip('12345678', ('1A', '1B', '2A', '2B', '3A', '3B', '4A', '4B')):
            ln = ln.replace(f'step: n={old} ', f'step: n={new} ')
        return ln

    def test_lettered_and_mixed_logs_pass(self):
        full = [self.lettered(ln) for ln in self.lines]
        self.lines = full
        r = self.check()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('n=3A', ''.join(self.lines))
        self.lines = [self.lettered(ln) if i % 2 else ln for i, ln in enumerate(self.lines)]
        self.assertEqual(self.check().returncode, 0)

    def test_old_gate_name_is_read_and_messages_name_g1_b(self):
        self.lines = [ln.replace('gate=G1-B', 'gate=G1b') for ln in self.lines]
        self.assertEqual(self.check().returncode, 0)
        self.lines = [ln for ln in self.lines if 'gate=G1b' not in ln]
        r = self.check()
        self.assertIn('FAIL approval-order: G1-B answer missing', r.stdout)

    def test_missing_answer_fails(self):
        self.lines = [ln for ln in self.lines if 'answer: gate=G3' not in ln]
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn('FAIL gates', r.stdout)

    def test_open_agent_fails(self):
        self.lines = [ln for ln in self.lines if not ln.split(' ', 2)[2].startswith('stop:')]
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn('FAIL agents', r.stdout)

    def test_execute_before_approval_fails(self):
        i = next(i for i, ln in enumerate(self.lines) if 'answer: gate=G1-B' in ln)
        moved = self.lines.pop(i)
        self.lines.append(moved)
        r = self.check()
        self.assertEqual(r.returncode, 1)
        self.assertIn('FAIL approval-order', r.stdout)

    def test_missing_step_fails_unless_skipped(self):
        self.lines = [ln for ln in self.lines if 'name=Plan-Review' not in ln]
        self.assertIn('FAIL steps', self.check().stdout)
        (self.T / 'plan-review.md').write_text('SKIPPED small task\n')
        self.assertEqual(self.check().returncode, 0)

    def test_units_must_end_done(self):
        """D3/C4: every `### u<n>` unit ends `done` (or `stale` after a revision)."""
        units = '## Work units\n\n### u1 parser\n- Status: done\n\n### u2 cli\n- Status: running\n\n### u3 old\n- Status: stale\n\n'
        (self.T / 'plan.md').write_text(f'# Plan\n\n{units}## Approval\n\n- Approved 2026-10-25 10:00 G1-B\n')
        out = self.check().stdout
        self.assertIn('FAIL units: unit Status not done: u2 running', out)
        (self.T / 'plan.md').write_text((self.T / 'plan.md').read_text().replace('running', 'done'))
        self.assertEqual(self.check().returncode, 0)

    def test_unreadable_line_fails(self):
        """C9: a record line no reader can parse is named, not dropped silently."""
        self.lines.insert(3, '2026-10-25 10:00:00 ask: gate=Q q="open quote')
        self.assertIn('FAIL log-format: unreadable run-log line(s) 4', self.check().stdout)

    def test_revision_needs_done(self):
        """B4: a revision line without its `state=done` line is an unfinished invalidation."""
        rev = L('revision', rev=1, why='x', archive='archive/a-rev1/', invalidated='verify.md', keep='-', state='pending')
        draft = L('revision', rev=0, before='G1-B', why='Request changes', archive='archive/b-rev0/')
        self.lines[6:6] = [draft, rev]
        self.assertIn('FAIL revisions: no state=done for rev 1', self.check().stdout)
        self.lines.insert(8, L('revision', rev=1, state='done'))
        self.assertEqual(self.check().returncode, 0, self.check().stdout)

    def test_verdict_files(self):
        (self.T / 'verify.md').write_text('Verdict: FAIL\n')
        (self.T / 'review.md').write_text('BLOCKER 2\n')
        out = self.check().stdout
        self.assertIn('FAIL verify', out)
        self.assertIn('FAIL review', out)

    def test_not_done_and_not_approved(self):
        (self.T / 'intake.md').write_text('Status: active\nProfile: general\n')
        (self.T / 'plan.md').write_text('# Plan\n\n## Approval\n')
        out = self.check().stdout
        self.assertIn('FAIL status', out)
        self.assertIn('FAIL approved', out)

    def test_usage(self):
        self.assertEqual(run_script(SCRIPT).returncode, 2)
        self.assertEqual(run_script(SCRIPT, str(self.T / 'nope')).returncode, 2)


if __name__ == '__main__':
    unittest.main()
