"""scripts/feedback.py: retro improvement points in the plugin's feedback.md (docs/specs/my-agent/maintenance.md)."""
import datetime
import tempfile
import unittest
from pathlib import Path

from helpers import L4, run_script

SCRIPT = L4 / 'scripts' / 'feedback.py'
EMPTY = '# my-agent feedback\n\nFormat: …\n\n## Open\n\n## Done\n\n- [done] L1 2026-10-01 t: x → y\n'


class FeedbackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name) / 'feedback.md'
        self.file.write_text(EMPTY, encoding='utf-8')
        self.env = {'MA_FEEDBACK_FILE': str(self.file)}

    def tearDown(self):
        self.tmp.cleanup()

    def run_fb(self, *args):
        return run_script(SCRIPT, *args, env=self.env)

    def run_dd(self, *args):
        """No MA_* overrides: the data folder comes from --data-dir (empty values count as not set)."""
        env = {'MA_FEEDBACK_FILE': '', 'MA_DATA_DIR': '', 'CLAUDE_PLUGIN_OPTION_DATA_DIR': '',
               'CLAUDE_PLUGIN_OPTION_TASK_DIR': ''}
        return run_script(SCRIPT, *args, env=env)

    def test_data_dir_feedback_file(self):
        """The default file is <data folder>/feedback.md, not in the plugin folder."""
        d = Path(self.tmp.name) / 'data'
        plugin = L4.parent / 'feedback.md'
        before = plugin.read_bytes() if plugin.exists() else None
        r = self.run_dd('add', 'L2', 't-1', 'point', '--data-dir', str(d))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('t-1: point', (d / 'feedback.md').read_text(encoding='utf-8'))
        self.assertEqual(self.run_dd('count', '--data-dir', str(d)).stdout, 'L1 0 · L2 1 · L3 0 · L4 0\n')
        self.assertEqual(plugin.read_bytes() if plugin.exists() else None, before)

    def test_data_dir_misplaced_is_usage_error(self):
        d = str(Path(self.tmp.name) / 'data2')
        self.assertEqual(self.run_dd('count', f'--data-dir={d}').returncode, 2)
        self.assertEqual(self.run_dd('--data-dir', d, 'count').returncode, 2)
        self.assertFalse(Path(d).exists())

    def test_add_and_count(self):
        r = self.run_fb('add', 'L2', '261025-a', 'verifier checked only 3 quotes')
        self.assertEqual(r.returncode, 0, r.stderr)
        today = datetime.date.today().isoformat()
        text = self.file.read_text(encoding='utf-8')
        line = f'- [open] L2 {today} 261025-a: verifier checked only 3 quotes'
        self.assertIn(line, text)
        self.assertLess(text.index(line), text.index('## Done'))
        self.assertIn('- [done] L1 2026-10-01 t: x → y', text)
        r = self.run_fb('count')
        self.assertEqual(r.stdout, 'L1 0 · L2 1 · L3 0 · L4 0\n')

    def test_open_count_per_level_is_no_signal(self):
        """4 open L4 items give the first line only; a REVIEW line comes with the third task on one item."""
        for i in range(4):
            self.run_fb('add', 'L4', f'261025-{i}', f'point {i}')
        self.assertEqual(self.run_fb('count').stdout, 'L1 0 · L2 0 · L3 0 · L4 4\n')
        self.run_fb('again', '1', 'x-1')
        self.run_fb('again', '1', 'x-2')
        self.assertEqual(self.run_fb('count').stdout,
                         'L1 0 · L2 0 · L3 0 · L4 4\nREVIEW: 1. L4 met in 3 tasks: point 0\n')

    def test_missing_file_counts_zero(self):
        self.file.unlink()
        self.assertEqual(self.run_fb('count').stdout, 'L1 0 · L2 0 · L3 0 · L4 0\n')

    def test_list_and_done(self):
        """E: an open item moves to ## Done with what fixed it."""
        self.run_fb('add', 'L4', '261025-a', 'first')
        self.run_fb('add', 'L1', '261025-b', 'second')
        today = datetime.date.today().isoformat()
        self.assertEqual(self.run_fb('list').stdout, f'1. L4 {today} 261025-a: first\n2. L1 {today} 261025-b: second\n')
        r = self.run_fb('done', '2', 'fixed SKILL.md')
        self.assertEqual(r.returncode, 0, r.stderr)
        text = self.file.read_text(encoding='utf-8')
        done = f'- [done] L1 {today} 261025-b: second → fixed SKILL.md'
        self.assertGreater(text.index(done), text.index('## Done'))
        self.assertNotIn('[open] L1', text)
        self.assertEqual(self.run_fb('count').stdout, 'L1 0 · L2 0 · L3 0 · L4 1\n')
        self.assertEqual(self.run_fb('done', '5', 'x').returncode, 2)

    def test_bad_args(self):
        for args in ([], ['add', 'L5', 't', 'x'], ['add', 'L1', 't'], ['add', 'L1', 't', ' '], ['drop'],
                     ['done', 'x', 'y'], ['done', '1'], ['again'], ['again', '1'], ['list', 'L5'], ['list', 'L1', 'L2'],
                     ['add', 'L1', 't', 'x (again: y)']):
            self.assertEqual(self.run_fb(*args).returncode, 2, args)

    # --- recurrences (again), list L<n>, REVIEW lines ---
    def put_open(self, *items):
        """Write open items (lines without the `- [open] ` prefix) under ## Open."""
        body = ''.join(f'- [open] {i}\n' for i in items)
        self.file.write_text(EMPTY.replace('## Open\n', '## Open\n\n' + body), encoding='utf-8')

    def text(self):
        return self.file.read_text(encoding='utf-8')

    SAMPLE = ('L1 2026-11-20 261120-a: popup asked twice for the same location',
              'L3 2026-11-22 261122-b: coder ran the slow suite half inside one call (again: 261125-c)',
              'L4 2026-11-23 261123-d: hook message names no file (Claude Code only)')

    def test_again_records_and_counts(self):
        self.put_open(*self.SAMPLE)
        r = self.run_fb('again', '1', '261201-e')
        self.assertEqual((r.returncode, r.stdout), (0, '1. met in 2 tasks\n'), r.stderr)
        self.assertIn('- [open] L1 2026-11-20 261120-a: popup asked twice for the same location (again: 261201-e)\n',
                      self.text())
        r = self.run_fb('again', '2', '261201-e')
        self.assertEqual((r.returncode, r.stdout), (0, '2. met in 3 tasks\n'))
        self.assertIn('inside one call (again: 261125-c, 261201-e)\n', self.text())

    def test_again_same_task_and_own_task_change_nothing(self):
        self.put_open(*self.SAMPLE)
        self.run_fb('again', '2', '261201-e')
        before = self.file.read_bytes()
        for task in ('261201-e', '261122-b', '261125-c'):
            r = self.run_fb('again', '2', task)
            self.assertEqual((r.returncode, r.stdout), (0, '2. met in 3 tasks\n'), task)
            self.assertEqual(self.file.read_bytes(), before, task)
        r = self.run_fb('again', '1', '261120-a')
        self.assertEqual((r.returncode, r.stdout), (0, '1. met in 1 tasks\n'))
        self.assertEqual(self.file.read_bytes(), before)

    def test_again_bad_number_or_task_changes_nothing(self):
        self.put_open(*self.SAMPLE)
        self.assertEqual(self.run_fb('again', '1', 'ok-1').returncode, 0)
        before = self.file.read_bytes()
        for args in (('0', 't'), ('4', 't'), ('x', 't'), ('-1', 't'), ('1',), ('1', ''), ('1', ' '), ('1', 'a b'),
                     ('1', 'a,b'), ('1', 'a(b'), ('1', 'a)b'), ('1', 'a\nb'), ('1', 't', 'u')):
            r = self.run_fb('again', *args)
            self.assertEqual(r.returncode, 2, args)
            self.assertEqual(r.stdout, '', args)
            self.assertEqual(self.file.read_bytes(), before, args)

    def test_again_after_other_bracketed_part(self):
        self.put_open(*self.SAMPLE)
        r = self.run_fb('again', '3', '261201-e')
        self.assertEqual((r.returncode, r.stdout), (0, '3. met in 2 tasks\n'))
        self.assertIn('names no file (Claude Code only) (again: 261201-e)\n', self.text())
        self.run_fb('again', '3', '261201-f')
        out = self.run_fb('count').stdout
        self.assertIn('REVIEW: 3. L4 met in 3 tasks: hook message names no file (Claude Code only)\n', out)

    def test_again_on_missing_file_is_refused_and_works_after_first_add(self):
        self.file.unlink()
        r = self.run_fb('again', '1', 'x')
        self.assertEqual(r.returncode, 2)
        self.assertFalse(self.file.exists())
        self.assertEqual(self.run_fb('add', 'L1', 't-1', 'x').returncode, 0)
        r = self.run_fb('again', '1', 't-2')
        self.assertEqual((r.returncode, r.stdout), (0, '1. met in 2 tasks\n'))

    def test_list_level_keeps_plain_numbers(self):
        self.put_open(*self.SAMPLE)
        self.run_fb('again', '2', '261201-e')
        r = self.run_fb('list', 'L3')
        self.assertEqual((r.returncode, r.stdout), (0, '2. ' + self.SAMPLE[1][:-1] + ', 261201-e)\n'))
        self.assertEqual(self.run_fb('list', 'L4').stdout, '3. ' + self.SAMPLE[2] + '\n')
        self.assertEqual(self.run_fb('list').stdout.splitlines()[0], '1. ' + self.SAMPLE[0])
        self.assertEqual(len(self.run_fb('list').stdout.splitlines()), 3)
        r = self.run_fb('list', 'L2')
        self.assertEqual((r.returncode, r.stdout), (0, ''))

    def test_list_level_bad_argument(self):
        self.put_open(*self.SAMPLE)
        self.assertEqual(self.run_fb('list', 'L1').stdout, '1. ' + self.SAMPLE[0] + '\n')
        for args in (('L0',), ('L5',), ('l1',), ('L1', 'L2'), ('',)):
            r = self.run_fb('list', *args)
            self.assertEqual((r.returncode, r.stdout), (2, ''), args)

    def test_review_boundary_two_tasks_no_line_three_tasks_line(self):
        self.put_open('L1 2026-11-20 a-1: two', 'L2 2026-11-20 a-2: three (again: b-1, b-2)')
        self.run_fb('again', '1', 'c-1')
        self.assertEqual(self.run_fb('count').stdout,
                         'L1 1 · L2 1 · L3 0 · L4 0\nREVIEW: 2. L2 met in 3 tasks: three\n')

    def test_review_limits_order_and_more_line(self):
        def again(k):
            return ' (again: ' + ', '.join(f'x{i}' for i in range(k)) + ')'
        spec = [('L1', 2), ('L2', 4), ('L3', 2), ('L4', 1), ('L1', 3), ('L2', 2), ('L3', 3), ('L4', 2)]
        self.put_open(*[f'{lv} 2026-11-20 t-{i}: item {i}{again(k)}' for i, (lv, k) in enumerate(spec, 1)])
        out = self.run_fb('count').stdout.splitlines()
        self.assertEqual(out, ['L1 2 · L2 2 · L3 2 · L4 2',
                               'REVIEW: 2. L2 met in 5 tasks: item 2',
                               'REVIEW: 5. L1 met in 4 tasks: item 5',
                               'REVIEW: 7. L3 met in 4 tasks: item 7',
                               'REVIEW: 1. L1 met in 3 tasks: item 1',
                               'REVIEW: 3. L3 met in 3 tasks: item 3',
                               'REVIEW: 2 more'])

    def test_review_text_cut_at_80(self):
        t80, t81 = 'a' * 80, 'b' * 81
        self.put_open(f'L1 2026-11-20 t-1: {t80} (again: x, y)', f'L2 2026-11-20 t-2: {t81} (again: x, y)')
        out = self.run_fb('count').stdout.splitlines()
        self.assertEqual(out[1], f'REVIEW: 1. L1 met in 3 tasks: {t80}')
        self.assertEqual(out[2], f'REVIEW: 2. L2 met in 3 tasks: {"b" * 80}…')

    def test_review_ignores_open_line_outside_open_section(self):
        self.put_open('L1 2026-11-20 t-1: counted (again: x, y)')
        self.file.write_text(self.text() + '- [open] L2 2026-11-21 t-2: stray (again: x, y)\n', encoding='utf-8')
        self.assertEqual(self.run_fb('count').stdout,
                         'L1 1 · L2 1 · L3 0 · L4 0\nREVIEW: 1. L1 met in 3 tasks: counted\n')

    def test_missing_file_gives_zero_count_and_empty_list_then_builds_up_to_review(self):
        self.file.unlink()
        self.assertEqual(self.run_fb('count').stdout, 'L1 0 · L2 0 · L3 0 · L4 0\n')
        self.assertEqual(self.run_fb('list', 'L1').stdout, '')
        self.assertEqual(self.run_fb('list', 'L9').returncode, 2)
        self.run_fb('add', 'L1', 't-1', 'x')
        self.run_fb('again', '1', 't-2')
        self.run_fb('again', '1', 't-3')
        self.assertEqual(self.run_fb('count').stdout,
                         'L1 1 · L2 0 · L3 0 · L4 0\nREVIEW: 1. L1 met in 3 tasks: x\n')

    def test_done_moves_recurrences_whole(self):
        self.put_open(*self.SAMPLE)
        self.run_fb('again', '2', '261201-e')
        r = self.run_fb('done', '2', 'split the suite')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('- [done] L3 2026-11-22 261122-b: coder ran the slow suite half inside one call '
                      '(again: 261125-c, 261201-e) → split the suite\n', self.text())
        self.assertIn('- [open] L1 2026-11-20 261120-a: popup asked twice', self.text())

    def test_add_refuses_text_ending_in_again_part(self):
        self.assertEqual(self.run_fb('add', 'L1', 't-1', 'fine').returncode, 0)
        before = self.file.read_bytes()
        r = self.run_fb('add', 'L1', 't-2', 'x (again: y)')
        self.assertEqual(r.returncode, 2)
        self.assertEqual(self.file.read_bytes(), before)
        self.assertEqual(self.run_fb('add', 'L1', 't-3', 'a (again: y) b').returncode, 0)

    def test_add_refuses_text_that_is_only_again_part(self):
        before = self.file.read_bytes()
        for text in ('(again: y, z)', '  (again: y)  '):
            r = self.run_fb('add', 'L1', 't-1', text)
            self.assertEqual(r.returncode, 2, text)
            self.assertEqual(self.file.read_bytes(), before, text)
        self.assertNotIn('REVIEW', self.run_fb('count').stdout)

    def test_again_on_open_line_of_other_form_is_usage_error(self):
        self.put_open('L1 2026-11-20 a-1: fine', 'L2 stray line without task part')
        self.assertEqual(self.run_fb('again', '1', 'b-1').returncode, 0)
        before = self.file.read_bytes()
        r = self.run_fb('again', '2', 'b-1')
        self.assertEqual((r.returncode, r.stdout), (2, ''))
        self.assertEqual(self.file.read_bytes(), before)

    def test_add_refuses_task_id_with_whitespace(self):
        self.assertEqual(self.run_fb('add', 'L1', 't-1', 'fine').returncode, 0)
        before = self.file.read_bytes()
        for task in ('a b', 'a\tb', 'a\nb'):
            self.assertEqual(self.run_fb('add', 'L1', task, 'x').returncode, 2, repr(task))
            self.assertEqual(self.file.read_bytes(), before, repr(task))


if __name__ == '__main__':
    unittest.main()
