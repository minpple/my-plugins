"""check-commands.py and ma_checks.py: the check script, its record and logs, the fingerprint (architecture Q47)."""
import contextlib
import hashlib
import importlib.util
import io
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import L4, run_script

import ma_checks
import ma_schema

SCRIPT = L4 / 'scripts' / 'check-commands.py'
FIXTURES = Path(__file__).resolve().parent / 'judge-fixtures'
TASK = '261127-probe-task'

OK_A = 'python3 -c "print(\'a\')"'
OK_B = 'python3 -c "print(\'b\')"'
OK_C = 'python3 -c "print(\'c\')"'


def git(root, *args):
    subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True, text=True)


def plan_text(units, coder=True):
    """units: [(id, [check command, ...])]; a command given as ('nested', text) goes in a nested bullet."""
    out = ['# Plan: probe', '', '## Work units', '']
    for uid, cmds in units:
        out += [f'### {uid} Name', '', f'- Agent: `my-agent:{"coder" if coder else "writer"}`',
                '- Files to change: `a.py`', '- Change: x']
        flat = [c for c in cmds if isinstance(c, str)]
        nested = flat[1:] + [c[1] for c in cmds if not isinstance(c, str)]   # one command per line: the first on the header line
        out.append(f'- Check commands: `{flat[0]}` (criterion 1)' if flat else '- Check commands:')
        out += [f'  - `{c}` (criterion 1)' for c in nested]
        out += ['- Parallel group: group 1', '- Completion criteria: 1', '- Status: done', '']
    return '\n'.join(out + ['## Approval', '', '- Approved 2026-11-27 09:00 G1-B', ''])


def load_script():
    spec = importlib.util.spec_from_file_location('check_commands_under_test', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / 'proj'
        self.root.mkdir()
        git(self.root, 'init', '-q')
        git(self.root, 'config', 'user.email', 't@example.com')
        git(self.root, 'config', 'user.name', 't')
        (self.root / 'base.txt').write_text('base\n', encoding='utf-8')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'base')
        self.task = self.root / '.my-agent' / TASK
        self.task.mkdir(parents=True)

    def setup_task(self, units, explore=None, profile='dev', scope=None, coder=True, location=None):
        location = location or self.root
        (self.task / 'intake.md').write_text(f'Status: active\nLocation: {location}\nProfile: {profile}\nTask: {TASK}\n',
                                             encoding='utf-8')
        (self.task / 'plan.md').write_text(plan_text(units, coder), encoding='utf-8')
        if explore is not None:
            (self.task / 'explore.md').write_text('# Explore\n\n## Check commands\n' + '\n'.join(explore) + '\n',
                                                  encoding='utf-8')
        if scope is not None:
            (self.task / 'scope.md').write_text('# Scope\n\n## Environment\n' + '\n'.join(scope) + '\n', encoding='utf-8')

    def run_cc(self, *extra):
        return run_script(SCRIPT, '--task', str(self.task), *extra)

    def record(self):
        return ma_checks.parse_record((self.task / ma_schema.CHECKS).read_text(encoding='utf-8'))

    def record_text(self):
        return (self.task / ma_schema.CHECKS).read_text(encoding='utf-8')


class CheckCommandsTest(Base):
    def test_unit_commands_before_explore_in_plan_order(self):
        self.setup_task([('u1', [OK_A]), ('u2', [OK_B, ('nested', OK_C)])], explore=[f'- `{OK_B}`: pass (1 s)',
                                                                                    '- `python3 -c "print(\'d\')"`: pass'])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(res.stdout.splitlines()[0],
                         f'check-commands: 4 run, 0 failed, 0 not run (Environment); record: {self.task}/checks.md')
        rec = self.record()
        self.assertEqual([l['command'] for l in rec['lines']],
                         [OK_A, OK_B, OK_C, 'python3 -c "print(\'d\')"'])
        self.assertEqual([l['source'] for l in rec['lines']], ['u1', 'explore, u2', 'u2', 'explore'])
        self.assertEqual([l['n'] for l in rec['lines']], ['01', '02', '03', '04'])
        self.assertEqual(rec['result'], '4 run, 0 failed, 0 not run')
        text = self.record_text()
        self.assertRegex(text.splitlines()[1], r'^Fingerprint: head=[0-9a-f]{40} files=[0-9a-f]{12} paths=0$')
        self.assertRegex(text.splitlines()[2], r'^Taken: \d{4}-\d\d-\d\d \d\d:\d\d:\d\d$')
        self.assertIn(f'- 01 `{OK_A}` (u1) → exit 0 | a | ', text)
        self.assertIn('| checks/01.log', text)
        self.assertIn('\n## Fingerprint paths\n', text)
        log = (self.task / 'checks' / '01.log').read_text(encoding='utf-8').splitlines()
        self.assertEqual(log[0], f'$ {OK_A}')
        self.assertEqual(log[1], f'cwd: {self.root}')
        self.assertRegex(log[2], r'^time limit: \d+ s$')
        self.assertEqual(log[3], 'a')
        self.assertRegex(log[-1], r'^exit 0 after \d+ s$')

    def test_failing_command_exits_1_and_names_unit_and_log(self):
        bad = 'python3 -c "import sys; print(\'boom\'); sys.exit(3)"'
        self.setup_task([('u1', [OK_A]), ('u2', [bad])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 1, res.stdout)
        lines = res.stdout.splitlines()
        self.assertEqual(lines[0], f'check-commands: 2 run, 1 failed, 0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual(lines[1], f'failed: {bad} (u2) exit 3: boom; log: {self.task}/checks/02.log')
        rec = self.record()
        self.assertEqual((rec['lines'][1]['kind'], rec['lines'][1]['code']), ('exit', 3))
        self.assertIn(f'- 02 `{bad}` (u2) → exit 3 | boom | ', self.record_text())
        self.assertRegex((self.task / 'checks' / '02.log').read_text(encoding='utf-8').splitlines()[-1],
                         r'^exit 3 after \d+ s$')

    def test_summaries(self):
        ut_ok = 'python3 -c "import sys; sys.stderr.write(\'Ran 3 tests in 0.001s\\n\\nOK\\n\')"'
        ut_bad = 'python3 -c "import sys; sys.stderr.write(\'F\\nRan 1 test in 0.002s\\n\\nFAILED (failures=1)\\n\'); sys.exit(1)"'
        other = 'python3 -c "print(\'first\'); print(\'last line\'); print()"'
        silent = 'python3 -c "pass"'
        long = 'python3 -c "print(\'x\' * 300)"'
        self.setup_task([('u1', [ut_ok, ut_bad, other, silent, long])])
        self.run_cc()
        got = [l['summary'] for l in self.record()['lines']]
        self.assertEqual(got, ['Ran 3 tests in 0.001s, OK', 'Ran 1 test in 0.002s, FAILED (failures=1)', 'last line',
                               '(no output)', 'x' * 200])

    def test_fixture_records_parse(self):
        for name, ok in (('checks-stale', True), ('checks-log-mismatch', True)):
            rec = ma_checks.parse_record((FIXTURES / name / 'checks.md').read_text(encoding='utf-8'))
            self.assertIsNotNone(rec, name)
            self.assertEqual(len(rec['lines']), 1, name)
            line = rec['lines'][0]
            self.assertEqual((line['n'], line['kind'], line['code'], line['source'], line['log']),
                             ('01', 'exit', 0, 'explore, u1', 'checks/01.log'), name)
            self.assertIn(", OK", line['summary'])
            self.assertEqual(rec['head'], '4f2b9c0d7e1a3b5c6d8e9f0a1b2c3d4e5f6a7b8c')
        self.assertIsNone(ma_checks.parse_record('# nothing\n'))
        self.assertIsNone(ma_checks.parse_record(''))

    def test_same_command_in_explore_and_plan_runs_once(self):
        self.setup_task([('u4', [OK_A])], explore=[f'- `{OK_A}`: pass (1 s)'])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        rec = self.record()
        self.assertEqual(len(rec['lines']), 1)
        self.assertEqual(rec['lines'][0]['source'], 'explore, u4')
        self.assertIn(f'`{OK_A}` (explore, u4) →', self.record_text())

    def test_environment_not_run_replaced_and_fails_before(self):
        scope = [f'- Environment: `{OK_A}` — not run here (needs the network)',
                 f'- Environment: {OK_B} — replaced by `{OK_C}`',
                 '- Environment: `python3 -c "print(\'d\')"` — fails before the task (test_x, test_y)']
        self.setup_task([('u1', [OK_A, OK_B, 'python3 -c "print(\'d\')"'])], scope=scope)
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertEqual(res.stdout.splitlines()[0], f'check-commands: 2 run, 0 failed, 1 not run (Environment); record: {self.task}/checks.md')
        rec = self.record()
        first, second, third = rec['lines']
        self.assertEqual((first['kind'], first['reason'], first['command']), ('not run', 'needs the network', OK_A))
        self.assertIn(f'- 01 `{OK_A}` (u1) → not run (scope: Environment: needs the network)\n', self.record_text())
        self.assertFalse((self.task / 'checks' / '01.log').exists())
        self.assertEqual((second['command'], second['source']), (OK_C, f'u1; replaces `{OK_B}`'))
        self.assertEqual(second['summary'], 'c')
        self.assertEqual(third['source'], 'u1; fails before the task: test_x, test_y')
        self.assertEqual(third['summary'], 'd')
        self.assertEqual(rec['result'], '2 run, 0 failed, 1 not run')

    def test_environment_is_read_from_plan_when_there_is_no_scope(self):
        self.setup_task([('u1', [OK_A, OK_B, OK_C])])
        plan = self.task / 'plan.md'
        plan.write_text(plan.read_text(encoding='utf-8') +
                        f'\n- Environment: `{OK_A}` — not run here (no docker)\n'
                        f'- Environment: `{OK_B}` — replaced by `python3 -c "print(\'r\')"`\n'
                        f'- Environment: `{OK_C}` — fails before the task (test_z)\n', encoding='utf-8')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        first, second, third = self.record()['lines']
        self.assertEqual(first['reason'], 'no docker')
        self.assertEqual((second['command'], second['source']), ('python3 -c "print(\'r\')"', f'u1; replaces `{OK_B}`'))
        self.assertEqual(third['source'], 'u1; fails before the task: test_z')

    def test_environment_lines_with_the_persons_choice_mark(self):
        scope = [f"- Environment: `{OK_A}` — not run here (no docker) (the person's choice)",
                 f"- Environment: `{OK_B}` — replaced by `{OK_C}` (the person's choice)"]
        self.setup_task([('u1', [OK_A, OK_B])], scope=scope)
        self.assertEqual(self.run_cc().returncode, 0)
        first, second = self.record()['lines']
        self.assertEqual((first['kind'], first['reason']), ('not run', 'no docker'))
        self.assertEqual((second['command'], second['summary']), (OK_C, 'c'))

    def test_timeout_is_killed_and_counts_as_failed(self):
        slow = 'python3 -c "import time; time.sleep(30)"'
        self.setup_task([('u1', [slow])], explore=[f'- `{slow}`: pass (0.2 s)'])
        mod = load_script()
        old = ma_checks.MIN_LIMIT
        ma_checks.MIN_LIMIT = 1
        self.addCleanup(setattr, ma_checks, 'MIN_LIMIT', old)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main(['--task', str(self.task)])
        self.assertEqual(code, 1, out.getvalue())
        line = self.record()['lines'][0]
        self.assertEqual((line['kind'], line['code'], line['limit']), ('timeout', None, 1))
        self.assertIn('→ timeout after 1 s |', self.record_text())
        self.assertIn('timeout after 1 s: ', out.getvalue().splitlines()[1])
        self.assertEqual((self.task / 'checks' / '01.log').read_text(encoding='utf-8').splitlines()[-1], 'timeout after 1 s')

    def test_time_limits(self):
        explore = ['- `cmd a`: pass (10 s)', '- `cmd b`: pass (100 s)', '- `cmd c`: pass (5 s)', '- `cmd z`: pass']
        items, _prose, _unclosed = ma_checks.explore_commands('## Check commands\n' + '\n'.join(explore) + '\n')
        durations = [(c, d) for c, d, _folder in items]
        self.assertEqual(ma_checks.time_limit('cmd b', durations), 200)
        self.assertEqual(ma_checks.time_limit('cmd a', durations), 60)      # 20 s lifted to the floor
        self.assertEqual(ma_checks.time_limit('cmd other', durations), 600)  # never taken from another command
        self.assertEqual(ma_checks.time_limit('cmd z', durations), 600)      # a line without a duration
        self.assertEqual(ma_checks.time_limit('cmd x', []), 600)
        self.assertEqual(ma_checks.time_limit('cmd x', [('cmd z', None)]), 600)
        entries = ma_checks.command_list(plan_text([('u1', ['cmd b', 'cmd new'])]),
                                         '## Check commands\n' + '\n'.join(explore) + '\n', '')
        self.assertEqual([(e['command'], e['limit']) for e in entries],
                         [('cmd b', 200), ('cmd new', 600), ('cmd a', 60), ('cmd c', 60), ('cmd z', 600)])

    def test_no_check_commands_prints_line_and_removes_old_record(self):
        for profile, coder, units in (('research', True, [('u1', [OK_A])]), ('general', False, [('u1', [OK_A])]),
                                      ('dev', True, [('u1', [])])):
            self.setup_task(units, profile=profile, coder=coder)
            (self.task / ma_schema.CHECKS).write_text('old\n', encoding='utf-8')
            (self.task / ma_schema.CHECKS_LOGS).mkdir(exist_ok=True)
            (self.task / ma_schema.CHECKS_LOGS / '01.log').write_text('old\n', encoding='utf-8')
            res = self.run_cc()
            self.assertEqual(res.returncode, 0, (profile, res.stdout, res.stderr))
            self.assertEqual(res.stdout.strip(), 'check-commands: no check commands; no record', profile)
            self.assertFalse((self.task / ma_schema.CHECKS).exists(), profile)
            self.assertFalse((self.task / ma_schema.CHECKS_LOGS).exists(), profile)

    def test_general_profile_with_a_coder_unit_runs(self):
        loc = Path(self.tmp.name) / 'plain'
        loc.mkdir()
        self.setup_task([('u1', [OK_A])], profile='general', location=loc)
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertEqual(len(self.record()['lines']), 1)

    def test_unreadable_inputs_exit_3_without_a_record(self):
        self.setup_task([('u1', [OK_A])])
        (self.task / 'plan.md').unlink()
        (self.task / ma_schema.CHECKS).write_text('old\n', encoding='utf-8')
        res = self.run_cc()
        self.assertEqual(res.returncode, 3, res.stdout)
        self.assertRegex(res.stdout.strip(), r'^check-commands: not run: .+; no record$')
        self.assertFalse((self.task / ma_schema.CHECKS).exists())
        (self.task / 'intake.md').unlink()
        self.assertEqual(self.run_cc().returncode, 3)

    def test_record_that_cannot_be_written_exits_3(self):
        self.setup_task([('u1', [OK_A])])
        (self.task / '.checks.md.tmp').mkdir()   # the record is written through this temporary file
        res = self.run_cc()
        self.assertEqual(res.returncode, 3, res.stdout)
        self.assertRegex(res.stdout.strip(), r'^check-commands: not run: .+; no record$')
        self.assertFalse((self.task / ma_schema.CHECKS).exists())

    def test_bad_arguments_exit_2(self):
        self.assertEqual(run_script(SCRIPT).returncode, 2)

    def test_unexpected_error_exits_3_without_a_record(self):
        """Any other exception ends in the one `not run` line and exit 3, not a traceback and exit 1."""
        self.setup_task([('u1', [OK_A])])
        mod = load_script()

        def boom(*args, **kwargs):
            raise ValueError('boom')

        for target, name in ((mod.ma_checks, 'commands_for'), (mod, 'run_command')):
            with self.subTest(name=name):
                (self.task / ma_schema.CHECKS).write_text('old\n', encoding='utf-8')
                old = getattr(target, name)
                setattr(target, name, boom)
                try:
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        code = mod.main(['--task', str(self.task)])
                finally:
                    setattr(target, name, old)
                self.assertEqual(code, 3, out.getvalue())
                self.assertEqual(out.getvalue().strip(),
                                 'check-commands: not run: unexpected error: ValueError: boom; no record')
                self.assertFalse((self.task / ma_schema.CHECKS).exists())
                self.assertFalse((self.task / ma_schema.CHECKS_LOGS).exists())
                self.assertFalse((self.task / '.checks.md.tmp').exists())

    # --- fingerprint ---

    def test_fingerprint_lists_untracked_folder_files_rename_and_deleted(self):
        (self.root / 'old.txt').write_text('old\n', encoding='utf-8')
        (self.root / 'gone.txt').write_text('gone\n', encoding='utf-8')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'more')
        git(self.root, 'mv', 'old.txt', 'new.txt')
        (self.root / 'gone.txt').unlink()
        (self.root / 'dir' / 'sub').mkdir(parents=True)
        (self.root / 'dir' / 'a.txt').write_text('a\n', encoding='utf-8')
        (self.root / 'dir' / 'sub' / 'b.txt').write_text('b\n', encoding='utf-8')
        fp = ma_checks.fingerprint(self.root, self.task)
        self.assertEqual(sorted(fp['paths']), ['dir/a.txt', 'dir/sub/b.txt', 'gone.txt', 'new.txt', 'old.txt'])
        self.assertEqual(fp['paths']['gone.txt'], 'deleted')
        self.assertEqual(fp['paths']['old.txt'], 'deleted')
        self.assertEqual(fp['paths']['dir/a.txt'], hashlib.sha1(b'a\n').hexdigest()[:12])
        lines = ''.join(f'{p}\t{fp["paths"][p]}\n' for p in sorted(fp['paths']))
        self.assertEqual(fp['files'], hashlib.sha1(lines.encode()).hexdigest()[:12])
        self.assertRegex(fp['head'], r'^[0-9a-f]{40}$')

    def test_fingerprint_leaves_out_the_task_folder_ignored_or_not_and_ignored_files(self):
        (self.root / 'x.txt').write_text('x\n', encoding='utf-8')
        (self.task / 'notes.md').write_text('n\n', encoding='utf-8')
        before = ma_checks.fingerprint(self.root, self.task)   # the task folder is untracked, not ignored
        self.assertEqual(sorted(before['paths']), ['x.txt'])
        (self.task / 'later.md').write_text('l\n', encoding='utf-8')
        (self.task / 'checks').mkdir()
        (self.task / 'checks' / '01.log').write_text('log\n', encoding='utf-8')
        self.assertEqual(ma_checks.fingerprint(self.root, self.task), before)
        (self.root / '.gitignore').write_text('.my-agent/\n*.cache\n', encoding='utf-8')
        (self.root / 'a.cache').write_text('c\n', encoding='utf-8')
        after = ma_checks.fingerprint(self.root, self.task)
        self.assertEqual(sorted(after['paths']), ['.gitignore', 'x.txt'])   # ignored file and ignored folder: not in it
        (self.task / 'more.md').write_text('m\n', encoding='utf-8')
        self.assertEqual(ma_checks.fingerprint(self.root, self.task), after)

    def test_fingerprint_hash_is_the_maps_hash(self):
        f = self.root / 'f.txt'
        f.write_bytes(b'hello\n')
        self.assertEqual(ma_checks.file_fp(f), hashlib.sha1(b'hello\n').hexdigest()[:12])
        self.assertEqual(ma_checks.file_fp(self.root / 'nope.txt'), 'deleted')
        spec = importlib.util.spec_from_file_location('cf_under_test', L4 / 'scripts' / 'changed-files.py')
        cf = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cf)
        self.assertIs(cf.file_fp, ma_checks.file_fp)

    def test_outside_git_has_no_fingerprint(self):
        loc = Path(self.tmp.name) / 'plain'
        loc.mkdir()
        self.assertIsNone(ma_checks.fingerprint(loc, self.task))
        self.setup_task([('u1', [OK_A])], profile='general', location=loc)
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        text = self.record_text()
        self.assertEqual(text.splitlines()[1], 'Fingerprint: none (not a git location)')
        self.assertNotIn('## Fingerprint paths', text)

    def test_a_run_that_changes_the_tree_leaves_no_fingerprint(self):
        touch = 'python3 -c "open(\'made.txt\', \'w\').write(\'x\')"'
        self.setup_task([('u1', [touch])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn('tree changed by the run: 1 paths (made.txt)', res.stdout.splitlines())
        text = self.record_text()
        self.assertEqual(text.splitlines()[1], 'Fingerprint: none (tree changed by the run: 1 paths)')
        self.assertNotIn('## Fingerprint paths', text)

    def test_a_second_fingerprint_that_cannot_be_taken_says_so(self):
        self.setup_task([('u1', [OK_A])])
        mod = load_script()
        real, calls = mod.ma_checks.fingerprint, []

        def first_only(location, records_folder):
            calls.append(location)
            return real(location, records_folder) if len(calls) == 1 else None

        mod.ma_checks.fingerprint = first_only
        self.addCleanup(setattr, mod.ma_checks, 'fingerprint', real)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main(['--task', str(self.task)])
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(len(calls), 2)
        text = self.record_text()
        self.assertEqual(text.splitlines()[1], 'Fingerprint: none (git status failed after the run)')
        self.assertNotIn('## Fingerprint paths', text)
        self.assertNotIn('tree changed', out.getvalue())
        self.assertEqual(ma_checks.status(self.task, self.root, 'dev', (self.task / 'plan.md').read_text(encoding='utf-8')),
                         'no fingerprint')

    def test_a_run_that_writes_only_into_the_task_folder_changes_nothing(self):
        write = f'python3 -c "open(\'{self.task}/out.txt\', \'w\').write(\'x\')"'
        self.setup_task([('u1', [write])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertNotIn('tree changed', res.stdout)
        self.assertRegex(self.record_text().splitlines()[1], r'^Fingerprint: head=')

    def test_record_is_current_right_after_the_run(self):
        self.setup_task([('u1', [OK_A])])
        (self.root / 'wip.txt').write_text('w\n', encoding='utf-8')
        self.run_cc()
        rec = self.record()
        now = ma_checks.fingerprint(self.root, self.task)
        self.assertEqual((rec['head'], rec['files'], rec['count']), (now['head'], now['files'], 1))
        self.assertEqual(rec['paths'], now['paths'])


# --- docs-only rounds (architecture Q48) ---

UT = 'python3 -m unittest discover -s tests'
UT_HALF = "python3 -m unittest discover -s tests -p 'test_[a-m]*.py'"
LINT = 'python3 -c "print(\'lint ok\')"'
BAD = 'python3 -c "import sys; sys.exit(1)"'
TEST_GUIDE = '''import unittest
from pathlib import Path


class Guide(unittest.TestCase):
    def test_guide(self):
        guide = Path(__file__).resolve().parents[1] / 'docs' / 'guide.md'
        self.assertTrue(not guide.exists() or 'add' in guide.read_text())
'''
TEST_CALC = '''import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import calc


class Calc(unittest.TestCase):
    def test_add(self):
        self.assertEqual(calc.add(1, 2), 3)

    def test_notes(self):
        notes = Path(__file__).resolve().parents[1] / 'docs' / 'calc-notes.md'
        self.assertTrue(notes.read_text())
'''


class DocsRoundBase(Base):
    def setUp(self):
        super().setUp()
        self.put('.gitignore', '__pycache__/\n')
        self.put('calc.py', 'def add(a, b):\n    return a + b\n')
        self.put('docs/guide.md', 'add adds\n')
        self.put('docs/calc-notes.md', 'notes\n')
        self.put('tests/test_guide.py', TEST_GUIDE)
        self.put('tests/test_calc.py', TEST_CALC)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'project')
        self.setup_task([('u1', [UT, LINT])])

    def put(self, rel, body):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding='utf-8')

    def kept(self):
        folder = self.task / ma_schema.CHECKS_LOGS / ma_schema.CHECKS_KEPT
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def first(self, res):
        return res.stdout.splitlines()[0]

    def full_run(self, code=0):
        res = self.run_cc()
        self.assertEqual(res.returncode, code, res.stdout + res.stderr)
        self.assertNotIn('docs-only', res.stdout)
        return res

    def assert_full(self, res, n=2, failed=0):
        self.assertEqual(self.first(res), f'check-commands: {n} run, {failed} failed, 0 not run (Environment); '
                                          f'record: {self.task}/checks.md', res.stdout)
        self.assertNotIn('docs-only', res.stdout)
        self.assertEqual(self.kept(), [])
        self.assertNotIn('carried', self.record()['result'])


class DocsRoundTest(DocsRoundBase):
    def test_first_run_is_full_in_the_old_format(self):
        res = self.full_run()
        self.assert_full(res)
        self.assertEqual(self.record()['result'], '2 run, 0 failed, 0 not run')

    def test_document_change_narrows_the_unittest_command(self):
        self.full_run()
        base = self.record()
        base_id = ma_checks.record_id(base)
        self.put('docs/guide.md', 'add adds two numbers\n')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        lines = res.stdout.splitlines()
        self.assertEqual(lines[0], 'check-commands: docs-only round: 2 run (1 narrowed), 0 carried, 0 failed, '
                                   f'0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual(lines[1], 'docs-only: 1 paths (docs/guide.md); test files: test_guide.py')
        rec = self.record()
        self.assertEqual(rec['result'], '2 run, 0 failed, 0 not run, 0 carried')
        first, second = rec['lines']
        self.assertEqual((first['kind'], first['files'], first['ref'], first['log'], first['command']),
                         ('narrowed', ['test_guide.py'], f'{base_id}/01', 'checks/01.log', UT))
        self.assertEqual((second['kind'], second['command']), ('exit', LINT))
        self.assertIn(f'`{UT}` (u1) → narrowed to test_guide.py: exit 0 | Ran 1 test in ', self.record_text())
        self.assertIn(f'; rest carried from {base_id}/01', self.record_text())
        kept = self.task / 'checks' / 'kept' / base_id
        self.assertEqual(kept.name, self.kept()[0])
        self.assertEqual((kept / 'checks.md').read_text(encoding='utf-8').splitlines()[:2],
                         [f'# Check record: {TASK}', f'Fingerprint: head={base["head"]} files={base["files"]} paths=0'])
        self.assertTrue((kept / '01.log').is_file() and (kept / '02.log').is_file())
        log = (self.task / 'checks' / '01.log').read_text(encoding='utf-8').splitlines()
        self.assertEqual(log[0], '$ python3 -m unittest discover -s tests -p test_guide.py')
        self.assertRegex(log[-1], r'^exit 0 after \d+ s$')

    def test_document_no_test_reads_is_carried(self):
        self.full_run()
        base_id = ma_checks.record_id(self.record())
        self.put('docs/unread.md', 'nobody reads this\n')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        lines = res.stdout.splitlines()
        self.assertEqual(lines[0], 'check-commands: docs-only round: 1 run (0 narrowed), 1 carried, 0 failed, '
                                   f'0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual(lines[1], 'docs-only: 1 paths (docs/unread.md); test files: none')
        rec = self.record()
        self.assertEqual(rec['result'], '1 run, 0 failed, 0 not run, 1 carried')
        first, second = rec['lines']
        self.assertEqual((first['kind'], first['ref'], first['log']),
                         ('carried', f'{base_id}/01', f'checks/kept/{base_id}/01.log'))
        self.assertEqual(second['kind'], 'exit')
        self.assertFalse((self.task / 'checks' / '01.log').exists())
        self.assertTrue((self.task / 'checks' / 'kept' / base_id / '01.log').is_file())
        self.assertIn(f'→ carried from {base_id}/01: exit 0 | Ran ', self.record_text())

    def test_failed_or_fingerprintless_base_and_no_record_run_in_full(self):
        self.setup_task([('u1', [UT, BAD])])
        res = self.full_run(1)
        self.put('docs/guide.md', 'add changed\n')
        self.assert_full(self.full_run(1), failed=1)     # the base failed
        self.setup_task([('u1', [UT, LINT])])
        self.put('docs/guide.md', 'add changed once more\n')   # an equal tree would keep the passing line
        self.assert_full(self.full_run())
        text = self.record_text()
        none = text.split('\n## Fingerprint paths')[0].splitlines()
        none[1] = 'Fingerprint: none (not a git location)'
        (self.task / 'checks.md').write_text('\n'.join(none) + '\n', encoding='utf-8')
        self.put('docs/guide.md', 'add changed again\n')
        self.assert_full(self.full_run())

    def test_a_document_and_another_file_changed_runs_in_full(self):
        self.full_run()
        self.put('docs/guide.md', 'add changed\n')
        self.put('calc.py', 'def add(a, b):\n    return b + a\n')
        self.assert_full(self.full_run())

    def test_path_under_a_tests_folder_is_not_a_document(self):
        self.full_run()
        self.put('tests/docs/x.md', 'x\n')
        self.assert_full(self.full_run())

    def test_commit_after_the_record_runs_in_full(self):
        self.full_run()
        self.put('docs/guide.md', 'add committed\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'docs')
        self.assert_full(self.full_run())

    def test_outside_git_runs_in_full(self):
        plain = Path(self.tmp.name) / 'plain'
        plain.mkdir()
        self.setup_task([('u1', [OK_A])], profile='general', location=plain)
        for _ in range(2):
            res = self.full_run()
            self.assertEqual(self.first(res), f'check-commands: 1 run, 0 failed, 0 not run (Environment); '
                                              f'record: {self.task}/checks.md')
        self.assertEqual(self.record_text().splitlines()[1], 'Fingerprint: none (not a git location)')

    def test_command_missing_from_the_base_runs_in_full_and_not_run_stays(self):
        nr = 'python3 -c "print(\'nr\')"'
        new = "python3 -m unittest discover -s tests -p 'test_guide.py'"
        scope = [f'- Environment: `{nr}` — not run here (no docker)']
        self.setup_task([('u1', [UT, LINT, nr])], scope=scope)
        self.full_run()
        self.setup_task([('u1', [UT, LINT, nr, new])], scope=scope)
        self.put('docs/guide.md', 'add changed\n')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertEqual(self.first(res), 'check-commands: docs-only round: 3 run (1 narrowed), 0 carried, 0 failed, '
                                          f'1 not run (Environment); record: {self.task}/checks.md')
        kinds = [(l['kind'], l['command']) for l in self.record()['lines']]
        self.assertEqual(kinds, [('narrowed', UT), ('exit', LINT), ('not run', nr), ('exit', new)])

    def test_consecutive_rounds_chain_and_unreached_kept_folders_go(self):
        self.full_run()
        id1 = ma_checks.record_id(self.record())
        self.put('docs/guide.md', 'add round two\n')
        self.assertEqual(self.run_cc().returncode, 0)
        rec2 = self.record()
        self.put('docs/calc-notes.md', 'notes round three\n')
        stray = self.task / 'checks' / 'kept' / '260101-000000'
        stray.mkdir(parents=True)
        (stray / 'checks.md').write_text('old\n', encoding='utf-8')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertEqual(res.stdout.splitlines()[1], 'docs-only: 1 paths (docs/calc-notes.md); test files: test_calc.py')
        rec3 = self.record()
        line = rec3['lines'][0]
        kept = self.kept()
        id2 = [k for k in kept if k != id1][0]
        self.assertEqual((line['kind'], line['files'], line['ref']), ('narrowed', ['test_calc.py'], f'{id2}/01'))
        self.assertFalse(stray.exists())
        self.assertEqual(sorted(ma_checks.kept_closure(self.task, rec3)), sorted([id1, id2]))
        self.assertEqual(kept, sorted([id1, id2]))
        self.assertTrue(ma_checks.passed(rec3) and ma_checks.passed(rec2))
        # a carried line takes over the reference of a carried base line
        self.put('docs/unread.md', 'u\n')
        self.assertEqual(self.run_cc().returncode, 0)
        carried = self.record()['lines'][0]
        self.assertEqual((carried['kind'], carried['ref'].split('/')[0] in self.kept()), ('carried', True))
        self.put('docs/unread2.md', 'u\n')
        self.assertEqual(self.run_cc().returncode, 0)
        again = self.record()['lines'][0]
        self.assertEqual((again['kind'], again['ref'], again['log']), ('carried', carried['ref'], carried['log']))

    def test_same_test_file_under_two_commands_narrows_both(self):
        self.setup_task([('u1', [UT_HALF, UT])])
        self.full_run()
        self.put('docs/guide.md', 'add changed\n')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertEqual(self.first(res), 'check-commands: docs-only round: 2 run (2 narrowed), 0 carried, 0 failed, '
                                          f'0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual([l['files'] for l in self.record()['lines']], [['test_guide.py'], ['test_guide.py']])

    def test_deleted_document_runs_in_full(self):
        self.full_run()
        (self.root / 'docs' / 'guide.md').unlink()
        plan = (self.task / 'plan.md').read_text(encoding='utf-8')
        self.assertEqual(ma_checks.docs_round(self.task, self.root, 'dev', plan)['status'],
                         'stale (1 paths differ: docs/guide.md)')
        self.assert_full(self.run_cc())

    def test_renamed_document_runs_in_full(self):
        self.full_run()
        git(self.root, 'mv', 'docs/guide.md', 'docs/guide-new.md')
        plan = (self.task / 'plan.md').read_text(encoding='utf-8')
        self.assertEqual(ma_checks.docs_round(self.task, self.root, 'dev', plan)['status'],
                         'stale (2 paths differ: docs/guide-new.md, docs/guide.md)')
        self.assert_full(self.run_cc())

    def test_failing_narrowed_command_fails_the_record_and_the_next_run_is_full(self):
        self.full_run()
        self.put('docs/guide.md', 'no word here\n')
        res = self.run_cc()
        self.assertEqual(res.returncode, 1, res.stdout)
        lines = res.stdout.splitlines()
        self.assertTrue(lines[0].startswith('check-commands: docs-only round: 2 run (1 narrowed), 0 carried, 1 failed'))
        failed = [l for l in lines if l.startswith('failed: ')]
        self.assertEqual(len(failed), 1)
        self.assertIn('python3 -m unittest discover -s tests -p test_guide.py (u1) exit 1:', failed[0])
        self.assertFalse(ma_checks.passed(self.record()))
        res = self.run_cc()   # the tree is the same: the passing line is kept, the failing command runs in full
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertNotIn('docs-only', res.stdout)
        self.assertTrue(self.first(res).startswith('check-commands: same tree: 1 run, 1 kept, 1 failed'), res.stdout)
        self.put('docs/guide.md', 'still no word\n')
        res = self.run_cc()   # a changed tree after a failed record: the full run
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertNotIn('docs-only', res.stdout)
        self.assertEqual(self.kept(), [])

    def test_narrowed_summary_joins_one_part_per_invocation(self):
        self.put('tests/test_guide_two.py', TEST_GUIDE.replace('Guide', 'GuideTwo'))
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'second reader')
        self.full_run()
        self.put('docs/guide.md', 'add changed\n')
        self.assertEqual(self.run_cc().returncode, 0)
        line = self.record()['lines'][0]
        self.assertEqual(line['files'], ['test_guide.py', 'test_guide_two.py'])
        parts = line['summary'].split('; ')
        self.assertEqual(len(parts), 2, line['summary'])
        log = (self.task / 'checks' / '01.log').read_text(encoding='utf-8')
        for part in parts:
            self.assertRegex(part, r'^Ran 1 test in [\d.]+s, OK$')
            self.assertIn(part.split(', OK')[0], log)
        self.assertIn(' && ', log.splitlines()[0])

    def test_summary_of_several_ran_lines(self):
        mod = load_script()
        out = 'Ran 2 tests in 0.1s\n\nOK\n.\nRan 1 test in 0.2s\n\nFAILED (failures=1)\n'
        self.assertEqual(mod.summary_of(out), 'Ran 2 tests in 0.1s, OK; Ran 1 test in 0.2s, FAILED (failures=1)')
        self.assertEqual(mod.summary_of('Ran 3 tests in 0.001s\n\nOK\n'), 'Ran 3 tests in 0.001s, OK')

    def test_kill_after_the_logs_moved_leaves_no_record_and_the_next_run_is_full(self):
        self.full_run()
        self.put('docs/guide.md', 'add changed\n')
        mod = load_script()

        def boom(*args, **kwargs):
            raise ValueError('boom')

        mod.run_command = boom
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main(['--task', str(self.task)])
        self.assertEqual(code, 3, out.getvalue())
        self.assertFalse((self.task / ma_schema.CHECKS).exists())
        self.assert_full(self.full_run())

    def test_docs_round_decision_and_status_strings(self):
        plan = (self.task / 'plan.md').read_text(encoding='utf-8')
        self.assertEqual(ma_checks.docs_round(self.task, self.root, 'dev', plan)['kind'], 'full')   # no record
        self.full_run()
        self.assertEqual(ma_checks.docs_round(self.task, self.root, 'dev', plan)['status'], 'current')
        self.put('docs/guide.md', 'add changed\n')
        decision = ma_checks.docs_round(self.task, self.root, 'dev', plan)
        self.assertEqual((decision['kind'], decision['docs']), ('run due', ['docs/guide.md']))
        self.assertEqual(decision['status'], 'docs-only (run due; 1 paths differ: docs/guide.md; test files: test_guide.py)')
        self.run_cc()
        kept = self.kept()[0]
        self.assertEqual(ma_checks.status(self.task, self.root, 'dev', plan),
                         f'docs-only (checked; 1 document paths since {kept}: docs/guide.md)')

    def test_docs_round_failure_falls_back_to_documented_stale_and_says_why(self):
        plan = (self.task / 'plan.md').read_text(encoding='utf-8')
        err = io.StringIO()
        original = ma_checks._decide
        ma_checks._decide = lambda *a: (_ for _ in ()).throw(ValueError('reader finder broke'))
        try:
            with contextlib.redirect_stderr(err):
                decision = ma_checks.docs_round(self.task, self.root, 'dev', plan)
        finally:
            ma_checks._decide = original
        self.assertEqual(decision, {'kind': 'full', 'status': 'stale (0 paths differ: none)'})
        self.assertIn('ValueError: reader finder broke', err.getvalue())

    def test_docs_only_fixture_records_parse(self):
        docs_only = ma_checks.parse_record((FIXTURES / 'checks-docs-only' / 'checks.md').read_text(encoding='utf-8'))
        line = docs_only['lines'][0]
        self.assertEqual((line['kind'], line['outcome'], line['code'], line['files'], line['ref'], line['log']),
                         ('narrowed', 'exit', 0, ['check_guide.py'], '261120-100000/01', 'checks/01.log'))
        self.assertEqual(docs_only['result'], '1 run, 0 failed, 0 not run, 0 carried')
        self.assertEqual(docs_only['paths'], {'docs/guide.md': '17e725ef2188'})
        kept_dir = FIXTURES / 'checks-docs-only' / 'checks' / 'kept' / '261120-100000'
        kept = ma_checks.parse_record((kept_dir / 'checks.md').read_text(encoding='utf-8'))
        self.assertEqual((kept['lines'][0]['kind'], kept['lines'][0]['ref']), ('exit', None))
        self.assertTrue(ma_checks.passed(kept) and ma_checks.passed(docs_only))
        self.assertEqual(ma_checks.record_id(kept), '261120-100000')
        for name in ('checks-docs-and-code', 'checks-readme-only'):
            rec = ma_checks.parse_record((FIXTURES / name / 'checks.md').read_text(encoding='utf-8'))
            self.assertEqual((rec['lines'][0]['kind'], rec['lines'][0]['summary']), ('exit', 'Ran 4 tests in 0.001s, OK'))
        carried = ('# Check record: t\nFingerprint: none (not a git location)\nTaken: 2026-11-27 14:02:11\n'
                   'Result: 0 run, 0 failed, 0 not run, 1 carried\n\n'
                   '- 01 `x` (u1) → carried from 261127-140211/02: exit 0 | Ran 1 test in 0.1s, OK | 3 s | '
                   'checks/kept/261127-140211/02.log\n')
        item = ma_checks.parse_record(carried)['lines'][0]
        self.assertEqual((item['kind'], item['ref'], item['log']), ('carried', '261127-140211/02',
                                                                    'checks/kept/261127-140211/02.log'))
        self.assertIsNone(ma_checks.parse_record(carried.replace('→ carried from', '→ carried frm')))


# --- the wider document set: root files and the project's settings file ---

SETTINGS = '.claude/my-agent/checks.json'
TEST_NAMES = '''import unittest


class Names(unittest.TestCase):
    def test_names(self):
        self.assertTrue('CLAUDE.md' and 'README-ko.md')
'''


class WiderDocumentSetTest(DocsRoundBase):
    def setUp(self):
        super().setUp()
        self.put('CLAUDE.md', 'rules\n')
        self.put('README-ko.md', 'ko\n')
        self.put('README-zz.md', 'zz\n')
        self.put('sub/CLAUDE.md', 'sub\n')
        self.put('tests/test_names.py', TEST_NAMES)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'root documents')
        self.plan = (self.task / 'plan.md').read_text(encoding='utf-8')

    def status(self):
        return ma_checks.docs_round(self.task, self.root, 'dev', self.plan)['status']

    def commit_settings(self, body):
        self.put(SETTINGS, body)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'settings')

    def test_root_claude_md_narrows_the_unittest_command_only(self):
        self.full_run()
        self.put('CLAUDE.md', 'rules changed\n')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        lines = res.stdout.splitlines()
        self.assertEqual(lines[0], 'check-commands: docs-only round: 2 run (1 narrowed), 0 carried, 0 failed, '
                                   f'0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual(lines[1], 'docs-only: 1 paths (CLAUDE.md); test files: test_names.py')
        first, second = self.record()['lines']
        self.assertEqual((first['kind'], first['files'], second['kind']), ('narrowed', ['test_names.py'], 'exit'))

    def test_root_readme_ko_narrows(self):
        self.full_run()
        self.put('README-ko.md', 'ko changed\n')
        res = self.run_cc()
        self.assertEqual(res.stdout.splitlines()[1], 'docs-only: 1 paths (README-ko.md); test files: test_names.py')

    def test_a_root_document_no_test_reads_is_carried_and_the_other_command_runs(self):
        self.full_run()
        self.put('README-zz.md', 'zz changed\n')
        res = self.run_cc()
        self.assertEqual(res.stdout.splitlines()[0],
                         'check-commands: docs-only round: 1 run (0 narrowed), 1 carried, 0 failed, '
                         f'0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual(res.stdout.splitlines()[1], 'docs-only: 1 paths (README-zz.md); test files: none')

    def test_document_and_code_change_together_runs_in_full(self):
        self.full_run()
        self.put('CLAUDE.md', 'rules changed\n')
        self.put('calc.py', 'def add(a, b):\n    return b + a\n')
        self.assert_full(self.full_run())

    def test_nested_claude_md_without_settings_runs_in_full(self):
        self.full_run()
        self.put('sub/CLAUDE.md', 'sub changed\n')
        self.assert_full(self.full_run())

    def test_settings_pattern_makes_a_path_a_document(self):
        self.commit_settings('{"documents": ["sub/CLAUDE.md"]}\n')
        self.full_run()
        self.put('sub/CLAUDE.md', 'sub changed\n')
        res = self.run_cc()
        self.assertEqual(res.stdout.splitlines()[1], 'docs-only: 1 paths (sub/CLAUDE.md); test files: test_names.py')

    def test_missing_settings_file_prints_no_extra_line(self):
        res = self.full_run()
        self.assertEqual(len(res.stdout.splitlines()), 1, res.stdout)

    def test_invalid_settings_file_is_named_on_the_second_line_and_ignored(self):
        self.put(SETTINGS, '{\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'bad settings')
        res = self.full_run()
        lines = res.stdout.splitlines()
        self.assertTrue(lines[1].startswith(f'check-commands: settings file {SETTINGS} ignored (invalid JSON: '), lines[1])
        self.assertTrue(lines[1].endswith('); only the common document set counts'), lines[1])
        self.put('CLAUDE.md', 'rules changed\n')
        res = self.run_cc()
        lines = res.stdout.splitlines()
        self.assertTrue(lines[0].startswith('check-commands: docs-only round: 2 run (1 narrowed)'), lines[0])
        self.assertIn('settings file', lines[1])
        self.assertEqual(lines[2], 'docs-only: 1 paths (CLAUDE.md); test files: test_names.py')

    def test_a_settings_change_is_a_differing_path_and_runs_in_full(self):
        self.commit_settings('{"documents": ["notes/**"]}\n')
        self.full_run()
        self.put(SETTINGS, '{"documents": ["other/**"]}\n')
        self.assertEqual(self.status(), f'stale (1 paths differ: {SETTINGS})')
        self.assert_full(self.full_run())

    def test_a_git_ignored_settings_file_is_still_in_the_fingerprint(self):
        self.put('.gitignore', '__pycache__/\n.claude/\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'ignore .claude')
        self.put(SETTINGS, '{"documents": ["notes/**"]}\n')
        self.full_run()
        self.assertIn(SETTINGS, self.record()['paths'])
        self.put(SETTINGS, '{"documents": ["other/**"]}\n')
        self.assertEqual(self.status(), f'stale (1 paths differ: {SETTINGS})')
        (self.root / SETTINGS).unlink()
        self.assertEqual(self.status(), f'stale (1 paths differ: {SETTINGS})')

    def test_the_task_folder_does_not_enter_the_decision(self):
        (self.task / 'review.md').write_text('BLOCKER 0\n\n## Applied after review\n- x\n', encoding='utf-8')
        (self.task / 'archive').mkdir()
        (self.task / 'archive' / 'old.md').write_text('old\n', encoding='utf-8')
        self.full_run()
        self.put('CLAUDE.md', 'rules changed\n')
        res = self.run_cc()
        self.assertTrue(res.stdout.splitlines()[0].startswith('check-commands: docs-only round: 2 run (1 narrowed)'),
                        res.stdout)


# --- covered single-file commands (docs/specs/my-agent/check-run.md) ---

TEST_OK = 'import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n'
TEST_FAIL = 'import unittest\n\n\nclass T(unittest.TestCase):\n    def test_fail(self):\n        self.fail("no")\n'
TEST_SLOW = 'import time\nimport unittest\n\n\nclass T(unittest.TestCase):\n    def test_slow(self):\n        time.sleep(30)\n'
HEAD = 'a' * 40


def skip_record(first, cover_line, cover_code=0):
    """A record text in the form of the checks-skipped fixture: line 01 skipped, line 02 the covering command."""
    return '\n'.join([
        '# Check record: probe', f'Fingerprint: head={HEAD} files=0123456789ab paths=0', 'Taken: 2026-12-02 10:00:00',
        'Result: 1 run, 0 failed, 0 not run, 1 skipped', '', first,
        cover_line.replace('exit 0', f'exit {cover_code}'), '', '## Fingerprint paths', ''])


class CoveredSkipTest(Base):
    def setUp(self):
        super().setUp()
        self.put('.gitignore', '__pycache__/\n')
        self.put('tests/test_a.py', TEST_OK)
        self.put('tests/test_b.py', TEST_OK)
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'tests')

    def put(self, rel, body):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding='utf-8')

    def ut(self, pattern=None, interp='python3', extra=''):
        return f'{interp} -m unittest discover -s {self.root}/tests' + (f' -p {pattern}' if pattern else '') + extra

    def first(self, res):
        return res.stdout.splitlines()[0]

    def test_single_file_command_before_a_wider_one_is_skipped_and_names_it(self):
        single, wide = self.ut('test_a.py'), self.ut()
        self.setup_task([('u1', [single, wide])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.first(res), 'check-commands: 1 run, 0 failed, 0 not run (Environment), 1 skipped (covered); '
                                          f'record: {self.task}/checks.md')
        self.assertIn(f'- 01 `{single}` (u1) → skipped: covered by 02 `{wide}`\n', self.record_text())
        self.assertEqual(self.record()['result'], '1 run, 0 failed, 0 not run, 1 skipped')
        self.assertFalse((self.task / 'checks' / '01.log').exists())
        line = self.record()['lines'][0]
        self.assertEqual((line['kind'], line['cover'], line['cover_command'], line['cover_state'], line['outcome']),
                         ('skipped', '02', wide, 'passed', None))
        self.assertTrue(ma_checks.passed(self.record()))

    def test_equal_single_file_commands_run_the_first_and_skip_the_later(self):
        first = f'python3 -m unittest discover -s {self.root}/tests/ -p test_a.py'
        second = self.ut('test_a.py')
        self.setup_task([('u1', [first, second])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.first(res), 'check-commands: 1 run, 0 failed, 0 not run (Environment), 1 skipped (covered); '
                                          f'record: {self.task}/checks.md')
        lines = self.record()['lines']
        self.assertEqual((lines[0]['kind'], lines[1]['kind'], lines[1]['cover'], lines[1]['cover_command']),
                         ('exit', 'skipped', '01', first))

    def test_other_forms_are_neither_skipped_nor_covering(self):
        single = self.ut('test_a.py')
        for other in (self.ut(interp='python'), self.ut(extra=' -k test_ok'), self.ut(extra=' | cat'),
                      self.ut(extra=' && echo done')):
            with self.subTest(other=other):
                self.setup_task([('u1', [single, other])])
                (self.task / ma_schema.CHECKS).unlink(missing_ok=True)   # an equal tree would keep the earlier lines
                self.run_cc()
                kinds = [l['kind'] for l in self.record()['lines']]
                self.assertEqual(kinds[0], 'exit', other)
                self.assertNotIn('skipped', kinds)
                self.assertNotIn('skipped', self.record()['result'])

    def test_an_equal_single_file_command_of_another_interpreter_word_is_not_skipped(self):
        self.setup_task([('u1', [self.ut('test_a.py'), self.ut('test_a.py', interp='python')])])
        self.run_cc()
        self.assertEqual([l['kind'] for l in self.record()['lines']], ['exit', 'exit'])

    def test_a_chained_unittest_command_is_never_narrowed_in_a_docs_only_round(self):
        self.put('docs/guide.md', 'g\n')
        self.put('tests/test_guide.py', 'import unittest\nfrom pathlib import Path\n\n\nclass G(unittest.TestCase):\n'
                 '    def test_g(self):\n        Path(__file__).resolve().parents[1].joinpath("docs", "guide.md").read_text()\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'docs')
        chain = f'{self.ut()} && {self.ut("test_guide.py")}'
        self.setup_task([('u1', [chain])])
        self.assertEqual(self.run_cc().returncode, 0)
        self.put('docs/guide.md', 'g two\n')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertTrue(self.first(res).startswith('check-commands: docs-only round: 1 run (0 narrowed), 0 carried'),
                        res.stdout)
        self.assertEqual([(l['kind'], l['command']) for l in self.record()['lines']], [('exit', chain)])

    def test_a_failing_cover_gives_the_not_run_form_and_the_next_run_is_full(self):
        self.put('tests/test_fail.py', TEST_FAIL)
        single, wide = self.ut('test_a.py'), self.ut()
        self.setup_task([('u1', [single, wide])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 1, res.stdout)
        self.assertEqual(self.first(res), 'check-commands: 1 run, 1 failed, 0 not run (Environment), 1 skipped (covered); '
                                          f'record: {self.task}/checks.md')
        self.assertEqual(sum(1 for l in res.stdout.splitlines() if l.startswith('failed: ')), 1, res.stdout)
        self.assertIn(f'- 01 `{single}` (u1) → not run: covered by 02 `{wide}`, which failed\n', self.record_text())
        self.assertEqual(self.record()['result'], '1 run, 1 failed, 0 not run, 1 skipped')
        line = self.record()['lines'][0]
        self.assertEqual((line['kind'], line['cover_state']), ('skipped', 'failed'))
        self.assertFalse(ma_checks.passed(self.record()))
        self.put('docs/new.md', 'n\n')
        res = self.run_cc()
        self.assertNotIn('docs-only', res.stdout)

    def test_a_cover_that_times_out_gives_the_timed_out_form_and_the_next_run_is_full(self):
        self.put('tests/test_slow.py', TEST_SLOW)
        single, wide = self.ut('test_a.py'), self.ut()
        self.setup_task([('u1', [single, wide])], explore=[f'- `{wide}`: pass (0.2 s)'])
        mod = load_script()
        old = ma_checks.MIN_LIMIT
        ma_checks.MIN_LIMIT = 1
        self.addCleanup(setattr, ma_checks, 'MIN_LIMIT', old)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mod.main(['--task', str(self.task)])
        self.assertEqual(code, 1, out.getvalue())
        self.assertIn(f'- 01 `{single}` (u1) → not run: covered by 02 `{wide}`, which timed out\n', self.record_text())
        self.assertEqual(self.record()['lines'][0]['cover_state'], 'timed out')
        self.assertFalse(ma_checks.passed(self.record()))
        self.put('docs/new.md', 'n\n')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            mod.main(['--task', str(self.task)])
        self.assertNotIn('docs-only', out.getvalue())

    def test_a_cover_not_run_here_is_no_cover(self):
        single, wide = self.ut('test_a.py'), self.ut()
        self.setup_task([('u1', [single, wide])], scope=[f'- Environment: `{wide}` — not run here (too slow)'])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.first(res), 'check-commands: 1 run, 0 failed, 1 not run (Environment); '
                                          f'record: {self.task}/checks.md')
        self.assertEqual([l['kind'] for l in self.record()['lines']], ['exit', 'not run'])
        self.assertEqual(self.record()['result'], '1 run, 0 failed, 1 not run')

    def test_a_record_without_skips_keeps_the_old_forms(self):
        self.setup_task([('u1', [OK_A, self.ut('test_a.py')])])
        res = self.run_cc()
        self.assertEqual(self.first(res), f'check-commands: 2 run, 0 failed, 0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual(self.record_text().splitlines()[3], 'Result: 2 run, 0 failed, 0 not run')

    def test_parse_record_reads_both_skipped_forms(self):
        cover = '- 02 `W` (u1) → exit 0 | Ran 2 tests in 0.0s, OK | 1 s | checks/02.log'
        ok = ma_checks.parse_record(skip_record('- 01 `S` (u1) → skipped: covered by 02 `W`', cover))
        line = ok['lines'][0]
        self.assertEqual((line['kind'], line['n'], line['cover'], line['cover_command'], line['cover_state'], line['outcome']),
                         ('skipped', '01', '02', 'W', 'passed', None))
        self.assertTrue(ma_checks.passed(ok))
        for state in ('failed', 'timed out'):
            rec = ma_checks.parse_record(skip_record(f'- 01 `S` (u1) → not run: covered by 02 `W`, which {state}', cover))
            self.assertEqual((rec['lines'][0]['kind'], rec['lines'][0]['cover_state']), ('skipped', state))
            self.assertFalse(ma_checks.passed(rec), state)
        self.assertIsNone(ma_checks.parse_record(
            skip_record('- 01 `S` (u1) → not run: covered by 02 `W`, which did not run', cover)))
        failing = ma_checks.parse_record(skip_record('- 01 `S` (u1) → skipped: covered by 02 `W`', cover, cover_code=1))
        self.assertFalse(ma_checks.passed(failing))
        missing = ma_checks.parse_record(skip_record('- 01 `S` (u1) → skipped: covered by 09 `W`', cover))
        self.assertFalse(ma_checks.passed(missing))

    def test_narrowed_run_on_a_base_with_skipped_lines_carries_or_narrows_from_the_cover(self):
        self.put('.gitignore', '__pycache__/\n')
        self.put('docs/guide.md', 'add\n')
        self.put('docs/calc-notes.md', 'n\n')
        self.put('tests/test_guide.py', TEST_GUIDE)
        self.put('tests/test_calc.py', TEST_CALC)
        self.put('calc.py', 'def add(a, b):\n    return a + b\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'docs project')
        guide, calc, wide = self.ut('test_guide.py'), self.ut('test_calc.py'), self.ut()
        self.setup_task([('u1', [guide, calc, wide])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        base_id = ma_checks.record_id(self.record())
        self.assertEqual([l['kind'] for l in self.record()['lines']], ['skipped', 'skipped', 'exit'])
        self.put('docs/guide.md', 'add changed\n')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        rec = self.record()
        self.assertEqual(rec['result'], '2 run, 0 failed, 0 not run, 1 carried')
        first, second, third = rec['lines']
        self.assertEqual((first['kind'], first['files'], first['ref']), ('narrowed', ['test_guide.py'], f'{base_id}/03'))
        self.assertEqual((second['kind'], second['ref'], second['log']),
                         ('carried', f'{base_id}/03', f'checks/kept/{base_id}/03.log'))
        self.assertEqual((third['kind'], third['files'], third['ref']), ('narrowed', ['test_guide.py'], f'{base_id}/03'))
        self.assertNotIn('skipped', self.record_text().split('## Fingerprint paths')[0])
        self.assertTrue((self.task / 'checks' / 'kept' / base_id / '03.log').is_file())


# --- how the commands are read: prose spans, folders, fenced blocks, headers (docs/specs/my-agent/check-run.md) ---

PWD = 'python3 -c "import os; print(os.getcwd())"'
FENCE = '```'


class ReadingCommandsTest(Base):
    def raw(self, units, explore=None):
        """units: [(id, [raw lines of the check-commands part])]; explore: [raw lines under `## Check commands`]."""
        self.setup_task([('u1', [])])
        plan = ['# Plan: probe', '', '## Work units', '']
        for uid, lines in units:
            plan += [f'### {uid} Name', '', '- Agent: `my-agent:coder`', '- Files to change: `a.py`', '- Change: x', *lines,
                     '- Parallel group: group 1', '- Completion criteria: 1', '- Status: done', '']
        plan += ['## Approval', '', '- Approved 2026-11-27 09:00 G1-B', '']
        (self.task / 'plan.md').write_text('\n'.join(plan), encoding='utf-8')
        if explore is not None:
            (self.task / 'explore.md').write_text('# Explore\n\n## Check commands\n' + '\n'.join(explore) + '\n',
                                                  encoding='utf-8')

    def commands(self):
        return [l['command'] for l in self.record()['lines']]

    def test_a_later_span_on_the_unit_line_is_prose_and_is_named_not_run(self):
        self.raw([('u1', [f'- Check commands: `{OK_A}` (multi>=1 `multi>=1`)'])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [OK_A])
        self.assertFalse((self.root / '=1').exists())
        lines = res.stdout.splitlines()
        self.assertEqual(lines[0], f'check-commands: 1 run, 0 failed, 0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual(lines[1], 'check-commands: not a command, not run: `multi>=1` (u1)')

    def test_a_later_span_on_a_nested_bullet_and_on_an_explore_line_is_prose(self):
        self.raw([('u1', [f'- Check commands: `{OK_A}`', f'  - `{OK_B}` then `{OK_C}`'])],
                 explore=[f'- `{OK_C}` and `python3 -c "print(\'d\')"`: pass (1 s)'])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [OK_A, OK_B, OK_C])
        lines = res.stdout.splitlines()
        self.assertEqual(lines[1:3], [f'check-commands: not a command, not run: `{OK_C}` (u1)',
                                      'check-commands: not a command, not run: `python3 -c "print(\'d\')"` (explore)'])

    def test_folder_forms_merge_by_resolved_folder_and_run_in_it(self):
        (self.root / 'plugins' / 'x').mkdir(parents=True)
        self.raw([('u1', [f'- Check commands: `{PWD}` in plugins/x, first', f'  - `{PWD}` in `plugins/x`', f'  - `{PWD}`',
                          f'  - `{PWD}` in {self.root}/plugins/x', f'  - `{PWD}` in `{self.root}`'])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(res.stdout.splitlines()[0],
                         f'check-commands: 2 run, 0 failed, 0 not run (Environment); record: {self.task}/checks.md')
        self.assertNotIn('not a command', res.stdout)
        first, second = self.record()['lines']
        self.assertEqual((first['folder'], second['folder']), ('plugins/x', None))
        self.assertIn(f'- 01 `{PWD}` in `plugins/x` (u1) → exit 0 | ', self.record_text())
        self.assertIn(f'- 02 `{PWD}` (u1) → exit 0 | ', self.record_text())
        self.assertEqual((self.task / 'checks' / '01.log').read_text(encoding='utf-8').splitlines()[1],
                         f'cwd: {self.root}/plugins/x')
        self.assertEqual((self.task / 'checks' / '02.log').read_text(encoding='utf-8').splitlines()[1], f'cwd: {self.root}')
        self.assertEqual(first['summary'], f'{self.root}/plugins/x')

    def test_the_same_discover_text_in_two_folders_runs_in_both(self):
        discover = 'python3 -m unittest discover -s tests'
        for folder in ('a', 'b'):
            (self.root / folder / 'tests').mkdir(parents=True)
            (self.root / folder / 'tests' / 'test_x.py').write_text(TEST_OK, encoding='utf-8')
        self.raw([('u1', [f'- Check commands: `{discover}` in `a`', f'  - `{discover}` in `b`'])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        rec = self.record()
        self.assertEqual([(l['kind'], l['folder']) for l in rec['lines']], [('exit', 'a'), ('exit', 'b')])
        self.assertEqual(rec['result'], '2 run, 0 failed, 0 not run')

    def test_a_missing_or_outside_folder_fails_and_runs_nothing_elsewhere(self):
        (Path(self.tmp.name) / 'outside').mkdir()
        touch = 'python3 -c "open(\'marker\', \'w\').write(\'x\')"'
        self.raw([('u1', [f'- Check commands: `{touch}` in `missing`', f'  - `{touch}` in `../outside`'])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        lines = res.stdout.splitlines()
        self.assertEqual(lines[0], f'check-commands: 0 run, 2 failed, 0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual(lines[1:], [f'failed: {touch} in `missing` (u1) failed: folder does not exist; log: none',
                                     f'failed: {touch} in `../outside` (u1) failed: folder is outside the task location; '
                                     'log: none'])
        text = self.record_text()
        self.assertIn(f'- 01 `{touch}` in `missing` (u1) → failed: folder does not exist\n', text)
        self.assertIn(f'- 02 `{touch}` in `../outside` (u1) → failed: folder is outside the task location\n', text)
        self.assertEqual(self.record()['result'], '0 run, 2 failed, 0 not run')
        self.assertFalse(ma_checks.passed(self.record()))
        for where in (self.root, self.root / 'missing', Path(self.tmp.name) / 'outside', self.root.parent):
            self.assertFalse((where / 'marker').exists(), where)
        self.assertFalse((self.task / 'checks' / '01.log').exists())

    def test_fenced_blocks_under_the_unit_header_and_the_explore_header_run_each_line(self):
        self.raw([('u1', ['- Check commands:', f'  {FENCE}sh', '  # a comment', f'  {OK_A}', '', f'  python3 -c \\',
                          '    "print(\'b\')"', f'  {FENCE}']),
                  ('u2', ['- Check commands:', '  ~~~', f'  {OK_C}', '  ~~~~'])],
                 explore=[f'{FENCE}', 'python3 -c "print(\'d\')"', f'{FENCE}'])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [OK_A, OK_B, OK_C, 'python3 -c "print(\'d\')"'])
        self.assertEqual([l['source'] for l in self.record()['lines']], ['u1', 'u1', 'u2', 'explore'])
        self.assertNotIn('unclosed', res.stdout)

    def test_a_header_with_text_after_the_key_counts(self):
        self.raw([('u1', ['- Check commands (run in order):', f'  - `{OK_A}`', f'  - `{OK_B}`'])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [OK_A, OK_B])

    def test_an_empty_fence_and_a_fence_of_comments_give_no_command(self):
        self.raw([('u1', [f'- Check commands: `{OK_A}`']),
                  ('u2', ['- Check commands:', f'  {FENCE}', f'  {FENCE}', f'  {FENCE}sh', '  # nothing', '  #  here', f'  {FENCE}'])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [OK_A])
        self.assertEqual(res.stdout.splitlines(), [f'check-commands: 1 run, 0 failed, 0 not run (Environment); record: {self.task}/checks.md'])

    def test_an_unclosed_fence_gives_no_command_and_is_named(self):
        self.raw([('u1', ['- Check commands:', f'  {FENCE}sh', f'  {OK_A}']), ('u2', [f'- Check commands: `{OK_B}`'])],
                 explore=[f'{FENCE}', OK_C])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [OK_B])
        lines = res.stdout.splitlines()
        self.assertEqual(lines[1:], ['check-commands: unclosed fence: u1; no command read from it',
                                     'check-commands: unclosed fence: explore; no command read from it'])

    def test_explore_command_starting_with_cd_is_not_run(self):
        cd = f'cd {self.root} && python3 -m unittest discover -s tests'
        self.raw([('u1', [f'- Check commands: `{OK_A}`'])], explore=[f'- `{OK_B}`', f'- `{cd}`'])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [OK_A, OK_B])
        self.assertFalse((self.task / 'checks' / '03.log').exists())
        self.assertIn(f'check-commands: not a command, not run: `{cd}` (explore.md line 5: starts with cd)',
                      res.stdout.splitlines())

    def test_plan_command_with_placeholder_is_not_run(self):
        dots, ell = 'python3 -m unittest discover -s tests -p ...', 'pytest tests -p …'
        self.raw([('u1', [f'- Check commands: `{dots}` (criterion 1)', f'  - `{ell}` (criterion 1)'])],
                 explore=[f'- `{OK_A}`'])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [OK_A])
        lines = res.stdout.splitlines()
        self.assertIn(f'check-commands: not a command, not run: `{dots}` (plan.md line 10: holds the placeholder ...)', lines)
        self.assertIn(f'check-commands: not a command, not run: `{ell}` (plan.md line 11: holds the placeholder …)', lines)

    def test_fenced_cd_command_is_not_run(self):
        cd = f'cd {self.root} && python3 -m unittest discover'
        self.raw([('u1', ['- Check commands:', f'  {FENCE}sh', f'  {cd}', f'  {OK_A}', f'  {FENCE}'])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [OK_A])
        self.assertIn(f'check-commands: not a command, not run: `{cd}` (plan.md line 12: starts with cd)', res.stdout.splitlines())

    def test_dots_inside_a_word_still_run(self):
        (self.root / 'more.txt').write_text('more\n', encoding='utf-8')
        git(self.root, 'add', 'more.txt')
        git(self.root, 'commit', '-q', '-m', 'more')
        range_cmd, quoted = 'git log --oneline HEAD~1...HEAD', 'python3 -c "print(\'x...y\')"'
        self.raw([('u1', [f'- Check commands: `{range_cmd}`', f'  - `{quoted}`'])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.commands(), [range_cmd, quoted])
        self.assertNotIn('not a command', res.stdout)

    def test_refused_command_changes_no_count_or_exit(self):
        self.raw([('u1', [f'- Check commands: `{OK_A}`', '  - `cd /nowhere && false`'])])
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(res.stdout.splitlines()[0],
                         f'check-commands: 1 run, 0 failed, 0 not run (Environment); record: {self.task}/checks.md')
        self.assertEqual(self.record()['result'], '1 run, 0 failed, 0 not run')
        self.assertEqual(self.commands(), [OK_A])

    def test_records_with_and_without_a_folder_part_parse(self):
        head = ('# Check record: t\nFingerprint: none (not a git location)\nTaken: 2026-11-27 14:02:11\n'
                'Result: 2 run, 0 failed, 0 not run\n\n')
        rec = ma_checks.parse_record(head + '- 01 `x` (u1) → exit 0 | OK | 3 s | checks/01.log\n'
                                     '- 02 `x` in `plugins/x` (u1, explore) → exit 0 | OK | 3 s | checks/02.log\n')
        self.assertEqual([(l['n'], l['command'], l['folder'], l['source']) for l in rec['lines']],
                         [('01', 'x', None, 'u1'), ('02', 'x', 'plugins/x', 'u1, explore')])
        bad = ma_checks.parse_record(head.replace('0 failed', '1 failed') + '- 01 `x` in `missing` (u1) → failed: folder does not exist\n')
        self.assertEqual((bad['lines'][0]['kind'], bad['lines'][0]['folder']), ('failed', 'missing'))
        self.assertFalse(ma_checks.passed(bad))


# --- the same tree: a run keeps what passed (docs/specs/my-agent/check-run.md, "Same tree") ---

class SameTreeTest(DocsRoundBase):
    raw = ReadingCommandsTest.raw

    def setUp(self):
        super().setUp()
        self.setup_task([('u1', [OK_A, OK_B])])

    def go(self, code=0):
        res = self.run_cc()
        self.assertEqual(res.returncode, code, res.stdout + res.stderr)
        return res

    def refs(self):
        return [(l['kind'], l['ref']) for l in self.record()['lines']]

    def assert_plain(self, res, n=2):
        self.assert_full(res, n=n)
        self.assertNotIn('carried from', self.record_text())

    def test_a_new_command_runs_and_the_passing_lines_come_back_carried(self):
        self.full_run()
        id1 = ma_checks.record_id(self.record())
        self.setup_task([('u1', [OK_A, OK_B, OK_C])])
        res = self.go()
        self.assertEqual(self.first(res), 'check-commands: same tree: 1 run, 2 kept, 0 failed, 0 not run (Environment); '
                                          f'record: {self.task}/checks.md')
        rec = self.record()
        self.assertEqual(rec['result'], '1 run, 0 failed, 0 not run, 2 kept')
        self.assertEqual(self.refs(), [('carried', f'{id1}/01'), ('carried', f'{id1}/02'), ('exit', None)])
        self.assertEqual([l['log'] for l in rec['lines']],
                         [f'checks/kept/{id1}/01.log', f'checks/kept/{id1}/02.log', 'checks/03.log'])
        self.assertTrue(all((self.task / l['log']).is_file() for l in rec['lines']))
        self.assertIn(f'- 01 `{OK_A}` (u1) → carried from {id1}/01: exit 0 | a | ', self.record_text())

    def test_nothing_new_runs_nothing_and_a_third_run_keeps_the_origins(self):
        self.full_run()
        id1 = ma_checks.record_id(self.record())
        plan = (self.task / 'plan.md').read_text(encoding='utf-8')
        for _ in range(2):
            res = self.go()
            self.assertEqual(self.first(res), 'check-commands: same tree: 0 run, 2 kept, 0 failed, 0 not run (Environment); '
                                              f'record: {self.task}/checks.md')
            self.assertEqual(self.refs(), [('carried', f'{id1}/01'), ('carried', f'{id1}/02')])
            self.assertEqual(self.kept(), [id1])   # the middle record's folder is removed
        self.assertEqual(self.record()['result'], '0 run, 0 failed, 0 not run, 2 kept')
        self.assertEqual(ma_checks.status(self.task, self.root, 'dev', plan), 'current')

    def test_after_a_failed_record_the_failed_and_timed_out_lines_run_again(self):
        self.setup_task([('u1', [OK_A, BAD])])
        self.full_run(1)
        id1 = ma_checks.record_id(self.record())
        res = self.go(1)
        self.assertEqual(self.first(res), 'check-commands: same tree: 1 run, 1 kept, 1 failed, 0 not run (Environment); '
                                          f'record: {self.task}/checks.md')
        self.assertEqual(self.refs(), [('carried', f'{id1}/01'), ('exit', None)])
        self.assertEqual(sum(1 for l in res.stdout.splitlines() if l.startswith('failed: ')), 1, res.stdout)
        timed = re.sub(r'→ exit 1 \| .*', '→ timeout after 186 s | (no output) | 186 s | checks/02.log', self.record_text())
        (self.task / ma_schema.CHECKS).write_text(timed, encoding='utf-8')
        res = self.go(1)
        self.assertTrue(self.first(res).startswith('check-commands: same tree: 1 run, 1 kept, 1 failed'), res.stdout)
        self.assertEqual(self.record()['lines'][1]['kind'], 'exit')
        self.assertEqual((self.task / 'checks' / '02.log').read_text(encoding='utf-8').splitlines()[2], 'time limit: 600 s')

    def test_narrowed_and_carried_lines_are_kept_with_their_origins(self):
        self.setup_task([('u1', [UT, LINT])])
        self.full_run()
        self.put('docs/guide.md', 'add one\n')
        self.go()   # narrowed
        self.put('docs/unread.md', 'u\n')
        self.go()   # carried
        rec3 = self.record()
        self.assertEqual([l['kind'] for l in rec3['lines']], ['carried', 'exit'])
        res = self.go()
        self.assertEqual(self.first(res), 'check-commands: same tree: 0 run, 2 kept, 0 failed, 0 not run (Environment); '
                                          f'record: {self.task}/checks.md')
        rec4 = self.record()
        first, second = rec4['lines']
        self.assertEqual((first['kind'], first['ref'], first['log']),
                         ('carried', rec3['lines'][0]['ref'], rec3['lines'][0]['log']))
        self.assertEqual(second['kind'], 'carried')
        self.assertTrue(second['ref'].startswith(ma_checks.record_id(rec3)) and second['ref'].endswith('/02'), second['ref'])
        self.assertTrue(all((self.task / l['log']).is_file() for l in rec4['lines']))
        plan = (self.task / 'plan.md').read_text(encoding='utf-8')
        self.assertTrue(ma_checks.status(self.task, self.root, 'dev', plan).startswith('docs-only (checked; '))

    def test_a_skipped_line_whose_cover_is_kept_stays_skipped_under_the_new_number(self):
        single = f'{UT} -p test_guide.py'
        self.setup_task([('u1', [single, UT])])
        self.full_run()
        self.assertEqual([l['kind'] for l in self.record()['lines']], ['skipped', 'exit'])
        res = self.go()
        self.assertEqual(self.first(res), 'check-commands: same tree: 0 run, 1 kept, 0 failed, 0 not run (Environment), '
                                          f'1 skipped (covered); record: {self.task}/checks.md')
        self.assertIn(f'- 01 `{single}` (u1) → skipped: covered by 02 `{UT}`\n', self.record_text())
        self.assertEqual([l['kind'] for l in self.record()['lines']], ['skipped', 'carried'])
        self.assertEqual(self.record()['result'], '0 run, 0 failed, 0 not run, 1 skipped, 1 kept')

    def test_a_new_single_file_command_covered_by_a_kept_wider_one_is_skipped(self):
        single = f'{UT} -p test_guide.py'
        self.setup_task([('u1', [UT])])
        self.full_run()
        self.setup_task([('u1', [single, UT])])
        res = self.go()
        self.assertEqual(self.first(res), 'check-commands: same tree: 0 run, 1 kept, 0 failed, 0 not run (Environment), '
                                          f'1 skipped (covered); record: {self.task}/checks.md')
        self.assertIn(f'- 01 `{single}` (u1) → skipped: covered by 02 `{UT}`\n', self.record_text())

    def test_changed_text_or_a_new_folder_keeps_nothing_for_the_command(self):
        self.setup_task([('u1', [OK_A])])
        self.full_run()
        other = 'python3 -c "print(\'a2\')"'
        self.setup_task([('u1', [other])])
        res = self.go()
        self.assertTrue(self.first(res).startswith('check-commands: same tree: 1 run, 0 kept, 0 failed'), res.stdout)
        self.assertEqual(self.refs(), [('exit', None)])
        (self.root / 'sub').mkdir()
        self.raw([('u1', [f'- Check commands: `{other}` in `sub`'])])
        res = self.go()
        self.assertTrue(self.first(res).startswith('check-commands: same tree: 1 run, 0 kept, 0 failed'), res.stdout)
        self.assertEqual([(l['kind'], l['folder']) for l in self.record()['lines']], [('exit', 'sub')])

    def test_a_dropped_command_leaves_no_line_and_an_unreadable_log_runs_the_command_again(self):
        self.full_run()
        self.setup_task([('u1', [OK_A])])
        res = self.go()
        self.assertTrue(self.first(res).startswith('check-commands: same tree: 0 run, 1 kept, 0 failed'), res.stdout)
        self.assertEqual([l['command'] for l in self.record()['lines']], [OK_A])
        self.assertNotIn(OK_B, self.record_text())
        (self.task / self.record()['lines'][0]['log']).unlink()
        res = self.go()
        self.assertTrue(self.first(res).startswith('check-commands: same tree: 1 run, 0 kept, 0 failed'), res.stdout)
        self.assertEqual(self.refs(), [('exit', None)])

    def test_fails_before_keeps_its_failed_line_and_reruns_a_timeout(self):
        scope = [f'- Environment: `{BAD}` — fails before the task (test_x)']
        self.setup_task([('u1', [OK_A, BAD])], scope=scope)
        self.full_run(1)
        id1 = ma_checks.record_id(self.record())
        res = self.go(1)
        self.assertEqual(self.first(res), 'check-commands: same tree: 0 run, 2 kept, 1 failed, 0 not run (Environment); '
                                          f'record: {self.task}/checks.md')
        failed = [l for l in res.stdout.splitlines() if l.startswith('failed: ')]
        self.assertEqual(len(failed), 1, res.stdout)
        self.assertIn(f'exit 1 (carried from {id1}/02)', failed[0])
        self.assertIn(f'log: {self.task}/checks/kept/{id1}/02.log', failed[0])
        line = self.record()['lines'][1]
        self.assertEqual((line['kind'], line['code'], line['ref']), ('carried', 1, f'{id1}/02'))
        self.assertEqual(self.record()['result'], '0 run, 1 failed, 0 not run, 2 kept')
        timed = re.sub(r'→ carried from \S+: exit 1 \| .*', '→ timeout after 186 s | (no output) | 186 s | checks/02.log',
                       self.record_text())
        (self.task / ma_schema.CHECKS).write_text(timed, encoding='utf-8')
        res = self.go(1)
        self.assertTrue(self.first(res).startswith('check-commands: same tree: 1 run, 1 kept, 1 failed'), res.stdout)
        self.assertEqual((self.task / 'checks' / '02.log').read_text(encoding='utf-8').splitlines()[2], 'time limit: 600 s')

    def test_replaced_by_is_matched_by_the_replacement_and_not_run_stays_not_run(self):
        scope = [f'- Environment: `{BAD}` — replaced by `{OK_B}`', f'- Environment: `{OK_C}` — not run here (no docker)']
        self.setup_task([('u1', [OK_A, BAD, OK_C])], scope=scope)
        self.full_run()
        self.assertEqual([l['command'] for l in self.record()['lines']], [OK_A, OK_B, OK_C])
        res = self.go()
        self.assertEqual(self.first(res), 'check-commands: same tree: 0 run, 2 kept, 0 failed, 1 not run (Environment); '
                                          f'record: {self.task}/checks.md')
        self.assertEqual([l['kind'] for l in self.record()['lines']], ['carried', 'carried', 'not run'])

    def test_a_moved_head_runs_in_full(self):
        self.full_run()
        self.put('docs/extra.md', 'e\n')
        git(self.root, 'add', '-A')
        git(self.root, 'commit', '-q', '-m', 'more')
        self.assert_plain(self.go())

    def test_a_changed_code_file_runs_in_full(self):
        self.full_run()
        self.put('calc.py', 'def add(a, b):\n    return b + a\n')
        self.assert_plain(self.go())

    def test_a_changed_settings_file_runs_in_full(self):
        self.full_run()
        self.put('.claude/my-agent/checks.json', '{"documents": ["notes/**"]}\n')
        self.assert_plain(self.go())

    def test_no_record_and_an_unreadable_record_run_in_full(self):
        self.full_run()
        (self.task / ma_schema.CHECKS).unlink()
        self.assert_plain(self.go())
        (self.task / ma_schema.CHECKS).write_text('not a record\n', encoding='utf-8')
        self.assert_plain(self.go())


class TimeLimitTest(Base):
    """The limit is read from the log's `time limit:` line after a run that has to run the command (a record without a
    fingerprint never keeps a line)."""
    CMD = OK_A
    NONE = 'Fingerprint: none (not a git location)'

    def limit(self, line=None, explore=None, kept=None):
        (self.task / 'explore.md').unlink(missing_ok=True)
        self.setup_task([('u1', [self.CMD])], explore=explore)
        rows = ['# Check record: t', self.NONE, 'Taken: 2026-12-03 10:00:00', 'Result: 1 run, 0 failed, 0 not run', '']
        if line is not None:
            rows.append(f'- 01 `{self.CMD}` (u1) → {line}')
        (self.task / ma_schema.CHECKS).write_text('\n'.join(rows) + '\n', encoding='utf-8')
        if kept:
            folder = self.task / 'checks' / 'kept' / '261203-101502'
            folder.mkdir(parents=True)
            (folder / ma_schema.CHECKS).write_text(
                '\n'.join(['# Check record: t', self.NONE, 'Taken: 2026-12-03 10:15:02', 'Result: 1 run, 0 failed, 0 not run', '',
                           f'- 01 `{self.CMD}` (u1) → {kept}']) + '\n', encoding='utf-8')
        res = self.run_cc()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        text = (self.task / 'checks' / '01.log').read_text(encoding='utf-8').splitlines()[2]
        self.assertRegex(text, r'^time limit: \d+ s$')
        return int(text.split()[2])

    def ok(self, secs):
        return f'exit 0 | ok | {secs} s | checks/01.log'

    def test_limit_from_the_record_the_explore_line_and_the_default(self):
        self.assertEqual(self.limit(self.ok(291)), 582)
        self.assertEqual(self.limit(explore=[f'- `{self.CMD}`: pass (25 s)']), 60)
        self.assertEqual(self.limit(explore=[f'- `{self.CMD}`: pass (400 s)']), 800)
        self.assertEqual(self.limit(explore=[f'- `{OK_B}`: pass (100 s)']), 600)   # never taken from another command
        self.assertEqual(self.limit(self.ok(700)), 1200)
        self.assertEqual(self.limit(self.ok(50), explore=[f'- `{self.CMD}`: pass (400 s)']), 100)   # the record first

    def test_a_duration_in_prose_only_gives_the_default(self):
        self.assertEqual(self.limit(explore=[f'- `{self.CMD}`: pass, about 40 s']), 600)
        self.assertEqual(self.limit(self.ok(50), explore=[f'- `{self.CMD}`: pass, about 40 s']), 100)

    def test_a_timed_out_line_gives_twice_its_limit_and_never_less_than_the_default(self):
        self.assertEqual(self.limit('timeout after 186 s | (no output) | 186 s | checks/01.log'), 600)
        self.assertEqual(self.limit('timeout after 700 s | (no output) | 700 s | checks/01.log'), 1200)
        self.assertEqual(self.limit('timeout after 400 s | (no output) | 400 s | checks/01.log'), 800)

    def test_a_failed_narrowed_not_run_or_covered_line_gives_no_measured_duration(self):
        explore = [f'- `{self.CMD}`: pass (100 s)']
        for line in ('exit 1 | bad | 400 s | checks/01.log',
                     'narrowed to test_x.py: exit 0 | ok | 3 s | checks/01.log; rest carried from 261203-100000/01',
                     'not run (scope: Environment: no docker)',
                     'skipped: covered by 02 `W`'):
            with self.subTest(line=line):
                self.assertEqual(self.limit(line, explore=explore), 200)
                self.assertEqual(self.limit(line), 600)

    def test_a_carried_line_gives_the_seconds_of_the_run_it_names_if_that_run_was_full(self):
        carried = 'carried from 261203-101502/01: exit 0 | ok | 3 s | checks/kept/261203-101502/01.log'
        narrowed = 'narrowed to x.py: exit 0 | ok | 3 s | checks/01.log; rest carried from 261203-100000/01'
        self.assertEqual(self.limit(carried, kept=narrowed), 600)   # a narrowed run: none, not the 60 s floor
        self.assertEqual(self.limit(carried, kept=self.ok(100)), 200)


if __name__ == '__main__':
    unittest.main()
