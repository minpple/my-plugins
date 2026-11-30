"""popup-replay.py: real popup entries of a task, replayed through run-log.py and popup-log.py in a temporary task, and
checked for one `ask` and one `answer` per answered question and one `step` per step entered.

The fixture `popup-fixtures/popups.jsonl` has the shape of a session's popup entries (an assistant entry with the
`tool_use`, a user entry with the `tool_result` and `toolUseResult`); all its text is synthetic."""
import importlib.util
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from helpers import run_script

TESTS = Path(__file__).resolve().parent
SCRIPT = TESTS / 'popup-replay.py'
FIXTURE = TESTS / 'popup-fixtures' / 'popups.jsonl'
SID = 'fixture-session-0001'
# step entry times (UTC) around the fixture popups: 1A before the first popup, 3A after the last
STEPS = [('1A', 'Intake', '2026-11-30T00:59:00Z'), ('1B', 'Explore-Scope', '2026-11-30T01:04:00Z'),
         ('2A', 'Plan', '2026-11-30T01:09:00Z'), ('2B', 'Plan-Review', '2026-11-30T01:14:00Z'),
         ('3A', 'Execute', '2026-11-30T01:16:00Z')]


def load():
    spec = importlib.util.spec_from_file_location('popup_replay', SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def local(utc: str) -> str:
    """A run-log time for a UTC entry time, converted as `ma_usage` converts transcript times."""
    t = datetime.fromisoformat(utc.replace('Z', '+00:00')).astimezone().replace(tzinfo=None)
    return t.strftime('%Y-%m-%d %H:%M:%S')


class Replay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name).resolve() / 'task'
        self.dir.mkdir()
        self.write_log(STEPS)
        self.mod = load()

    def tearDown(self):
        self.tmp.cleanup()

    def write_log(self, steps):
        rows = [f'{local(ts)} step: n={n} name={name} rev=0 session={SID}' for n, name, ts in steps]
        (self.dir / 'run-log.md').write_text('\n'.join(rows) + '\n', encoding='utf-8')

    def replay(self, entries=FIXTURE, faults=None):
        return self.mod.replay(entries, self.dir, faults)

    def test_fixture_replays_without_gaps_or_duplicates(self):
        summary, problems = self.replay()
        self.assertEqual(problems, [])
        self.assertEqual((summary['gaps'], summary['duplicates']), (0, 0))
        self.assertGreaterEqual(summary['multi'], 1)
        self.assertGreaterEqual(summary['other'], 1)
        self.assertEqual(summary['steps'], len(STEPS))   # one `step` line per step entered
        self.assertEqual(summary['popups'], 7)           # the subagent popup is left out
        self.assertEqual(summary['questions'], 7)        # the two [1A] questions are left out

    def test_script_prints_the_line_and_exits_0(self):
        res = run_script(SCRIPT, '--entries', str(FIXTURE), '--task-folder', str(self.dir))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(res.stdout.strip(),
                         'popup-replay: popups=7 questions=7 multi=1 other=1 steps=5 gaps=0 duplicates=0')

    def test_dropped_post_is_a_gap(self):
        summary, problems = self.replay(faults={'drop_post': {'toolu_fx02'}})
        self.assertGreaterEqual(summary['gaps'], 1)
        self.assertEqual(summary['duplicates'], 0)
        self.assertTrue(any(p.startswith('gap') and 'answer' in p for p in problems), problems)

    def test_step_fed_twice_is_a_duplicate(self):
        summary, problems = self.replay(faults={'repeat_step': 2})
        self.assertEqual(summary['duplicates'], 1)
        self.assertEqual(summary['gaps'], 0)
        self.assertTrue(any(p.startswith('duplicate') and 'step' in p for p in problems), problems)

    def test_intake_questions_are_not_a_gap(self):
        summary, problems = self.replay()
        self.assertEqual(problems, [])
        # the fixture's first popup is [1A] and answered; the hook skips it and nothing is expected for it
        self.assertEqual(summary['questions'], 7)

    def test_missing_entries_file_exits_2(self):
        res = run_script(SCRIPT, '--entries', str(self.dir / 'nope.jsonl'), '--task-folder', str(self.dir))
        self.assertEqual(res.returncode, 2)
        self.assertIn('missing', res.stdout + res.stderr)

    def test_entries_without_a_popup_exit_2(self):
        empty = self.dir / 'empty.jsonl'
        empty.write_text('{"type": "assistant", "message": {"content": []}}\n', encoding='utf-8')
        res = run_script(SCRIPT, '--entries', str(empty), '--task-folder', str(self.dir))
        self.assertEqual(res.returncode, 2)
        self.assertIn('AskUserQuestion', res.stdout + res.stderr)

    def test_fixture_has_no_home_path_but_the_example(self):
        text = FIXTURE.read_text(encoding='utf-8')
        self.assertNotIn('/Users/', text.replace('/Users/x/', ''))


if __name__ == '__main__':
    unittest.main()
