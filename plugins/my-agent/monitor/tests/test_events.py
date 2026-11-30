import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run directly: tests/<name>.py
from monitor.events import build_events
from monitor.runlog import parse_line, read_lines

FX = Path(__file__).resolve().parent / 'fixtures' / 'projects'


def ev(project, task):
    return build_events(read_lines(FX / project / 'docs/agent' / task / 'run-log.md'))


def synth(*texts):
    return build_events([parse_line(t) for t in texts])


def agents(e, name):
    return [x for x in e.log if x['k'] == 'agent' and x['a'] == name]


class EventsTest(unittest.TestCase):
    def test_agent_pairing_and_live(self):
        e = ev('claude-sessions', '261024-cli-json-output')
        c1, c2 = agents(e, 'coder')
        self.assertTrue(c1['live'])
        self.assertEqual((c2['res'], c2['live']), ('DONE', False))
        self.assertNotIn('tok', c2)
        self.assertNotIn('tokens', c2)
        self.assertEqual(sum(c2['usage'].values()), 84000)
        self.assertEqual(c2['effort'], 'medium')
        self.assertEqual(c2['dur'], 8)
        self.assertEqual([r['id'] for r in e.running], ['ag-c1'])

    def test_phase_items(self):
        e = ev('claude-sessions', '261024-cli-json-output')
        ph = [x for x in e.log if x['k'] == 'phase']
        self.assertEqual([(x['s'], x['a']) for x in ph],
                         [(1, 'router'), (2, 'orchestrator'), (3, 'orchestrator'), (4, 'orchestrator'), (5, 'orchestrator')])
        self.assertEqual([x['tx'] for x in ph],
                         ['① Define start', 'step 2 · Explore-Scope', '② Plan start', 'step 4 · Plan-Review', '③ Build start'])
        self.assertEqual(e.step_enter[-1][1:], (5, 0, 's-cli'))

    def test_orchestrator_items(self):
        """Delegation, L1 fixes and back-to-Execute belong to the orchestrator (monitor design 4 "2 Architecture")."""
        e = synth('2026-10-24 15:42:00 step: n=3 name=Plan rev=0 session=s',
                  '2026-10-24 15:42:05 call: agent=my-agent:architect model=- effort=- isolation=- background=false',
                  '2026-10-24 15:49:00 fix: what="Plan Review NITPICK plan.md:12" files=plan.md before=G1b archive=x/archive/a-rev0-draft',
                  '2026-10-24 15:56:00 step: n=5 name=Execute rev=0 session=s',
                  '2026-10-24 15:56:05 call: agent=my-agent:coder model=- effort=- isolation=worktree background=true unit=u1',
                  '2026-10-24 16:20:00 fix: what="Scope change: skip the --json flag" files=scope.md',
                  '2026-10-24 16:30:00 fix: what="verify.md typo in README" files=README.md',
                  '2026-10-24 16:40:00 step: n=5 name=Execute rev=0 session=s back="Review SHOULD-FIX" archive=archive/261024-164000-run1/')
        orch = [(x['k'], x['tx'], x.get('sub')) for x in e.log if x['a'] == 'orchestrator']
        self.assertEqual(orch, [
            ('phase', '② Plan start', None),
            ('delegate', 'delegate → my-agent:architect', None),
            ('phase', 'plan edit by L1 · Plan Review NITPICK plan.md:12', None),
            ('phase', '③ Build start', None),
            ('delegate', 'delegate → my-agent:coder · u1', None),
            ('phase', 'Scope change: skip the --json flag', None),
            ('phase', 'fix · verify.md typo in README', None),
            ('phase', 'back to Execute · Review SHOULD-FIX', 'archive archive/261024-164000-run1/')])
        self.assertEqual([x['a'] for x in e.log if x['k'] == 'agent'], ['architect', 'coder'])
        self.assertEqual([x['a'] for x in e.log if x['k'] == 'phase' and x['a'] == 'recorder'], [])

    def test_l4_items(self):
        """Script bookkeeping lines go to the scripts chip, a hook's own failure to hooks, a merge to the orchestrator."""
        e = synth('2026-10-26 02:23:37 base: commit=7c5a898e7fba0db648abfb48ae92de681eb1faf5 dirty="35 entries: docs/ref renames"',
                  '2026-10-26 01:46:55 cost: session=3eded7bb-320b-42c0-af6f-f4f1210110be usd=3.3040307',
                  '2026-10-26 01:47:00 cost: session=3eded7bb-320b-42c0-af6f-f4f1210110be usd=oops',
                  '2026-10-27 01:25:16 merge: unit=S1,S2 files="S2 plan-approved-check.py" how="applied the diff first" by=L1',
                  '2026-10-27 01:30:00 resume: session=94305e07-60b5-4770-988f-6c3b4d596b8d',
                  '2026-10-27 01:31:00 rules-changed: from=6e165bd to=19dce9a',
                  '2026-10-27 01:32:00 stale: id=a81c rev=1',
                  '2026-10-27 01:33:00 log-error: where=subagent-log error="OSError: disk full"')
        self.assertEqual([(x['a'], x['tx'], x.get('sub')) for x in e.log], [
            ('scripts', 'base · 7c5a898', '35 entries: docs/ref renames'),
            ('scripts', 'cost · 3.30 USD (statusline)', None),
            ('orchestrator', 'merge · S1,S2 by L1', 'S2 plan-approved-check.py'),
            ('scripts', 'resume · session 94305e07', None),
            ('scripts', 'rules changed · 6e165bd → 19dce9a', None),
            ('scripts', 'stale · a81c rev1', None),
            ('hooks', 'log-error · subagent-log', 'OSError: disk full')])
        self.assertEqual({x['k'] for x in e.log if x['a'] in ('scripts', 'hooks')}, {'note'})

    def test_guard_line_is_a_hooks_note(self):
        e = synth('2026-11-01 10:05:12 guard: hook=scope-guard agent=my-agent:coder id=a1 tool=Bash decision=deny '
                  'why="scope-guard: Outside the read scope of coder: /etc/hosts"')
        self.assertEqual([(x['k'], x['a'], x['tx'], x.get('sub')) for x in e.log], [
            ('note', 'hooks', 'scope-guard deny · Bash', 'scope-guard: Outside the read scope of coder: /etc/hosts')])

    def test_mismatch(self):
        w, = agents(ev('obsidian-notes', '261023-hooks-notify-note'), 'writer')
        self.assertEqual((w['model'], w['actual'], w['mm']), ('sonnet', 'haiku', True))

    def test_waiting_and_g2(self):
        e = synth('2026-10-24 16:00:00 step: n=5 name=Execute rev=0 session=s',
                  '2026-10-24 16:01:15 ask: gate=G2 agent=my-agent:coder id=a1 tool=Bash q="npm i x"',
                  '2026-10-24 16:01:31 answer: gate=G2 id=a1 result=allowed',
                  '2026-10-24 16:10:00 ask: gate=G3 q="Accept it?"')
        self.assertEqual(e.waiting, {'gate': 'G3', 'q': 'Accept it?'})
        self.assertEqual(e.gates['G3'], 'wait')
        self.assertEqual(e.gates['G2'], 'ok')
        g2 = [x for x in e.log if x['k'] == 'popup' and x['a'] == 'perms'][0]
        self.assertEqual(g2['sub'], 'allowed')

    def test_inline_line_is_one_finished_agent_item(self):
        e = synth('2026-11-04 15:00:00 step: n=7 name=Verify rev=0 session=s',
                  '2026-11-04 15:10:02 inline: agent=my-agent:verifier unit=- file=/t/verify.md result="Verdict: FAIL" model=claude-opus-5-5',
                  '2026-11-04 15:20:02 inline: agent=my-agent:verifier unit=- file=/t/verify.md result="Verdict: FAIL" model=claude-opus-5-5',
                  '2026-11-04 15:30:00 inline: agent=my-agent:coder unit=u2 file=- result=DONE model=claude-opus-5-5')
        v = agents(e, 'verifier')
        self.assertEqual(len(v), 2)
        self.assertEqual((v[0]['sub'], v[0]['model'], v[0]['res'], v[0]['end'], v[0]['live']),
                         ('inline', 'opus', 'Verdict: FAIL', 'ok', False))
        self.assertEqual((agents(e, 'coder')[0]['res'], agents(e, 'coder')[0]['sub']), ('DONE', 'inline'))
        self.assertEqual((e.vfail, e.vfail_max), (2, 2))
        self.assertEqual(e.running, [])

    def test_codex_g2_keyed_ask_closed_by_idless_answer(self):
        e = synth('2026-11-04 14:00:00 step: n=5 name=Execute rev=0 session=s',
                  '2026-11-04 14:02:11 ask: gate=G2 agent=main id=- tool=apply_patch q=/Users/x/notes/todo.md key=5c1e09a4b7d2f388 hook=plan-approved-check session=019a',
                  '2026-11-04 14:02:40 answer: gate=G2 tool=apply_patch q=/Users/x/notes/todo.md key=5c1e09a4b7d2f388 result=allowed session=019a')
        before = (len(e.log), dict(e.gates), e.answered)
        g2 = [x for x in e.log if x['k'] == 'popup' and x['a'] == 'perms']
        self.assertEqual([x['sub'] for x in g2], ['allowed'])
        e2 = synth('2026-11-04 14:00:00 step: n=5 name=Execute rev=0 session=s',
                   '2026-11-04 14:02:11 ask: gate=G2 agent=main id=- tool=apply_patch q=/Users/x/notes/todo.md key=5c1e09a4b7d2f388 hook=plan-approved-check session=019a',
                   '2026-11-04 14:02:40 answer: gate=G2 tool=apply_patch q=/Users/x/notes/todo.md key=5c1e09a4b7d2f388 result=allowed session=019a',
                   '2026-11-04 14:02:41 release: gate=G2 hook=plan-approved-check tool=apply_patch key=5c1e09a4b7d2f388 session=019a')
        self.assertEqual((len(e2.log), dict(e2.gates), e2.answered), before)
        self.assertEqual(e2.gates['G2'], 'ok')
        self.assertIsNone(e2.waiting)

    def test_codex_g2_two_keyed_asks_one_answer(self):
        head = ['2026-11-04 14:00:00 step: n=5 name=Execute rev=0 session=s',
                '2026-11-04 14:02:11 ask: gate=G2 agent=main id=- tool=apply_patch q=/x/todo.md key=5c1e09a4b7d2f388 hook=plan-approved-check session=019a',
                '2026-11-04 14:02:11 ask: gate=G2 agent=main id=- tool=apply_patch q=/x/todo.md key=5c1e09a4b7d2f388 hook=verdict-fresh-check session=019a',
                '2026-11-04 14:02:40 answer: gate=G2 tool=apply_patch q=/x/todo.md key=5c1e09a4b7d2f388 result=allowed session=019a']
        rel = ['2026-11-04 14:02:41 release: gate=G2 hook=plan-approved-check tool=apply_patch key=5c1e09a4b7d2f388 session=019a',
               '2026-11-04 14:02:41 release: gate=G2 hook=verdict-fresh-check tool=apply_patch key=5c1e09a4b7d2f388 session=019a']
        for lines in (head, head + rel):
            e = synth(*lines)
            g2 = [x for x in e.log if x['k'] == 'popup' and x['a'] == 'perms']
            self.assertEqual([x['sub'] for x in g2], ['allowed', 'allowed'])
            self.assertNotEqual((e.waiting or {}).get('gate'), 'G2')
            self.assertNotEqual(e.gates['G2'], 'wait')
            self.assertNotIn('key', g2[0])

    def test_codex_g2_other_key_stays_open(self):
        e = synth('2026-11-04 14:00:00 step: n=5 name=Execute rev=0 session=s',
                  '2026-11-04 14:02:11 ask: gate=G2 agent=main id=- tool=apply_patch q=/x/a.md key=aaaa hook=plan-approved-check session=019a',
                  '2026-11-04 14:02:12 ask: gate=G2 agent=main id=- tool=apply_patch q=/x/b.md key=bbbb hook=plan-approved-check session=019a',
                  '2026-11-04 14:02:40 answer: gate=G2 tool=apply_patch q=/x/a.md key=aaaa result=allowed session=019a')
        g2 = [x for x in e.log if x['k'] == 'popup' and x['a'] == 'perms']
        self.assertEqual([x['sub'] for x in g2], ['allowed', None])
        self.assertEqual(e.waiting['gate'], 'G2')
        self.assertEqual(e.gates['G2'], 'wait')

    def test_g2_denied_guess(self):
        e = synth('2026-10-24 16:00:00 call: agent=my-agent:coder model=- effort=- isolation=- background=false',
                  '2026-10-24 16:00:01 start: agent=my-agent:coder id=a1 configured=sonnet effort=medium',
                  '2026-10-24 16:01:15 ask: gate=G2 agent=my-agent:coder id=a1 tool=Bash q="rm -rf build"',
                  '2026-10-24 16:03:00 stop: id=a1 actual=claude-sonnet-5-5 tokens=1000 secs=120 result=DONE end=ok')
        g2 = [x for x in e.log if x['k'] == 'popup'][0]
        self.assertEqual(g2['sub'], 'not run (denied?)')
        self.assertIsNone(e.waiting)

    def test_revision_steps(self):
        e = ev('agent-tasks', '261024-hitl-survey')
        self.assertEqual(len(e.revs), 2)
        self.assertEqual(e.revs[0], {'at': '14:10'})
        r1 = e.revs[1]
        self.assertEqual((r1['at'], r1['from'], r1['back']), ('14:47', 5, 3))
        self.assertEqual(r1['invalid'], ['plan-review.md', 'plan.md ## Approval'])
        self.assertEqual(r1['archive'], 'archive/261024-144700-rev1/')
        after = [x for x in e.log if x['ts'] > '2026-10-24 14:47:00']
        self.assertTrue(after and all(x['r'] == 1 for x in after))
        rev = [x for x in e.log if x['k'] == 'rev'][0]
        self.assertEqual(rev['r'], 1)

    def test_escalation_counters(self):
        """A1: the verifier's real first line is `Verdict: FAIL` (verifier.md); D5: a revision starts the count again."""
        def verify(i, res):
            return [f'2026-10-24 16:0{i}:00 call: agent=my-agent:verifier model=- effort=- isolation=- background=false',
                    f'2026-10-24 16:0{i}:01 start: agent=my-agent:verifier id=v{i} configured=opus effort=high',
                    f'2026-10-24 16:0{i}:30 stop: id=v{i} actual=claude-opus-5-5 tokens=1000 secs=29 result={res} end=ok']
        lines = []
        for i, res in enumerate(['"Verdict: FAIL"', '"Verdict: FAIL"', '"Verdict: ALL PASS"', '"Verdict: FAIL"']):
            lines += verify(i, res)
        e = synth(*lines)
        self.assertEqual((e.vfail, e.vfail_max), (1, 2))
        e = synth(*(lines + ['2026-10-24 16:05:00 revision: rev=1 why=x archive=a state=pending'] + verify(6, '"Verdict: FAIL"')))
        self.assertEqual((e.vfail, e.vfail_max), (1, 2))
        self.assertEqual(ev('flight-search', '261021-flight-watch').sstop, 2)

    def test_unit_stops_counted_per_unit(self):
        """D3: E's "same unit stopped twice" counts per `unit=`; two units stopping once each is 1."""
        def worker(i, unit):
            return [f'2026-10-24 16:0{i}:01 start: agent=my-agent:coder id=c{i} configured=sonnet effort=medium',
                    f'2026-10-24 16:0{i}:30 stop: id=c{i} unit={unit} actual=claude-sonnet-5-5 tokens=1 result=- end=partial']
        self.assertEqual(synth(*(worker(1, 'u1') + worker(2, 'u2'))).sstop, 1)
        self.assertEqual(synth(*(worker(1, 'u1') + worker(2, 'u2') + worker(3, 'u1'))).sstop, 2)

    def test_unitless_stops_are_not_one_unit(self):
        """A stop without unit= (a prototype writer, an old line) is not "the same unit" as another one."""
        lines = [f'2026-10-24 16:0{i}:01 start: agent=my-agent:writer id=w{i} configured=sonnet effort=medium\n'
                 f'2026-10-24 16:0{i}:30 stop: id=w{i} actual=claude-sonnet-5-5 tokens=1 result=- end=partial'
                 for i in (1, 2)]
        self.assertEqual(synth(*'\n'.join(lines).splitlines()).sstop, 1)

    def test_back_to_execute_logged(self):
        """B2: the `step:` line that goes back to Execute shows its reason and the kept verdicts."""
        e = synth('2026-10-24 16:00:00 step: n=7 name=Verify rev=0',
                  '2026-10-24 16:10:00 step: n=5 name=Execute rev=0 back="Verify FAIL 2" archive=archive/261024-161000-run1')
        it = [x for x in e.log if x['tx'].startswith('back to')][0]
        self.assertEqual((it['tx'], it['sub'], it['s']), ('back to Execute · Verify FAIL 2', 'archive archive/261024-161000-run1', 5))

    def test_draft_and_done_revisions(self):
        """B1/B4: a plan rewritten before G1b is no new rev; `state=done` updates its revision, not a second one."""
        e = synth('2026-10-24 16:00:00 step: n=3 name=Plan rev=0 session=s',
                  '2026-10-24 16:01:00 revision: rev=0 before=G1b why="Request changes" archive=archive/a-rev0/',
                  '2026-10-24 16:02:00 step: n=3 name=Plan rev=0 session=s',
                  '2026-10-24 16:10:00 revision: rev=1 why=x archive=archive/b-rev1/ state=pending',
                  '2026-10-24 16:10:30 revision: rev=1 state=done',
                  '2026-10-24 16:11:00 step: n=3 name=Plan rev=1 session=s')
        self.assertEqual(len(e.revs), 2)
        self.assertEqual((e.revs[1]['state'], e.revs[1]['back']), ('done', 3))
        self.assertEqual([x['r'] for x in e.log if x['tx'].startswith('plan rewrite')], [0])

    def test_two_questions_one_popup(self):
        e = synth('2026-10-30 10:00:00 step: n=1 name=Intake rev=0',
                  '2026-10-30 10:00:01 ask: gate=Q q=A qn=1',
                  '2026-10-30 10:00:01 ask: gate=Q q=B qn=2',
                  '2026-10-30 10:00:09 answer: gate=Q choice=two qn=2')
        self.assertEqual(e.gates['Q'], 'wait')
        e = synth('2026-10-30 10:00:00 step: n=1 name=Intake rev=0',
                  '2026-10-30 10:00:01 ask: gate=Q q=A qn=1',
                  '2026-10-30 10:00:01 ask: gate=Q q=B qn=2',
                  '2026-10-30 10:00:09 answer: gate=Q choice=two qn=2',
                  '2026-10-30 10:00:10 answer: gate=Q choice=one qn=1')
        self.assertNotIn('Q', e.gates)
        self.assertIsNone(e.waiting)
        subs = {x['tx']: x['sub'] for x in e.log if x['k'] == 'popup'}
        self.assertEqual(subs, {'Q A': 'one', 'Q B': 'two'})

    def test_old_asks_without_qn(self):
        e = synth('2026-10-30 10:00:01 ask: gate=Q q=A', '2026-10-30 10:00:02 ask: gate=Q q=B',
                  '2026-10-30 10:00:09 answer: gate=Q choice=two')
        subs = {x['tx']: x['sub'] for x in e.log if x['k'] == 'popup'}
        self.assertEqual(subs, {'Q A': None, 'Q B': 'two'})
        self.assertEqual(e.waiting, None)

    def test_delegated_approval_items(self):
        e = synth('2026-10-29 04:00:01 step: n=1 name=Intake rev=0',
                  '2026-10-29 04:00:02 delegate: state=on how=flag',
                  '2026-10-29 04:06:10 ask: gate=G1a q="Scope?" rec=Confirm',
                  '2026-10-29 04:06:10 answer: gate=G1a choice=Confirm by=L1',
                  '2026-10-29 04:07:00 ask: gate=G1b q="Plan?" rec=Approve',
                  '2026-10-29 04:07:05 answer: gate=G1b choice=Approve',
                  '2026-10-29 04:09:00 delegate: state=off how=person')
        tx = [x['tx'] for x in e.log]
        self.assertIn('delegated approval on (flag)', tx)
        self.assertIn('delegated approval off (person)', tx)
        subs = {x['tx']: x['sub'] for x in e.log if x['k'] == 'popup'}
        self.assertEqual(subs, {'G1-A Scope?': 'Confirm · answered by L1', 'G1-B Plan?': 'Approve'})

    def test_popup_events_carry_the_new_gate_name(self):
        """An old `G1a` ask and a new `G1-A` ask give the same popup gate."""
        for gate in ('G1a', 'G1-A'):
            e = synth(f'2026-10-29 04:06:10 ask: gate={gate} q="Scope?" rec=Confirm')
            self.assertEqual([x['tx'] for x in e.log if x['k'] == 'popup'], ['G1-A Scope?'], gate)
            self.assertEqual(e.waiting, {'gate': 'G1-A', 'q': 'Scope?'}, gate)
            self.assertEqual(e.gates, {'G1-A': 'wait'}, gate)

    def test_lettered_step_lines_give_the_step_index(self):
        e = synth('2026-10-29 04:00:01 step: n=1A name=Intake rev=0', '2026-10-29 04:00:02 step: n=2A name=Plan rev=0',
                  '2026-10-29 04:00:03 step: n=3 name=Plan')
        self.assertEqual([s[1] for s in e.step_enter], [1, 3, 3])

    def test_profile_and_plan_edit_items(self):
        e = synth('2026-10-29 03:12:40 profile: from=dev to=general back=2 archive=archive/a',
                  '2026-10-29 03:13:00 profile: from=research to=dev back=- archive=-',
                  '2026-10-29 03:14:00 fix: what="Plan Review NITPICK plan.md:41" files=plan.md before=G1b archive=archive/b',
                  '2026-10-29 03:15:00 fix: what=plain')
        self.assertEqual([(x['a'], x['tx']) for x in e.log],
                         [('recorder', 'profile dev → general · back to ② Plan'), ('recorder', 'profile research → dev'),
                          ('orchestrator', 'plan edit by L1 · Plan Review NITPICK plan.md:41'), ('orchestrator', 'fix · plain')])

    def test_cost_usd(self):
        self.assertEqual(ev('claude-sessions', '261024-cli-json-output').cost_usd, '2.41')

    def test_old_log_form_without_header_or_steps(self):
        e = synth('15:56 call: my-agent:coder model=- isolation=worktree', '15:56 start: coder-1 Configured=sonnet')
        self.assertEqual((e.log, e.step_enter), ([], []))
        e = build_events([l for l in map(parse_line, ['# run-log x', '15:56 stop: coder-2 Actual=sonnet 84k DONE']) if l])
        self.assertEqual(e.log, [])
        self.assertIsNone(e.started)

    def round_lines(self, verifier_stop):
        return ['2026-11-27 23:10:00 step: n=4A name=Verify',
                '2026-11-27 23:10:05 step: n=4B name=Review-Deliver',
                '2026-11-27 23:10:10 call: agent=my-agent:verifier',
                '2026-11-27 23:10:10 call: agent=my-agent:reviewer',
                '2026-11-27 23:10:11 start: agent=my-agent:verifier id=v1 configured=sonnet',
                '2026-11-27 23:10:11 start: agent=my-agent:reviewer id=r1 configured=sonnet',
                *verifier_stop]

    def test_overlapping_round_verifier_is_step_7(self):
        for stops in (['2026-11-27 23:21:00 stop: id=r1 secs=60', '2026-11-27 23:22:00 stop: id=v1 secs=60'],
                      ['2026-11-27 23:21:00 stop: id=v1 secs=60', '2026-11-27 23:22:00 stop: id=r1 secs=60']):
            e = synth(*self.round_lines(stops))
            self.assertEqual((agents(e, 'verifier')[0]['s'], agents(e, 'reviewer')[0]['s']), (7, 8))
            self.assertEqual({x['a']: x['et'] for x in e.log if x['k'] == 'agent'},
                             {'verifier': stops_end(stops, 'v1'), 'reviewer': stops_end(stops, 'r1')})

    def test_sequential_round_verifier_stays_in_its_step(self):
        e = synth('2026-11-27 23:10:00 step: n=4A name=Verify',
                  '2026-11-27 23:10:10 call: agent=my-agent:verifier',
                  '2026-11-27 23:10:11 start: agent=my-agent:verifier id=v1 configured=sonnet',
                  '2026-11-27 23:20:00 stop: id=v1 secs=60',
                  '2026-11-27 23:20:05 step: n=4B name=Review-Deliver',
                  '2026-11-27 23:20:10 call: agent=my-agent:reviewer',
                  '2026-11-27 23:20:11 start: agent=my-agent:reviewer id=r1 configured=sonnet',
                  '2026-11-27 23:21:00 stop: id=r1 secs=60')
        self.assertEqual((agents(e, 'verifier')[0]['s'], agents(e, 'reviewer')[0]['s']), (7, 8))
        # a verifier run under 4B with no 4A line right before it keeps step 8
        e = synth('2026-11-27 23:10:00 step: n=4A name=Verify',
                  '2026-11-27 23:10:11 start: agent=my-agent:verifier id=v1 configured=sonnet',
                  '2026-11-27 23:20:00 stop: id=v1 secs=60',
                  '2026-11-27 23:20:05 step: n=4B name=Review-Deliver',
                  '2026-11-27 23:20:11 start: agent=my-agent:verifier id=v2 configured=sonnet')
        self.assertEqual([x['s'] for x in agents(e, 'verifier')], [7, 8])


def stops_end(stops, ident):
    line = next(l for l in stops if f'id={ident} ' in l)
    return line[11:16]


L4 = Path(__file__).resolve().parents[2] / 'l4-tools-guards'
SID = 's-owner'
REC = ' (Recommended)'
# A popup is a list of questions: (gate, summary, option labels, index of the recommended one, answer)
SINGLE = [('Q', 'Which way should the sample go?', ['Left', 'Right'], 0, 'Left')]
DOUBLE = [('Q', 'First of two?', ['A', 'B'], 0, 'A'), ('Q', 'Second of two?', ['C', 'D'], 1, 'typed text')]
G1B = [('G1-B', 'Approve this plan?', ['Approve', 'Revise'], 0, 'Approve')]


class PopupRecorder:
    """A scratch project whose run-log is written by `popup-log.py` (the hook) or by `run-log.py` (L1's commands)."""

    def __init__(self, root):
        self.loc = Path(root)
        (self.loc / '.git').mkdir(parents=True)
        (self.loc / '.my-agent' / 'task').mkdir(parents=True)
        (self.loc / '.my-agent' / '.active').write_text(
            f'task: task\nphase: 1\nsession: {SID}\nstarted: 2026-10-25 09:00\n', encoding='utf-8')
        self.log = self.loc / '.my-agent' / 'task' / 'run-log.md'
        env = {k: v for k, v in os.environ.items() if k != 'CLAUDE_PLUGIN_OPTION_TASK_DIR'}
        self.env = dict(env, MA_HOST='', CLAUDECODE='1', MA_TASK_DIR='.my-agent', MA_DATA_DIR=str(self.loc / 'none'))

    def run(self, script, *args, payload=None):
        r = subprocess.run([sys.executable, str(L4 / script), *args], input=payload, capture_output=True, text=True,
                           cwd=self.loc, env=self.env, timeout=30)
        assert r.returncode == 0, r.stdout + r.stderr
        return r

    def l1(self, kind, *fields):
        self.run('scripts/run-log.py', kind, *fields, f'session={SID}', '--cwd', str(self.loc))

    def questions(self, popup):
        return [{'question': f'[3A] Execute · {g}\n{q}', 'header': 'H', 'multiSelect': False,
                 'options': [{'label': l + (REC if i == r else ''), 'description': 'd'} for i, l in enumerate(ls)]}
                for g, q, ls, r, _a in popup]

    def hook(self, mode, popup):
        qs = self.questions(popup)
        p = {'hook_event_name': 'PostToolUse' if mode == 'post' else 'PreToolUse', 'tool_name': 'AskUserQuestion',
             'session_id': SID, 'cwd': str(self.loc), 'tool_input': {'questions': qs}}
        if mode == 'post':
            p['tool_response'] = {'questions': qs, 'answers': {
                q['question']: next((o['label'] for o in q['options'] if o['label'].replace(REC, '') == a), a)
                for q, (*_, a) in zip(qs, popup)}}
        self.run('hooks/popup-log.py', mode, payload=json.dumps(p))

    def ask(self, popup, by_hook):
        """The `ask` lines of a popup (a G1-B `ask` is `pre-gate.py`'s, `run-log.py ask`, in both)."""
        if popup[0][0] == 'G1-B':
            self.l1('ask', 'gate=G1-B', f'q={popup[0][1]}', f'rec={popup[0][2][popup[0][3]]}')
        elif by_hook:
            self.hook('pre', popup)
        else:
            for n, (g, q, ls, r, _a) in enumerate(popup, 1):
                self.l1('ask', f'gate={g}', *([f'qn={n}'] if len(popup) > 1 else []), f'q={q}', f'rec={ls[r]}')

    def answer(self, popup, by_hook):
        if by_hook:
            self.hook('post', popup)
            return
        for n, (g, _q, ls, _r, a) in enumerate(popup, 1):
            self.l1('answer', f'gate={g}', *([f'qn={n}'] if len(popup) > 1 else []), f'choice={a}',
                    *([] if a in ls else ['other=1']))

    def events(self):
        return build_events(read_lines(self.log))


class HookWrittenPopupLinesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()

    def tearDown(self):
        self.tmp.cleanup()

    def rec(self, name):
        return PopupRecorder(self.root / name)

    def test_waiting_is_on_after_the_hook_ask_and_off_after_its_answer(self):
        r = self.rec('a')
        r.ask(SINGLE, True)
        e = r.events()
        self.assertEqual(e.waiting, {'gate': 'Q', 'q': 'Which way should the sample go?'})
        self.assertEqual(e.gates, {'Q': 'wait'})
        r.answer(SINGLE, True)
        e = r.events()
        self.assertIsNone(e.waiting)
        self.assertNotIn('Q', e.gates)
        self.assertEqual(e.answered['Q'], 'Left')

    def test_pairing_by_gate_and_qn_is_the_same_as_in_the_l1_written_log(self):
        result = []
        for name, by_hook in (('hook', True), ('l1', False)):
            r = self.rec(name)
            for popup in (SINGLE, DOUBLE, G1B):
                r.ask(popup, by_hook)
                if popup is DOUBLE:   # the second question is answered first: matched by `qn`, not by order
                    e = r.events()
                    self.assertEqual({x['tx'] for x in e.log if x['k'] == 'popup'},
                                     {'Q Which way should the sample go?', 'Q First of two?', 'Q Second of two?'})
                    self.assertEqual(len(e.waiting or {}), 2)
                r.answer(popup, by_hook)
            e = r.events()
            result.append(([(x['tx'], x['sub']) for x in e.log if x['k'] == 'popup'], e.gates, e.answered, e.waiting))
        self.assertEqual(result[0], result[1])
        popups, gates, answered, waiting = result[0]
        self.assertEqual(popups, [('Q Which way should the sample go?', 'Left'), ('Q First of two?', 'A'),
                                  ('Q Second of two?', 'typed text'), ('G1-B Approve this plan?', 'Approve')])
        self.assertEqual((gates, waiting), ({}, None))

    def test_g1_b_waits_after_the_pregate_ask_and_the_hook_answer_ends_it(self):
        r = self.rec('g')
        r.ask(G1B, True)   # no hook ask for a gate popup: the `ask` is the one `run-log.py ask` wrote
        self.assertEqual(r.events().waiting, {'gate': 'G1-B', 'q': 'Approve this plan?'})
        r.answer(G1B, True)
        e = r.events()
        self.assertEqual((e.waiting, e.answered['G1-B']), (None, 'Approve'))

    def test_a_reused_ask_after_a_cancel_pairs_with_one_answer(self):
        r = self.rec('c')
        r.ask(SINGLE, True)
        r.ask(SINGLE, True)   # the popup was cancelled and shown again: the pending ask is reused
        self.assertEqual(len([x for x in r.events().log if x['k'] == 'popup']), 1)
        r.answer(SINGLE, True)
        e = r.events()
        self.assertEqual([(x['tx'], x['sub']) for x in e.log if x['k'] == 'popup'],
                         [('Q Which way should the sample go?', 'Left')])
        self.assertIsNone(e.waiting)


if __name__ == '__main__':
    unittest.main()
