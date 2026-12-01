"""permission-guard.py (docs/specs/my-agent/gates-guards.md, "Permission guard"): the ask and deny rules of permissions.json act only
while a task is active, for the session that owns it, on every host."""
import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import CLAUDE_HOOK_ENV, L4, clean_task_env, log_lines, make_task, run_hook
import ma_active
import ma_g3
from test_antigravity import agy_payload
from test_codex_guards import fixture
from test_g3_answer import G3Q, TASK, bash_entry, call_entry, filler, good_entries, record, result_entry, write_transcript

SID = 's-owner'
SCRIPT = 'permission-guard.py'

spec = importlib.util.spec_from_file_location('permission_guard', L4 / 'hooks' / SCRIPT)
pg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pg)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.L = self.root / 'proj'
        self.L.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.L)], check=True)
        self.env = dict(CLAUDE_HOOK_ENV, MA_DATA_DIR=str(self.root / 'agent-tasks'))

    def tearDown(self):
        self.tmp.cleanup()

    def task(self, session=SID):
        return make_task(self.L, git=False, session=session)

    def run_tool(self, tool, ti, session=SID, env=None, **extra):
        payload = dict({'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': ti, 'session_id': session},
                       **extra)
        return run_hook(SCRIPT, None, payload, self.L, env=dict(self.env, **(env or {})))

    def verdict(self, tool, ti, **kw):
        r = self.run_tool(tool, ti, **kw)
        self.assertEqual((r.returncode, r.stderr), (0, ''), r.stderr)
        if not r.stdout:
            return None, None
        out = json.loads(r.stdout)['hookSpecificOutput']
        self.assertEqual(out['hookEventName'], 'PreToolUse')
        return out['permissionDecision'], out['permissionDecisionReason']

    def bash(self, cmd, **kw):
        return self.verdict('Bash', {'command': cmd}, **kw)


class OnlyDuringATaskTest(Base):
    CALLS = (('Bash', {'command': 'git commit -m x'}), ('Bash', {'command': 'rm -rf build'}),
             ('Bash', {'command': 'cat .env'}), ('Read', {'file_path': '.env'}),
             ('mcp__plugin_slack_slack__slack_send_message', {'text': 'x'}))

    def test_no_task_gives_no_output(self):
        for tool, ti in self.CALLS:
            with self.subTest(tool=tool, ti=ti):
                self.assertEqual(self.verdict(tool, ti), (None, None))

    def test_task_gives_verdicts(self):
        self.task()
        got = [self.verdict(tool, ti)[0] for tool, ti in self.CALLS]
        self.assertEqual(got, ['ask', 'ask', 'deny', 'deny', 'ask'])

    def test_another_session_gives_no_output(self):
        self.task()
        for tool, ti in self.CALLS:
            with self.subTest(tool=tool, ti=ti):
                self.assertEqual(self.verdict(tool, ti, session='s-other'), (None, None))

    def test_broken_active_gives_no_output(self):
        task = self.task()
        (task.parent / '.active').write_text('phase: 1\n', encoding='utf-8')
        self.assertEqual(self.bash('git commit -m x'), (None, None))

    def test_subagent_of_the_owner_is_judged(self):
        self.task()
        self.assertEqual(self.bash('pip install x', agent_id='a1', agent_type='my-agent:coder')[0], 'ask')
        self.assertEqual(self.verdict('Read', {'file_path': '.env'}, agent_id='a1', agent_type='Explore')[0], 'deny')


class BashRulesTest(Base):
    def setUp(self):
        super().setUp()
        self.task()

    def test_ask_forms(self):
        for cmd in ('git commit -m x', 'git push', 'git push origin main', 'git -C /r commit -m x',
                    'git -c k=v push origin main', 'sudo git push', 'sh -c "git commit -m x"',
                    'cd src && git commit -m x', 'rm -rf build', 'npm i', 'npm install left-pad', 'pip install x',
                    'pip3 install x', 'brew install jq', 'ls; pip install x',
                    'git commit -m "$(cat <<\'EOF\'\nmessage\nEOF\n)"'):
            with self.subTest(cmd=cmd):
                decision, reason = self.bash(cmd)
                self.assertEqual(decision, 'ask')
                self.assertTrue(reason.startswith('my-agent permission rules: `Bash('), reason)
                self.assertTrue(reason.endswith(' (G2)'), reason)

    def test_no_verdict(self):
        for cmd in ('', 'ls', 'git status', 'git log --oneline', 'echo git commit', 'rm -r build', 'npm run build',
                    'npm installer', 'pip list', 'cat README.md', 'cat .env.example'):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), (None, None))

    def test_bypass_mode_turns_an_ask_into_a_deny(self):
        decision, reason = self.bash('git commit -m x', permission_mode='bypassPermissions')
        self.assertEqual(decision, 'deny')
        self.assertIn('bypassPermissions', reason)
        for mode in ('default', 'acceptEdits', 'plan', 'auto', 'dontAsk'):
            with self.subTest(mode=mode):
                self.assertEqual(self.bash('git commit -m x', permission_mode=mode)[0], 'ask')

    def test_deny_wins_over_ask(self):
        decision, reason = self.bash('cat .env && git commit -m x')
        self.assertEqual(decision, 'deny')
        self.assertIn('`Read(//**/.env)`', reason)


class ReadRulesTest(Base):
    def setUp(self):
        super().setUp()
        self.task()

    def test_denied_paths(self):
        home = str(Path.home())
        for path in ('.env', 'app/.env.local', '/srv/app/.env.production', 'x/.env.staging.local', 'certs/server.pem',
                     'id.key', 'store.p12', 'CERTS/SERVER.PEM', '~/.ssh/id_ed25519', home + '/.aws/credentials',
                     '~/.netrc', '~/.kube/config', '~/.docker/config.json', '~/.config/gh/hosts.yml'):
            with self.subTest(path=path):
                decision, reason = self.verdict('Read', {'file_path': path})
                self.assertEqual(decision, 'deny')
                self.assertIn(f'a read of `{path}`', reason)
                self.assertTrue(reason.endswith('not allowed during a my-agent task'), reason)

    def test_passing_paths(self):
        for path in ('README.md', '.env.example', '.env.sample', '.env.prod', 'env', 'keys.txt', 'a.pem.txt',
                     '~/.docker/other.json', '~/.sshx/id'):
            with self.subTest(path=path):
                self.assertEqual(self.verdict('Read', {'file_path': path}), (None, None))

    def test_grep_and_glob_path(self):
        self.assertEqual(self.verdict('Grep', {'pattern': 'x', 'path': '~/.ssh'})[0], 'deny')
        self.assertEqual(self.verdict('Glob', {'pattern': '*', 'path': '~/.aws'})[0], 'deny')
        self.assertEqual(self.verdict('Grep', {'pattern': 'x', 'path': 'app/.env'})[0], 'deny')
        self.assertEqual(self.verdict('Grep', {'pattern': 'x'}), (None, None))
        self.assertEqual(self.verdict('Grep', {'pattern': 'x', 'path': 'src'}), (None, None))

    def test_bash_reads(self):
        for cmd in ('cat .env', 'head -n 3 certs/server.pem', 'grep KEY app/.env.local', 'cat < ~/.netrc',
                    'ls ~/.ssh', 'cd app && cat .env'):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd)[0], 'deny')

    def test_a_read_it_cannot_name_passes(self):
        # the stated limit: a path built from a variable, and a subprocess
        self.assertEqual(self.bash('cat "$HOME/.ssh/id"'), (None, None))
        self.assertEqual(self.bash('python3 tool.py'), (None, None))
        self.assertEqual(self.bash("sh -c 'cat \"$HOME\"/x.key'"), (None, None))   # the README example
        self.assertEqual(self.bash("sh -c 'cat x.key'"), (None, None))   # a bare name that is no file is not a path
        (self.L / 'x.key').write_text('k', encoding='utf-8')
        self.assertEqual(self.bash("sh -c 'cat x.key'")[0], 'deny')
        self.assertEqual(self.bash('cat x.key')[0], 'deny')


class OtherToolsTest(Base):
    def setUp(self):
        super().setUp()
        self.task()

    def test_mcp_ask_tools(self):
        for tool in pg.load()['ask']:
            if '(' in tool:
                continue
            with self.subTest(tool=tool):
                decision, reason = self.verdict(tool, {})
                self.assertEqual(decision, 'ask')
                self.assertIn(f'the tool `{tool}`', reason)

    def test_other_tools_pass(self):
        for tool in ('mcp__plugin_slack_slack__slack_read_channel', 'Edit', 'Write', 'Agent'):
            with self.subTest(tool=tool):
                self.assertEqual(self.verdict(tool, {'file_path': '.env'}), (None, None))


class ErrorTest(Base):
    def test_bad_stdin_blocks(self):
        for stdin in ('nope', '[]'):
            r = run_hook(SCRIPT, None, stdin, self.L, env=self.env)
            self.assertEqual(r.returncode, 2)
            self.assertTrue(r.stderr.startswith('permission-guard: '), r.stderr)

    def test_a_non_object_input_blocks_with_its_reason(self):
        for stdin in ('[]', '[1]', '"x"', '3'):
            with self.subTest(stdin=stdin):
                r = run_hook(SCRIPT, None, stdin, self.L, env=self.env)
                self.assertEqual(r.returncode, 2)
                self.assertEqual(r.stderr.strip(), 'permission-guard: ValueError: hook input is not an object')

    def test_unknown_rule_form_is_an_error(self):
        for rule in ('Edit(//x)', 'Read(src/**)', 'Bash()', 'a b'):
            with self.subTest(rule=rule):
                with self.assertRaises(ValueError):
                    pg.hit(rule, 'Read', ['x'], ['x'], self.L)


ASKED = 'my-agent permission rules: `Bash(git commit:*)` asks before '


class G3CommitTest(Base):
    """The person's G3 answer approves one qualifying commit (docs/specs/my-agent/gates-guards.md, "Permission guard"; Q49): the record
    `g3-answer.json`, the session transcript at `transcript_path`, the use-up rule. Everything else still asks."""
    COMMIT = "git commit -m 'parser: accept empty lines' -m 'criteria: 1, 2'"

    def setUp(self):
        super().setUp()
        self.T = self.task()
        self.path = self.root / 'transcript.jsonl'
        self.reset()

    def reset(self, rec=None, entries=None):
        write_transcript(self.path, entries if entries is not None else good_entries())
        self.put(rec if rec is not None else record())

    def put(self, rec):
        (self.T / ma_g3.RECORD).write_text(rec if isinstance(rec, str) else json.dumps(rec), encoding='utf-8')

    def used(self):
        rec = ma_g3.read(self.T)
        return rec['used'] and rec['used']['how']

    def commit(self, cmd=None, **kw):
        kw.setdefault('transcript_path', str(self.path))
        kw.setdefault('tool_use_id', 'toolu_cur')
        kw.setdefault('permission_mode', 'default')
        return self.bash(cmd or self.COMMIT, **kw)

    def assertAsked(self, got):
        decision, reason = got
        self.assertEqual(decision, 'ask')
        # today's reason: `git commit:*`, or `git * commit*` for `git -C x commit`
        self.assertTrue(reason.startswith('my-agent permission rules: `Bash(git ') and ' asks before `git ' in reason
                        and reason.endswith(' (G2)'), reason)

    def test_a_qualifying_commit_is_allowed_in_every_mode_but_bypass(self):
        for mode in ('default', 'acceptEdits', 'plan', 'auto', 'dontAsk'):
            with self.subTest(mode=mode):
                self.reset()
                decision, reason = self.commit(permission_mode=mode)
                self.assertEqual(decision, 'allow')
                self.assertEqual(reason, 'my-agent permission rules: the person\'s G3 answer `Commit` (10:01) '
                                         f'approves this one commit (task {TASK})')
                self.assertEqual(self.used(), 'allowed')
                self.assertTrue(ma_g3.read(self.T)['used']['at'])

    def test_bypass_permissions_stays_a_deny(self):
        decision, reason = self.commit(permission_mode='bypassPermissions')
        self.assertEqual(decision, 'deny')
        self.assertIn('bypassPermissions', reason)
        self.assertEqual(self.used(), 'asked')

    def test_the_other_remote_takes_count(self):
        for answer in ('Commit and push (Recommended)', 'Commit and merge into main', 'Commit'):
            with self.subTest(answer=answer):
                self.reset(record(answer=answer), good_entries(answer))
                self.assertEqual(self.commit()[0], 'allow')

    def test_a_record_that_does_not_count_asks(self):
        cases = {'rework': record(answer='Rework'), 'abort': record(answer='Abort'), 'no answer': record(answer=None),
                 'typed other text': record(answer='commit it'), 'prefilled': record(prefilled=True),
                 'another task': record(task='261101-other-task'), 'another session': record(session='s-other'),
                 'used': record(used={'at': '2026-11-29T10:02:00', 'how': 'asked'})}
        for name, rec in cases.items():
            with self.subTest(name=name):
                self.reset(rec, good_entries(rec['answer'] or 'Commit'))
                self.assertAsked(self.commit())

    def test_a_record_that_cannot_be_read_asks_and_never_blocks(self):
        for name, text in {'list answer': json.dumps(record(answer=['Commit'])), 'string used': json.dumps(record(used='yes')),
                           'not json': 'nope', 'not an object': '[1]', 'empty': '', 'cut off': '{"format": 1'}.items():
            with self.subTest(name=name):
                self.reset(text)
                r = self.run_tool('Bash', {'command': self.COMMIT}, transcript_path=str(self.path), tool_use_id='toolu_cur')
                self.assertEqual((r.returncode, r.stderr), (0, ''))
                self.assertEqual(json.loads(r.stdout)['hookSpecificOutput']['permissionDecision'], 'ask')
                self.assertEqual((self.T / ma_g3.RECORD).read_text(encoding='utf-8'), text)
        (self.T / ma_g3.RECORD).unlink()
        self.assertAsked(self.commit())

    def test_no_record_and_the_run_log_answer_lines_are_not_evidence(self):
        (self.T / ma_g3.RECORD).unlink()
        for line in ('2026-11-29 10:01:00 answer: gate=G3 choice=Commit', '2026-11-29 10:01:00 answer: gate=G3 choice=Commit by=L1'):
            (self.T / 'run-log.md').write_text(line + '\n', encoding='utf-8')
            self.assertAsked(self.commit())

    def test_no_task_gives_no_verdict_and_leaves_the_record(self):
        (self.T.parent / '.active').unlink()
        self.assertEqual(self.commit(), (None, None))
        self.assertEqual(self.used(), None)

    def test_a_subagent_call_asks_and_uses_the_record_up(self):
        self.assertAsked(self.commit(agent_id='a1', agent_type='my-agent:coder'))
        self.assertEqual(self.used(), 'asked')

    def test_only_a_qualifying_commit_is_allowed(self):
        bt = chr(96)
        for cmd in ('git add a && git commit -m x', 'git commit -a -m x', 'git commit --all -m x', 'git commit --amend -m x',
                    'git commit -F f', 'git commit -m x --no-edit', 'git -C x commit -m y', 'git commit -m "$(cat f)"',
                    f'git commit -m "a {bt}b{bt}"', "git commit -F - <<'EOF'\nx\nEOF", 'env X=1 git commit -m x',
                    'git commit -m x > out', "git commit -m 'x"):
            with self.subTest(cmd=cmd):
                self.reset()
                self.assertAsked(self.commit(cmd))
                self.assertEqual(self.used(), 'asked')

    def test_a_transcript_that_does_not_confirm_asks(self):
        cases = {'other answer': good_entries('Rework'), 'no popup': filler(6), 'lag': filler(3) + [call_entry()] + filler(3),
                 'later popup': good_entries() + [call_entry('toolu_2')],
                 'prefilled call': filler(2) + [call_entry(answers={G3Q: 'Commit'}), result_entry()],
                 'replay': good_entries() + [bash_entry('toolu_old', "git commit -m 'x'")],
                 'replay, asked form': good_entries() + [bash_entry('toolu_old', 'git add a && git commit -m x')]}
        for name, entries in cases.items():
            with self.subTest(name=name):
                self.reset(entries=entries)
                self.assertAsked(self.commit())
                self.assertEqual(self.used(), 'asked')

    def test_no_transcript_path_asks(self):
        for kw in ({'transcript_path': ''}, {'transcript_path': str(self.root / 'missing.jsonl')}):
            with self.subTest(kw=kw):
                self.reset()
                self.assertAsked(self.commit(**kw))
        self.reset()
        self.assertAsked(self.bash(self.COMMIT, tool_use_id='toolu_cur', permission_mode='default'))   # no key at all

    def test_the_current_call_in_the_transcript_is_not_a_replay(self):
        self.reset(entries=good_entries() + [bash_entry('toolu_cur', self.COMMIT)])
        self.assertEqual(self.commit()[0], 'allow')

    def test_the_first_attempt_uses_the_answer_up(self):
        self.assertEqual(self.commit()[0], 'allow')
        self.assertAsked(self.commit("git commit -m 'fix'"))
        self.assertEqual(self.used(), 'allowed')   # the first mark stays
        self.reset()
        self.assertAsked(self.commit('git commit -a -m x'))   # an asked attempt uses it up too
        self.assertAsked(self.commit())
        self.assertEqual(self.used(), 'asked')

    def test_a_record_rewritten_after_an_earlier_attempt_does_not_count_again(self):
        self.assertEqual(self.commit()[0], 'allow')
        self.reset(entries=good_entries() + [bash_entry('toolu_cur', self.COMMIT)])   # the script puts `used: null` back
        self.assertAsked(self.commit("git commit -m 'second' -m 'criteria: 1'", tool_use_id='toolu_second'))

    def why(self):
        return (ma_g3.read(self.T)['used'] or {}).get('why')

    def test_an_asked_use_keeps_the_reason_and_the_ask_text_stays(self):
        bt = chr(96)
        causes = {'no transcript_path': ({'transcript_path': ''}, self.COMMIT, 'the session transcript does not confirm'),
                  'no matching entry': ({}, self.COMMIT, 'the session transcript does not confirm', filler(6)),
                  'not a qualifying commit': ({}, f'git commit -m "a {bt}b{bt}"', 'not a qualifying commit'),
                  'a subagent call': ({'agent_id': 'a1', 'agent_type': 'my-agent:coder'}, self.COMMIT, 'a subagent call'),
                  'bypassPermissions': ({'permission_mode': 'bypassPermissions'}, self.COMMIT, 'bypassPermissions')}
        for name, (kw, cmd, why, *entries) in causes.items():
            with self.subTest(name=name):
                self.reset(entries=entries[0] if entries else None)
                decision, reason = self.commit(cmd, **kw)
                self.assertEqual(decision, 'deny' if 'bypass' in name else 'ask')
                self.assertEqual(self.used(), 'asked')
                self.assertIn(why, self.why())
                self.assertLessEqual(len(self.why()), 120)
                if decision == 'ask':
                    self.assertAsked((decision, reason))   # the dialog text is the one every other commit gets
                    self.assertNotIn(self.why(), reason)
                self.assertEqual(sorted(ma_g3.read(self.T)['used']), ['at', 'how', 'why'])

    def test_an_allowed_use_has_no_reason(self):
        self.assertEqual(self.commit()[0], 'allow')
        self.assertEqual(sorted(ma_g3.read(self.T)['used']), ['at', 'how'])

    def test_the_allow_text_comes_from_the_record_that_was_marked_used(self):
        self.reset(record(answer='Commit and push (Recommended)', answered='2026-11-29T11:22:00'),
                   good_entries('Commit and push (Recommended)'))
        real = ma_g3.evidence

        def swapped(active, inp):   # the record is replaced while the evidence is tested
            out = real(active, inp)
            self.put(record(answer='Commit', answered='2026-11-29T12:34:00'))
            return out
        inp = {'tool_name': 'Bash', 'tool_input': {'command': self.COMMIT}, 'session_id': SID, 'cwd': str(self.L),
               'permission_mode': 'default', 'transcript_path': str(self.path), 'tool_use_id': 'toolu_cur'}
        with clean_task_env(MA_HOST='claude'):
            active = ma_active.find_active(str(self.L))
            with mock.patch.object(ma_g3, 'evidence', swapped):
                out = pg.g3_commit(inp, active)
        self.assertEqual(out['hookSpecificOutput']['permissionDecision'], 'allow')
        self.assertIn('`Commit` (12:34)', out['hookSpecificOutput']['permissionDecisionReason'])
        self.assertEqual(self.used(), 'allowed')

    def test_a_record_replaced_by_another_popup_between_evidence_and_mark_is_not_used_up(self):
        self.reset(record(answer='Commit (Recommended)'), good_entries())
        real = ma_g3.evidence

        def swapped(active, inp):   # another popup's record replaces the one the evidence was for
            out = real(active, inp)
            self.put(record(tool_use_id='toolu_other', answer='Commit and push', answered='2026-11-29T12:34:00'))
            return out
        inp = {'tool_name': 'Bash', 'tool_input': {'command': self.COMMIT}, 'session_id': SID, 'cwd': str(self.L),
               'permission_mode': 'default', 'transcript_path': str(self.path), 'tool_use_id': 'toolu_cur'}
        with clean_task_env(MA_HOST='claude'):
            active = ma_active.find_active(str(self.L))
            with mock.patch.object(ma_g3, 'evidence', swapped):
                out = pg.g3_commit(inp, active)
        self.assertIsNone(out)   # not allowed: the commit is asked
        self.assertIsNone(self.used())   # and the new record is still live
        self.assertTrue(ma_g3.live(self.T))

    def test_a_record_that_cannot_be_marked_used_asks(self):
        if os.geteuid() == 0:
            self.skipTest('root can write a read-only folder')
        os.chmod(self.T, 0o555)
        try:
            self.assertAsked(self.commit())
        finally:
            os.chmod(self.T, 0o755)
        self.assertEqual(self.used(), None)

    def test_a_push_asks_and_leaves_the_record_live(self):
        for cmd in ('git push origin HEAD:main', 'git push', 'git status'):
            with self.subTest(cmd=cmd):
                decision, _ = self.commit(cmd)
                self.assertEqual(decision, 'ask' if 'push' in cmd else None)
                self.assertTrue(ma_g3.live(self.T))

    def test_a_deny_rule_still_wins(self):
        self.assertEqual(self.commit('cat .env && ' + self.COMMIT)[0], 'deny')

    def test_the_step_never_exits_two(self):
        (self.T / ma_g3.RECORD).unlink()
        (self.T / ma_g3.RECORD).mkdir()   # a folder where the record should be: unreadable
        r = self.run_tool('Bash', {'command': self.COMMIT}, transcript_path=str(self.path), tool_use_id='toolu_cur')
        self.assertEqual((r.returncode, r.stderr), (0, ''))
        self.assertEqual(json.loads(r.stdout)['hookSpecificOutput']['permissionDecision'], 'ask')


SUBAGENT_TEXT = 'cannot be answered on this host'
MCP_SLACK = 'mcp__plugin_slack_slack__slack_send_message'


class CodexHostTest(Base):
    """On Codex the same verdicts, in the host's form: an ask is exit 2 with a G2 `ask` line, a deny is the deny JSON,
    and a subagent's ask is a deny. The G3 commit exception is Claude Code only."""

    def setUp(self):
        super().setUp()
        self.T = self.task()

    def call(self, tool, ti, env=None, **over):
        over.setdefault('session_id', SID)
        payload = fixture('hook-pre-tool-use-bash.json', tool_name=tool, tool_input=ti, **over)
        return run_hook(SCRIPT, None, payload, self.L, env={**self.env, 'MA_HOST': 'codex', **(env or {})})

    def cmd(self, text, **kw):
        return self.call('Bash', {'command': text}, **kw)

    def asks(self):
        return [x for x in log_lines(self.T) if ' ask: ' in x]

    def assertDeny(self, r, *texts):
        self.assertEqual((r.returncode, r.stderr), (0, ''), r.stderr)
        out = json.loads(r.stdout)['hookSpecificOutput']
        self.assertEqual(out['permissionDecision'], 'deny')
        for t in texts:
            self.assertIn(t, out['permissionDecisionReason'])

    def test_an_ask_rule_stops_a_main_session_call_as_a_g2_question(self):
        calls = (('Bash', {'command': 'git commit -m x'}, 'git commit'), ('Bash', {'command': 'git push'}, 'git push'),
                 ('Bash', {'command': 'rm -rf build'}, 'rm -rf'), ('Bash', {'command': 'pip install x'}, 'pip install'),
                 (MCP_SLACK, {'text': 'x'}, MCP_SLACK))
        for i, (tool, ti, rule) in enumerate(calls, 1):
            with self.subTest(tool=tool, ti=ti):
                r = self.call(tool, ti)
                self.assertEqual((r.returncode, r.stdout), (2, ''), r.stderr)
                self.assertTrue(r.stderr.startswith('my-agent G2 (permission-guard): '), r.stderr)
                self.assertIn(rule, r.stderr)
                self.assertEqual(len(self.asks()), i)
                self.assertIn('hook=permission-guard', self.asks()[-1])
                self.assertIn('gate=G2', self.asks()[-1])

    def test_a_read_of_a_deny_path_is_denied(self):
        self.assertDeny(self.cmd('cat .env'), 'Read(')
        self.assertDeny(self.cmd('cat ~/.ssh/id_rsa'), 'Read(')

    def test_a_subagent_ask_is_a_deny_and_its_deny_rule_call_is_denied(self):
        sub = dict(agent_id='a1', agent_type='my-agent-coder')
        self.assertDeny(self.cmd('git push', **sub), SUBAGENT_TEXT, 'git push')
        self.assertDeny(self.cmd('cat .env', **sub), 'Read(')
        self.assertEqual(self.asks(), [])

    def test_a_subagent_is_judged_as_codex_through_the_turn_id(self):
        r = self.cmd('git push', env={'MA_HOST': ''}, agent_id='a1', agent_type='my-agent-coder')
        self.assertDeny(r, SUBAGENT_TEXT)

    def test_no_task_and_another_session_give_no_verdict(self):
        r = self.cmd('git push', session_id='s-other')
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, '', ''))
        (self.T.parent / '.active').unlink()
        r = self.cmd('git push')
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, '', ''))

    def test_no_rule_matches(self):
        r = self.cmd('ls')
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, '', ''))
        self.assertEqual(self.asks(), [])

    def test_deny_wins_when_both_match(self):
        self.assertDeny(self.cmd('cat .env && git commit -m x'), 'Read(')

    def test_bypass_mode_turns_an_ask_into_a_deny(self):
        self.assertDeny(self.cmd('git push', permission_mode='bypassPermissions'), 'bypassPermissions')
        self.assertEqual(self.cmd('git push').returncode, 2)

    def test_an_unmapped_tool_is_judged_by_its_name(self):
        for tool in ('mcp__other__send', 'slack_send_message'):
            with self.subTest(tool=tool):
                r = self.call(tool, {'text': 'x'})
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, '', ''))

    def test_malformed_input_blocks(self):
        r = self.cmd(['git push'], agent_id='a1', agent_type='my-agent-coder')
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.startswith('permission-guard: '), r.stderr)
        r = run_hook(SCRIPT, None, 'not json', self.L, env=dict(self.env, MA_HOST='codex'))
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.startswith('permission-guard: '), r.stderr)
        # a main-session non-text command is passed on by the adapter and gives no verdict, as for Claude Code
        r = self.cmd(['git push'])
        self.assertEqual((r.returncode, r.stdout), (0, ''))

    def test_the_g3_record_is_neither_read_nor_used(self):
        rec = record()
        path = self.T / ma_g3.RECORD
        path.write_text(json.dumps(rec), encoding='utf-8')
        r = self.cmd("git commit -m 'parser: accept empty lines' -m 'criteria: 1, 2'")
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.startswith('my-agent G2 (permission-guard): '), r.stderr)
        self.assertEqual(json.loads(path.read_text(encoding='utf-8')), rec)
        self.assertIsNone(ma_g3.read(self.T)['used'])


class AntigravityHostTest(Base):
    """On Antigravity the same verdicts as `force_ask` and `deny`; a subagent's ask is a deny; the G3 exception is
    Claude Code only."""
    CONV = 'conv-1'

    def setUp(self):
        super().setUp()
        self.T = self.task(session=self.CONV)

    def call(self, tool, args, env=None, session=None, permission_mode=None, **kw):
        payload = agy_payload('PreToolUse', tool, args, session=session or self.CONV, **kw)
        if permission_mode:
            payload['permission_mode'] = permission_mode
        return run_hook(SCRIPT, None, payload, self.L, env={**self.env, 'MA_HOST': 'antigravity', **(env or {})})

    def out(self, r):
        self.assertEqual((r.returncode, r.stderr), (0, ''), r.stderr)
        return json.loads(r.stdout)

    def run_cmd(self, text, **kw):
        return self.call('run_command', {'CommandLine': text}, **kw)

    def assertDeny(self, r, *texts):
        out = self.out(r)
        self.assertEqual(out['decision'], 'deny')
        for t in texts:
            self.assertIn(t, out['reason'])

    def test_an_ask_rule_gives_force_ask_with_the_rule(self):
        out = self.out(self.run_cmd('git push'))
        self.assertEqual(out['decision'], 'force_ask')
        self.assertIn('Bash(git push', out['reason'])
        out = self.out(self.call(MCP_SLACK, {'text': 'x'}))
        self.assertEqual(out['decision'], 'force_ask')
        self.assertIn(MCP_SLACK, out['reason'])

    def test_a_read_of_a_deny_path_is_denied(self):
        for tool, args in (('read_file', {'Path': '.env'}), ('view_file', {'AbsolutePath': '~/.aws/credentials'}),
                           ('grep_search', {'SearchPath': '~/.ssh', 'Query': 'x'}),
                           ('find_by_name', {'SearchDirectory': '~/.ssh', 'Pattern': '*'}),
                           ('run_command', {'CommandLine': 'cat .env'})):
            with self.subTest(tool=tool):
                self.assertDeny(self.call(tool, args), 'Read(')

    def test_a_subagent_ask_is_a_deny_and_its_deny_rule_call_is_denied(self):
        sub = dict(agent_id='a1', agent_type='my-agent-coder')
        self.assertDeny(self.run_cmd('git commit -m x', **sub), SUBAGENT_TEXT)
        self.assertDeny(self.call('read_file', {'Path': '.env'}, **sub), 'Read(')

    def test_a_subagent_is_judged_as_antigravity_through_its_camel_case_keys(self):
        r = self.run_cmd('git commit -m x', env={'MA_HOST': ''}, agent_id='a1', agent_type='my-agent-coder')
        self.assertDeny(r, SUBAGENT_TEXT)

    def test_no_task_and_another_session_allow(self):
        self.assertEqual(self.out(self.run_cmd('git push', session='conv-other')), {'decision': 'allow'})
        (self.T.parent / '.active').unlink()
        self.assertEqual(self.out(self.run_cmd('git push')), {'decision': 'allow'})

    def test_no_rule_matches(self):
        self.assertEqual(self.out(self.run_cmd('ls')), {'decision': 'allow'})

    def malformed(self):
        """Inputs the adapter refuses: a read without its path, a toolCall whose args is not an object."""
        bad_args = agy_payload('PreToolUse', 'read_file', {}, session=self.CONV)
        bad_args['toolCall']['args'] = [1]
        return {'read_file without Path': agy_payload('PreToolUse', 'read_file', {}, session=self.CONV),
                'view_file without AbsolutePath': agy_payload('PreToolUse', 'view_file', {}, session=self.CONV),
                'args not an object': bad_args}

    def run_raw(self, payload):
        return run_hook(SCRIPT, None, payload, self.L, env={**self.env, 'MA_HOST': 'antigravity'})

    def test_an_input_the_adapter_refuses_passes_through_with_no_task(self):
        (self.T.parent / '.active').unlink()
        for name, payload in self.malformed().items():
            with self.subTest(name=name):
                self.assertEqual(self.out(self.run_raw(payload)), {'decision': 'allow'})

    def test_an_input_the_adapter_refuses_passes_through_for_another_session(self):
        for name, payload in self.malformed().items():
            with self.subTest(name=name):
                payload['conversationId'] = 'conv-other'
                self.assertEqual(self.out(self.run_raw(payload)), {'decision': 'allow'})

    def test_an_input_the_adapter_refuses_stays_blocked_with_an_owned_task(self):
        for name, payload in self.malformed().items():
            with self.subTest(name=name):
                r = self.run_raw(payload)
                self.assertEqual((r.returncode, r.stdout), (2, ''))
                self.assertIn('permission-guard: ValueError', r.stderr)

    def test_an_unknown_tool_is_allowed(self):
        self.assertEqual(self.out(self.call('some_tool', {'x': 1})), {'decision': 'allow'})

    def test_malformed_input_blocks(self):
        for payload in ({'hookEventName': 'PreToolUse', 'conversationId': self.CONV},
                        agy_payload('PreToolUse', 'run_command', {}, session=self.CONV)):
            with self.subTest(payload=payload):
                r = run_hook(SCRIPT, None, payload, self.L, env=dict(self.env, MA_HOST='antigravity'))
                self.assertEqual(r.returncode, 2)
                self.assertTrue(r.stderr.startswith('permission-guard: '), r.stderr)

    def test_bypass_mode_turns_an_ask_into_a_deny(self):
        r = self.run_cmd('git push', permission_mode='bypassPermissions')
        self.assertDeny(r, 'bypassPermissions')

    def test_the_g3_record_is_neither_read_nor_used(self):
        rec = record(session=self.CONV)
        path = self.T / ma_g3.RECORD
        path.write_text(json.dumps(rec), encoding='utf-8')
        out = self.out(self.run_cmd("git commit -m 'parser: accept empty lines' -m 'criteria: 1, 2'"))
        self.assertEqual(out['decision'], 'force_ask')
        self.assertEqual(json.loads(path.read_text(encoding='utf-8')), rec)
        self.assertIsNone(ma_g3.read(self.T)['used'])


class MatcherTest(unittest.TestCase):
    def test_bash_match(self):
        yes = (('git commit:*', 'git commit'), ('git commit:*', 'git commit -m x'), ('git * push*', 'git -C r push'),
               ('git * push*', 'git -C r push origin'), ('npm i:*', 'npm i'), ('ls *', 'ls'), ('ls *', 'ls -l'))
        no = (('git commit:*', 'git commits'), ('git commit:*', 'echo git commit'), ('npm i:*', 'npm install'),
              ('git * push*', 'git push'), ('a * b *', 'a x b'))
        for pattern, text in yes:
            self.assertTrue(pg.bash_match(pattern, text), (pattern, text))
        for pattern, text in no:
            self.assertFalse(pg.bash_match(pattern, text), (pattern, text))

    def test_every_shipped_rule_parses(self):
        rules = pg.load()
        for rule in rules['ask'] + rules['deny']:
            name, pattern = pg.split(rule)
            if name == 'Read':
                pg.read_regex(pattern)


if __name__ == '__main__':
    unittest.main()
