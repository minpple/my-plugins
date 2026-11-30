"""popup-log.py and lib/ma_popup.py: the popup `ask` and `answer` lines a hook writes on Claude Code (architecture 4.7.2
"Popup records").

The hook inputs follow the structure of real popup entries of a session (`tool_input.questions[]` with `question`,
`header`, `multiSelect` and `options[].label`, a popup with several questions, `tool_response.answers` as question text
to the label as shown, ` (Recommended)` included, or to the text typed in Other). All question, option and answer text
here is synthetic."""
import json
import tempfile
import unittest
from pathlib import Path

from helpers import CLAUDE_HOOK_ENV, L4, log_lines, make_task, parse, run_hook, run_script

SID = 's-owner'
TASK = '261130-popup-probe'
REC = ' (Recommended)'
TS_CTX = r'popup-log: \d{4}-\d\d-\d\d \d\d:\d\d:\d\d answer: '   # one context line of the hook


def opts(*labels, rec=0):
    return [{'label': f'{l}{REC if i == rec else ""}', 'description': 'synthetic'} for i, l in enumerate(labels)]


def q(text, *labels, rec=0, multi=False):
    return {'question': text, 'header': 'Head', 'multiSelect': multi, 'options': opts(*labels, rec=rec) if labels else []}


Q1 = '[3A] Execute · Q\nWhich way should the sample go? Pick one for the synthetic case.'
E1 = '[3A] Execute · E\nA unit stopped; what next?'


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.L = self.root / 'proj'
        self.L.mkdir()
        self.T = make_task(self.L, task=TASK, session=SID)
        self.env = dict(CLAUDE_HOOK_ENV, MA_DATA_DIR=str(self.root / 'agent-tasks'))
        self.n = 0

    def tearDown(self):
        self.tmp.cleanup()

    def payload(self, event, questions, answers=None, session=SID, prefilled=None, **extra):
        self.n += 1
        ti = {'questions': questions}
        if prefilled is not None:   # the model put an answer into the call (as g3-answer.py detects it)
            ti['answers'] = prefilled
        elif answers is not None:   # a real PostToolUse tool_input carries the chosen answers
            ti['answers'] = answers
        p = {'hook_event_name': event, 'tool_name': 'AskUserQuestion', 'session_id': session, 'tool_use_id': 'toolu_p1',
             'tool_input': ti}
        if answers is not None:
            p['tool_response'] = {'questions': questions, 'answers': answers, 'annotations': {}}
        return dict(p, **extra)

    def run_popup(self, mode, payload, env=None):
        return run_hook('popup-log.py', mode, payload, self.L, env=dict(self.env, **(env or {})))

    def pre(self, questions, **kw):
        return self.run_popup('pre', self.payload('PreToolUse', questions, **kw))

    def post(self, questions, answers, **kw):
        return self.run_popup('post', self.payload('PostToolUse', questions, answers, **kw))

    def lines(self, *kinds):
        out = []
        for line in log_lines(self.T):
            kind = line.split(' ', 2)[2].split(':', 1)[0] if line.count(' ') >= 2 else ''
            if not kinds or kind in kinds:
                out.append((kind, parse(line)))
        return out

    def popup_lines(self):
        return [(k, f) for k, f in self.lines('ask', 'answer')]

    def kinds(self):
        return [k for k, _ in self.popup_lines()]

    def errors(self):
        return [f for _, f in self.lines('log-error')]

    def assertSilent(self, r):
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, '', ''))


class OneQuestion(Base):
    def test_q_popup_one_ask_and_one_answer(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.assertSilent(self.pre(qs))
        asks = self.popup_lines()
        self.assertEqual([k for k, _ in asks], ['ask'])
        f = asks[0][1]
        self.assertEqual((f['gate'], f['rec'], f['session']), ('Q', 'Left', SID))
        self.assertEqual(f['q'], 'Which way should the sample go? Pick one for the synthetic case.')
        self.assertNotIn('qn', f)
        self.assertEqual(set(f) & {'by', 'prose', 'pre', 'other'}, set())
        r = self.post(qs, {Q1: 'Left' + REC})
        self.assertEqual((r.returncode, r.stderr), (0, ''))
        self.assertEqual(self.kinds(), ['ask', 'answer'])
        a = self.popup_lines()[1][1]
        self.assertEqual((a['gate'], a['choice'], a['session']), ('Q', 'Left', SID))
        self.assertEqual(set(a) & {'other', 'qn', 'by', 'prose', 'pre'}, set())
        out = json.loads(r.stdout)['hookSpecificOutput']
        self.assertEqual(out['hookEventName'], 'PostToolUse')
        self.assertRegex(out['additionalContext'], TS_CTX + r'gate=Q choice=Left session=s-owner$')

    def test_several_answers_are_joined_with_a_bar_and_carry_a_timestamp(self):
        t = [f'[3A] Execute · Q\nQuestion number {i}?' for i in (1, 2)]
        qs = [q(t[0], 'A1', 'B1'), q(t[1], 'A2', 'B2')]
        self.pre(qs)
        r = self.post(qs, {t[0]: 'A1', t[1]: 'B2'})
        ctx = json.loads(r.stdout)['hookSpecificOutput']['additionalContext']
        self.assertRegex(ctx, '^' + TS_CTX + r'gate=Q qn=1 choice=A1 session=s-owner \| ' + TS_CTX
                         + r'gate=Q qn=2 choice=B2 session=s-owner$')

    def test_prefilled_popup_writes_no_ask_and_no_answer(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.assertSilent(self.run_popup('pre', self.payload('PreToolUse', qs, prefilled={Q1: 'Left'})))
        self.assertEqual(self.popup_lines(), [])
        r = self.run_popup('post', self.payload('PostToolUse', qs, {Q1: 'Left'}, prefilled={Q1: 'Left'}))
        self.assertSilent(r)
        self.assertEqual(self.popup_lines(), [])
        self.pre(qs, prefilled={})   # an empty object is no prefill
        self.assertEqual(self.kinds(), ['ask'])

    def test_a_multi_line_question_still_matches_its_pending_ask(self):
        text = '[3A] Execute · Q\nFirst line of the body.\nSecond line, with "quotes" and a \\ slash.'
        qs = [q(text, 'Left', 'Right')]
        self.pre(qs)
        self.pre(qs)   # shown again: reused
        self.assertEqual(self.kinds(), ['ask'])
        self.post(qs, {text: 'Left'})
        self.assertEqual(self.kinds(), ['ask', 'answer'])

    def test_ordinary_post_carries_tool_input_answers_and_gets_one_answer(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        p = self.payload('PostToolUse', qs, {Q1: 'Left'})
        self.assertEqual(p['tool_input']['answers'], {Q1: 'Left'})
        self.run_popup('post', p)
        self.assertEqual(self.kinds(), ['ask', 'answer'])

    def test_question_is_cut_to_120_characters(self):
        text = '[3A] Execute · Q\n' + 'w' * 300
        self.pre([q(text, 'A', 'B')])
        self.assertEqual(self.popup_lines()[0][1]['q'], 'w' * 120)

    def test_field_order_is_the_one_l1_writes(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        self.post(qs, {Q1: 'Right'})
        ask, answer = [l for l in log_lines(self.T) if ': ' in l]
        self.assertRegex(ask, r'ask: gate=Q q=.* rec=Left session=s-owner$')
        self.assertRegex(answer, r'answer: gate=Q choice=Right session=s-owner$')

    def test_e_popup_gives_ask_and_answer(self):
        qs = [q(E1, 'Retry', 'Stop', rec=1)]
        self.pre(qs)
        self.post(qs, {E1: 'Stop' + REC})
        self.assertEqual(self.kinds(), ['ask', 'answer'])
        self.assertEqual([f['gate'] for _, f in self.popup_lines()], ['E', 'E'])
        self.assertEqual(self.popup_lines()[0][1]['rec'], 'Stop')

    def test_gate_popups_get_only_the_answer(self):
        for gate in ('G1-A', 'G1-B', 'G3'):
            with self.subTest(gate=gate):
                text = f'[2A] Plan · {gate}\nApprove this synthetic thing?'
                qs = [q(text, 'Approve', 'Revise')]
                self.run_log_ask(gate, q='Commit approval: 261130-popup-probe')   # pre-gate.py's ask: a rule summary
                before = len(self.popup_lines())
                self.pre(qs)   # the hook writes no ask of its own
                self.assertEqual(len(self.popup_lines()), before)
                self.post(qs, {text: 'Approve' + REC})
                last = self.popup_lines()[-1]
                self.assertEqual((last[0], last[1]['gate'], last[1]['choice']), ('answer', gate, 'Approve'))
                self.assertEqual(self.kinds()[-2:], ['ask', 'answer'])

    def test_g3_and_g1b_popup_body_may_differ_from_the_pregate_q(self):
        for gate, summary in (('G3', 'Final acceptance: 261130-popup-probe → /x/report.html'),
                              ('G1-B', 'Scope confirmation: 261130-popup-probe')):
            with self.subTest(gate=gate):
                text = f'[4B] Accept · {gate}\nA long popup body that is no summary of the ask.'
                qs = [q(text, 'Accept', 'Revise')]
                self.run_log_ask(gate, q=summary)
                self.pre(qs)
                self.post(qs, {text: 'Accept' + REC})
                self.assertEqual(self.kinds()[-2:], ['ask', 'answer'])
                self.assertEqual([k for k, f in self.popup_lines() if f['gate'] == gate], ['ask', 'answer'])

    def test_a_gate_popup_with_no_pending_ask_still_gets_its_answer_and_an_error(self):
        text = '[2A] Plan · G1-B\nApprove?'
        qs = [q(text, 'Approve', 'Revise')]
        self.pre(qs)
        r = self.post(qs, {text: 'Approve'})
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.kinds(), ['answer'])
        self.assertEqual(self.popup_lines()[0][1]['choice'], 'Approve')
        self.assertEqual(len(self.errors()), 1)
        self.assertIn('ask', self.errors()[0]['error'])

    def test_an_ordinary_popup_whose_ask_is_missing_gets_its_answer_and_one_error(self):
        qs = [q(Q1, 'Left', 'Right')]
        r = self.post(qs, {Q1: 'Right'})   # no pre: the ask never came
        self.assertEqual(self.kinds(), ['answer'])
        self.assertEqual(self.popup_lines()[0][1]['choice'], 'Right')
        self.assertEqual(len(self.errors()), 1)
        self.assertEqual(self.errors()[0]['where'], 'popup-log post')
        self.assertIn('ask', self.errors()[0]['error'])
        self.assertRegex(json.loads(r.stdout)['hookSpecificOutput']['additionalContext'],
                         r'^popup-log: \d{4}-\d\d-\d\d \d\d:\d\d:\d\d answer: gate=Q choice=Right session=s-owner$')

    def test_prefilled_g1b_call_after_a_pregate_ask_gets_no_answer(self):
        text = '[2A] Plan · G1-B\nApprove?'
        qs = [q(text, 'Approve', 'Revise')]
        self.run_log_ask('G1-B', q='Approve?')   # pre-gate.py's ask is pending
        self.assertSilent(self.run_popup('pre', self.payload('PreToolUse', qs, prefilled={text: 'Approve'})))
        r = self.run_popup('post', self.payload('PostToolUse', qs, {text: 'Approve'}, prefilled={text: 'Approve'}))
        self.assertSilent(r)
        self.assertEqual(self.kinds(), ['ask'])
        self.assertEqual(self.errors(), [])

    def test_prefilled_q_call_gets_no_lines_and_the_id_is_dropped_after_post(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.run_popup('pre', self.payload('PreToolUse', qs, prefilled={Q1: 'Left'}))
        self.assertTrue(any(self.T.glob('popup-prefill*')))
        self.assertSilent(self.run_popup('post', self.payload('PostToolUse', qs, {Q1: 'Left'}, prefilled={Q1: 'Left'})))
        self.assertEqual(log_lines(self.T), [])
        # the same id again is an ordinary call now: it gets its answer (and the missing-ask error)
        self.post(qs, {Q1: 'Left'})
        self.assertEqual(self.kinds(), ['answer'])

    def test_prefilled_call_does_not_hide_another_calls_answer(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)   # an ordinary popup is pending
        self.run_popup('pre', self.payload('PreToolUse', qs, prefilled={Q1: 'Left'}, tool_use_id='toolu_pre'))
        self.post(qs, {Q1: 'Right'})   # the ordinary call (toolu_p1) is answered
        self.assertEqual(self.kinds(), ['ask', 'answer'])
        self.assertSilent(self.run_popup('post', self.payload('PostToolUse', qs, {Q1: 'Left'}, prefilled={Q1: 'Left'},
                                                              tool_use_id='toolu_pre')))
        self.assertEqual(self.kinds(), ['ask', 'answer'])

    def test_gate_popup_after_a_pregate_ask_has_one_ask(self):
        text = '[2A] Plan · G1-B\nApprove?'
        self.run_log_ask('G1-B', q='Approve?')
        qs = [q(text, 'Approve', 'Revise')]
        self.pre(qs)
        self.post(qs, {text: 'Approve' + REC})
        self.assertEqual(self.kinds(), ['ask', 'answer'])

    def run_log_ask(self, gate, kind='ask', *more, q='earlier'):
        import ma_logline
        ma_logline.append(self.T / 'run-log.md', ma_logline.format_line(
            kind, [('gate', gate), ('q', q), ('rec', 'Approve'), ('session', SID)] if kind == 'ask'
            else [('gate', gate), ('choice', 'Approve'), ('session', SID), *more]))

    def test_intake_popup_writes_nothing(self):
        text = '[1A] Intake · Q\nWhich profile?'
        qs = [q(text, 'dev', 'general')]
        self.assertSilent(self.pre(qs))
        r = self.post(qs, {text: 'dev' + REC})
        self.assertSilent(r)
        self.assertEqual(log_lines(self.T), [])

    def test_cancelled_popup_shown_again_reuses_the_ask(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        self.pre(qs)   # no post between: the popup was cancelled
        self.assertEqual(self.kinds(), ['ask'])
        self.post(qs, {Q1: 'Left'})
        self.assertEqual(self.kinds(), ['ask', 'answer'])

    def test_another_question_while_an_ask_is_pending_gets_a_new_ask(self):
        self.pre([q(Q1, 'Left', 'Right')])
        other = '[3A] Execute · Q\nA different question altogether?'
        self.pre([q(other, 'Yes', 'No')])
        self.assertEqual(self.kinds(), ['ask', 'ask'])
        self.assertEqual(self.popup_lines()[1][1]['q'], 'A different question altogether?')
        self.pre([q(other, 'Yes', 'No')])   # the same one again is the cancelled popup shown again
        self.assertEqual(self.kinds(), ['ask', 'ask'])

    def test_next_popup_after_an_answer_gets_a_new_ask(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        self.post(qs, {Q1: 'Left'})
        self.pre(qs)
        self.assertEqual(self.kinds(), ['ask', 'answer', 'ask'])

    def test_prose_answer_makes_the_next_popup_a_new_decision(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        r = run_script(L4 / 'scripts' / 'run-log.py', 'answer', 'gate=Q', 'choice=typed in chat', 'prose=1',
                       f'session={SID}', '--data-dir', str(self.root / 'agent-tasks'), payload=None, cwd=self.L, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.pre(qs)
        self.post(qs, {Q1: 'Right'})
        self.assertEqual(self.kinds(), ['ask', 'answer', 'ask', 'answer'])
        self.assertEqual([f.get('prose') for _, f in self.popup_lines()], [None, '1', None, None])

    def test_l1_marks_are_never_written_by_the_hook(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        self.post(qs, {Q1: 'Left'})
        self.run_log_ask('Q', 'answer', ('by', 'L1'))
        answers = [f for k, f in self.popup_lines() if k == 'answer']
        self.assertEqual(len(answers), 2)
        hook = [f for f in answers if 'by' not in f]
        self.assertEqual(len(hook), 1)
        for _, f in self.popup_lines():
            if 'by' not in f:
                self.assertEqual(set(f) & {'by', 'prose', 'pre'}, set())


class SeveralQuestions(Base):
    def test_three_questions_give_qn_one_to_three_matched_by_text(self):
        t = [f'[3A] Execute · Q\nQuestion number {i}?' for i in (1, 2, 3)]
        qs = [q(t[0], 'A1', 'B1'), q(t[1], 'A2', 'B2', rec=1), q(t[2], 'A3', 'B3')]
        self.pre(qs)
        asks = self.popup_lines()
        self.assertEqual([(f['qn'], f['rec']) for _, f in asks], [('1', 'A1'), ('2', 'B2'), ('3', 'A3')])
        # the answers come in another key order: they are matched by question text, not by position
        answers = {t[2]: 'B3', t[0]: 'A1' + REC, t[1]: 'B2' + REC}
        self.post(qs, answers)
        got = {f['qn']: f['choice'] for k, f in self.popup_lines() if k == 'answer'}
        self.assertEqual(got, {'1': 'A1', '2': 'B2', '3': 'B3'})
        self.assertEqual(self.kinds(), ['ask'] * 3 + ['answer'] * 3)

    def test_a_later_question_without_a_label_takes_the_first_gate(self):
        t1 = '[3A] Execute · E\nFirst question?'
        t2 = 'Second question, no label line'
        qs = [q(t1, 'A', 'B'), q(t2, 'C', 'D')]
        self.pre(qs)
        self.assertEqual([f['gate'] for _, f in self.popup_lines()], ['E', 'E'])
        self.assertEqual(self.popup_lines()[1][1]['q'], t2)

    def test_a_popup_without_any_label_is_q_with_an_error(self):
        qs = [q('Plain question with no label?', 'A', 'B')]
        self.pre(qs)
        self.assertEqual([f['gate'] for _, f in self.popup_lines()], ['Q'])
        errs = self.errors()
        self.assertEqual(len(errs), 1)
        self.assertEqual(errs[0]['where'], 'popup-log pre')
        self.assertIn('label', errs[0]['error'])

    def test_intake_label_skips_the_unlabelled_questions_of_the_popup(self):
        t1 = '[1A] Intake · Q\nProfile?'
        qs = [q(t1, 'dev', 'general'), q('No label here', 'x', 'y')]
        self.pre(qs)
        self.post(qs, {t1: 'dev', 'No label here': 'x'})
        self.assertEqual(self.popup_lines(), [])


class TypedAnswers(Base):
    def test_an_answer_that_is_no_option_gives_other_and_is_cut(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        typed = 'free text ' + 'z' * 300
        self.post(qs, {Q1: typed})
        a = self.popup_lines()[1][1]
        self.assertEqual(a['other'], '1')
        self.assertEqual(a['choice'], typed[:120])

    def test_other_text_that_ends_like_the_suffix_is_cut_not_an_option(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        self.post(qs, {Q1: 'Middle'})
        self.assertEqual(self.popup_lines()[1][1]['other'], '1')

    def test_a_multi_select_answer_of_labels_has_no_mark(self):
        qs = [q(Q1, 'Red', 'Green', 'Blue', multi=True)]
        self.pre(qs)
        self.post(qs, {Q1: 'Red' + REC + ', Blue'})
        a = self.popup_lines()[1][1]
        self.assertNotIn('other', a)
        self.assertEqual(a['choice'], 'Red, Blue')

    def test_a_multi_select_part_that_is_no_label_gives_other(self):
        qs = [q(Q1, 'Red', 'Green', multi=True)]
        self.pre(qs)
        self.post(qs, {Q1: 'Red, Purple'})
        self.assertEqual(self.popup_lines()[1][1]['other'], '1')

    def test_no_recommended_option_gives_rec_dash(self):
        qs = [{'question': Q1, 'header': 'H', 'multiSelect': False, 'options': [{'label': 'Left'}, {'label': 'Right'}]}]
        self.pre(qs)
        self.assertEqual(self.popup_lines()[0][1]['rec'], '-')
        self.assertEqual(self.errors(), [])


class UnknownForms(Base):
    def test_questions_without_options_give_rec_dash_and_an_error(self):
        qs = [{'question': Q1, 'header': 'H', 'multiSelect': False}]
        self.pre(qs)
        self.assertEqual(self.popup_lines()[0][1]['rec'], '-')
        errs = self.errors()
        self.assertEqual(len(errs), 1)
        self.assertIn('options', errs[0]['error'])
        r = self.post(qs, {Q1: 'Left' + REC + ' ' + 'y' * 300})
        self.assertEqual(r.returncode, 0)
        a = self.popup_lines()[1][1]
        self.assertNotIn('other', a)
        self.assertEqual(a['choice'], ('Left' + REC + ' ' + 'y' * 300)[:120])
        self.assertEqual(len(self.errors()), 2)

    def test_an_answer_that_is_not_a_string_is_read_as_given(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        r = self.post(qs, {Q1: ['Left', 'Right']})
        self.assertEqual(r.returncode, 0)
        a = self.popup_lines()[1][1]
        self.assertNotIn('other', a)
        self.assertEqual(a['choice'], json.dumps(['Left', 'Right'])[:120])
        self.assertTrue(any('answer' in e['error'] for e in self.errors()))

    def test_a_missing_answers_object_gives_an_error_and_no_line(self):
        qs = [q(Q1, 'Left', 'Right')]
        self.pre(qs)
        p = self.payload('PostToolUse', qs)
        p['tool_response'] = {'questions': qs}
        r = self.run_popup('post', p)
        self.assertEqual((r.returncode, r.stdout), (0, ''))
        self.assertEqual(self.kinds(), ['ask'])
        self.assertEqual(len(self.errors()), 1)


class Failures(Base):
    def test_input_that_is_not_json_gives_an_error_and_exit_0(self):
        for mode in ('pre', 'post'):
            r = run_hook('popup-log.py', mode, 'nope {', self.L, env=self.env)
            self.assertEqual((r.returncode, r.stdout), (0, ''))
        self.assertEqual(self.popup_lines(), [])
        self.assertEqual(len(self.errors()), 2)

    def test_a_tool_input_that_is_not_an_object_gives_an_error(self):
        for mode, event in (('pre', 'PreToolUse'), ('post', 'PostToolUse')):
            p = self.payload(event, [q(Q1, 'A', 'B')])
            p['tool_input'] = 'oops'
            r = self.run_popup(mode, p)
            self.assertEqual((r.returncode, r.stdout), (0, ''))
        self.assertEqual(self.popup_lines(), [])
        self.assertEqual([e['where'] for e in self.errors()], ['popup-log pre', 'popup-log post'])

    def test_questions_that_are_no_list_give_an_error(self):
        p = self.payload('PreToolUse', [])
        p['tool_input'] = {'questions': 'nope'}
        r = self.run_popup('pre', p)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.popup_lines(), [])
        self.assertEqual(len(self.errors()), 1)

    def test_a_run_log_that_cannot_be_written_exits_0(self):
        log = self.T / 'run-log.md'
        log.mkdir()   # a folder: every append fails
        r = self.pre([q(Q1, 'A', 'B')])
        self.assertEqual((r.returncode, r.stdout), (0, ''))
        r = self.post([q(Q1, 'A', 'B')], {Q1: 'A'})
        self.assertEqual((r.returncode, r.stdout), (0, ''))

    def test_an_unknown_mode_writes_nothing_and_exits_0(self):
        r = self.run_popup('bogus', self.payload('PreToolUse', [q(Q1, 'A', 'B')]))
        self.assertEqual((r.returncode, r.stdout), (0, ''))
        self.assertEqual(self.popup_lines(), [])
        self.assertEqual(self.errors()[0]['where'], 'popup-log bogus')


class NotForThisHook(Base):
    def test_a_subagent_call_writes_nothing(self):
        qs = [q(Q1, 'A', 'B')]
        self.assertSilent(self.pre(qs, agent_id='agent-1'))
        self.assertSilent(self.post(qs, {Q1: 'A'}, agent_id='agent-1'))
        self.assertEqual(log_lines(self.T), [])

    def test_no_active_task_writes_nothing(self):
        (self.L / '.my-agent' / '.active').unlink()
        qs = [q(Q1, 'A', 'B')]
        self.assertSilent(self.pre(qs))
        self.assertSilent(self.post(qs, {Q1: 'A'}))
        self.assertEqual(log_lines(self.T), [])

    def test_another_session_writes_nothing(self):
        qs = [q(Q1, 'A', 'B')]
        self.assertSilent(self.pre(qs, session='s-other'))
        self.assertSilent(self.post(qs, {Q1: 'A'}, session='s-other'))
        self.assertEqual(log_lines(self.T), [])

    def test_codex_and_antigravity_write_nothing(self):
        qs = [q(Q1, 'A', 'B')]
        hosts = [{'MA_HOST': 'codex', 'CLAUDECODE': ''}, {'MA_HOST': 'antigravity', 'CLAUDECODE': ''}]
        for env in hosts:
            for mode, p in (('pre', self.payload('PreToolUse', qs)), ('post', self.payload('PostToolUse', qs, {Q1: 'A'}))):
                with self.subTest(env=env['MA_HOST'], mode=mode):
                    self.assertSilent(self.run_popup(mode, p, env=env))
        self.assertEqual(log_lines(self.T), [])

    def test_another_tool_or_a_permission_request_writes_nothing(self):
        qs = [q(Q1, 'A', 'B')]
        for mode, event in (('pre', 'PreToolUse'), ('post', 'PostToolUse')):
            p = self.payload(event, qs, {Q1: 'A'} if mode == 'post' else None, tool_name='Bash')
            self.assertSilent(self.run_popup(mode, p))
        p = self.payload('PermissionRequest', qs)
        for mode in ('pre', 'post'):
            r = self.run_popup(mode, dict(p, tool_name='Bash', tool_input={'command': 'ls'}))
            self.assertSilent(r)
        self.assertEqual(log_lines(self.T), [])

    def test_permission_log_g2_lines_are_unchanged(self):
        base = {'tool_name': 'Bash', 'tool_input': {'command': 'ls'}, 'session_id': SID, 'tool_use_id': 'toolu_g2'}
        before = []
        for mode, event in (('ask', 'PermissionRequest'), ('answer', 'PostToolUse')):
            run_hook('permission-log.py', mode, dict(base, hook_event_name=event), self.L, env=self.env)
            before.append(len(log_lines(self.T)))
        self.assertTrue(all(f['gate'] == 'G2' for _, f in self.popup_lines()))
        # popup-log does not touch the G2 lines
        for mode in ('pre', 'post'):
            self.assertSilent(self.run_popup(mode, dict(base, hook_event_name='PermissionRequest')))
        self.assertEqual(len(log_lines(self.T)), before[-1])


class Registered(unittest.TestCase):
    def test_both_commands_are_registered_on_ask_user_question(self):
        data = json.loads((L4 / 'hooks' / 'hooks.json').read_text(encoding='utf-8'))
        for event, mode in (('PreToolUse', 'pre'), ('PostToolUse', 'post')):
            cmds = [h for g in data['hooks'][event] if g.get('matcher') == 'AskUserQuestion' for h in g['hooks']
                    if h['command'].endswith(f'popup-log.py {mode}')]
            self.assertEqual(len(cmds), 1, event)
            self.assertEqual(cmds[0]['timeout'], 10)
            self.assertNotIn('onFailure', cmds[0])


if __name__ == '__main__':
    unittest.main()
