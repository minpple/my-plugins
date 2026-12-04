"""hosts.md: the Claude Code -> Codex name table of the shared text."""
import re
import unittest

import helpers
import ma_host

HOSTS = helpers.REPO / 'l1-orchestration' / 'hosts.md'
SKILL = helpers.REPO / 'skills' / 'my-agent' / 'SKILL.md'
SHARED = (sorted((helpers.REPO / 'l1-orchestration' / 'phases').glob('*.md'))
          + sorted((helpers.REPO / 'l1-orchestration' / 'profiles').glob('*.md'))
          + sorted((helpers.REPO / 'l2-design-judge' / 'agents').glob('*.md'))
          + sorted((helpers.REPO / 'l3-workers' / 'agents').glob('*.md')))


def rows():
    out = {}
    for line in HOSTS.read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if line.startswith('|') and len(cells) == 3 and cells[0] not in ('Claude Code', '---'):
            out[cells[0]] = cells
    return out


class HostsTest(unittest.TestCase):
    def find(self, word):
        hit = [r for k, r in rows().items() if word in k]
        self.assertTrue(hit, f'no row for {word}')
        return hit[0]

    def test_codex_names_match_ma_host(self):
        self.assertIn(f'`{ma_host.SPAWN_TOOL}`', self.find('`Agent`')[1])
        self.assertIn(f'`{ma_host.FILE_TOOL}`', self.find('`Edit`')[1])
        role = self.find('subagent_type')
        self.assertEqual(role[1], f'`agent_type` `{ma_host.CODEX_PREFIX}<role>`')
        self.assertEqual(ma_host.claude_agent(ma_host.codex_agent('my-agent:coder')), 'my-agent:coder')

    POINTER = ('Codex: before the first question or command, read `l1-orchestration/hosts.md` in the plugin folder, '
               'two levels above the folder of this `SKILL.md`, and use the Codex names it gives.')

    def test_skill_pointer(self):
        text = SKILL.read_text(encoding='utf-8')
        self.assertIn('\n' + self.POINTER + '\n', text)
        self.assertEqual(text.count('l1-orchestration/hosts.md'), 1)
        self.assertLess(text.index(self.POINTER), text.index('## Core rules'))
        self.assertGreater(text.index(self.POINTER), text.index('# my-agent\n'))
        phase_files = text[text.index('### Phase files'):text.index('## Arguments')]
        self.assertNotIn('Codex', phase_files)

    def test_skill_has_one_codex_pointer(self):
        lines = [l for l in SKILL.read_text(encoding='utf-8').splitlines() if l.lstrip('- ').startswith('Codex')]
        self.assertEqual(lines, [self.POINTER])

    def test_no_codex_text_in_shared_files(self):
        self.assertTrue(SHARED)
        for path in SHARED:
            self.assertNotIn('codex', path.read_text(encoding='utf-8').lower(), str(path))

    def test_no_unit_copies_in_codex(self):
        """Criterion 3: Codex has no unit copies; coder units of one parallel group run one at a time."""
        row = self.find('.claude/worktrees')
        self.assertEqual(row[1], 'not used in Codex')
        for text in ('No coder worktree', '`worktree.py`', 'coder units of one parallel group run one at a time in the main tree'):
            self.assertIn(text, row[2])
        self.assertIn('not available', self.find('`isolation`')[1])

    def test_two_judges_start_together(self):
        """Criterion 8: the verifier and the reviewer start in one turn and overlap; the shared rule files name no host."""
        row = self.find('Verifier and reviewer started together')
        self.assertIn('`accept.md` 4A item 3', row[0])
        for text in ('both `collaborationspawn_agent` calls in one turn', 'start together in one turn and overlap'):
            self.assertIn(text, ' '.join(row))
        l1 = helpers.REPO / 'l1-orchestration'
        for path in (l1 / 'phases' / 'accept.md', l1 / 'phases' / 'build.md', l1 / 'profiles' / 'dev.md', l1 / 'profiles' / 'general.md'):
            text = path.read_text(encoding='utf-8').lower()
            for word in ('codex', 'antigravity', 'agy', 'collaborationspawn_agent', 'invoke_subagent'):
                self.assertNotRegex(text, rf'\b{word}\b', f'{path.name}: {word}')

    def test_no_fallback_wording(self):
        text = HOSTS.read_text(encoding='utf-8').lower()
        for word in ('fallback', 'workaround'):
            self.assertNotIn(word, text)

    def test_model_effort_and_identity_rows(self):
        row = self.find('`model`')
        self.assertEqual(row[1], '`model`, `reasoning_effort`')
        self.assertIn('`effort`', row[0])
        self.assertNotIn('not available', row[1])
        self.assertIn('`reasoning_effort`', self.find('`Agent`')[2])
        ident = self.find('Agent identity')
        self.assertIn('`agent_type`', ident[1])
        self.assertIn('`agent_id`', ident[1])

    def test_variable_rows_do_not_claim_expansion(self):
        for word in ('CLAUDE_PLUGIN_ROOT', 'user_config'):
            row = self.find(word)
            self.assertIn('literally, not expanded', ' '.join(row[1:]))

    def test_my_agent_row(self):
        row = self.find('`/my-agent`')
        self.assertEqual(row[1], 'the skill `my-agent:my-agent`')
        self.assertIn('Codex lists it from `skills/my-agent/SKILL.md`', row[2])
        self.assertNotIn('my-agent:monitor', row[2])

    def test_plugin_root_row_names_the_session_line(self):
        row = self.find('`${CLAUDE_PLUGIN_ROOT}`')
        self.assertEqual(row[1], 'the plugin folder of the session line')
        self.assertIn('`my-agent on Codex: plugin folder <path> \u2026`', row[2])
        self.assertIn('When that line is absent, the plugin folder is two levels above the folder of the skill\'s '
                      '`SKILL.md` (`<plugin folder>/skills/my-agent/SKILL.md`).', row[2])
        self.assertIn('Hooks get `CLAUDE_PLUGIN_ROOT` expanded.', row[2])

    def test_data_and_task_rows_name_the_session_line(self):
        row = self.find('`${user_config.data_dir}`')
        self.assertEqual(row[1], 'the data and task folders of the session line')
        self.assertIn('the data folder and task folder the session line names', row[2])
        self.assertIn('without that line, `data-dir.py` gives them', row[2])

    def test_no_skill_dir_row(self):
        self.assertNotIn('CLAUDE_SKILL_DIR', HOSTS.read_text(encoding='utf-8'))

    def test_role_row_names_the_installed_agent(self):
        row = self.find('`my-agent:<role>`')
        self.assertEqual(row[1], '`agent_type` `my-agent-<role>`')
        self.assertIn('unknown agent_type', row[2])
        self.assertIn('`agent_type` `my-agent-<role>`', row[1])
        self.assertIn('<codex home>/agents/', row[2])
        self.assertIn('next session', row[2])

    def test_name_rule_is_for_task_name(self):
        text = HOSTS.read_text(encoding='utf-8')
        preamble = text.split('\n\n')[1]
        self.assertIn('`task_name`', preamble)
        self.assertIn('`[a-z0-9_]`', preamble)
        self.assertIn('agent names are not restricted', preamble)
        self.assertIn('colon in an agent name is unverified', preamble)
        self.assertNotIn('agent names allow only', text)
        self.assertNotRegex(text, r'(?i)fallback|workaround')
        self.assertIn('`task_name` allows only `[a-z0-9_]`', self.find('`Agent`')[2])

    def test_intake_codex_agents_row(self):
        row = self.find('Intake item 9')
        self.assertEqual(row[0], 'Intake item 9 (Record)')
        self.assertEqual(row[1], 'item 9, then the Codex agents check')
        note = row[2]
        self.assertTrue(note.startswith('After the create call, run '))
        self.assertIn('build-codex.py --check-agents', note)
        self.assertIn('build-codex.py --install-agents', note)
        self.assertIn('beyond its 7-line limit', note)   # the Intake report limit (new-task.md item 10)
        self.assertIn('`Install (Recommended)` / `Skip`', note)
        self.assertIn('This popup goes to the person: L1 never answers it, also under delegated approval.', note)
        self.assertNotIn('item 1\u20135', note)
        self.assertIn('Its popup is recorded after the create call as `run-log.py` ask/answer lines (the create call already wrote Intake\'s lines); the check line itself is not a run-log line.', note)
        self.assertNotIn('recorded in item 9', note)
        self.assertNotIn('monitor', note)
        self.assertIn('New agents show in a new Codex session.', note)
        self.assertIn('Codex agents: installed 10 (<version>)', note)

    def test_tools_maxturns_row(self):
        row = self.find('`maxTurns`')
        self.assertEqual(row[1], 'not available in Codex')
        self.assertIn('carry neither', row[2])
        self.assertIn('inline role', row[2])
        self.assertIn('pass=inline', row[2])
        self.assertIn('main session', row[2])

    def test_question_row_names_the_codex_tool(self):
        row = self.find('AskUserQuestion')
        self.assertEqual(row[1], '`request_user_input`, with the choices')
        note = row[2]
        for text in ('header, id, question and options of label and description', 'Plan mode',
                     '`default_mode_request_user_input`', '`codex features enable default_mode_request_user_input`',
                     'new Codex session', '`request_user_input_async` is not used', 'plain text',
                     'no question in chat text'):
            self.assertIn(text, note)
        self.assertNotIn('G2 `ask` line', note)
        self.assertNotIn('Both Codex tools', note)
        self.assertNotRegex(note, r'request_user_input_async[^.]*shows the choices')

    def test_popup_rows_name_the_label_line(self):
        """Criterion 8: the Codex and Antigravity popup rows name the label line."""
        label = 'the label line `[<step ID>] <step name> · <gate>` (recorder.md "Popup label")'
        self.assertIn(label, self.find('AskUserQuestion')[2])
        anti = (helpers.REPO / 'l1-orchestration' / 'hosts-antigravity.md').read_text(encoding='utf-8')
        row = next(l for l in anti.splitlines() if l.startswith('| `AskUserQuestion` popup'))
        self.assertIn(label, row)

    def test_l1_writes_popup_lines_on_codex(self):
        """Criterion 4: no popup hook runs on Codex, so L1 writes the `ask` and `answer` line of every popup."""
        text = HOSTS.read_text(encoding='utf-8')
        self.assertIn('No popup hook runs on Codex: L1 writes the `ask` line before and the `answer` line after every popup '
                      '(recorder.md "Popup lines")', text)
        self.assertIn('reuse its existing `ask` across retries', text)

    def test_codex_intake_popups_follow_auto(self):
        """Criterion 10: under `--auto` L1 answers the profile and preset popups on Codex too."""
        text = HOSTS.read_text(encoding='utf-8')
        self.assertNotIn('including under `--auto`', text)
        self.assertNotIn('must submit', text)
        entry = text.split('## Codex new-task entry')[1].split('## Waiting for Codex popup responses')[0]
        for phrase in ('Without `--auto`, ask the Intake item 3 popups', 'Under `--auto` L1 answers them as `new-task.md` "With `--auto`" says',
                       'the waiting rule applies to a popup sent to the person'):
            self.assertIn(phrase, entry)

    def test_question_check_row(self):
        row = self.find('Intake item 1')
        self.assertEqual(row[0], 'Intake item 1, `continue` item 1')
        self.assertEqual(row[1], 'first the Codex question tool check')
        note = row[2]
        for text in ('build-codex.py --check-question-tool', '`Codex question tool: flag off`', 'could not tell',
                     'Plan mode', 'collaboration mode', 'try the first popup once', 'before anything is created',
                     'not a run-log line'):
            self.assertIn(text, note)
        rows_in_order = list(rows())
        self.assertLess(rows_in_order.index(row[0]), rows_in_order.index('Intake item 9 (Record)'))

    def test_g2_row_describes_the_codex_flow(self):
        row = self.find('G2 permission dialog')
        self.assertEqual(row[1], "a G2 popup after a gate hook's exit 2")
        for text in ('request_user_input', 'Allow once', 'Deny', 'answer gate=G2', 'q=', 'key=',
                     'retry the same call unchanged', 'never answers it', 'hookSpecificOutput.decision.behavior',
                     'my-agent G2', '`release`', 'paths only'):
            self.assertIn(text, row[2])
        self.assertNotIn('not available', row[1])

    def test_g3_commit_is_asked_on_codex(self):
        """Q49, criterion 10: the commit exception is Claude Code only; the branch cleanup is the same; dev.md names no host."""
        row = self.find('Commit after the G3 answer')
        self.assertIn('G2 permission dialog', ' '.join(row))
        for text in ('only on Claude Code', 'permission guard asks', 'G2 popup', 'every commit', 'denies the secret reads',
                     'only when Codex gives the listed name', '`task-branch.py cleanup` runs as on Claude Code'):
            self.assertIn(text, row[2], text)
        self.assertNotIn('asked as before', row[2])
        dev = (helpers.REPO / 'l1-orchestration' / 'profiles' / 'dev.md').read_text(encoding='utf-8').lower()
        for word in ('codex', 'antigravity', 'claude code'):
            self.assertNotIn(word, dev, word)

    def test_rows_present(self):
        for word in ('AskUserQuestion', '`Workflow`', '`SendMessage`', 'hand-back', '`Bash`', 'WebFetch',
                     'CLAUDE_CODE_SESSION_ID', 'G2', '.claude/worktrees', 'isolation',
                     'run_in_background'):
            self.find(word)
        self.assertNotIn('monitor', HOSTS.read_text(encoding='utf-8'))
        self.assertNotRegex(HOSTS.read_text(encoding='utf-8'), re.compile('/Users/|/home/'))


if __name__ == '__main__':
    unittest.main()
