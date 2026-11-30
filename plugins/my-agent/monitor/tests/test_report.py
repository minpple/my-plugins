"""Report data of one task (`monitor/report.py`, `Registry.get_report`) on the static fixtures in fixtures/report/."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run directly: tests/<name>.py
from monitor.registry import Registry
from monitor.runlog import read_lines

import ma_schema

FINDINGS = Path(__file__).resolve().parents[2] / 'l4-tools-guards' / 'scripts' / 'findings.py'

FIXTURE = Path(__file__).resolve().parent / 'fixtures' / 'report'
PROJECT = FIXTURE / 'project'
FULL, ONLY, FOLLOW = '261102-full-report', '261103-intake-only', '261104-follow-up'
LETTERED = '261125-lettered-steps'
KEYS = {'overview', 'timeline', 'criteria', 'units', 'background_research', 'review', 'plan_review', 'decisions', 'gate_report',
        'verdict', 'gate', 'takeaway', 'review_totals'}
ROUNDS, G1B, G1A, G3, ABORTED, GENERAL = ('261105-review-rounds', '261106-gate-g1b', '261107-gate-g1a', '261108-gate-g3',
                                          '261109-aborted', '261110-general-running')


class ReportEnv:
    """An environment with MA_TASK_DIR=docs/agent and a Registry whose projects list holds the fixture project."""

    def start(self):
        self.tmp = tempfile.TemporaryDirectory()
        tmp = Path(self.tmp.name)
        projects = tmp / 'projects.txt'
        projects.write_text(str(PROJECT) + '\n', encoding='utf-8')
        self.env = mock.patch.dict(os.environ, {'MA_TASK_DIR': 'docs/agent'})
        self.env.start()
        self.registry = Registry(projects, claude_root=tmp / 'claude', prices_file=tmp / 'prices.json')
        self.keys = {t['id']: t['key'] for t in self.registry.list_tasks()}

    def stop(self):
        self.env.stop()
        self.tmp.cleanup()


def temp_copy(name, status=None):
    """(tmp dir object, copy of a fixture task folder, task dict) for tests that edit the files."""
    tmp = tempfile.TemporaryDirectory()
    dst = Path(tmp.name) / name
    shutil.copytree(PROJECT / 'docs' / 'agent' / name, dst)
    return tmp, dst, {'id': name, 'profile': 'dev', 'status': status or 'running', 'key': 'h/' + name}


def snapshot(folder):
    return sorted((str(p.relative_to(folder)), p.stat().st_mtime_ns, p.stat().st_size) for p in folder.rglob('*'))


class ReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = ReportEnv()
        cls.e.start()
        cls.full = cls.e.registry.get_report(cls.e.keys[FULL])

    @classmethod
    def tearDownClass(cls):
        cls.e.stop()

    def test_keys_and_overview(self):
        self.assertEqual(set(self.full), KEYS)
        o = self.full['overview']
        self.assertEqual((o['task'], o['profile'], o['status']), (FULL, 'dev', 'done'))
        self.assertEqual((o['delivered'], o['base'], o['follows'], o['followed_by']),
                         ('commit:abc1234', '0123456', '261101-earlier-task', [FOLLOW]))
        self.assertTrue(o['request'].startswith('--dev Build the full report'))
        self.assertTrue(o['purpose'].startswith('Give the report tests one task'))
        self.assertTrue(o['background'].startswith('Give the report tests one task'))   # no labels: the first paragraph

    def test_base_dash_gives_no_base_commit(self):
        from monitor import report
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / 'a-task'
            task.mkdir()
            (task / 'intake.md').write_text('Status: active\nProfile: dev\n', encoding='utf-8')
            info = {'id': 'a-task', 'profile': 'dev', 'status': 'running'}
            log = task / 'run-log.md'
            log.write_text('2026-11-02 09:00:00 base: commit=- dirty=-\n', encoding='utf-8')
            self.assertIsNone(report.build_report(Path(tmp), task, info, [])['overview']['base'])
            log.write_text('2026-11-02 09:00:00 base: commit=0123456789abcdef dirty=clean\n', encoding='utf-8')
            self.assertEqual(report.build_report(Path(tmp), task, info, [])['overview']['base'], '0123456')

    def test_criteria(self):
        c = self.full['criteria']
        self.assertEqual([r['n'] for r in c], [1, 2, 3])
        self.assertEqual([r['verdict'] for r in c], ['PASS', 'PASS', 'FAIL'])
        self.assertEqual(c[0]['short'], 'The report has eight keys.')
        self.assertEqual(c[0]['title'], 'The report has eight keys. It is read only.')
        self.assertIn('no cost table', c[2]['evidence'])

    def test_units(self):
        u = self.full['units']
        self.assertEqual([(x['id'], x['status'], x['secs']) for x in u], [('u1', 'done', 100), ('u2', 'running', 30)])
        self.assertEqual([x['criteria'] for x in u], [[1, 2, 3], [2, 3]])   # parenthesized numbers are ignored
        self.assertEqual(u[1]['files'], ['P/monitor/server.py', 'P/monitor/tests/test_server.py'])
        self.assertEqual(u[0]['group'], 'group 1 (worktree)')
        self.assertEqual(u[0]['title'], 'Report builder')

    def test_decisions_and_recommended_rate(self):
        d = self.full['decisions']
        self.assertEqual([(x['n'], x['at'], x['gate'], x['choice'], x['picked']) for x in d],
                         [(1, '09:06', 'G1-A', 'Confirm', 'yes'), (2, '09:20', 'G1-B', 'Reject', 'no'),
                          (3, '09:55', 'G3', 'Commit', 'yes')])
        self.assertEqual(self.full['gate_report']['recommended'], {'picked': 2, 'counted': 3})

    def test_cost_stretches_from_tally(self):
        cost = self.full['timeline']['cost']
        self.assertEqual(cost[0], {'steps': '1 Intake, 2 Explore-Scope', 'span': '09:00-09:10', 'usd': None, 'tokens': 1000})
        self.assertEqual(cost[1]['usd'], 2.5)
        self.assertEqual(cost[1]['tokens'], 2500)

    def test_cost_from_run_log_without_tally(self):
        from monitor import report
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / 'a-task'
            task.mkdir()
            (task / 'intake.md').write_text('Status: active\nProfile: dev\n', encoding='utf-8')
            (task / 'run-log.md').write_text(
                '2026-11-02 09:00:00 step: n=1 name=Intake\n2026-11-02 09:05:00 cost: usd=1.00 session=s\n'
                '2026-11-02 09:06:00 step: n=2 name=Plan\n2026-11-02 09:20:00 cost: usd=4.00 session=s\n', encoding='utf-8')
            data = report.build_report(Path(tmp), task, {'id': 'a-task', 'profile': 'dev', 'status': 'running'}, [])
        self.assertEqual([(c['steps'], c['usd']) for c in data['timeline']['cost']], [('1A Intake', None), ('1B Plan', 3.0)])
        self.assertEqual(data['timeline']['cost'][0]['span'], '09:00-09:05')

    def test_plan_review_runs(self):
        old = ('run', 'verdict', 'blockers', 'should_fix', 'nitpicks')
        self.assertEqual([{k: r[k] for k in old} for r in self.full['plan_review']], [
            {'run': 1, 'verdict': 'REVISE', 'blockers': 1, 'should_fix': 1, 'nitpicks': 0},
            {'run': 2, 'verdict': 'READY FOR APPROVAL', 'blockers': 0, 'should_fix': 0, 'nitpicks': 2}])

    def test_review_marks(self):
        r = self.full['review']
        self.assertEqual(r['blockers'], 0)
        a, b = r['findings']
        self.assertEqual((a['sev'], a['applied'], 'mark' in a), ('SHOULD-FIX', True, False))
        self.assertEqual((b['sev'], b['applied'], b['mark']), ('NITPICK', False, 'new'))
        self.assertEqual(a['where'], 'monitor/monitor/report.py:40')

    def test_gate_report(self):
        g = self.full['gate_report']
        self.assertEqual(len(g['summary']), 2)
        self.assertEqual([(i['level'], i['strength']) for i in g['improvements']], [('L1', 'weak'), ('L1', 'clear')])

    def test_timeline(self):
        t = self.full['timeline']
        self.assertEqual([s['n'] for s in t['steps']], [1, 2, 3, 4, 5, 7, 5, 7, 8])   # repeats kept, in order
        s0 = t['steps'][0]
        self.assertEqual({k: s0[k] for k in ('n', 'name', 'start', 'end', 'secs')},
                         {'n': 1, 'name': 'Intake', 'start': '2026-11-02T09:00:00', 'end': '2026-11-02T09:02:00', 'secs': 120})
        self.assertEqual((s0['left'], s0['width']), (0.0, 4.0))
        self.assertEqual([b['row'] for b in t['backs']], [3, 5])   # revision in Plan-Review; first Verify, not the second
        self.assertEqual([b['slot'] for b in t['backs']], [0, 0])
        self.assertEqual((t['slots'], t['chart_end']), (1, '2026-11-02T09:50:00'))
        self.assertEqual(t['gates'], [{'id': 'G1-A', 'at': '2026-11-02T09:05:00'}, {'id': 'G1-B', 'at': '2026-11-02T09:20:00'},
                                      {'id': 'G3', 'at': '2026-11-02T09:50:00'}])
        self.assertEqual([(b['from'], b['to'], b['at']) for b in t['backs']],
                         [(4, 3, '2026-11-02T09:14:00'), (7, 5, '2026-11-02T09:33:00')])
        self.assertTrue(t['backs'][0]['why'].startswith('Plan Review REVISE'))
        self.assertEqual(t['end'], '2026-11-02T09:50:00')
        self.assertEqual(t['wait'], {'step': 8, 'from': '2026-11-02T09:50:00', 'until': '2026-11-02T09:55:00'})

    def test_intake_only(self):
        data = self.e.registry.get_report(self.e.keys[ONLY])
        self.assertEqual(set(data), KEYS)
        o = data['overview']
        self.assertEqual((o['task'], o['profile'], o['status']), (ONLY, 'dev', 'running'))
        self.assertEqual((o['delivered'], o['base'], o['follows'], o['followed_by'], o['purpose']), (None, None, None, [], None))
        self.assertTrue(o['request'].startswith('--dev add a thing'))
        self.assertTrue(all(data[k] is None for k in KEYS - {'overview'}))
        self.assertEqual((o['background'], o['purpose']), (None, None))

    def report(self, name):
        return self.e.registry.get_report(self.e.keys[name])

    def test_lettered_log_steps(self):
        t = self.report(LETTERED)['timeline']
        self.assertEqual([s['n'] for s in t['steps']], [1, 2, 3, 4, 5, 7, 8])
        self.assertEqual([s['name'] for s in t['steps']],
                         ['Intake', 'Explore-Scope', 'Plan', 'Plan-Review', 'Execute', 'Verify', 'Review-Deliver'])
        self.assertEqual([g['id'] for g in t['gates']], ['G1-A', 'G1-B'])

    def test_counts_table_does_not_change_review_findings(self):
        from monitor import report
        tmp, task, info = temp_copy(ROUNDS, 'done')
        with tmp:
            plain = report.build_report(PROJECT, task, info, [])
            path = task / 'review.md'
            text = path.read_text(encoding='utf-8')
            first, rest = text.split('\n', 1)
            path.write_text(first + '\n\n## Counts\n| Round | BLOCKER | SHOULD-FIX | NITPICK |\n|---|---|---|---|\n'
                            '| 1 | 1 | 1 | 2 |\n| 2 | 0 | 1 | 3 |\n' + rest, encoding='utf-8')
            counted = report.build_report(PROJECT, task, info, [])
        self.assertEqual(counted['review'], plain['review'])
        self.assertEqual(counted['review_totals'], plain['review_totals'])

    def test_background_purpose_labeled(self):
        o = self.report(ROUNDS)['overview']
        self.assertEqual(o['background'], 'The export command writes one file per run and overwrites the last one.')
        self.assertEqual(o['purpose'], 'Keep every export by adding a dated name, and ship it as 1.4.0.')

    def test_background_purpose_unlabeled(self):
        o = self.report(G1A)['overview']
        self.assertEqual((o['background'], o['purpose']),
                         ('The export command lists nothing about earlier runs.', 'Show the export history in the CLI.'))

    def test_background_purpose_general(self):
        o = self.report(GENERAL)['overview']
        self.assertEqual((o['background'], o['purpose']), (None, 'Collect the release notes into one page.'))
        self.assertEqual([c['n'] for c in self.report(GENERAL)['criteria']], [1, 2])

    def test_review_totals_cumulative(self):
        self.assertEqual(self.report(ROUNDS)['review_totals'], {
            'BLOCKER': {'found': 1, 'fixed': 1, 'open': 0}, 'SHOULD-FIX': {'found': 2, 'fixed': 2, 'open': 0},
            'NITPICK': {'found': 3, 'fixed': 1, 'open': 2}, 'rounds': 2})

    def test_review_totals_single_round(self):
        self.assertEqual(self.full['review_totals'], {
            'BLOCKER': {'found': 0, 'fixed': 0, 'open': 0}, 'SHOULD-FIX': {'found': 1, 'fixed': 1, 'open': 0},
            'NITPICK': {'found': 1, 'fixed': 0, 'open': 1}, 'rounds': 1})

    def totals(self, round1, round2, log=''):
        """review_totals of a temp copy of the rounds task with the two rounds and the run-log replaced."""
        from monitor import report
        tmp, task, info = temp_copy(ROUNDS, 'done')
        with tmp:
            (task / 'archive' / '261105-101500-run1' / 'review.md').write_text(round1, encoding='utf-8')
            (task / 'review.md').write_text(round2, encoding='utf-8')
            if log is not None:
                (task / 'run-log.md').write_text(
                    '2026-11-05 10:20:00 step: n=8 name=Review-Deliver rev=0 session=s1\n' + log, encoding='utf-8')
            return report.build_report(PROJECT, task, info, [])['review_totals']

    def test_carried_counted_once(self):
        t = self.totals('BLOCKER 0\n\n## Findings\n- NITPICK a.py:1 x (new)\n',
                        'BLOCKER 0\n\n## Findings\n- NITPICK a.py:1 x (carried)\n')
        self.assertEqual(t['NITPICK'], {'found': 1, 'fixed': 0, 'open': 1})

    def test_carried_without_earlier_round(self):
        t = self.totals('BLOCKER 0\n\n## Findings\n- NITPICK a.py:1 x (new)\n',
                        'BLOCKER 0\n\n## Findings\n- NITPICK b.py:2 y (carried)\n- NITPICK a.py:1 x (carried)\n\n'
                        '## Applied after review\n- b.py:2 done\n')
        self.assertEqual(t['NITPICK'], {'found': 2, 'fixed': 1, 'open': 1})   # never below 0 fixed

    def test_fix_line_before_last_review_ignored(self):
        from monitor import report
        tmp, task, info = temp_copy(ROUNDS, 'done')
        with tmp:
            log = task / 'run-log.md'
            rows = log.read_text(encoding='utf-8').splitlines()
            fix = next(r for r in rows if 'Review NITPICK src/app.py:88' in r)
            rows.remove(fix)
            rows.insert(max(i for i, r in enumerate(rows) if 'n=8' in r), fix)   # now before the last step 8
            text = '\n'.join(rows) + '\n'
            log.write_text(text, encoding='utf-8')
            t = report.build_report(PROJECT, task, info, [])['review_totals']
        self.assertEqual(t['NITPICK'], {'found': 3, 'fixed': 0, 'open': 3})

    def findings(self, task, file):
        """(counts {sev: (found, fixed, open)}, open lines) printed by findings.py for one task folder."""
        r = subprocess.run([sys.executable, str(FINDINGS), '--task', str(task), '--file', file], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        rows = [[c.strip() for c in l.strip('|').split('|')] for l in r.stdout.splitlines() if l.startswith('| ') and l[2:3] in 'BSN']
        opens = [l[2:] for l in r.stdout.splitlines() if l.startswith('- ')]
        cells = lambda row: [[int(x) for x in c.split('/')] for c in row[1:]]   # per round: Found, Fixed, Open
        return {row[0]: (sum(cells(row)[0]), sum(cells(row)[1]), cells(row)[2][-1]) for row in rows if row[0] != 'Severity'}, opens

    def test_findings_command_equals_review_totals(self):
        """The counts of findings.py are the Report tab's review_totals, the open lines its open items."""
        for name in (ROUNDS, G3, FULL):
            task = PROJECT / 'docs' / 'agent' / name
            counts, opens = self.findings(task, 'review')
            totals = self.report(name)['review_totals']
            # the table's Found counts a finding again in each round that lists it; the totals count it once
            self.assertEqual({s: (c[1] + c[2], c[1], c[2]) for s, c in counts.items()},
                             {s: (totals[s]['found'], totals[s]['fixed'], totals[s]['open']) for s in ma_schema.SEVERITIES}, name)
            pairs = [(l.kind, l.f) for l in read_lines(task / 'run-log.md')]
            _totals, items = ma_schema.review_state(task, (task / 'review.md').read_text(encoding='utf-8'), pairs)
            self.assertEqual(opens, [f'{s} {w} {b}'.rstrip() for s, w, b, _m in items] or ['none'], name)
            self.assertEqual(sum(totals[s]['open'] for s in ma_schema.SEVERITIES), len(items) if items else 0, name)

    def test_criterion_tag_shows_as_marker(self):
        """The Report tab and the G3 gate show ` · criterion <n>` and no raw tag; findings.py prints the same open items."""
        from monitor import report
        tmp, task, info = temp_copy(G3, 'running')
        with tmp:
            (task / 'review.md').write_text(
                'BLOCKER 0\n\n## Findings\n- SHOULD-FIX src/cli.py:30 no unit → add one [criterion 2, 5]\n'
                '- SHOULD-FIX src/util.py:8 two helpers [criterion none]\n- NITPICK src/app.py:70 long line (new)\n', encoding='utf-8')
            built = report.build_report(PROJECT, task, info, [])
            _counts, opens = self.findings(task, 'review')
        texts = [f['text'] for f in built['review']['findings']]
        self.assertEqual(texts, ['no unit → add one · criterion 2, 5', 'two helpers', 'long line'])
        self.assertEqual(built['review']['findings'][2]['mark'], 'new')
        open_items = built['gate']['review']['open']
        self.assertEqual([i['text'] for i in open_items], texts)
        self.assertFalse(any('[criterion' in i['text'] for i in open_items))
        self.assertEqual(opens, [f"{i['sev']} {i['where']} {i['text']}" for i in open_items])

    def test_review_finding_keeps_plan_mark(self):
        """A `[plan]` mark stays in the open item's text in the Report tab and the G3 gate; the counts do not change."""
        from monitor import report
        plain = ('BLOCKER 0\n\n## Findings\n- SHOULD-FIX src/cli.py:30 no unit → add one [criterion 2]\n'
                 '- SHOULD-FIX src/util.py:8 two helpers [criterion none]\n- NITPICK src/app.py:70 long line (new)\n')
        marked = ('BLOCKER 0\n\n## Findings\n- SHOULD-FIX src/cli.py:30 no unit → add one [plan] [criterion 2]\n'
                  '- SHOULD-FIX src/util.py:8 two helpers [criterion none]\n- NITPICK src/app.py:70 long line [plan] (new)\n')
        built = {}
        tmp, task, info = temp_copy(G3, 'running')
        with tmp:
            for name, text in (('plain', plain), ('marked', marked)):
                (task / 'review.md').write_text(text, encoding='utf-8')
                built[name] = report.build_report(PROJECT, task, info, [])
            _counts, opens = self.findings(task, 'review')
        texts = [f['text'] for f in built['marked']['review']['findings']]
        self.assertEqual(texts, ['no unit → add one [plan] · criterion 2', 'two helpers', 'long line [plan]'])
        self.assertEqual(built['marked']['review']['findings'][2]['mark'], 'new')
        self.assertEqual(built['marked']['review']['blockers'], built['plain']['review']['blockers'])
        self.assertEqual(built['marked']['review_totals'], built['plain']['review_totals'])
        open_items = built['marked']['gate']['review']['open']
        self.assertEqual([i['text'] for i in open_items], texts)
        self.assertEqual(len(open_items), len(built['plain']['gate']['review']['open']))
        self.assertEqual(opens, [f"{i['sev']} {i['where']} {i['text']}" for i in open_items])

    def test_findings_command_equals_plan_review_entry(self):
        from monitor import report
        tmp, task, info = temp_copy(ROUNDS, 'done')
        with tmp:
            log = task / 'run-log.md'
            log.write_text(log.read_text(encoding='utf-8') +
                           '2026-11-05 10:40:00 fix: what="Plan Review NITPICK plan.md:50 heading" files=plan.md before=G1-B\n', encoding='utf-8')
            counts, _opens = self.findings(task, 'plan-review')
            runs = report.build_report(PROJECT, task, info, [])['plan_review']
        # findings.py counts every run: found is the sum over the runs, open is what the latest run leaves open
        self.assertGreater(len(runs), 1)
        self.assertEqual({s: c[0] for s, c in counts.items()}, {s: sum(r['found'][s] for r in runs) for s in ma_schema.SEVERITIES})
        self.assertEqual({s: c[2] for s, c in counts.items()},
                         {s: runs[-1]['found'][s] - runs[-1]['fixed'][s] for s in ma_schema.SEVERITIES})
        self.assertEqual((runs[-1]['found']['SHOULD-FIX'], runs[-1]['fixed']['SHOULD-FIX'], counts['NITPICK']), (1, 1, (1, 1, 0)))
        counts, opens = self.findings(PROJECT / 'docs' / 'agent' / ROUNDS, 'plan-review')   # without the fix line: the nitpick is declined
        self.assertEqual((counts['NITPICK'], opens), ((1, 0, 1), ['NITPICK plan.md:50 A heading could be shorter.']))

    def test_short_path_decision_counts_as_fixed(self):
        """A Decisions line with the file name and line fixes an absolute-path finding, in the Report tab and in findings.py."""
        from monitor import report
        tmp, task, info = temp_copy(ROUNDS, 'done')
        with tmp:
            (task / 'plan-review.md').write_text(
                'READY FOR APPROVAL\nRun: 3\n\n## Findings\n- SHOULD-FIX /a/rules/scope.md:14 text [ask person]\n- NITPICK /a/b.md:2 other\n\n'
                '## Decisions\n- SHOULD-FIX scope.md:14 text → applied by L1\n- NITPICK ope.md:2 other → applied by L1\n', encoding='utf-8')
            counts, _opens = self.findings(task, 'plan-review')
            runs = report.build_report(PROJECT, task, info, [])['plan_review']
        self.assertEqual(runs[-1]['fixed'], {'BLOCKER': 0, 'SHOULD-FIX': 1, 'NITPICK': 0})
        self.assertEqual(runs[-1]['found'], {'BLOCKER': 0, 'SHOULD-FIX': 1, 'NITPICK': 1})
        self.assertEqual(counts['SHOULD-FIX'][2], 0)
        self.assertEqual(counts['NITPICK'][2], 1)

    def test_g3_answer_by_l1(self):
        """A G3 answer `by=L1` is a delegated decision row and marks the wait; a person's answer does not."""
        from monitor import report
        base = ('2026-11-08 11:30:00 step: n=8 name=Review-Deliver\n2026-11-08 11:40:00 ask: gate=G3 q="Commit?" rec=Commit\n'
                '2026-11-08 11:50:00 answer: gate=G3 choice=Commit%s\n')
        for suffix, by in ((' by=L1', 'L1'), ('', None)):
            tmp, task, info = temp_copy(G3, 'done')
            with tmp:
                (task / 'run-log.md').write_text(base % suffix, encoding='utf-8')
                data = report.build_report(PROJECT, task, info, [])
            self.assertEqual(data['decisions'][-1]['picked'], 'delegated' if by else 'yes')
            self.assertEqual(data['timeline']['wait'].get('by'), by)
            self.assertEqual('by' in data['timeline']['wait'], bool(by))

    def test_plan_review_found_fixed(self):
        a, b = self.report(ROUNDS)['plan_review']
        self.assertEqual((a['found'], a['fixed']), ({'BLOCKER': 1, 'SHOULD-FIX': 2, 'NITPICK': 0}, {'BLOCKER': 1, 'SHOULD-FIX': 0, 'NITPICK': 0}))
        self.assertEqual((b['found'], b['fixed']), ({'BLOCKER': 0, 'SHOULD-FIX': 1, 'NITPICK': 1}, {'BLOCKER': 0, 'SHOULD-FIX': 1, 'NITPICK': 0}))

    def test_gate_g1a(self):
        g = self.report(G1A)['gate']
        self.assertEqual(g, {'id': 'G1-A', 'at': '2026-11-07T09:05:00', 'q': 'Scope confirmation: 261107-gate-g1a',
                             'purpose': 'Show the export history in the CLI.', 'criteria': 4,
                             'non_goals': ['No change to the file format.', 'No GUI.'],
                             'background_research': None})

    def test_gate_g1b(self):
        g = self.report(G1B)['gate']
        self.assertEqual((g['id'], g['at'], g['q']), ('G1-B', '2026-11-06T10:20:00', 'Plan approval: 261106-gate-g1b'))
        self.assertEqual(g['summary'], 'Two coder units: the dated file name, then the docs.')
        self.assertEqual(g['units'], [{'id': 'u1', 'title': 'Dated export names', 'group': 'group 1'},
                                      {'id': 'u2', 'title': 'Docs', 'group': 'group 2'}])
        self.assertEqual(g['groups'], 2)
        self.assertIsNone(g['background_research'])
        self.assertEqual(g['estimate'], ['Subagents: 6 (2 my-agent:coder plus 4 judges).', 'Workflow: none.'])
        self.assertEqual(g['models'], {'preset': 'standard (definition values)', 'recommendation': None, 'rows': [
            {'agent': 'architect', 'model': 'opus', 'effort': 'high', 'note': ''},
            {'agent': 'coder', 'model': 'sonnet', 'effort': 'medium', 'note': ''}]})
        self.assertEqual(g['prototype'], f'/api/tasks/{self.e.keys[G1B]}/prototype')

    def test_gate_g1b_without_prototype(self):
        from monitor import report
        tmp, task, info = temp_copy(G1B)
        with tmp:
            (task / 'prototype' / 'index.html').unlink()
            g = report.build_report(PROJECT, task, info, [])['gate']
        self.assertIsNone(g['prototype'])

    def test_gate_g1b_summary_fallback(self):
        from monitor import report
        tmp, task, info = temp_copy(G1B)
        with tmp:
            plan = task / 'plan.md'
            original = plan.read_text(encoding='utf-8')
            base = report.build_report(PROJECT, task, info, [])['gate']
            for lead in ('', 'Profile: dev. Completion criteria 1-3 are in scope.md (confirmed).\n\n'):
                plan.write_text(original.replace('Two coder units: the dated file name, then the docs.\n\n', lead), encoding='utf-8')
                g = report.build_report(PROJECT, task, info, [])['gate']
                self.assertIsNone(g['summary'])
                self.assertEqual({k: v for k, v in g.items() if k != 'summary'}, {k: v for k, v in base.items() if k != 'summary'})

    def test_gate_g3(self):
        g = self.report(G3)['gate']
        self.assertEqual((g['id'], g['at']), ('G3', '2026-11-08T11:40:00'))
        self.assertEqual(g['verify'], {'verdict': 'ALL PASS', 'run': 1, 'pass': 4, 'total': 4, 'failed': []})
        self.assertEqual(g['review']['blockers'], 0)
        self.assertEqual(g['review']['totals']['SHOULD-FIX'], {'found': 1, 'fixed': 0, 'open': 1})
        self.assertEqual([(i['sev'], i['where'], i['mark']) for i in g['review']['open']],
                         [('SHOULD-FIX', 'src/cli.py:30', 'new'), ('NITPICK', 'src/app.py:70', 'new'), ('NITPICK', 'src/cli.py:12', None)])
        self.assertEqual(g['review']['open'][0]['text'], 'The count line has no unit.')

    def test_gate_g3_without_files(self):
        from monitor import report
        tmp, task, info = temp_copy(G3)
        with tmp:
            (task / 'verify.md').unlink()
            (task / 'review.md').unlink()
            g = report.build_report(PROJECT, task, info, [])['gate']
        self.assertEqual((g['id'], g['verify'], g['review']), ('G3', None, None))

    def test_gate_null_when_answered(self):
        self.assertIsNone(self.full['gate'])
        self.assertIsNone(self.report(GENERAL)['gate'])
        self.assertIsNone(self.report(ROUNDS)['gate'])

    def test_gate_null_when_not_running(self):
        from monitor import report
        tmp, task, info = temp_copy(ROUNDS, 'done')
        with tmp:
            with open(task / 'run-log.md', 'a', encoding='utf-8') as f:
                f.write('2026-11-05 10:40:00 ask: gate=G3 q="Again" rec=Commit session=s1\n')
            self.assertIsNone(report.build_report(PROJECT, task, info, [])['gate'])
        self.assertIsNone(self.report(ABORTED)['gate'])   # an open G1b ask, but the task is stopped

    def test_gate_latest_ask_wins(self):
        from monitor import report
        tmp, task, info = temp_copy(G1B)
        with tmp:
            with open(task / 'run-log.md', 'a', encoding='utf-8') as f:
                f.write('2026-11-06 10:30:00 ask: gate=G3 q="Later" rec=Commit session=s1\n')
            self.assertEqual(report.build_report(PROJECT, task, info, [])['gate']['id'], 'G3')

    def test_verdict_done(self):
        v = self.report(ROUNDS)['verdict']
        self.assertEqual(v, {'status': 'done', 'delivered': 'commit:abc1234', 'commit': 'abc1234', 'tag': None, 'reason': None,
                             'step': None, 'criteria': {'pass': 3, 'total': 3}, 'secs': 5160, 'usd': 12.4})

    def test_verdict_counts_only_the_criteria_rows(self):
        """verify.md may judge `Scope change:` lines after the criteria; those rows never raise the pass count above the total."""
        from monitor import report
        tmp, task, info = temp_copy(ROUNDS)
        with tmp:
            with open(task / 'verify.md', 'a', encoding='utf-8') as f:
                f.write('- 4. PASS the theme switch\n- 5. PASS the banner colors\n')
            self.assertEqual(report.build_report(PROJECT, task, info, [])['verdict']['criteria'], {'pass': 3, 'total': 3})
        tmp, task, info = temp_copy(G3)
        with tmp:
            with open(task / 'verify.md', 'a', encoding='utf-8') as f:
                f.write('- 9. PASS a scope change line\n')
            gate = report.build_report(PROJECT, task, info, [])['gate']
            self.assertEqual(gate['verify']['pass'], gate['verify']['total'])

    def test_verdict_aborted(self):
        v = self.report(ABORTED)['verdict']
        self.assertEqual((v['status'], v['reason'], v['step']), ('aborted', 'the person stopped it to split the work', {'n': 3, 'name': 'Plan'}))
        self.assertEqual((v['commit'], v['tag'], v['usd']), (None, None, None))

    def test_verdict_abort_line_reason(self):
        from monitor import report
        tmp, task, info = temp_copy(ABORTED, 'stopped')
        with tmp:
            with open(task / 'run-log.md', 'a', encoding='utf-8') as f:
                f.write('2026-11-09 10:00:00 abort: why="split into two tasks"\n')
            self.assertEqual(report.build_report(PROJECT, task, info, [])['verdict']['reason'], 'split into two tasks')

    def test_verdict_running_no_gate(self):
        data = self.report(GENERAL)
        v = data['verdict']
        self.assertEqual((v['status'], v['step'], v['delivered'], v['secs']), ('running', {'n': 5, 'name': 'Execute'}, None, 3900))
        self.assertIsNone(data['gate'])

    def test_takeaway_lines(self):
        t = self.report(ROUNDS)['takeaway']
        self.assertEqual(t['scope'], {'criteria': 3, 'pass': 3, 'units': 2, 'units_done': 2, 'verify_run': 2, 'plan_rewrites': 1})
        self.assertEqual(t['delivered'], {'status': 'done', 'delivered': 'commit:abc1234', 'commit': 'abc1234', 'step': None})
        self.assertEqual(t['next'], {'text': 'Record the cost of the Intake stretch.', 'clear': 1, 'weak': 2})

    def test_takeaway_next_weak_first_item(self):
        from monitor import report
        tmp, task, info = temp_copy(ROUNDS, 'done')
        with tmp:
            gr = task / 'gate-report.md'
            gr.write_text(gr.read_text(encoding='utf-8').replace('- [L1, clear]', '- [L1, weak]'), encoding='utf-8')
            n = report.build_report(PROJECT, task, info, [])['takeaway']['next']
        self.assertEqual(n, {'text': 'Put a short summary in the G3 popup.', 'clear': 0, 'weak': 3})

    def test_no_token_label_in_new_keys(self):
        for name in (ROUNDS, G1B, G3):
            data = self.report(name)
            for key in ('verdict', 'gate', 'takeaway', 'review_totals'):
                self.assertNotIn('token', str(data[key]).lower())

    def test_followed_by_and_unknown_key(self):
        self.assertEqual(self.e.registry.get_report(self.e.keys[FOLLOW])['overview']['follows'], FULL)
        self.assertIsNone(self.e.registry.get_report('deadbeef/nope'))

    def test_read_only(self):
        before = snapshot(PROJECT)
        for key in self.e.keys.values():
            self.e.registry.get_report(key)
        self.assertEqual(snapshot(PROJECT), before)



class CarriedVerifyTest(unittest.TestCase):
    """Carried lines of a rerun's verify.md count as PASS in the criteria rows, the G3 gate and the takeaway."""

    def test_carried_rows_are_pass(self):
        from monitor import report
        tmp, task, info = temp_copy(FULL, 'done')
        with tmp:
            (task / 'verify.md').write_text('Verdict: ALL PASS\nRun: 2\n- 1. PASS (carried from Run 1) report.py:10 keys\n'
                                            '- 2. PASS (carried from Run 1) server.py:5 endpoint\n- 3. PASS gate-tally.md:4 table\n',
                                            encoding='utf-8')
            d = report.build_report(PROJECT, task, info, [])
        self.assertEqual([c['verdict'] for c in d['criteria']], ['PASS', 'PASS', 'PASS'])
        self.assertTrue(d['criteria'][0]['evidence'].startswith('(carried from Run 1)'))
        self.assertEqual(d['takeaway']['scope']['pass'], 3)
        self.assertEqual(d['takeaway']['scope']['verify_run'], 2)

    def test_carried_rows_count_in_the_g3_gate(self):
        from monitor import report
        tmp, task, info = temp_copy(G3)
        with tmp:
            (task / 'verify.md').write_text('Verdict: ALL PASS\nRun: 2\n' + ''.join(
                f'- {n}. PASS (carried from Run 1) a.py:{n} ok\n' for n in (1, 2, 3)) + '- 4. PASS b.py:4 fixed\n',
                encoding='utf-8')
            v = report.build_report(PROJECT, task, info, [])['gate']['verify']
        self.assertEqual(v, {'verdict': 'ALL PASS', 'run': 2, 'pass': 4, 'total': 4, 'failed': []})


class KoCopyTest(unittest.TestCase):
    """The Korean copy adds `*_ko` fields only for items whose sha matches the English source."""

    def build(self, edit=None):
        import json
        import ma_schema
        from monitor import report
        tmp, task, info = temp_copy(FULL, 'done')
        with tmp:
            scope, plan = ((task / n).read_text(encoding='utf-8') for n in ('scope.md', 'plan.md'))
            src = ma_schema.ko_sources(scope, plan)
            items = {k: {'sha': ma_schema.text_sha(en), 'ko': '한국어 ' + k + '.'} for k, en in src.items()}
            if edit is not None:
                (task / 'report-ko.json').write_text(json.dumps({'items': items}, ensure_ascii=False), encoding='utf-8')
                edit(task)
            return report.build_report(PROJECT, task, info, []), src

    def test_no_copy_no_fields(self):
        d, _src = self.build()
        self.assertEqual(set(d), KEYS)
        self.assertNotIn('background_ko', d['overview'])
        self.assertFalse(any('title_ko' in c for c in d['criteria']))
        self.assertFalse(any('title_ko' in u for u in d['units']))

    def test_matching_copy(self):
        d, src = self.build(lambda task: None)
        self.assertEqual(set(d), KEYS)                              # still all thirteen keys
        o = d['overview']
        self.assertEqual((o['background_ko'], o['purpose_ko']), ('한국어 background.', '한국어 purpose.'))
        c = d['criteria'][0]
        self.assertEqual((c['title_ko'], c['short_ko']), ('한국어 c1.', '한국어 c1.'))
        self.assertEqual(d['units'][0]['title_ko'], '한국어 u1.')
        self.assertEqual(c['title'], src['c1'])                     # the English stays beside it

    def test_stale_item_falls_back_alone(self):
        def edit(task):
            scope = (task / 'scope.md').read_text(encoding='utf-8')
            (task / 'scope.md').write_text(scope.replace('The report has eight keys.', 'The report has twelve keys.', 1),
                                           encoding='utf-8')
        d, _src = self.build(edit)
        self.assertNotIn('title_ko', d['criteria'][0])              # c1 changed after the copy
        self.assertEqual(d['criteria'][1]['title_ko'], '한국어 c2.')
        self.assertEqual(d['units'][0]['title_ko'], '한국어 u1.')

    def test_broken_copy_is_ignored(self):
        d, _src = self.build(lambda task: (task / 'report-ko.json').write_text('{oops', encoding='utf-8'))
        self.assertNotIn('purpose_ko', d['overview'])


HEAD = '2026-11-22 %s '


class TimelineRowsTest(unittest.TestCase):
    """Return rows, slots and row ends of `_timeline`, on run-logs built in a temp folder."""

    def tl(self, *rows, status='running'):
        from monitor import report
        with tempfile.TemporaryDirectory() as tmp:
            task = Path(tmp) / 'a-task'
            task.mkdir()
            (task / 'intake.md').write_text('Status: active\nProfile: dev\n', encoding='utf-8')
            (task / 'run-log.md').write_text(''.join(HEAD % t + body + '\n' for t, body in rows), encoding='utf-8')
            data = report.build_report(Path(tmp), task, {'id': 'a-task', 'profile': 'dev', 'status': status}, [])
        return data['timeline']

    def check_widths(self, t):
        from datetime import datetime
        steps = t['steps']
        t0 = datetime.fromisoformat(steps[0]['start'])
        span = max(1, (datetime.fromisoformat(t['chart_end']) - t0).total_seconds())
        for s in steps:
            self.assertGreaterEqual(s['secs'], 0)
            self.assertLessEqual(s['left'] + s['width'], 100 + 1e-9)
            self.assertLessEqual(s['start'], s['end'])
            self.assertLessEqual(s['end'], t['chart_end'])
            self.assertLess(abs(s['width'] - 100 * s['secs'] / span), 2e-3)

    def test_back_row_per_run(self):
        rows = [('09:00:00', 'step: n=5 name=Execute')]
        for i in range(3):
            rows += [(f'09:{10 + i * 10}:00', 'step: n=7 name=Verify'), (f'09:{15 + i * 10}:00', 'step: n=5 name=Execute back="FAIL %d"' % i)]
        rows += [('09:40:00', 'step: n=7 name=Verify'), ('09:45:00', 'step: n=8 name=Review-Deliver')]
        t = self.tl(*rows)
        self.assertEqual([s['n'] for s in t['steps']], [5, 7, 5, 7, 5, 7, 5, 7, 8])
        self.assertEqual([(b['row'], b['slot']) for b in t['backs']], [(1, 0), (3, 0), (5, 0)])
        self.assertNotIn(7, [b['row'] for b in t['backs']])

    def test_two_returns_one_row(self):
        t = self.tl(('09:00:00', 'step: n=7 name=Verify'), ('09:02:00', 'revision: rev=0 to=2 why="x"'),
                    ('09:03:00', 'step: n=5 name=Execute back="y"'))
        self.assertEqual([(b['row'], b['slot']) for b in t['backs']], [(0, 0), (0, 1)])
        self.assertEqual(t['slots'], 2)

    def test_mark_after_bar_at_chart_end(self):
        t = self.tl(('09:00:00', 'step: n=3 name=Plan'), ('09:10:00', 'step: n=4 name=Plan-Review'),
                    ('09:20:00', 'revision: rev=0 before=G1b why="r"'))
        last = t['steps'][-1]
        self.assertAlmostEqual(last['left'] + last['width'], 100, places=6)
        self.assertEqual(t['backs'][0]['row'], len(t['steps']) - 1)
        self.assertGreaterEqual(t['slots'], 1)

    def test_mark_after_short_bar(self):
        t = self.tl(('09:00:00', 'step: n=5 name=Execute'), ('09:30:00', 'step: n=7 name=Verify'),
                    ('09:30:03', 'step: n=5 name=Execute back="f"'), ('09:40:00', 'step: n=7 name=Verify'))
        s = t['steps'][1]
        self.assertEqual(s['secs'], 3)
        self.assertTrue(0 < s['width'] < 1)
        self.assertLessEqual(s['left'] + s['width'], 100 + 1e-9)
        self.assertEqual(t['backs'][0]['row'], 1)

    def test_revision_returns(self):
        t = self.tl(('09:00:00', 'step: n=4 name=Plan-Review'), ('09:01:00', 'revision: rev=0 before=G1b why="a"'),
                    ('09:02:00', 'revision: rev=0 to=1 why="b"'), ('09:03:00', 'revision: rev=0 to=2 why="c"'))
        self.assertEqual([b['to'] for b in t['backs']], [3, 2, 3])
        self.assertEqual([(b['row'], b['slot']) for b in t['backs']], [(0, 0), (0, 1), (0, 2)])

    def test_return_before_any_step(self):
        t = self.tl(('09:00:00', 'revision: rev=0 before=G1b why="a"'),
                    ('09:01:00', 'step: n=5 name=Execute back="b"'), ('09:02:00', 'step: n=7 name=Verify'))
        self.assertEqual(len(t['backs']), 2)
        self.assertTrue(all(b['row'] is None and b['slot'] is None for b in t['backs']))
        self.assertEqual(t['slots'], 0)

    def test_no_return(self):
        t = self.tl(('09:00:00', 'step: n=5 name=Execute'), ('09:05:00', 'step: n=7 name=Verify'))
        self.assertEqual((t['backs'], t['slots']), ([], 0))

    def test_mixed_log_gives_one_ordered_step_list(self):
        """Old numeric step lines followed by lettered ones: one step list, no error."""
        t = self.tl(('09:00:00', 'step: n=1 name=Intake'), ('09:01:00', 'step: n=2 name=Explore-Scope'),
                    ('09:02:00', 'step: n=2A name=Plan'), ('09:03:00', 'step: n=2B name=Plan-Review'),
                    ('09:04:00', 'step: n=3A name=Execute'), ('09:05:00', 'step: n=4A name=Verify'))
        self.assertEqual([s['n'] for s in t['steps']], [1, 2, 3, 4, 5, 7])
        self.assertEqual([s['name'] for s in t['steps']], ['Intake', 'Explore-Scope', 'Plan', 'Plan-Review', 'Execute', 'Verify'])

    def test_pending_gate_of_old_and_new_ask_is_g1_b(self):
        from monitor import report
        from monitor.runlog import read_lines
        for gate in ('G1b', 'G1-B'):
            with tempfile.TemporaryDirectory() as tmp:
                log = Path(tmp) / 'run-log.md'
                log.write_text(HEAD % '09:00:00' + f'ask: gate={gate} q="Plan?" rec=Approve\n', encoding='utf-8')
                ask = report._waiting_gate(read_lines(log))
                self.assertEqual(report.ma_schema.gate_name(ask.f['gate']), 'G1-B', gate)
        for gate in ('G1b', 'G1-B'):
            with tempfile.TemporaryDirectory() as tmp:
                task = Path(tmp) / 'a-task'
                task.mkdir()
                (task / 'intake.md').write_text('Status: active\nProfile: dev\n', encoding='utf-8')
                (task / 'run-log.md').write_text(HEAD % '09:00:00' + f'ask: gate={gate} q="Plan?" rec=Approve\n', encoding='utf-8')
                data = report.build_report(Path(tmp), task, {'id': 'a-task', 'profile': 'dev', 'status': 'running'}, [])
                self.assertEqual(data['gate']['id'], 'G1-B', gate)

    def test_hook_answer_ends_the_waiting_gate_after_a_pregate_ask(self):
        """A G1-B `ask` of `pre-gate.py` and the `answer` of `popup-log.py`: waiting, then not; the same as with L1's answer."""
        from monitor import report
        from test_events import G1B, SINGLE, PopupRecorder
        for by_hook in (True, False):
            with tempfile.TemporaryDirectory() as tmp:
                r = PopupRecorder(Path(tmp) / 'p')
                r.ask(SINGLE, by_hook)
                r.answer(SINGLE, by_hook)
                r.ask(G1B, by_hook)
                task = r.log.parent
                (task / 'intake.md').write_text('Status: active\nProfile: dev\n', encoding='utf-8')
                meta = {'id': 'task', 'profile': 'dev', 'status': 'running'}
                ask = report._waiting_gate(read_lines(r.log))
                self.assertEqual(ma_schema.gate_name(ask.f['gate']), 'G1-B', by_hook)
                self.assertEqual(report.build_report(Path(tmp), task, meta, [])['gate']['id'], 'G1-B', by_hook)
                r.answer(G1B, by_hook)
                self.assertIsNone(report._waiting_gate(read_lines(r.log)), by_hook)
                self.assertIsNone(report.build_report(Path(tmp), task, meta, [])['gate'], by_hook)

    def test_hook_written_q_popups_never_make_a_waiting_gate(self):
        """The Report banner names only G1-A, G1-B and G3: a reused `ask` of a cancelled Q popup and a two-question Q
        popup, hook-written, leave no waiting gate."""
        from monitor import report
        from test_events import DOUBLE, SINGLE, PopupRecorder
        with tempfile.TemporaryDirectory() as tmp:
            r = PopupRecorder(Path(tmp) / 'p')
            r.ask(SINGLE, True)
            r.ask(SINGLE, True)
            r.answer(SINGLE, True)
            r.ask(DOUBLE, True)
            r.answer(DOUBLE, True)
            kinds = [l.kind for l in read_lines(r.log)]
            self.assertEqual(kinds, ['ask', 'answer', 'ask', 'ask', 'answer', 'answer'])
            self.assertIsNone(report._waiting_gate(read_lines(r.log)))

    def test_no_steps(self):
        t = self.tl(('09:00:00', 'ask: gate=G1a q="q" rec=Confirm'), ('09:01:00', 'answer: gate=G1a choice=Confirm'))
        self.assertEqual((t['steps'], t['chart_end'], t['slots']), ([], None, 0))

    def steps_after_g3(self, second_ask):
        rows = [('09:00:00', 'step: n=8 name=Review-Deliver'), ('09:10:00', 'ask: gate=G3 q="q" rec=Commit'),
                ('09:12:00', 'answer: gate=G3 choice=Rework'), ('09:13:00', 'step: n=5 name=Execute back="rework"'),
                ('09:20:00', 'step: n=7 name=Verify'), ('09:30:00', 'step: n=8 name=Review-Deliver')]
        if second_ask:
            rows.append(('09:40:00', 'ask: gate=G3 q="q" rec=Commit'))
        return self.tl(*rows)

    def test_steps_after_first_g3(self):
        for second in (True, False):
            t = self.steps_after_g3(second)
            self.check_widths(t)
            self.assertEqual(t['end'], '2026-11-22T09:10:00')
            self.assertEqual(t['steps'][-1]['end'], '2026-11-22T09:40:00' if second else '2026-11-22T09:30:00')
            self.assertEqual(t['chart_end'], t['steps'][-1]['end'])
            self.assertAlmostEqual(t['steps'][-1]['left'] + t['steps'][-1]['width'], 100, places=6)

    def round_rows(self, verifier_stop, reviewer_stop):
        return [('09:00:00', 'step: n=4A name=Verify'), ('09:00:05', 'step: n=4B name=Review-Deliver'),
                ('09:00:10', 'call: agent=my-agent:verifier'), ('09:00:10', 'call: agent=my-agent:reviewer'),
                ('09:00:11', 'start: agent=my-agent:verifier id=v1 configured=sonnet'),
                ('09:00:11', 'start: agent=my-agent:reviewer id=r1 configured=sonnet'),
                *sorted([(verifier_stop, 'stop: id=v1 secs=60'), (reviewer_stop, 'stop: id=r1 secs=60')])]

    def test_overlapping_round_4a_ends_at_the_verifier_stop(self):
        for v, r in (('09:12:00', '09:10:00'), ('09:10:00', '09:12:00')):
            t = self.tl(*self.round_rows(v, r))
            a, b = t['steps']
            self.assertEqual((a['n'], b['n']), (7, 8))
            self.assertEqual(a['end'], f'2026-11-22T{v}')
            self.assertEqual(a['secs'], 60 * int(v[3:5]))
            self.assertEqual(b['start'], '2026-11-22T09:00:05')
            self.assertLess(b['start'], a['end'])   # the two rows overlap
            self.assertEqual(b['end'], '2026-11-22T09:12:00')   # the 4B row ends as today: the last run-log line
            self.check_widths(t)

    def test_sequential_round_rows_unchanged(self):
        t = self.tl(('09:00:00', 'step: n=4A name=Verify'), ('09:00:10', 'start: agent=my-agent:verifier id=v1 configured=sonnet'),
                    ('09:05:00', 'stop: id=v1 secs=60'), ('09:05:05', 'step: n=4B name=Review-Deliver'),
                    ('09:05:10', 'start: agent=my-agent:reviewer id=r1 configured=sonnet'), ('09:08:00', 'stop: id=r1 secs=60'))
        a, b = t['steps']
        self.assertEqual((a['end'], b['start'], b['end']), ('2026-11-22T09:05:05', '2026-11-22T09:05:05', '2026-11-22T09:08:00'))
        self.check_widths(t)

    def test_running_task_durations(self):
        t = self.tl(('09:00:00', 'step: n=5 name=Execute'), ('09:10:00', 'step: n=7 name=Verify'), ('09:15:00', 'cost: usd=1.00 session=s'))
        self.assertEqual(t['steps'][-1]['end'], '2026-11-22T09:15:00')
        self.assertEqual([s['secs'] for s in t['steps']], [600, 300])
        self.check_widths(t)

    def test_out_of_order_timestamp(self):
        t = self.tl(('09:00:00', 'step: n=5 name=Execute'), ('09:20:00', 'step: n=7 name=Verify'),
                    ('09:10:00', 'step: n=5 name=Execute back="f"'), ('09:30:00', 'step: n=7 name=Verify'))
        self.assertTrue(all(s['secs'] >= 0 for s in t['steps']))
        self.assertEqual(t['steps'][1]['secs'], 0)
        self.check_widths(t)


if __name__ == '__main__':
    unittest.main()
