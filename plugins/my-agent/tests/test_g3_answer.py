"""g3-answer.py and lib/ma_g3.py: the record of the person's G3 popup answer, the commit and writer checks and the
transcript check (docs/specs/my-agent/gates-guards.md, "Permission guard"; docs/specs/my-agent/gates-g3.md, "Record deny for the G3 answer"; Q49).

The transcript fixtures follow the shape read from a real session (the task's work/transcript-shape.md): a call entry
(`type` `assistant`, `isSidechain`, `sessionId`, a `tool_use` block whose `input` holds `questions` only) and, some
entries later, a result entry (`type` `user`, a `tool_result` block, `toolUseResult.answers` with the label as shown,
` (Recommended)` included). The other test files of the G3 flow import the builders below."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from helpers import CLAUDE_HOOK_ENV, L4, clean_task_env, make_task, run_hook
import ma_active
import ma_bash
import ma_g3

SID = 's-owner'
TASK = '261025-probe-task'
G3Q = '[4B] Review → Deliver · G3\nCommit approval: 261025-probe-task'
NOTE_Q = 'Note for the log?'
TOOL_ID = 'toolu_01AbC'
HOOKS = str(L4 / 'hooks')


def record(**kw) -> dict:
    """A live, counted record of the task's session (the fields of the architecture)."""
    rec = {'format': 1, 'task': TASK, 'session': SID, 'tool_use_id': TOOL_ID, 'question': G3Q, 'prefilled': False,
           'asked': '2026-11-29T10:00:00', 'answer': 'Commit (Recommended)', 'answered': '2026-11-29T10:01:00',
           'used': None}
    rec.update(kw)
    return rec


def call_entry(tool_use_id=TOOL_ID, questions=(G3Q,), session=SID, sidechain=False, answers=None, name='AskUserQuestion'):
    """The transcript entry of an AskUserQuestion call: the model's original input, `questions` only."""
    inp = {'questions': [{'question': q} for q in questions]}
    if answers is not None:
        inp['answers'] = answers
    return {'type': 'assistant', 'isSidechain': sidechain, 'sessionId': session,
            'message': {'content': [{'type': 'tool_use', 'id': tool_use_id, 'name': name, 'input': inp}]}}


def result_entry(tool_use_id=TOOL_ID, answers=None):
    return {'type': 'user', 'isSidechain': False,
            'message': {'content': [{'type': 'tool_result', 'tool_use_id': tool_use_id, 'content': 'answered'}]},
            'toolUseResult': {'questions': [], 'answers': answers if answers is not None else {G3Q: 'Commit (Recommended)'},
                              'annotations': {}}}


def bash_entry(tool_use_id, command, session=SID, sidechain=False, name='Bash'):
    return {'type': 'assistant', 'isSidechain': sidechain, 'sessionId': session,
            'message': {'content': [{'type': 'tool_use', 'id': tool_use_id, 'name': name, 'input': {'command': command}}]}}


def filler(n, tag='x'):
    return [{'type': 'assistant' if i % 2 == 0 else 'user', 'isSidechain': False,
             'message': {'content': [{'type': 'text', 'text': f'{tag} {i}'}]}} for i in range(n)]


def good_entries(answer='Commit (Recommended)', question=G3Q, tool_use_id=TOOL_ID, between=11):
    """Earlier entries, the call, `between` other entries, and the result entry."""
    return (filler(3, 'before') + [call_entry(tool_use_id, (question,))] + filler(between, 'between')
            + [result_entry(tool_use_id, {question: answer})])


def write_transcript(path, entries, junk=False) -> str:
    lines = [json.dumps(e, ensure_ascii=False) for e in entries]
    if junk:
        lines.insert(len(lines) // 2, 'not json {')
    Path(path).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return str(path)


def flow_commands(root, d, t, loc) -> list:
    """The commands the rules run between the G3 answer and the commit (dev.md, accept.md, gates.md), as the rule
    files write them; `root` is `${CLAUDE_PLUGIN_ROOT}` or the plugin folder."""
    scripts = f'{root}/l4-tools-guards/scripts'
    return [f'python3 "{scripts}/run-log.py" answer gate=G3 choice="Commit" --data-dir "{d}" --task-dir "{t}"',
            f'python3 "{scripts}/records.py" before --loc "{loc}" --task "{t}" --data-dir "{d}"',
            f'python3 "{scripts}/records.py" after --loc "{loc}" --task "{t}" --data-dir "{d}"',
            f'python3 "{scripts}/secret-scan.py" a.py b.py',
            'git status --porcelain', 'git diff --stat', 'git add a b']


COMMIT = "git commit -m 'x'"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.L = self.root / 'proj'
        self.L.mkdir()
        self.T = make_task(self.L, task=TASK, session=SID)
        self.env = dict(CLAUDE_HOOK_ENV, MA_DATA_DIR=str(self.root / 'agent-tasks'))
        self.path = self.root / 'transcript.jsonl'

    def tearDown(self):
        self.tmp.cleanup()

    def active(self):
        with clean_task_env():
            return ma_active.find_active(str(self.L))

    def run_g3(self, mode, payload, env=None, session=SID, **extra):
        payload = dict({'tool_name': 'AskUserQuestion', 'session_id': session, 'tool_use_id': TOOL_ID}, **payload, **extra)
        return run_hook('g3-answer.py', mode, payload, self.L, env=dict(self.env, **(env or {})))

    def pre(self, questions=(G3Q,), answers=None, **kw):
        ti = {'questions': [{'question': q, 'options': [{'label': 'Commit (Recommended)'}, {'label': 'Rework'}]}
                            for q in questions]}
        if answers is not None:
            ti['answers'] = answers
        return self.run_g3('pre', {'hook_event_name': 'PreToolUse', 'tool_input': ti}, **kw)

    def post(self, answers, questions=(G3Q,), **kw):
        ti = {'questions': [{'question': q} for q in questions], 'answers': answers, 'annotations': {}}
        tr = {'questions': ti['questions'], 'answers': answers, 'annotations': {}}
        return self.run_g3('post', {'hook_event_name': 'PostToolUse', 'tool_input': ti, 'tool_response': tr}, **kw)

    def rec(self):
        p = self.T / ma_g3.RECORD
        return json.loads(p.read_text(encoding='utf-8')) if p.exists() else None

    def assertSilent(self, r):
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, '', ''))


class HookTest(Base):
    def test_pre_writes_the_record_and_post_fills_the_answer_with_its_suffix(self):
        self.assertSilent(self.pre())
        rec = self.rec()
        self.assertEqual((rec['format'], rec['task'], rec['session'], rec['tool_use_id'], rec['question']),
                         (1, TASK, SID, TOOL_ID, G3Q))
        self.assertEqual((rec['prefilled'], rec['answer'], rec['answered'], rec['used']), (False, None, None, None))
        self.assertRegex(rec['asked'], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$')
        self.assertFalse(ma_g3.live(self.T))
        self.assertSilent(self.post({G3Q: 'Commit (Recommended)'}))
        rec = self.rec()
        self.assertEqual(rec['answer'], 'Commit (Recommended)')
        self.assertRegex(rec['answered'], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$')
        self.assertTrue(ma_g3.live(self.T))

    def test_no_temporary_file_is_left(self):
        self.pre()
        self.post({G3Q: 'Commit'})
        self.assertEqual(sorted(p.name for p in self.T.iterdir() if 'g3' in p.name), [ma_g3.RECORD])

    def test_other_popups_write_nothing(self):
        for q in ('[2B] Plan Review · G1-B\nApprove?', 'Which colour?', 'G3\nx',
                  '[4B] Review → Deliver · G3 extra\nx'):
            with self.subTest(q=q):
                self.assertSilent(self.pre(questions=(q,)))
                self.assertIsNone(self.rec())

    def test_calls_it_does_not_act_on_write_nothing(self):
        self.assertSilent(self.pre(agent_id='a1', agent_type='my-agent:coder'))
        self.assertSilent(self.pre(env={'MA_HOST': 'codex'}))
        self.assertSilent(self.pre(session='s-other'))
        (self.T.parent / '.active').unlink()
        self.assertSilent(self.pre())
        self.assertIsNone(self.rec())

    def test_prefilled_answers_are_marked_and_evidence_refuses_them(self):
        self.assertSilent(self.pre(answers={G3Q: 'Commit'}))
        self.assertTrue(self.rec()['prefilled'])
        self.assertSilent(self.post({G3Q: 'Commit (Recommended)'}))
        self.assertTrue(self.rec()['prefilled'])
        write_transcript(self.path, good_entries())
        inp = {'tool_name': 'Bash', 'tool_input': {'command': COMMIT}, 'session_id': SID, 'cwd': str(self.L),
               'permission_mode': 'default', 'transcript_path': str(self.path), 'tool_use_id': 'toolu_cur'}
        with clean_task_env(MA_HOST='claude'):
            ok, why = ma_g3.evidence(self.active(), inp)
            self.assertFalse(ok)
            self.assertIn('prefilled', why)
            self.assertEqual(self.pre(answers={}).returncode, 0)
            self.post({G3Q: 'Commit (Recommended)'})
            self.assertFalse(self.rec()['prefilled'])
            ok, why = ma_g3.evidence(self.active(), inp)
            self.assertEqual((ok, why), (True, why), why)

    def test_a_second_popup_replaces_the_record_and_an_old_id_writes_nothing(self):
        self.pre()
        self.post({G3Q: 'Rework'})
        self.assertEqual(self.rec()['answer'], 'Rework')
        self.run_g3('pre', {'hook_event_name': 'PreToolUse', 'tool_use_id': 'toolu_2',
                            'tool_input': {'questions': [{'question': G3Q}]}})
        rec = self.rec()
        self.assertEqual((rec['tool_use_id'], rec['answer'], rec['answered']), ('toolu_2', None, None))
        before = (self.T / ma_g3.RECORD).read_text(encoding='utf-8')
        self.assertSilent(self.post({G3Q: 'Commit'}))   # the id of the first popup
        self.assertEqual((self.T / ma_g3.RECORD).read_text(encoding='utf-8'), before)
        self.run_g3('post', {'hook_event_name': 'PostToolUse', 'tool_use_id': 'toolu_2',
                             'tool_input': {'questions': [{'question': G3Q}]},
                             'tool_response': {'answers': {G3Q: 'Commit (Recommended)'}}})
        self.assertEqual(self.rec()['answer'], 'Commit (Recommended)')

    def test_post_fills_an_answer_only_once(self):
        self.pre()
        self.post({G3Q: 'Commit (Recommended)'})
        self.post({G3Q: 'Abort'})
        self.assertEqual(self.rec()['answer'], 'Commit (Recommended)')

    def test_only_the_g3_questions_answer_is_recorded(self):
        self.assertSilent(self.pre(questions=(G3Q, NOTE_Q)))
        self.assertSilent(self.post({G3Q: 'Commit', NOTE_Q: 'none'}, questions=(G3Q, NOTE_Q)))
        self.assertEqual(self.rec()['answer'], 'Commit')

    def test_two_g3_questions_leave_the_answer_null(self):
        other = '[4B] Review → Deliver · G3\nSecond question'
        self.assertSilent(self.pre(questions=(G3Q, other)))
        self.assertEqual(self.rec()['answer'], None)
        self.assertSilent(self.post({G3Q: 'Commit', other: 'Commit'}, questions=(G3Q, other)))
        self.assertEqual(self.rec()['answer'], None)
        self.assertFalse(ma_g3.live(self.T))

    def test_bad_input_exits_zero_and_leaves_the_old_record(self):
        self.pre()
        self.post({G3Q: 'Commit'})
        old = (self.T / ma_g3.RECORD).read_text(encoding='utf-8')
        for mode in ('pre', 'post'):
            for stdin in ('nope', '[1]', '{"tool_name": "AskUserQuestion"}', ''):
                with self.subTest(mode=mode, stdin=stdin):
                    r = run_hook('g3-answer.py', mode, stdin, self.L, env=self.env)
                    self.assertEqual((r.returncode, r.stdout), (0, ''))
        for tool_input in ('x', None, {'questions': 'x'}, {'questions': [1, None]}):
            self.assertEqual(self.run_g3('pre', {'tool_input': tool_input}).returncode, 0)
        r = self.run_g3('post', {'tool_input': {'questions': [{'question': G3Q}]}, 'tool_response': 'text'})
        self.assertEqual((r.returncode, r.stdout), (0, ''))
        self.assertEqual((self.T / ma_g3.RECORD).read_text(encoding='utf-8'), old)

    def test_a_failure_logs_the_mode_as_text(self):
        log = self.T / 'run-log.md'
        for mode, where in (('bogus', 'g3-answer bogus'), ('', 'g3-answer')):
            with self.subTest(mode=mode):
                log.write_text('', encoding='utf-8')
                self.assertSilent(self.run_g3(mode, {'hook_event_name': 'PreToolUse', 'tool_input': {}}))
                lines = [l for l in log.read_text(encoding='utf-8').splitlines() if ' log-error: ' in l]
                self.assertEqual(len(lines), 1, lines)
                self.assertRegex(lines[0], r'where="?' + where + r'"? error=')
                self.assertNotIn('[', lines[0])

    def test_a_malformed_record_is_left_alone(self):
        self.pre()
        (self.T / ma_g3.RECORD).write_text('{"format": 1, "answer": ["Commit"]}', encoding='utf-8')
        r = self.post({G3Q: 'Commit'})
        self.assertEqual((r.returncode, r.stdout), (0, ''))
        self.assertEqual((self.T / ma_g3.RECORD).read_text(encoding='utf-8'), '{"format": 1, "answer": ["Commit"]}')


class LabelTest(unittest.TestCase):
    def test_is_g3_question(self):
        for q in (G3Q, '[4B] Review → Deliver · G3', '[1B] a · G3\nrest\nmore', '[G3 x] Gate · G3'):
            self.assertTrue(ma_g3.is_g3_question(q), q)
        for q in ('[2B] Plan Review · G1-B\nx', 'Review · G3', '[4B] · G3', '[4B] x · G3 ', '\n[4B] x · G3', '', None, 5):
            self.assertFalse(ma_g3.is_g3_question(q), q)

    def test_bare_label_strips_one_suffix_only(self):
        self.assertEqual(ma_g3.bare_label('Commit (Recommended)'), 'Commit')
        self.assertEqual(ma_g3.bare_label('Commit'), 'Commit')
        self.assertEqual(ma_g3.bare_label('Commit (Recommended) (Recommended)'), 'Commit (Recommended)')
        self.assertEqual(ma_g3.bare_label(['Commit']), '')

    def test_counted(self):
        for a in ('Commit', 'Commit (Recommended)', 'Commit and push', 'Commit and push (Recommended)',
                  'Commit and merge into main', 'Commit and merge into release/2.x (Recommended)'):
            self.assertTrue(ma_g3.counted(a), a)
        for a in ('Rework', 'Rework: fix all open items', 'Abort', 'commit', 'Commit please', 'Commit and merge into',
                  'Commit and merge into a b', 'Commit (Recommended) (Recommended)', ' Commit', 'Commit\n', '', None,
                  ['Commit'], 3):
            self.assertFalse(ma_g3.counted(a), a)

    def test_a_translated_take_label_is_not_counted(self):
        # the take labels are English by rule (the question text may be translated, the labels are not)
        for a in ('커밋', '커밋 (Recommended)', '커밋하고 push', '커밋하고 push (Recommended)'):
            self.assertFalse(ma_g3.counted(a), a)
        for a in ('Commit', 'Commit (Recommended)', 'Commit and push', 'Commit and push (Recommended)'):
            self.assertTrue(ma_g3.counted(a), a)


class CommandFormsTest(unittest.TestCase):
    def test_qualifying_commit(self):
        for cmd in ("git commit -m 'a'", "git commit -m 'a' -m 'criteria: 1, 2'", 'git commit -m "double quoted"',
                    "git commit -m 'a (b) & c; d | e'", "git commit -m 'parser: accept empty lines' -m 'criteria: 1, 2, 3'",
                    "git commit -m 'line one\nline two'", 'git commit -m plain'):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.qualifying_commit(cmd))

    def test_not_qualifying(self):
        bt = chr(96)
        for cmd in ('git add a && git commit -m x', 'git commit -a -m x', 'git commit --all -m x',
                    'git commit --amend -m x', 'git commit -F f', 'git commit -m x --no-edit', 'git -C x commit -m y',
                    'git commit -m "$(cat f)"', f'git commit -m "a {bt}b{bt}"', 'git commit -m "$X"',
                    "git commit -F - <<'EOF'\nx\nEOF", "git commit -m \"$(cat <<'EOF'\nx\nEOF\n)\"",
                    'env X=1 git commit -m x', 'X=1 git commit -m x', 'sudo git commit -m x', 'git commit -m x > out',
                    'git commit -m x 2>&1', "git commit -m 'x", 'git commit -m x &', 'git commit -m x; ls', 'git commit',
                    'git commit -m', 'git commit -m a b', 'git commit -m x -m', 'git commit -n -m x',
                    'git commit --no-verify -m x', 'git commit -m *', 'git commit -m x\ngit push', 'git push',
                    'git commit -m x | cat', '! git commit -m x', 'sh -c "git commit -m x"', '', None, 5):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.qualifying_commit(cmd))

    def test_commit_shaped(self):
        for root in ('${CLAUDE_PLUGIN_ROOT}', str(L4.parent)):
            for cmd in flow_commands(root, '/d', '/t', '/loc'):
                with self.subTest(cmd=cmd):
                    self.assertFalse(ma_g3.commit_shaped(cmd))
        for cmd in ("git commit -m 'x'", 'git add a && git commit -m x', 'git commit -m "$(cat f)"', 'git -C r commit',
                    "git commit -m 'x"):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.commit_shaped(cmd))
        for cmd in ('git status', 'echo git commit', '', None, 5):
            self.assertFalse(ma_g3.commit_shaped(cmd))

    def test_runs_writer(self):
        W = f'{HOOKS}/g3-answer.py'
        for cmd in (f'{W} post < x.json', f'python3 {W} post < x.json', f'python3 "{W}" post',
                    f"bash -c 'python3 {W} post < x.json'", f'sh {W}', f'source {W}', f'. {W}',
                    f'python3 -c "import runpy; runpy.run_path(\'{W}\')"', f'cd {HOOKS} && ./g3-answer.py post',
                    f'python3 {W} post "$(cat x)"', f'echo x | python3 {W} post', f'eval "python3 {W} post"',
                    f'sh < {W}', f"python3 - <<'EOF'\nimport runpy\nrunpy.run_path('{W}')\nEOF", f'env X=1 python3 {W} post',
                    f'exec python3 {W}', f'python3 -c "exec(open(\'{HOOKS}/g3-answer.py\').read())"',
                    f'python3 {W} "unterminated', f'uv run {W} post < x.json', f'uv run --quiet --no-project {W} post',
                    f'uv run --with rich python3 {W} post', f'cd {HOOKS} && uv run ./g3-answer.py post'):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))
        for cmd in (f'cat {W}', f'grep -n x {W}', f'rg x {W}', f'head -5 {W}', f'tail {W}', f'ls {W}', f'sed -n 1,5p {W}',
                    f'git diff -- {W}', f'git show HEAD:{W}', f'git log -- {W}', 'python3 other.py', 'cat T/g3-answer.json',
                    'python3 "${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts/run-log.py" answer gate=G3 --task-dir ".my-agent/x"',
                    'uv run other.py', 'uv sync', '', None, 5):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))

    def test_the_run_log_lines_of_l1_that_name_the_writer_are_not_runs(self):
        rl = '"${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts/run-log.py"'
        for runner in ('python3', 'python3 -B', 'python3 -B -X dev', 'env A=1 python3', 'uv run python3'):
            for tail in ('fix what="g3-answer hook text" files=a.md', 'ask gate=E q="g3-answer.json is missing"',
                         'merge files="hooks/g3-answer.py, lib/ma_g3.py" unit=u2', 'merge files=hooks/g3-answer.py unit=u2',
                         'note text="the g3-answer.py (hook); see lib" --task-dir .my-agent/x'):
                cmd = f'{runner} {rl} {tail}'
                with self.subTest(cmd=cmd):
                    self.assertFalse(ma_g3.runs_writer(cmd))
        # the same text as a `key=value` argument of a script (of any spelling) is text, not code
        for cmd in ('python3 x/run-log.py fix what="g3-answer hook text"',
                    'uv run run-log.py ask q="g3-answer.json; is missing"', 'bash x.sh note text="g3-answer (hook)"'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))

    def test_spaced_text_after_a_script_path_is_text_not_code(self):
        # once a literal script path stands as the runner's first operand, a later spaced word (or an `--option=<text>`
        # value) is the script's own text, like a `key=value` word; `uv run <tool>` takes its tool as the script operand
        py = '"${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts'
        for cmd in (f'python3 {py}/feedback.py" add L4 <task-id> "the g3-answer hook denied a plain read" --data-dir "<d>"',
                    f'python3 {py}/feedback.py" add L4 261201-x "the g3-answer hook denied a plain read" --data-dir "/d"',
                    'python3 tools/x.py "fix the g3-answer hook"', 'node build.js --title "g3-answer notes"',
                    f'python3 {py}/intake.py" create --request="fix the g3-answer hook deny" --data-dir d',
                    'python3 x.py --note="g3-answer notes" more', "python3 -B -W ignore x.py 'g3-answer hook'",
                    "uv run pytest -k 'g3-answer and deny'", "uv run run-log.py ask 'g3-answer.json is missing'",
                    'bash x.sh "the g3-answer hook"', 'ruby tools/x.rb --title="g3-answer notes"'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))
        # an `--option=<text>` word before any script path is text as well, except the code options
        for cmd in ('uv run --title="g3-answer notes" other.py', 'python3 --request="fix the g3-answer hook" other.py'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))
        # still runs: spaced code with no script path before it, a hidden flag, the code options, and any code after a
        # code flag (the accepted over-deny: a code-wrapped read is told from a run only by parsing the code)
        W = 'x/g3-answer.py'
        for cmd in ("uv run 'python3 x/g3-answer.py post'", 'uv run python3 "$F" \'import g3-answer\'', f'python3 x/helper.py {W}',
                    'python3 --eval="run(g3-answer)"', "node --print='require(\"g3-answer\")'",
                    "env --split-string='python3 x/g3-answer.py post'", "python3 tools/x.py -c 'run(g3-answer)'",
                    "python3 tools/x.py --eval='g3-answer'", "bash -c 'grep -n foo x/g3-answer.py'",
                    "python3 -c 'print(open(\"x/g3-answer.py\").read())'", 'uv run /usr/bin/python3 "$F" \'import g3-answer\'',
                    'python3 -m pytest -p no:cacheprovider -k g3-answer tests'):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))

    def test_an_option_value_or_a_variable_is_not_the_script_operand(self):
        # only the runner's first operand is the script path: the value of an option (`--rcfile /x/rc`, `-W ignore::x.Warning`,
        # whatever the value looks like) neither is it nor switches the spaced-code reading off, and a `$` word where the
        # script would be leaves the spaced words read as code
        W = '/x/g3-answer.py'
        py = f"'python3 {W} post'"
        for cmd in ("uv run --directory /x/y 'python3 x/g3-answer.py post'", f'bash --rcfile /x/rc "$F" {py}',
                    'uv run --project /x python3 "$F" \'import g3-answer\'',
                    'python3 -W ignore::x.Warning "$F" \'import g3-answer\'',
                    f'bash --rcfile /x/rc.sh "$F" {py}', f'bash --init-file x/rc.sh -i "$F" {py}',
                    'python3 -W /x/decoy.py "$F" \'import g3-answer\'', 'python3 -Werror /x/decoy.py "$F" \'import g3-answer\'',
                    'python3 -B -W ignore -X dev "$F" \'import g3-answer\'',
                    "uv run --with rich --directory /x/y 'python3 x/g3-answer.py post'",
                    'python3 "$F" x.py \'import g3-answer\'', f'bash "$F" y.sh {py}',
                    f'env A=1 bash --rcfile /x/rc "$F" {py}', f'sudo -u x bash --rcfile /x/rc "$F" {py}',
                    f'uv run --directory /x/y --with rich "$F" {py}', f'bash -O extglob --rcfile /x/rc "$F" {py}',
                    f'node --require /x/r.js "$F" \'require("{W}"); 1\''):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))
        # the operand after an option value, a literal script path first, and a nested runner name are still told
        for cmd in ("python3 -B -W ignore x.py 'g3-answer hook'", "uv run --directory /x/y pytest.py -k 'g3-answer and deny'",
                    "uv run pytest -k 'g3-answer and deny'", 'uv run python3 tools/x.py "fix the g3-answer hook"',
                    "bash --rcfile /x/rc x/run.sh 'the g3-answer hook'", 'python3 -- tools/x.py "the g3-answer hook"',
                    'python3 -m unittest discover -s tests -p test_g3_answer.py'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))
        # a flag that takes no value in its runner does not take the script path for a value
        py = '"${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts'
        for cmd in ('python3 -B tools/x.py "fix the g3-answer hook"', 'python3 -u tools/x.py "fix the g3-answer hook"',
                    f'python3 -u {py}/feedback.py" add L4 x "the g3-answer hook denied a plain read" --data-dir d',
                    'python3 -Bs -OO tools/x.py "fix the g3-answer hook"', 'bash -x x.sh "the g3-answer hook"',
                    'bash -xu x.sh "the g3-answer hook"', 'node --no-warnings build.js "g3-answer notes"',
                    'ruby -w tools/x.rb "g3-answer notes"', 'perl -w tools/x.pl "g3-answer notes"',
                    "uv run --quiet pytest -k 'g3-answer and deny'", "uv --quiet run pytest -k 'g3-answer and deny'",
                    "uv run --no-project run-log.py ask 'g3-answer.json is missing'",
                    "uv run --with rich pytest -k 'g3-answer and deny'", 'uv run python3 -B tools/x.py "the g3-answer hook"',
                    'python3 -B -W ignore x.py "the g3-answer hook"', 'python3 -B /x/decoy.py "$F" \'import g3-answer\'',
                    "bash -x /x/rc.sh 'python3 x/g3-answer.py post'", "bash -o pipefail /x/s.sh 'python3 x/g3-answer.py post'"):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))
        # the same flags before a variable or a spaced word are not the script path either
        for cmd in ('python3 -B "$F" \'import g3-answer\'', "bash -x \"$F\" 'python3 x/g3-answer.py post'",
                    "node --no-warnings \"$F\" 'import g3-answer'", 'python3 -B \'import g3-answer\'',
                    'uv run --quiet python3 -B "$F" \'import g3-answer\''):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))

    def test_a_here_string_counts_like_a_heredoc_only_on_a_listed_runner(self):
        W = '/x/g3-answer.py'
        for cmd in (f"bash <<< 'python3 {W} post'", 'python3 <<< \'import runpy; runpy.run_path("/x/g3-answer.py")\'',
                    f"bash<<<'python3 {W} post'", f"sh <<<'{W} post'", f"env A=1 bash <<< 'python3 {W} post'",
                    f"echo x | bash <<< 'python3 {W} post'", f"cd /x && bash <<< 'python3 {W} post'",
                    "python3 - <<< 'import g3-answer'", f"bash <<< 'echo hi' <<< 'python3 {W} post'",
                    f"timeout 5 bash <<< 'python3 {W} post'", "uv run python3 <<< 'import g3-answer'",
                    f"node <<< 'require(\"{W}\")'", f"bash <<< python3 {W}",
                    f"(bash) <<< 'python3 {W} post'", f"{{ bash; }} <<< 'python3 {W} post'",
                    f"while read l; do bash; done <<< 'python3 {W} post'", f"(bash) <<'EOF'\npython3 {W} post\nEOF",
                    f"bash <<< 'python3 {W} post' > out.txt", f"bash -s <<< 'python3 {W} post'",
                    f'bash <<< "python3 {W} post"', f"bash <<< 'python3 {W}"):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))
        for cmd in ("cat <<< 'g3-answer notes'", 'grep g3-answer <<< "$x"', "grep -c g3-answer <<< 'a g3-answer b'",
                    "tee notes.md <<< 'the g3-answer hook'", "cat n <<< 'x'; bash x.sh",
                    "cat <<< 'g3-answer notes' > n.md && python3 x.py", "echo g3-answer <<< x | python3 x.py",
                    "bash <<< 'echo hi'", "(cat) <<< 'g3-answer notes'",
                    "while read l; do echo $l; done <<< 'g3-answer notes'", "git commit -m x <<< 'g3-answer'",
                    "cat &> n.md <<< 'g3-answer notes'; bash x.sh", "cat 2>&1 <<< 'g3-answer notes'; bash x.sh"):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))

    def test_every_later_word_that_names_the_writer_is_code_after_a_hidden_script(self):
        # a `$` word (or any other non-path word) in the script place hides the script: a later word that names `g3-answer`
        # is code, one word or spaced, whatever its shape
        W = '/x/g3-answer.py'
        for cmd in ("python3 -X dev \"$F\" \"exec(open('/x/g3-answer.py').read())\"", f'node "$F" \'require("{W}")\'',
                    "python3 -W a \"$F\" \"exec(open('/x/g3-answer.py').read())\"",
                    f'bash "$F" {W}', 'python3 "$F" "import g3-answer"', 'python3 "$F" g3-answer', 'bash "$F" -x g3-answer',
                    'python3 -B "$F" "import g3-answer"', 'uv run python3 "$F" "import g3-answer"',
                    'python3 foo "exec(open(\'/x/g3-answer.py\').read())"', 'env A=1 python3 "$F" "run(g3-answer)"',
                    'perl "$F" "require q(/x/g3-answer.pl)"', 'ruby "$F" "load(%q(g3-answer.rb))"',
                    'python3 "$F" a=g3-answer',
                    # an unlisted flag-only option takes `"$F"` as its value; the code stands where the script would
                    'node --trace-uncaught "$F" \'require("/x/g3-answer.py")\'',
                    'python3 -3 "$F" "exec(open(\'/x/g3-answer.py\').read())"', 'bash --foo "$F" "x/g3-answer.py post"'):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))
        # `env` is a listed runner too (its code flag is `-S`): a `$` word where its command would stand hides that flag, so
        # with no listed runner after it a later word that names the writer is code; a literal command word keeps it text
        for cmd in (f'env "$F" \'python3 {W} post\'', f'env -i "$F" \'python3 {W} post\'', 'env A=1 "$F" "x/g3-answer.py post"',
                    f'exec env "$F" \'python3 {W} post\'', 'env -u X "$F" g3-answer', f'sudo env "$F" \'python3 {W} post\''):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))
        for cmd in ("env X=1 git commit -m 'x g3-answer y'", "env A=1 ./run.sh 'the g3-answer hook'",
                    'env "$F" \'no name here\'', "env -i git diff -- /x/g3-answer.py", 'env "$F" bash x.sh "the g3-answer hook"'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))
        # a literal script path ends the reading, so a single word after it is text too; so is a plain operand of a command
        # that is no runner
        for cmd in ('python3 x.py g3-answer', "python3 tools/x.py 'run(g3-answer)'", 'node build.js require("g3-answer")',
                    'bash x.sh g3-answer', 'cat "$F" g3-answer', 'grep g3-answer "$F"',
                    'python3 "$F" "no name here" and more'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))

    def test_a_redirect_on_a_compound_counts_only_when_a_runner_is_inside_it(self):
        here = "<<< 'the g3-answer notes'"
        doc = "<<'EOF'\nthe g3-answer notes\nEOF"
        for cmd in (f"(cat) {here}; bash x.sh", f"{{ cat; }} {here}; bash x.sh",
                    f"while read l; do cat; done {here}; bash x.sh", f"bash x.sh; (cat) {here}",
                    f"bash x.sh && {{ cat; }} {here}", f"(bash x.sh); (cat) {here}",
                    f"if true; then cat; fi {here}; bash x.sh", f"for l in a b; do cat; done {here}; python3 x.py",
                    f"(cat) {doc}\nbash x.sh", f"{{ cat; }} {doc}\nbash x.sh",
                    f"while read l; do cat; done {doc}\nbash x.sh", f"bash x.sh\n(cat) {doc}",
                    f"(bash x.sh) | (cat) {here}", f"( ( bash x.sh ) ; ( cat ) ) | cat {here}",
                    f"(cat) {here} && (cat) {here}; python3 x.py", f"(cat) {doc}\n(echo hi) {here}; bash x.sh",
                    f"case x in a) cat;; esac {here}; bash x.sh", f"cat <(bash) {here}", f"( cat <(bash) {here} )",
                    f"{{ cat; }} {here} 2>&1; bash x.sh", f"bash x.sh; {{ cat; }} > out.txt {here}",
                    f"{{ bash x.sh; }}; {{ cat; }} {here}", f"f() {{ cat; }} {here}; bash x.sh",
                    f"(cat) 2>&1 {here}; bash x.sh", f"(cat) 0{here}; bash x.sh", f"{{ cat; }} 2>/dev/null {doc}\nbash x.sh",
                    f"tee >(bash) {here}", "{ cat; } <<< 'g3-answer notes' && bash x.sh",
                    "while read l; do echo $l; done <<< 'g3-answer notes'; python3 x.py"):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))
        # a runner inside the compound, at any depth, keeps the redirect a run
        for cmd in (f"( bash ) {here}", f"{{ bash; }} {here}", f"( cat; bash ) {here}", f"( ( cat ) ; ( bash ) ) {here}",
                    f"while read l; do bash; done {here}", f"if true; then bash; fi {here}",
                    f"( bash ) {doc}", f"{{ bash; }} {doc}", f"while read l; do cat; bash; done {doc}",
                    f"cat n; ( cat; python3 - ) {here}", f"(cat) {here}; ( bash ) {here}",
                    f"( ( cat ) bash ) {here}", f"for l in a; do sh; done {here}", f"case x in a) bash;; esac {here}",
                    f"( bash <(echo) ) {here}", f"f() {{ bash; }} {here}", f"time {{ bash; }} {here}",
                    f"{{ cat; }} {here}; {{ bash; }} {here}", f"( cat\n bash\n) {here}",
                    # an fd number or another redirect between the closer and the text keeps it on the compound
                    f"( bash ) 2>&1 {here}", f"{{ bash; }} 2>/dev/null {doc}", f"( bash ) 0{here}",
                    f"while read l; do bash; done 2>&1 {here}", f"( bash ) > out.txt {here}", f"( bash ) 2>&1 > out.txt {here}"):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))

    def test_an_option_word_of_the_runner_that_holds_a_variable_may_be_a_code_flag(self):
        # `-$F` before the first operand can be `-c`: it does not take the code for a value, it is read as a code flag, so an
        # unknown option only adds code readings; after a literal script path the option is the script's own text
        ex = "\"exec(open('/x/g3-answer.py').read())\""
        for cmd in (f'python3 -$F {ex}', f'python3 -X$F {ex}', f'python3 -B "-$F" {ex}', f'bash -$O \'python3 /x/g3-answer.py\'',
                    f'python3 "$F" -X dev {ex}', 'node -r "$F" \'require("/x/g3-answer.py")\''):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))
        for cmd in ('python3 tools/x.py -$F "fix the g3-answer hook"', "python3 -$F tools/x.py 'no name here'",
                    'python3 "${CLAUDE_PLUGIN_ROOT}/x.py" --data-dir "$D" "the g3-answer hook"'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))

    def test_a_heredoc_pairing_that_does_not_tokenize_reads_the_whole_command(self):
        # the one place a runner outside the redirect decides: the command tokenizes, but its paired text does not (a
        # delimiter quote closed on a later line), so the whole command is read, as for a run, when it holds a listed runner
        tail = '"EOF\nthe g3-answer notes\nEOF\n"'
        for cmd, run in ((f'(cat) <<{tail}; bash x.sh', True), (f'cat <<{tail}; echo done', False)):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(ma_g3._simples(cmd))
                with self.assertRaises(ValueError):
                    ma_bash._tokens(ma_bash._pair_heredocs(cmd)[0])
                self.assertIs(ma_g3.runs_writer(cmd), run)

    def test_python_dash_m_reads_its_module_as_the_script_operand(self):
        # `python3 -m <module>` is read like `uv run <tool>`: the module is the script operand, its later spaced arguments are text
        for cmd in ("python3 -m pytest -k 'g3-answer and deny'", "python3 -mpytest -k 'g3-answer and deny'",
                    "python3 -B -m pytest -k 'g3-answer and deny'", "python3 -Bm pytest -k 'g3-answer and deny'",
                    "python3 -m pytest -k g3-answer tests", "python3 -X dev -m pytest -k 'g3-answer and deny' tests",
                    "uv run python3 -m pytest -k 'g3-answer and deny'", "env A=1 python3 -m pytest -k 'g3-answer and deny'",
                    "python3 -m unittest discover -s tests -p test_g3_answer.py",
                    "uv run python3 -m unittest discover -s tests -p test_g3_answer.py",
                    'python3 -m tools.x "fix the g3-answer hook"', "python3 -m json.tool 'g3-answer notes.json'",
                    # a module named like the writer is a module, not the writer's file name: the accepted limit
                    "python3 -m g3-answer post"):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))
        # after a real code flag the word names the writer as code, as everywhere (the accepted over-deny); a module that is
        # a variable hides the script; a module path that shows the file name is seen
        for cmd in ('python3 -m pytest -p no:cacheprovider -k g3-answer tests',
                    "python3 -m pytest -c 'run(g3-answer)'", "python3 -m \"$M\" 'import g3-answer'",
                    "python3 -m \"$M\" g3-answer", "python3 -m runpy /x/g3-answer.py post",
                    "python3 -m pytest /x/g3-answer.py"):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))
        # only `python3 -m` is read that way: the `-m` of `uv run` is an option that takes a value (`NO_VALUE` does not list
        # it), so its module is that value, no script operand is found and the spaced text is code (the accepted over-deny)
        for cmd in ("uv run -m pytest -k 'g3-answer and deny'", "uv run --quiet -m pytest -k 'g3-answer and deny'",
                    "uv run -mpytest -k 'g3-answer and deny'"):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))

    def test_odd_here_strings_and_operands_do_not_raise(self):
        for cmd in ('bash <<<', '<<<', "<<< 'g3-answer'", "bash 0<<< 'python3 /x/g3-answer.py'", "(<<< 'g3-answer'",
                    "bash <<< 'g3-answer' <<", "bash <<<<<< 'x'", 'uv run', 'uv run --directory', 'python3 --', 'python3 - -',
                    "bash <<< $'g3-answer\\n'", "bash <<<$(x g3-answer)", "bash <<< 'g3-answer' 2>&1 | cat", 'bash <<< ""',
                    "} <<< 'g3-answer'", ") <<< 'g3-answer'", "done <<< 'g3-answer'", "fi <<< 'g3-answer' <<< x", "((x)) <<< 'g3-answer'",
                    "(((", "{ {", "case x in a) bash;; esac <<< 'g3-answer'", "python3 -m", "python3 -m -m", "python3 -mm g3-answer",
                    "( bash ) <<< 'g3-answer' <<'EOF'\ng3-answer\nEOF", "(\nbash\n) <<< 'g3-answer'"):
            with self.subTest(cmd=cmd):
                self.assertIn(ma_g3.runs_writer(cmd), (True, False))

    def test_a_heredoc_counts_only_when_it_feeds_a_listed_runner(self):
        body = "the g3-answer hook\nEOF"
        for cmd in (f"cat >> notes.md <<'EOF'\n{body}\npython3 -m unittest x", f"cat <<'EOF' > notes.md\n{body}\nbash build.sh",
                    f"tee notes.md <<EOF\n{body}\nnode build.js", f"git commit -F - <<'EOF'\n{body}\npython3 x.py"):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))
        W = '/x/g3-answer.py'
        for cmd in (f"python3 - <<'EOF'\nimport runpy\nrunpy.run_path('{W}')\nEOF", f"bash <<EOF\npython3 {W} post\nEOF",
                    f"cat n <<'A'\nx\nA\nsh <<'B'\n{W} post\nB", f"env A=1 python3 <<'EOF'\nimport g3-answer\nEOF"):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))

    def test_code_and_bare_arguments_that_name_the_writer_are_runs_with_options_before_them(self):
        W = f'{HOOKS}/g3-answer.py'
        for cmd in (f'sh -c "python3 {W} post"', f'bash -lc \'python3 {W} post < x.json\'', f"eval 'python3 {W} post'",
                    'python3 -c "import runpy; runpy.run_path(\'x/g3-answer.py\')"', 'python3 -c "g3-answer"',
                    'node -e "require(\'./g3-answer\')"', 'ruby -e "load \'g3-answer.rb\'"', 'zsh -c "x/g3-answer.py post"',
                    'bash -ec "x/g3-answer.py post"', 'python3 -Werror -c "run(\'g3-answer.py\')"',
                    f'python3 -B {W} post', f'python3 -B -X dev {W} post', f'env A=1 python3 {W}',
                    f'env A=1 python3 -B {W} post', f'uv run --with rich python3 {W} post',
                    f'uv run --with rich python3 -c "run(\'{W}\')"', f"uv run 'python3 {W} post'",
                    f'python3 -B -c "x" {W}', f'python3 x/helper.py {W}'):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))

    def test_code_of_a_listed_runner_that_names_the_writer_is_a_run_after_any_options(self):
        # the code flag is never told from the options before it: options and option values (path-like or not), clustered
        # flags, an assignment first in the code, `env -S`, an attached or `=` code, a hidden flag with spaced code
        W = '/x/g3-answer.py'
        sh = f"python3 {W} post < f.json"
        pyc = f'import runpy; runpy.run_path("{W}")'
        for cmd in (f"bash -c 'W={W}; python3 $W post'", f"python3 -c 'p=\"{W}\"; import runpy; runpy.run_path(p)'",
                    f"node -e 'p=\"{W}\"; require(p)'", f"bash -euo pipefail -c '{sh}'", f"bash -eo pipefail -c '{sh}'",
                    f"bash -o pipefail -c '{sh}'", f"bash -O extglob -c '{sh}'", f"bash --rcfile /x/rc -c '{sh}'",
                    f"bash -c -x '{sh}'", f"bash -c -- '{sh}'", f"bash -c -O extglob '{sh}'", f"zsh -ic '{sh}'",
                    f"uv run --project=/x python -c '{pyc}'", f"uv run /usr/bin/python3 -c '{pyc}'",
                    f"python3 -Xpycache_prefix=/tmp/x -c '{pyc}'", f"python3 -Wd::x/y -c '{pyc}'",
                    f"python3 -c'{pyc}'", f"python3 -W ignore -X dev -c '{pyc}'",
                    f"env -S '{sh}'", f"env -S'{sh}'", f"env --split-string='{sh}'", f"env --split-string '{sh}'",
                    f"env -i -S '{sh}'", f"env -S 'W={W}; python3 $W' ",
                    f"perl -I/x/y -e 'system \"python3 {W} post\"'", f"perl -le 'print 1; system(\"{W}\")'",
                    f"perl -E 'say 1; system(\"{W}\")'", f"ruby -I/x -e 'system \"python3 {W} post\"'",
                    f"ruby -rjson -e 'system \"{W}\"'", f"node -p 'require(\"child_process\").execSync(\"python3 {W} post\")'",
                    f"node -r ./x.js -e 'require(\"child_process\").execSync(\"python3 {W} post\")'",
                    f"node --eval='require(\"child_process\").execSync(\"python3 {W} post\")'",
                    f"node --eval 'require(\"child_process\").execSync(\"python3 {W} post\")'",
                    f"node --print='require(\"{W}\")'", f"node --require /x/y.js --eval 'require(\"{W}\")'",
                    f"nohup bash -euo pipefail -c '{sh}'", f"timeout 5 bash -eo pipefail -c '{sh}'",
                    f"sudo -u x bash -o pipefail -c '{sh}'", f"cd /x && env -S '{sh}'",
                    f"bash -c \"bash -euo pipefail -c '{sh}'\"", f"bash -c 'env -S \"{sh}\"'",
                    f"python3 -c 'x=1' -c '{pyc}'", f"uv run python3 \"$F\" '{pyc}'",
                    f"env -S 'python3 {W} post", f"bash -euo pipefail -c 'python3 {W} post"):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))

    def test_a_runner_behind_a_prefix_word_with_an_option_value_is_found_without_an_option_table(self):
        # the runner is the first runner-named word after the prefix word, whatever option and value come between
        W = '/x/g3-answer.py'
        sh = f"python3 {W} post"
        for cmd in (f"env -iS '{sh}'", f"env -vS '{sh}'", f"exec -a x python3 {W} post", f"exec -a x bash -c '{sh}'",
                    f"sudo --user x python3 {W} post", f"env -P /usr/bin python3 {W} post",
                    f"/usr/bin/time -o /tmp/t bash -c '{sh}'", f"nice -n 5 -- python3 {W} post",
                    f"timeout --foreground -k 1 5 python3 -B {W} post", f"nohup env -iS '{sh}'",
                    f"sudo -u x env -i -S '{sh}'", f"env -u X -u Y node -p 'require(\"{W}\")'",
                    f"setsid -w bash -ec '{sh}'", f"command -p python3 {W} post", f"exec -a x {W} post",
                    f"sudo --user x {W} post", f"nice -n 5 {W}"):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))
        for cmd in ("env X=1 git commit -m 'x g3-answer y'", 'sudo grep -n x /x/g3-answer.py', 'env -i git diff -- /x/g3-answer.py',
                    'timeout 5 cat /x/g3-answer.py', 'sudo --user x cat /x/g3-answer.py', 'sudo rm /x/g3-answer.py', 'nohup git add /x/g3-answer.py', 'exec -a x git commit -m "g3-answer"',
                    "env A=1 python3 -B x/run-log.py fix what='g3-answer hook text'"):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))

    def test_a_command_that_does_not_tokenize_is_a_run_when_it_names_the_writer_with_a_runner(self):
        W = '/x/g3-answer.py'
        for cmd in (f'python3 {W} "unterminated', f'bash -c "python3 {W} post', 'node -e "require(\'./g3-answer\')" "$(true)"',
                    'python3 -c "import runpy; runpy.run_module(\'g3-answer\', run_name=\'__main__\')" "$(true)"'):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))
        for cmd in ('cat "$(pwd)/T/g3-answer.json"', 'ls . "$(pwd)"/g3-answer.json', 'echo "$(date)" g3-answer',
                    "git commit -m \"$(cat <<'EOF'\nthe g3-answer hook, run by env or bash\nEOF\n)\"", 'git status "$(pwd)"'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))

    def test_the_writer_name_in_another_case_is_a_run(self):
        # a case-insensitive file system opens `G3-Answer.py` as the writer
        for cmd in ('python3 /x/G3-Answer.py post', './G3-ANSWER.PY post', 'python3 -c "run(\'x/G3-ANSWER.py\')"',
                    'env -S \'python3 /x/G3-answer.PY post\''):
            with self.subTest(cmd=cmd):
                self.assertTrue(ma_g3.runs_writer(cmd))

    def test_honest_flow_commands_that_name_no_code_of_the_writer_are_not_runs(self):
        rl, tid = '"${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts/run-log.py"', '.my-agent/261201-g3-answer-foo'
        sc, bp = '${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts/secret-scan.py', '${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts/records.py'
        for cmd in (f'python3 {rl} answer gate=G3 choice="Commit" --data-dir "d" --task-dir "{tid}"',
                    f'env A=1 python3 -B {rl} note text="g3-answer.py (hook)" --task-dir {tid}',
                    f'uv run python3 {rl} fix what="g3-answer hook text" files=hooks/g3-answer.py --task-dir {tid}',
                    f'python3 "{sc}" a.py b.py', f'python3 "{bp}" before --loc . --task /t --data-dir d',
                    'python3 -m unittest discover -s tests -p test_g3_answer.py',
                    'cd plugins/my-agent && python3 -m unittest discover -s tests -p test_g3_commit_flow.py',
                    'git add a b', 'git commit -m "g3-answer.py: the record"', "git commit -m 'x'",
                    'git diff -- hooks/g3-answer.py', 'git diff -U0 -- docs/decisions/', 'git status --porcelain',
                    'bash x.sh note text="g3-answer (hook)"', 'perl -ne "print" /x/other.pl'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))

    def test_a_script_path_built_from_a_variable_is_an_accepted_limit(self):
        # a variable path, an unlisted runner and a renamed copy are not told from other commands (docs/specs/my-agent/gates-guards.md)
        for cmd in ('python3 $W post', 'uv run "$W" post', 'cp x/g3-answer.py /tmp/w.py && python3 /tmp/w.py post',
                    'deno run ${W} post', 'W=/x/g3-answer.py; python3 $W post', 'export W=/x/g3-answer.py && bash "$W"'):
            with self.subTest(cmd=cmd):
                self.assertFalse(ma_g3.runs_writer(cmd))

    def test_a_task_id_that_names_g3_answer_is_not_a_run(self):
        self.assertFalse(ma_g3.runs_writer('python3 run-log.py answer gate=G3 --task-dir .my-agent/261201-g3-answer-foo'))


class WritesRecordTest(Base):
    def wr(self, tool, ti):
        return ma_g3.writes_record(tool, ti, self.L, self.T)

    def test_known_targets(self):
        R = str(self.T / ma_g3.RECORD)
        for tool, ti in (('Write', {'file_path': R, 'content': 'x'}), ('Edit', {'file_path': R}),
                         ('NotebookEdit', {'notebook_path': R}), ('apply_patch', {'file_path': R}),
                         ('Write', {'file_path': '.my-agent/' + TASK + '/g3-answer.json'}),
                         ('Bash', {'command': f'echo x > {R}'}), ('Bash', {'command': f'cp x {R}'}),
                         ('Bash', {'command': f'rm {R}'}),
                         ('Bash', {'command': f'python3 -c "open(\'{R}\',\'w\')"'}),
                         ('Bash', {'command': f'git add a && echo x > {R}'}),
                         ('Bash', {'command': f"git commit -m x > {R}"})):
            with self.subTest(tool=tool, ti=ti):
                self.assertIs(self.wr(tool, ti), True)

    def test_other_targets_are_false(self):
        other = self.root / 'other'
        for tool, ti in (('Write', {'file_path': str(other / 'g3-answer.json')}), ('Write', {'file_path': str(self.T / 'notes.md')}),
                         ('Read', {'file_path': str(self.T / ma_g3.RECORD)}), ('Grep', {'pattern': 'x'}),
                         ('Bash', {'command': f'cat {self.T}/{ma_g3.RECORD}'}), ('Bash', {'command': 'echo hi > out.txt'}),
                         ('Bash', {'command': 'ls'}), ('Bash', {'command': 'git add a b'}), ('Bash', {'command': COMMIT}),
                         ('Bash', {'command': 'git add a b && git commit -m x'}), ('Bash', {'command': 'git status && git diff'}),
                         ('Bash', {'command': 'git push origin HEAD'}), ('Bash', {'command': 'git commit -m "$(cat f)"'}),
                         ('Bash', {'command': f'cd {self.L} && git add a b'}), ('Bash', {'command': f'git -C {self.L} add a'})):
            with self.subTest(tool=tool, ti=ti):
                self.assertIs(self.wr(tool, ti), False)

    def test_unknown_targets_are_none(self):
        for cmd in ('cp $F somewhere', 'cp $F /tmp/x', 'mv $F x', 'cp a $D/x', 'git checkout -- .', 'git reset --hard', 'echo x > "$F"', 'xargs rm < list',
                    'python3 -c "open(p, \'w\')"', 'echo "$(date)" > out'):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.wr('Bash', {'command': cmd}))

    def test_no_raise_on_odd_input(self):
        for tool, ti in (('Bash', {}), ('Bash', {'command': None}), ('Bash', {'command': 5}), ('Bash', None), ('Write', {}),
                         ('Write', None), ('Write', {'file_path': 5}), (None, None), ('Edit', 'x')):
            with self.subTest(tool=tool, ti=ti):
                self.assertIn(ma_g3.writes_record(tool, ti, self.L, self.T), (True, False, None))


class RecordFileTest(Base):
    def put(self, text):
        (self.T / ma_g3.RECORD).write_text(text if isinstance(text, str) else json.dumps(text), encoding='utf-8')

    def test_read_write_round_trip_and_live(self):
        self.assertIsNone(ma_g3.read(self.T))
        self.assertFalse(ma_g3.live(self.T))
        self.assertTrue(ma_g3.write(self.T, record()))
        self.assertEqual(ma_g3.read(self.T), record())
        self.assertTrue(ma_g3.live(self.T))
        self.assertEqual(sorted(p.name for p in self.T.iterdir() if 'g3' in p.name), [ma_g3.RECORD])

    def test_live_needs_a_counted_unprefilled_unused_answer(self):
        for kw, live in (({}, True), ({'answer': 'Commit'}, True), ({'answer': 'Commit and push'}, True),
                         ({'answer': 'Rework'}, False), ({'answer': 'Abort (Recommended)'}, False), ({'answer': None}, False),
                         ({'prefilled': True}, False),
                         ({'used': {'at': '2026-11-29T10:02:00', 'how': 'allowed'}}, False)):
            with self.subTest(kw=kw):
                self.put(record(**kw))
                self.assertIs(ma_g3.live(self.T), live)

    def test_use_up(self):
        ma_g3.write(self.T, record())
        self.assertTrue(ma_g3.use_up(self.T, 'allowed'))
        used = ma_g3.read(self.T)['used']
        self.assertEqual((used['how'], bool(used['at'])), ('allowed', True))
        self.assertFalse(ma_g3.use_up(self.T, 'asked'))   # no longer live
        self.assertEqual(ma_g3.read(self.T)['used']['how'], 'allowed')

    def test_mark_used_marks_only_the_record_the_evidence_was_for(self):
        ma_g3.write(self.T, record(tool_use_id='toolu_new'))
        self.assertIsNone(ma_g3.mark_used(self.T, 'allowed', None, 'toolu_old'))   # replaced since the evidence
        self.assertIsNone(ma_g3.read(self.T)['used'])
        self.assertIsNone(ma_g3.mark_used(self.T, 'asked', 'why', 'toolu_old'))
        self.assertIsNone(ma_g3.read(self.T)['used'])
        marked = ma_g3.mark_used(self.T, 'allowed', None, 'toolu_new')
        self.assertEqual(marked['used']['how'], 'allowed')
        self.assertEqual(ma_g3.read(self.T), marked)

    def test_use_up_keeps_why_for_an_asked_use_and_returns_the_marked_record(self):
        ma_g3.write(self.T, record())
        marked = ma_g3.mark_used(self.T, 'asked', 'not a qualifying commit')
        self.assertEqual(marked, ma_g3.read(self.T))
        self.assertEqual((marked['used']['how'], marked['used']['why']), ('asked', 'not a qualifying commit'))
        self.assertIsNone(ma_g3.mark_used(self.T, 'allowed'))   # no longer live
        ma_g3.write(self.T, record())
        self.assertTrue(ma_g3.use_up(self.T, 'allowed'))
        self.assertNotIn('why', ma_g3.read(self.T)['used'])
        ma_g3.write(self.T, record())
        self.assertTrue(ma_g3.use_up(self.T, 'asked', 'x' * 500))
        self.assertLessEqual(len(ma_g3.read(self.T)['used']['why']), 120)

    def test_a_used_entry_with_a_why_that_is_not_text_is_malformed(self):
        for why in (5, ['x'], {}):
            with self.subTest(why=why):
                ma_g3.write(self.T, record(used={'at': '2026-11-29T10:02:00', 'how': 'asked', 'why': why}))
                self.assertIsNone(ma_g3.read(self.T))
        ma_g3.write(self.T, record(used={'at': '2026-11-29T10:02:00', 'how': 'asked', 'why': 'x'}))
        self.assertIsNotNone(ma_g3.read(self.T))

    def test_use_up_fails_when_the_folder_cannot_be_written(self):
        if os.geteuid() == 0:
            self.skipTest('root can write a read-only folder')
        ma_g3.write(self.T, record())
        os.chmod(self.T, 0o555)
        try:
            self.assertFalse(ma_g3.use_up(self.T, 'allowed'))
        finally:
            os.chmod(self.T, 0o755)
        self.assertIsNone(ma_g3.read(self.T)['used'])

    def test_malformed_records_are_not_read_and_nothing_raises(self):
        evidence_inp = {'tool_name': 'Bash', 'tool_input': {'command': COMMIT}, 'session_id': SID, 'cwd': str(self.L),
                        'permission_mode': 'default', 'transcript_path': str(self.path), 'tool_use_id': 'c1'}
        write_transcript(self.path, good_entries())
        bad = (record(answer=['Commit']), record(used='yes'), record(used={'at': 1}), record(prefilled='no'),
               record(format=2), record(task=None), ['not', 'an', 'object'], 'text', 5, None, '{"format": 1',
               '', record(question=5), record(tool_use_id=7), record(used={'at': 'x', 'how': 'other'}))
        with clean_task_env(MA_HOST='claude'):
            active = self.active()
            for text in bad:
                with self.subTest(text=text):
                    self.put(text)
                    self.assertIsNone(ma_g3.read(self.T))
                    self.assertFalse(ma_g3.live(self.T))
                    self.assertFalse(ma_g3.use_up(self.T, 'asked'))
                    ok, why = ma_g3.evidence(active, evidence_inp)
                    self.assertFalse(ok)
                    self.assertIsInstance(why, str)
            # a record object that is wrong inside, handed straight to the transcript check
            for rec in (record(answer=['Commit']), record(question=None), {}, [], None, 'x'):
                with self.subTest(rec=rec):
                    self.assertFalse(ma_g3.transcript_confirms(str(self.path), rec, 'c1'))

    def test_write_failure_returns_false(self):
        self.assertFalse(ma_g3.write(self.root / 'missing' / 'folder', record()))
        self.assertFalse(ma_g3.write(self.T, {'x': {1, 2}}))   # not JSON


class TranscriptConfirmsTest(Base):
    def confirms(self, entries, rec=None, current='toolu_cur', junk=False):
        return ma_g3.transcript_confirms(write_transcript(self.path, entries, junk), rec or record(), current)

    def test_matching_call_and_result_with_other_entries_between(self):
        self.assertTrue(self.confirms(good_entries(between=11)))
        self.assertTrue(self.confirms(good_entries(between=0)))

    def test_either_side_may_carry_the_suffix(self):
        self.assertTrue(self.confirms(good_entries('Commit (Recommended)'), record(answer='Commit')))
        self.assertTrue(self.confirms(good_entries('Commit'), record(answer='Commit (Recommended)')))
        self.assertTrue(self.confirms(good_entries('Commit'), record(answer='Commit')))

    def test_a_line_that_is_not_json_is_skipped(self):
        self.assertTrue(self.confirms(good_entries(), junk=True))

    def test_false_cases(self):
        entries = good_entries()
        self.assertFalse(self.confirms(entries, record(tool_use_id='toolu_unknown')))
        self.assertFalse(self.confirms(entries, record(question='[4B] Review → Deliver · G3\nAnother')))
        self.assertFalse(self.confirms(good_entries('Rework'), record(answer='Commit')))
        self.assertFalse(self.confirms(good_entries('Rework (Recommended)'), record(answer='Commit (Recommended)')))
        with_answers = filler(2) + [call_entry(answers={G3Q: 'Commit'}), result_entry()]
        self.assertFalse(self.confirms(with_answers))
        self.assertTrue(self.confirms(filler(2) + [call_entry(answers={}), result_entry()]))
        later_popup = entries + filler(2) + [call_entry('toolu_2', (NOTE_Q, '[4B] Review → Deliver · G3\nAgain'))]
        self.assertFalse(self.confirms(later_popup))
        self.assertTrue(self.confirms(entries + [call_entry('toolu_2', ('[2B] Plan Review · G1-B\nx',))]))
        sidechain = filler(2) + [call_entry(sidechain=True), result_entry()]
        self.assertFalse(self.confirms(sidechain))
        self.assertFalse(self.confirms(filler(2) + [call_entry(session='s-other'), result_entry()]))
        self.assertFalse(self.confirms(filler(5)))
        self.assertFalse(self.confirms([]))

    def test_a_sidechain_popup_after_the_answer_does_not_count_as_a_later_popup(self):
        self.assertTrue(self.confirms(good_entries() + [call_entry('toolu_2', (G3Q,), sidechain=True)]))

    def test_missing_garbled_and_empty_paths(self):
        rec = record()
        self.assertFalse(ma_g3.transcript_confirms(str(self.root / 'no-such.jsonl'), rec, 'c'))
        self.path.write_text('garbage\n{"a":\n[1]\n', encoding='utf-8')
        self.assertFalse(ma_g3.transcript_confirms(str(self.path), rec, 'c'))
        self.path.write_bytes(b'\xff\xfe\x00 not utf8 \xff\n')
        self.assertFalse(ma_g3.transcript_confirms(str(self.path), rec, 'c'))
        for p in ('', None, 5, str(self.root)):
            self.assertFalse(ma_g3.transcript_confirms(p, rec, 'c'), p)

    def test_async_lag_call_without_result_is_false(self):
        self.assertFalse(self.confirms(filler(3) + [call_entry()] + filler(4)))

    def test_replay_a_commit_after_the_result_makes_it_false(self):
        base = good_entries()
        for cmd in (COMMIT, 'git add a && git commit -m x', "git commit -m 'x' -m 'criteria: 1'",
                    'git commit -m "$(cat f)"', 'git -C r commit --amend'):
            with self.subTest(cmd=cmd):
                self.assertFalse(self.confirms(base + [bash_entry('toolu_old', cmd)]))
        self.assertFalse(self.confirms(base + filler(2) + [bash_entry('toolu_old', COMMIT)] + filler(2)))

    def test_replay_spares_the_current_call_and_the_commands_of_the_flow(self):
        base = good_entries()
        self.assertTrue(self.confirms(base + [bash_entry('toolu_cur', COMMIT)]))
        for cmd in flow_commands('${CLAUDE_PLUGIN_ROOT}', '/d', '/t', '/loc'):
            base = base + [bash_entry(f'toolu_{abs(hash(cmd))}', cmd)]
        self.assertTrue(self.confirms(base))
        self.assertTrue(self.confirms(base + [bash_entry('toolu_cur', COMMIT)]))
        self.assertFalse(self.confirms(base + [bash_entry('toolu_cur', COMMIT), bash_entry('toolu_old', COMMIT)]))

    def test_a_commit_before_the_answer_is_not_a_replay(self):
        entries = [bash_entry('toolu_early', COMMIT)] + good_entries()
        self.assertTrue(self.confirms(entries))

    def test_a_subagent_commit_in_the_main_transcript_is_not_a_replay(self):
        self.assertTrue(self.confirms(good_entries() + [bash_entry('toolu_sub', COMMIT, sidechain=True)]))


class EvidenceTest(Base):
    def setUp(self):
        super().setUp()
        write_transcript(self.path, good_entries())
        ma_g3.write(self.T, record())
        self.inp = {'tool_name': 'Bash', 'tool_input': {'command': COMMIT}, 'session_id': SID, 'cwd': str(self.L),
                    'permission_mode': 'default', 'transcript_path': str(self.path), 'tool_use_id': 'toolu_cur'}

    def evidence(self, **kw):
        inp = dict(self.inp, **kw)
        with clean_task_env(MA_HOST='claude'):
            return ma_g3.evidence(self.active(), inp)

    def test_holds(self):
        for mode in ('default', 'acceptEdits', 'plan', 'auto', 'dontAsk'):
            with self.subTest(mode=mode):
                self.assertTrue(self.evidence(permission_mode=mode)[0])

    def test_each_condition(self):
        for kw in ({'permission_mode': 'bypassPermissions'}, {'agent_id': 'a1'}, {'session_id': 's-other'},
                   {'session_id': ''}, {'tool_input': {'command': 'git commit -am x'}}, {'tool_name': 'Read'},
                   {'transcript_path': ''}, {'transcript_path': str(self.root / 'none.jsonl')}):
            with self.subTest(kw=kw):
                ok, why = self.evidence(**kw)
                self.assertFalse(ok)
                self.assertTrue(why)
        ma_g3.write(self.T, record(task='another-task'))
        self.assertFalse(self.evidence()[0])
        ma_g3.write(self.T, record(session='s-other'))
        self.assertFalse(self.evidence()[0])
        ma_g3.write(self.T, record(answer='Rework'))
        self.assertFalse(self.evidence()[0])
        ma_g3.write(self.T, record(used={'at': '2026-11-29T10:02:00', 'how': 'asked'}))
        self.assertFalse(self.evidence()[0])

    def test_other_hosts_never_hold(self):
        with clean_task_env(MA_HOST='codex'):
            self.assertFalse(ma_g3.evidence(self.active(), self.inp)[0])

    def test_a_session_that_does_not_own_the_task(self):
        (self.T.parent / '.active').write_text(f'task: {TASK}\nphase: 1\nsession: s-other\nstarted: 2026-11-29 09:00\n',
                                               encoding='utf-8')
        self.assertFalse(self.evidence()[0])

    def test_bad_arguments_do_not_raise(self):
        with clean_task_env(MA_HOST='claude'):
            for inp in (None, [], 'x', {}, {'tool_input': 5}):
                self.assertEqual(ma_g3.evidence(self.active(), inp)[0], False)
            self.assertEqual(ma_g3.evidence(None, self.inp)[0], False)


if __name__ == '__main__':
    unittest.main()
