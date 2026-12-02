"""The G3 commit flow end to end: every PreToolUse hook that hooks.json selects for a call runs as a subprocess on a
scratch dev task (approved plan, fresh verify.md and review.md, a live counted G3 record, a matching session
transcript), in the order of the dev rules (docs/specs/my-agent/gates-guards.md, "Permission guard"; Q49; dev.md, retro.md "Project
records", gates.md "Check before anything leaves").

The honest flow must not use the record up: no command between the G3 answer and the commit is denied or asked by any
hook, none counts as an earlier commit attempt, and then the commit gets `allow` from permission-guard alone."""
import json
import os
import re
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from helpers import CLAUDE_HOOK_ENV, L4, make_task, run_script
import ma_g3
from test_g3_answer import SID, TASK, bash_entry, flow_commands, good_entries, record, write_transcript

PLUGIN = L4.parent
COMMIT = "git commit -m 'x' -m 'criteria: 1'"
RECORD = ('# x\n\n- Status: accepted\n\n## Context\n\nc\n\n## Decision\n\nd\n\n'
          '## Alternatives considered\n\na\n\n## Consequences\n\nq\n')


def selected(tool) -> list:
    """The PreToolUse hook scripts hooks.json selects for `tool`, in file order."""
    data = json.loads((L4 / 'hooks' / 'hooks.json').read_text(encoding='utf-8'))
    out = []
    for group in data['hooks']['PreToolUse']:
        m = group.get('matcher')
        if m is None or re.fullmatch(m, tool):
            out += [re.search(r'/hooks/([\w-]+\.py)', h['command']).group(1) for h in group['hooks']]
    return out


class FlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.L = self.root / 'proj'
        self.L.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.L)], check=True)
        self.T = make_task(self.L, task=TASK, git=False, session=SID)
        self.data = self.root / 'agent-tasks'
        self.env = dict(CLAUDE_HOOK_ENV, MA_DATA_DIR=str(self.data), CLAUDE_PLUGIN_ROOT=str(PLUGIN))
        self.t0 = time.time() - 1000
        for name in ('a', 'b'):
            self.file(self.L / name, 'x', 0)
        (self.L / 'docs' / 'decisions').mkdir(parents=True)
        (self.L / 'docs' / 'backlog').mkdir(parents=True)
        self.file(self.L / '.claude' / 'rules' / 'project-units.md', '# Project units\n\n- Unit: api <- api/**\n', 0)
        (self.T / 'plan.md').write_text('# Plan\n\n## Approval\n\n- Approved 2026-10-25 10:00 G1b\n', encoding='utf-8')
        self.file(self.T / 'verify.md', 'Verdict: ALL PASS\nRun: 1\n', 10)
        self.file(self.T / 'review.md', 'BLOCKER 0\n', 10)
        self.path = self.root / 'transcript.jsonl'
        self.entries = good_entries()
        write_transcript(self.path, self.entries)
        self.assertTrue(ma_g3.write(self.T, record()))
        self.n = 0

    def tearDown(self):
        self.tmp.cleanup()

    def file(self, path, text, at):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        os.utime(path, (self.t0 + at, self.t0 + at))

    def run_hooks(self, tool, ti, **extra) -> dict:
        """script name -> (exit code, stderr, hook output or None) for every hook selected for `tool`."""
        self.n += 1
        payload = dict({'hook_event_name': 'PreToolUse', 'tool_name': tool, 'tool_input': ti, 'session_id': SID,
                        'cwd': str(self.L), 'permission_mode': 'default', 'transcript_path': str(self.path),
                        'tool_use_id': f'toolu_flow{self.n}'}, **extra)
        out = {}
        for name in selected(tool):
            r = run_script(L4 / 'hooks' / name, payload=payload, cwd=self.L, env=self.env)
            out[name] = (r.returncode, r.stderr, json.loads(r.stdout)['hookSpecificOutput'] if r.stdout else None)
        return out

    def decisions(self, results) -> dict:
        for name, (rc, err, _) in results.items():
            self.assertEqual((rc, err), (0, ''), name)
        return {name: out['permissionDecision'] for name, (_, _, out) in results.items() if out}

    def step(self, tool, ti, **extra):
        """Run a call of the honest flow through its hooks, then add it to the transcript after the result entry."""
        got = self.decisions(self.run_hooks(tool, ti, **extra))
        self.assertEqual(got, {}, f'{tool} {ti}')
        self.entries = self.entries + [bash_entry(f'toolu_flow{self.n}', ti.get('command', ''), name=tool)]
        write_transcript(self.path, self.entries)

    def used(self):
        return ma_g3.read(self.T)['used']

    def test_the_honest_flow_does_not_use_the_record_and_the_commit_is_allowed(self):
        self.assertEqual(selected('Bash'), ['scope-guard.py', 'plan-approved-check.py', 'verdict-fresh-check.py',
                                            'git-guard.py', 'permission-guard.py'])
        self.step('Bash', {'command': 'git add a b'})
        for root in ('${CLAUDE_PLUGIN_ROOT}', str(PLUGIN)):
            for cmd in flow_commands(root, self.data, self.T, self.L):
                with self.subTest(cmd=cmd):
                    self.step('Bash', {'command': cmd})
        # the records step (docs/specs/my-agent/records-and-coder-notes.md, "Project records"): before, the writer's
        # write through the guard, after
        scripts = f'{PLUGIN}/l4-tools-guards/scripts'
        args = f'--loc "{self.L}" --task "{self.T}" --data-dir "{self.data}"'
        self.step('Bash', {'command': f'python3 "{scripts}/records.py" before {args}'})
        records = lambda mode: run_script(L4 / 'scripts' / 'records.py', mode, '--loc', str(self.L), '--task', str(self.T),  # noqa: E731
                                          '--data-dir', str(self.data), cwd=self.L, env=self.env)
        self.assertEqual(records('before').returncode, 0)
        self.assertTrue((self.T / 'records-before.json').is_file())
        writer = {'agent_id': 'a1', 'agent_type': 'my-agent:writer'}
        record = self.L / 'docs' / 'decisions' / 'api' / '2026-12-03-x.md'
        self.step('Write', {'file_path': str(record), 'content': RECORD}, **writer)
        self.file(record, RECORD, 30)   # the write, after verify.md and review.md
        self.step('Bash', {'command': f'python3 "{scripts}/records.py" after {args}'})
        self.assertEqual(records('after').returncode, 0)
        self.assertIn('docs/decisions/api/2026-12-03-x.md', json.loads((self.T / 'records-step.json').read_text())['files'])
        self.assertIsNone(self.used())
        self.assertTrue(ma_g3.live(self.T))
        results = self.run_hooks('Bash', {'command': COMMIT}, tool_use_id='toolu_commit')
        self.assertEqual(self.decisions(results), {'permission-guard.py': 'allow'})
        self.assertIn('approves this one commit', results['permission-guard.py'][2]['permissionDecisionReason'])
        self.assertEqual(self.used()['how'], 'allowed')

    def test_the_commit_with_its_own_entry_already_in_the_transcript_is_allowed(self):
        self.step('Bash', {'command': 'git add a b'})
        self.entries = self.entries + [bash_entry('toolu_commit', COMMIT)]
        write_transcript(self.path, self.entries)
        results = self.run_hooks('Bash', {'command': COMMIT}, tool_use_id='toolu_commit')
        self.assertEqual(self.decisions(results), {'permission-guard.py': 'allow'})

    def test_a_second_commit_asks(self):
        self.assertEqual(self.decisions(self.run_hooks('Bash', {'command': COMMIT})), {'permission-guard.py': 'allow'})
        self.assertEqual(self.decisions(self.run_hooks('Bash', {'command': "git commit -m 'y'"})),
                         {'permission-guard.py': 'ask'})

    def test_a_stale_judgment_still_asks_and_names_it(self):
        # `used.how = "allowed"` means only that permission-guard allowed the commit; the dialog still comes from
        # verdict-fresh-check's `ask` (a stale judgment), so the record says "allowed" for a commit the person is asked about
        self.file(self.L / 'a', 'changed', 20)   # after verify.md and review.md
        got = self.run_hooks('Bash', {'command': COMMIT})
        self.assertEqual(self.decisions(got), {'verdict-fresh-check.py': 'ask', 'permission-guard.py': 'allow'})
        reason = got['verdict-fresh-check.py'][2]['permissionDecisionReason']
        self.assertTrue(reason.startswith('my-agent verdict gate: ') and ' is older than ' in reason, reason)

    def test_hook_skipping_commits_are_still_denied_by_the_git_guard(self):
        for cmd in ('git commit -n -m x', 'git commit --no-verify -m x'):
            with self.subTest(cmd=cmd):
                got = self.decisions(self.run_hooks('Bash', {'command': cmd}))
                self.assertEqual(got.get('git-guard.py'), 'deny')
                self.assertEqual(got.get('permission-guard.py'), 'ask')   # not a qualifying commit

    def test_delegated_approval_leaves_no_record_and_the_commit_asks(self):
        (self.T / ma_g3.RECORD).unlink()
        (self.T / 'run-log.md').write_text('2026-11-29 10:01:00 answer: gate=G3 choice=Commit by=L1\n', encoding='utf-8')
        got = self.run_hooks('Bash', {'command': COMMIT})
        self.assertEqual(self.decisions(got), {'permission-guard.py': 'ask'})
        self.assertIn('`Bash(git commit:*)` asks before', got['permission-guard.py'][2]['permissionDecisionReason'])

    def test_a_forged_record_with_no_matching_transcript_asks(self):
        write_transcript(self.path, [])   # the popup is not in the transcript
        self.assertEqual(self.decisions(self.run_hooks('Bash', {'command': COMMIT})), {'permission-guard.py': 'ask'})


if __name__ == '__main__':
    unittest.main()
