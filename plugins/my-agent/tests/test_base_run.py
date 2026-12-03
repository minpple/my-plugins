"""base-run.py: named tests run against the base commit on a temporary copy (docs/specs/my-agent/records-and-coder-notes.md, "Coder notes")."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import L4, run_script

SCRIPT = L4 / 'scripts' / 'base-run.py'

TEST_CALC = (
    'import os, sys, unittest\n'
    'sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))\n'
    'import calc\n\n\n'
    'class T(unittest.TestCase):\n'
    '    def test_value(self):\n'
    '        self.assertEqual(calc.value(), {n})\n\n\n'
    'if __name__ == "__main__":\n'
    '    unittest.main()\n'
)


def git(cwd, *args):
    return subprocess.run(['git', '-C', str(cwd), '-c', 'user.email=t@t', '-c', 'user.name=t', *args],
                          check=True, capture_output=True, text=True).stdout


class BaseRunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name).resolve()
        self.loc = root / 'proj'
        self.scratch = root / 'scratch'
        self.scratch.mkdir()
        (self.loc / 'tests').mkdir(parents=True)
        self.task = self.loc / '.my-agent' / 't1'
        (self.task / 'work').mkdir(parents=True)
        (self.loc / '.gitignore').write_text('.my-agent/\n__pycache__/\n', encoding='utf-8')
        (self.loc / 'calc.py').write_text('def value():\n    return 1\n', encoding='utf-8')
        (self.loc / 'tests' / 'helpers.py').write_text('MARK = "base"\n', encoding='utf-8')
        (self.loc / 'tests' / 'test_calc.py').write_text(TEST_CALC.format(n=1), encoding='utf-8')
        git(self.loc, 'init', '-q')
        git(self.loc, 'add', '.')
        git(self.loc, 'commit', '-q', '-m', 'base')
        self.sha = git(self.loc, 'rev-parse', 'HEAD').strip()
        (self.task / 'intake.md').write_text(f'Status: active\nLocation: {self.loc}\n', encoding='utf-8')
        self.write_base(self.sha)
        self.out = self.task / 'work' / 'base-runs.log'

    def tearDown(self):
        self.tmp.cleanup()

    def write_base(self, commit, dirty='clean'):
        dirty_text = f'"{dirty}"' if ' ' in dirty else dirty
        (self.task / 'run-log.md').write_text(
            f'2026-12-04 10:00:00 step: n=1A\n2026-12-04 10:00:01 base: commit={commit} dirty={dirty_text}\n',
            encoding='utf-8')

    def cmd(self, name='test_calc.py'):
        return ['python3', '-m', 'unittest', 'discover', '-s', str(self.loc / 'tests'), '-p', name]

    def run_base(self, tests=None, command=None, out=None, extra=(), task=None, env=None):
        tests = [self.loc / 'tests' / 'test_calc.py'] if tests is None else tests
        args = ['--task', str(task or self.task), '--out', str(out or self.out)]
        for t in tests:
            args += ['--test', str(t)]
        args += list(extra)
        args += ['--'] + (self.cmd() if command is None else command)
        return run_script(SCRIPT, *args, env=dict({'TMPDIR': str(self.scratch)}, **(env or {})))

    def change_working_tree(self):
        (self.loc / 'calc.py').write_text('def value():\n    return 2\n', encoding='utf-8')
        (self.loc / 'tests' / 'test_calc.py').write_text(TEST_CALC.format(n=2), encoding='utf-8')

    def test_named_test_runs_against_base_and_fails(self):
        self.change_working_tree()
        r = self.run_base()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = self.out.read_text(encoding='utf-8')
        self.assertRegex(text, rf'--- base run \d{{4}}-\d\d-\d\d \d\d:\d\d:\d\d base {self.sha[:7]}\n')
        self.assertIn('$ ' + ' '.join(self.cmd()), text)
        self.assertIn('FAILED', text)
        self.assertTrue(text.rstrip().endswith('exit 1'), text)
        self.assertIn(f'base-run: wrote {self.out}; FAILED (failures=1)', r.stdout)

    def test_only_named_test_files_come_from_the_working_tree(self):
        self.change_working_tree()
        (self.loc / 'tests' / 'helpers.py').write_text('MARK = "changed"\n', encoding='utf-8')
        (self.loc / 'tests' / 'test_show.py').write_text(
            'import os, sys, unittest\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n'
            'import helpers\n\n\nclass T(unittest.TestCase):\n    def test_mark(self):\n'
            '        print("MARK=" + helpers.MARK)\n', encoding='utf-8')
        git(self.loc, 'add', 'tests/test_show.py')
        git(self.loc, 'commit', '-q', '-m', 'show')
        self.write_base(git(self.loc, 'rev-parse', 'HEAD').strip())
        (self.loc / 'tests' / 'test_show.py').write_text(
            (self.loc / 'tests' / 'test_show.py').read_text(encoding='utf-8'), encoding='utf-8')
        r = self.run_base(tests=[self.loc / 'tests' / 'test_show.py'], command=self.cmd('test_show.py'))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = self.out.read_text(encoding='utf-8')
        self.assertIn('MARK=base', text)
        self.assertNotIn('MARK=changed', text)

    def test_new_test_file_is_copied(self):
        (self.loc / 'tests' / 'test_new.py').write_text(TEST_CALC.format(n=1), encoding='utf-8')
        r = self.run_base(tests=[self.loc / 'tests' / 'test_new.py'], command=self.cmd('test_new.py'))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = self.out.read_text(encoding='utf-8')
        self.assertIn('Ran 1 test', text)
        self.assertIn('OK', text)

    def test_import_of_new_module_fails_on_base_and_is_written(self):
        (self.loc / 'newmod.py').write_text('X = 1\n', encoding='utf-8')
        (self.loc / 'tests' / 'test_newmod.py').write_text(
            'import os, sys, unittest\nsys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))\n'
            'import newmod\n\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(newmod.X, 1)\n',
            encoding='utf-8')
        r = self.run_base(tests=[self.loc / 'tests' / 'test_newmod.py'], command=self.cmd('test_newmod.py'))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = self.out.read_text(encoding='utf-8')
        self.assertIn('newmod', text)
        self.assertRegex(text, r'ModuleNotFoundError|ImportError')

    def test_passing_run_is_still_written(self):
        r = self.run_base()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = self.out.read_text(encoding='utf-8')
        self.assertIn('\nOK\n', text)
        self.assertTrue(text.rstrip().endswith('exit 0'), text)
        self.assertTrue(r.stdout.strip().endswith('; OK'), r.stdout)

    def sleeper(self):
        (self.loc / 'tests' / 'test_sleep.py').write_text(
            'import time, unittest\n\n\nclass T(unittest.TestCase):\n    def test_s(self):\n        time.sleep(30)\n',
            encoding='utf-8')
        return self.loc / 'tests' / 'test_sleep.py'

    def test_timeout_stops_and_writes(self):
        sleep = self.sleeper()
        r = self.run_base(tests=[sleep], command=self.cmd('test_sleep.py'), extra=['--time-limit', '2'])
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        text = self.out.read_text(encoding='utf-8')
        self.assertTrue(text.rstrip().endswith('timeout after 2 s'), text)
        self.assertIn('timeout after 2 s', r.stdout)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_copy_removed_after_failing_tests(self):
        self.change_working_tree()
        r = self.run_base()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def snapshot(self):
        return [git(self.loc, *a) for a in (('rev-parse', 'HEAD'), ('branch', '--list'), ('ls-files', '-s'),
                                           ('status', '--porcelain'), ('worktree', 'list'))]

    def test_location_unchanged(self):
        self.change_working_tree()
        before = self.snapshot()
        r = self.run_base()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_dirty_base_is_named(self):
        self.write_base(self.sha, '1 entry: a.py')
        r = self.run_base()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        first = self.out.read_text(encoding='utf-8').splitlines()[0]
        self.assertTrue(first.endswith('(base recorded dirty: 1 entry: a.py)'), first)

    def assert_refused(self, r, word):
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn(word, r.stdout + r.stderr)
        self.assertFalse(self.out.exists())
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_invalid_input_exits_2_and_names_it(self):
        self.assert_refused(self.run_base(tests=[]), '--test')
        self.assert_refused(self.run_base(command=[]), 'command')
        self.assert_refused(self.run_base(out=self.out, extra=['--time-limit', 'x']), '--time-limit')
        self.assert_refused(self.run_base(tests=[self.loc / 'tests' / 'test_missing.py']), 'test_missing.py')
        outside = Path(self.tmp.name).resolve() / 'notes.txt'
        r = self.run_base(out=outside)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('--out', r.stdout + r.stderr)
        self.assertFalse(outside.exists())
        r = self.run_base(out=self.task / 'work' / 'nodir' / 'x.log')
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('--out', r.stdout + r.stderr)
        self.assertFalse((self.task / 'work' / 'nodir').exists())
        other = Path(self.tmp.name).resolve() / 'other.py'
        other.write_text(TEST_CALC.format(n=1), encoding='utf-8')
        r = self.run_base(tests=[other])
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn('other.py is outside the task location', r.stdout + r.stderr)
        self.assertFalse(self.out.exists())
        self.write_base('0' * 40)
        self.assert_refused(self.run_base(), 'base')
        (self.task / 'run-log.md').write_text('2026-12-04 10:00:00 step: n=1A\n', encoding='utf-8')
        self.assert_refused(self.run_base(), 'base line')

    def test_command_that_cannot_start_exits_3(self):
        r = self.run_base(command=['no-such-program-xyz', 'a'])
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn('no-such-program-xyz', r.stdout + r.stderr)
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_git_that_cannot_start_exits_3_and_writes_nothing(self):
        empty = Path(self.tmp.name).resolve() / 'empty-bin'
        empty.mkdir()
        r = self.run_base(env={'PATH': str(empty)})
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn('base-run: git', r.stdout)
        self.assertNotIn('Traceback', r.stderr)
        self.assertFalse(self.out.exists())
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_location_joined_to_an_option_is_replaced(self):
        self.change_working_tree()
        command = ['python3', '-m', 'unittest', 'discover', f'--start-directory={self.loc / "tests"}',
                   '-p', 'test_calc.py']
        r = self.run_base(command=command)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        text = self.out.read_text(encoding='utf-8')
        self.assertIn('$ ' + ' '.join(command), text)
        self.assertIn('FAILED (failures=1)', text)


if __name__ == '__main__':
    unittest.main()
