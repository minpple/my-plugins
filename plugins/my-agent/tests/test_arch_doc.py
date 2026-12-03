"""The design files (docs/specs/my-agent/, read in order as one text) agree with SKILL.md, the rule files and the code."""
import json
import re
import unittest

from helpers import REPO
import ma_schema
from test_skill_md import SKILL, frontmatter

DESIGN = REPO.parent.parent / 'docs' / 'specs' / 'my-agent'
# The design files in reading order (the table in docs/specs/my-agent/README.md).
FILES = ('overview.md', 'platform-facts.md', 'steps-and-profiles.md', 'gates.md', 'gates-guards.md', 'gates-g3.md',
         'check-run.md', 'agents.md', 'delegation.md',
         'file-layout.md', 'skill-layout.md', 'run-log.md', 'monitor.md', 'records-and-coder-notes.md',
         'failure-handling.md', 'change-requests.md', 'resume-and-task-location.md', 'maintenance.md',
         'security.md', 'testing.md', 'hosts.md', 'out-of-scope.md')
PROFILES = REPO / 'l1-orchestration' / 'profiles'
L4 = REPO / 'l4-tools-guards'
HOOKS = L4 / 'hooks'
# The asks of these hooks are what a host without a permission dialog has to put to the person.
ASKING_HOOKS = ('plan-approved-check.py', 'verdict-fresh-check.py', 'git-guard.py', 'permission-guard.py')


def unquote(value):
    return value.strip().strip('\'"')


def hook_groups():
    """(script, matcher) of every group in the plugin hooks.json; the matcher is None for a group without one."""
    data = json.loads((HOOKS / 'hooks.json').read_text(encoding='utf-8'))
    out = []
    for groups in data['hooks'].values():
        for group in groups:
            for hook in group['hooks']:
                out.append((re.search(r'([\w-]+\.py)', hook['command']).group(1), group.get('matcher')))
    return out


def deny_rules():
    data = json.loads((L4 / 'permissions' / 'permissions.json').read_text(encoding='utf-8'))
    return data['permissions']['deny']


class ArchDocTest(unittest.TestCase):
    def setUp(self):
        self.text = '\n\n'.join((DESIGN / name).read_text(encoding='utf-8') for name in FILES)

    def section(self, start, end):
        a = self.text.index(start)
        return self.text[a:self.text.index(end, a)]

    def security(self):
        """docs/specs/my-agent/security.md alone: testing and the host layers follow it before "Out of scope"."""
        return self.section('\n### Security', '\n### Testing')

    def hard_gate(self):
        return self.section('**G1-B hard gate**', '**What G1-B shows')

    def line_of(self, marker):
        found = [l for l in self.text.splitlines() if marker in l]
        self.assertEqual(len(found), 1, marker)
        return found[0]

    def row(self, section, prefix):
        """The one table row of `section` that starts with `prefix`."""
        found = [l for l in section.splitlines() if l.startswith(prefix)]
        self.assertEqual(len(found), 1, prefix)
        return found[0]

    def bullet(self, start, end, prefix):
        """The bullet of the section `start`..`end` that begins with `prefix`, with its nested lines."""
        lines = self.section(start, end).splitlines()
        i = next(k for k, l in enumerate(lines) if l.startswith(prefix))
        j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith(('- ', '**', '#'))), len(lines))
        return '\n'.join(lines[i:j])

    def assert_words(self, text, words):
        for word in words:
            self.assertIn(word, text, word)

    def test_unmarked_review_findings_handled(self):
        """Criterion 10: unmarked findings are handled, not all applied (Scope Review unchanged: the clause names Plan Review only)."""
        bullet = self.bullet('\n### Common steps and profiles', '\n### HITL gates', '- **Review findings')
        self.assertIn('unmarked findings are handled without a popup (an unmarked SHOULD-FIX is applied; only an unmarked Plan Review NITPICK may be declined)', bullet)
        self.assertNotIn('findings are applied without a popup', self.text.lower())

    def test_gates_design_findings_bullet_keeps_the_unmarked_clause(self):
        """Criterion 10: the gates design file says an unmarked SHOULD-FIX is applied and only an unmarked Plan Review NITPICK may be declined."""
        text = (DESIGN / 'gates.md').read_text(encoding='utf-8')
        bullet = next(l for l in text.splitlines() if l.startswith('- **Findings after a judgment:**'))
        self.assertIn('Unmarked findings are handled without a popup (an unmarked SHOULD-FIX is applied; only an unmarked Plan Review NITPICK may be declined)', bullet)

    def test_gates_design_popup_rules_keep_scope_and_content(self):
        """The settled-popup rule names the task scope of an earlier answer; the stand-alone rule names content."""
        text = (DESIGN / 'gates.md').read_text(encoding='utf-8')
        settled = next(l for l in text.splitlines() if l.startswith('- **Settled popup:**'))
        alone = next(l for l in text.splitlines() if l.startswith('- **Stand-alone popup:**'))
        self.assertIn('an earlier answer of the person in this task', settled)
        self.assertIn('by content', alone)

    def test_gates_design_delegated_approval_standard(self):
        """Criterion 1: L1 picks for a popup without a recommendation; the always-person list is short."""
        text = (DESIGN / 'gates.md').read_text(encoding='utf-8')
        lines = text.splitlines()
        person = next(l for l in lines if l.startswith('- **Always the person:**'))
        self.assert_words(person, ('G2', 'E', 'flag popups', 'confirms turning delegated approval on', 'ends or abandons the task'))
        self.assertNotIn('third `REVISE`', person)
        self.assertNotIn('the Intake popups', person)
        answers = next(l for l in lines if l.startswith('- **What L1 answers:**'))
        self.assert_words(answers, ('without a recommended choice', 'own pick', 'why=', '(picked by L1: <reason>)'))
        asked = next(l for l in lines if l.startswith('- **Always asked'))
        self.assertTrue(asked.startswith('- **Always asked (without delegated approval):**'), asked)
        self.assertLessEqual(len(text), 15000)

    def test_third_revise_design_with_and_without_delegated_approval(self):
        """Criteria 3, 4: the third REVISE goes to the person only without delegated approval."""
        for name in ('failure-handling.md', 'steps-and-profiles.md'):
            text = (DESIGN / name).read_text(encoding='utf-8')
            line = next(l for l in text.splitlines() if 'third `REVISE`' in l)
            self.assert_words(line, ('Without delegated approval', 'to the person', 'With it', 'L1 fixes', 'loop cap'))

    def test_skill_layout_design_names_the_auto_intake_answers(self):
        """Criteria 1, 2: under --auto L1 answers the Intake popups; a task already running gets Cancel."""
        text = (DESIGN / 'skill-layout.md').read_text(encoding='utf-8')
        line = next(l for l in text.splitlines() if l.startswith('- The flag popups'))
        self.assert_words(line, ('flag popups always go to the person', '`--auto`', 'recommended choice', 'profile', 'models preset',
                                 '`.gitignore`', 'Git check', 'second failure', '`Cancel`', 'Fix it first',
                                 'turned on by message starts after Intake',
                                 'Codex and Antigravity agents install popup', 'always the person\'s',
                                 '`<question> → <choice> (answered by L1)`'))
        self.assertNotIn('Intake item 1–5 popups always go to the person', text)

    def test_file_list_matches_the_folder_and_its_readme(self):
        on_disk = sorted(p.name for p in DESIGN.glob('*.md') if p.name != 'README.md')
        self.assertEqual(sorted(FILES), on_disk)
        readme = (DESIGN / 'README.md').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'^\| `([\w-]+\.md)` \|', readme, re.M), list(FILES))

    def test_arch_doc_argument_hint_matches_skill_md(self):
        hints = re.findall(r'^argument-hint:(.*)$', self.text, re.M)
        self.assertEqual(len(hints), 1, hints)
        skill = frontmatter(SKILL.read_text(encoding='utf-8'))['argument-hint']
        self.assertEqual(unquote(hints[0]), unquote(skill))

    def test_arch_doc_names_every_flag(self):
        start = self.text.index('\n### Skill layout')
        end = self.text.index('\n### run-log records')
        section = self.text[start:end]
        for path in sorted(PROFILES.glob('*.md')):
            self.assertIn(f'--{path.stem}', section)

    def test_draft_frontmatter_has_no_hooks_key(self):
        """The frontmatter block of the design has the keys of SKILL.md, and neither has `hooks`."""
        start = self.text.index('**Frontmatter**')
        block = re.search(r'```yaml\n(.*?)```', self.text[start:], re.S).group(1)
        self.assertNotRegex(block, r'(?m)^hooks:')
        skill = frontmatter(SKILL.read_text(encoding='utf-8'))
        self.assertNotIn('hooks', skill)
        self.assertEqual(sorted(frontmatter(block)), sorted(skill))

    def test_plugin_hook_table_lists_the_gate_hooks_with_their_matchers(self):
        """Every matcher of hooks.json stands in the table row of its script."""
        section = self.section('\n### Loading as a plugin', '\n### Choosing a delegation method')
        table = [l for l in section.splitlines() if l.startswith('|')]
        groups = hook_groups()
        for script, matcher in groups:
            rows = [l for l in table if script in l]
            self.assertTrue(rows, script)
            if matcher:
                shown = matcher.replace('|', '\\|')
                self.assertTrue(any(f'`{shown}`' in l for l in rows), (script, matcher))
        for script in ASKING_HOOKS:
            self.assertIn(script, [s for s, _ in groups])
            self.assertEqual(len([l for l in table if script in l]), 1, script)

    def test_g2_panel_has_no_bold_only_line(self):
        # tools/build-docs.py cut_bold('actions G2 asks about') stops at the next bold-only line
        panel = self.section('**actions G2 asks about**', '**Storing the deliverable after G3')
        self.assertIn('- **`ask` rules:**', panel)
        self.assertIn('- **`deny` rules:**', panel)
        self.assertFalse(any(re.match(r'^\*\*[^*]+\*\*$', l) for l in panel.splitlines()[1:]))

    def test_permission_modes_say_the_git_guard_ignores_the_mode(self):
        sec = self.section('**Permission modes**', '**Workflow run approval prompt**')
        self.assertIn('git guard', sec)
        self.assertIn('turn an ask into a deny', sec)

    def test_security_section_states_the_subprocess_limit(self):
        sec = self.security()
        self.assert_words(sec, ('subprocess', 'sandbox', 'Keynote'))
        self.assertNotIn('`Read(//**/.env.*)`', sec)
        # the secret list of the design is the deny list of permissions.json
        secrets = sec[sec.index('**Secret blocking rules'):sec.index('**check before anything leaves**')]
        for rule in deny_rules():
            path = re.fullmatch(r'Read\((.*)\)', rule).group(1)
            name = re.sub(r'^(//\*\*/|~/)', '', path)
            name = name[:-2] if name.endswith('/**') else name
            self.assertIn(f'`{name}`', secrets, rule)

    def test_host_sections_name_the_git_guard(self):
        codex = self.section('\n### Host layer (Codex)', '\n### Host layer (Antigravity)')
        self.assertIn('git-guard.py', codex)
        agy = self.section('\n### Host layer (Antigravity)', '\n## Out of scope')
        self.assertIn('git-guard.py', agy)
        self.assertIn('`conversationId`', agy[agy.index('**Not verified**'):])

    def test_g1b_section_says_ask_for_writes_and_deny_for_delegation(self):
        sec = self.hard_gate()
        self.assertNotIn('blocks **regardless of phase**', sec)
        self.assertNotIn('pre-approval write block', sec)
        denied = next(l for l in sec.splitlines() if l.startswith('- **What is denied:**'))
        self.assert_words(denied, ('`Agent`', '`Workflow`'))
        asked = next(l for l in sec.splitlines() if l.startswith('- **What is asked:**'))
        self.assert_words(asked, ('`Edit`', '`Write`', '`NotebookEdit`', 'Bash', 'outside the active task folder'))

    def test_background_research_before_the_plan(self):
        step = self.bullet('\n### Common steps and profiles', '\n### HITL gates', '- **Background research:**')
        self.assert_words(step, ('`## Background research`', '`(background b<n>)`', 'reopens G1-A with `Revise`',
                                 'or on Codex'))
        self.assertIn('step n=1B name=Background-research', self.section('\n### Common steps and profiles', '\n### HITL gates'))
        self.assertIn('`Background question: b<n> <slug>`', self.section('\n### Resume · concurrent tasks', '\n### Asynchronous HITL'))
        gate = self.hard_gate()
        self.assert_words(gate, ('profile is not research', 'scope is confirmed', '`## Background research`',
                                 '`Background question: b<n>`'))
        self.assertIn('(background b<n>)', self.section('- **Plan gaps:**', '\n### Agent definitions'))
        self.assertIn('unit=b<n>', self.section('\n### run-log records', '\n### Task ID rules'))
        self.assertIn('background/', self.section('\n### File layout', '\n### Skill layout'))

    def test_no_line_says_web_research_waits_for_approval_without_the_exception(self):
        after = re.compile(r'(web research|researcher)[^.\n]*only after (the )?(plan is approved|plan approval|G1-B)', re.I)
        for line in self.text.splitlines():
            if after.search(line):
                self.assertIn('Background research', line, line)

    def test_g2_rows_name_the_asking_hooks(self):
        """A host without a permission dialog asks for the gate hooks, never for scope-guard, which only denies."""
        for script in ASKING_HOOKS:
            self.assertTrue((HOOKS / script).is_file(), script)
        agy = self.row(self.section('\n### Host layer (Antigravity)', '\n## Out of scope'), '| G2 |')
        self.assert_words(agy, ASKING_HOOKS)
        self.assertNotIn('scope-guard', agy)
        bullet = next(l for l in self.text.splitlines() if l.startswith('- **On Codex:**'))
        self.assertIn("a gate hook's ask stops the call", bullet)
        self.assertNotIn('scope-guard.py', bullet)

    def test_inline_text_says_first_non_empty_line(self):
        line = self.line_of('- An `inline:` line records a role')
        self.assertIn('first non-empty line', line)
        self.assertIn('first non-empty line', (L4 / 'scripts' / 'run-log.py').read_text(encoding='utf-8'))

    def test_host_layer_notes_grant_share_and_paths_only_key(self):
        sec = self.section('\n### Host layer (Codex)', '\n### Host layer (Antigravity)')
        grants = sec[sec.index('**Codex G2 grants.**'):sec.index('**Hook trust.**')]
        self.assertIn('one share per asking hook', grants)
        self.assertIn('paths only', grants)

    def test_skill_layout_and_manifest_have_no_skills_key(self):
        plugin = json.loads((REPO / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
        self.assertNotIn('skills', plugin)
        manifest = self.section('**Plugin manifest (`.claude-plugin/plugin.json`)**', '**Marketplace file')
        self.assertNotIn('"skills"', manifest)
        self.assertIn('no `skills` key', manifest)
        for folder in (REPO / 'skills').iterdir():   # the skills the scan finds are the ones the design names
            if (folder / 'SKILL.md').is_file():
                self.assertIn(f'`{folder.name}`', manifest, folder.name)
        self.assertIn('tools/claude-skill-check.py', self.section('\n### Testing', '\n### Host layer (Codex)'))
        sec = self.section('\n### Skill layout', '\n### run-log records')
        self.assertIn('skills/my-agent/SKILL.md', sec)
        self.assertIn('`skills/` folder scan', sec)
        self.assertNotIn('${CLAUDE_SKILL_DIR}', sec)
        self.assertIn('two levels above', self.row(self.section('\n### Host layer (Codex)', '\n### Host layer (Antigravity)'), '| Skill text variables |'))

    def test_run_log_section_names_inline_and_release_lines(self):
        sec = self.section('\n### run-log records', '\n### Task ID rules')
        self.assert_words(self.row(sec, '| `inline` |'), ('`agent`', '`file`', '`result`'))
        self.assert_words(self.row(sec, '| `release` (Codex G2) |'), ('`gate=G2`', '`hook`', '`key`'))
        self.assertIn('release: gate=G2', sec)
        self.assertIn('answer: gate=G2 tool=', sec)

    def test_agent_section_describes_inline_roles(self):
        sec = self.section('\n### Agent definitions', '\n### Loading as a plugin')
        self.assertIn('**Inline roles', sec)
        self.assertIn('"model": "inline"', sec)
        self.assertIn('scope-guard', sec[sec.index('**Inline roles'):])

    def test_host_section_has_g2_row_and_listed_main_skill(self):
        sec = self.section('\n### Host layer (Codex)', '\n### Host layer (Antigravity)')
        row = self.row(sec, '| G2 |')
        self.assert_words(row, ('stops the call', '`Allow once` / `Deny`', 'never answered by L1', 'passes once'))
        self.assertIn('exits 2', sec)
        self.assertIn('`my-agent:my-agent`', sec)
        self.assertNotIn('The main skill is not listed', sec)
        self.assertNotIn('no G2 dialog', sec)
        self.assertIn('my-agent on Codex: plugin folder', sec)

    def test_monitor_section_names_gate_view(self):
        section = self.section('\n### Running the monitor', '\n### Failure handling')
        for word in ('gate', '/api/tasks/<key>/prototype', '--report'):
            self.assertIn(word, section, word)

    def test_prototype_uses_mock_up_skill(self):
        a = self.text.index('**What G1-B shows: mock-up and prototype**')
        section = self.text[a:self.text.index('**What a prototype is**')]
        self.assertIn('`mock-up` skill', section)
        self.assertTrue((REPO / 'skills' / 'mock-up' / 'SKILL.md').is_file())

    def test_preset_mechanism_is_described(self):
        section = self.section('\n### Agent definitions', '\n### Loading as a plugin')
        for word in ('`agent-models.json`', 'agent-models.py', 'agent-models.example.json',
                     'pass=', 'CLAUDE_CODE_EFFORT_LEVEL', 'beats'):
            self.assertIn(word, section, word)
        self.assertNotIn('does not pass an `effort` argument in calls', section)
        f13 = [l for l in self.text.splitlines() if l.startswith('| F13 |')][0]
        self.assertIn('preset', f13)
        self.assertIn('retry', f13)

    def test_run_log_section_names_the_models_line(self):
        row = self.row(self.section('\n### run-log records', '\n### Task ID rules'), '| `models` |')
        self.assert_words(row, ('`preset`', '`source=file`'))

    def test_retry_beats_the_preset(self):
        section = self.section('\n### Failure handling', '\n### Change requests during a task')
        self.assertIn('beats the preset', section)

    def test_monitor_section_names_report_tab_and_open_html(self):
        section = self.section('\n### Running the monitor', '\n### Failure handling')
        for word in ('Report', '/api/tasks/<key>/report', 'open-html.py', 'monitor-up.py'):
            self.assertIn(word, section, word)

    def test_gate_reports_open_with_overview_and_takeaway(self):
        self.assertIn('### Overview', self.text)
        self.assertIn('### Takeaway', self.text)

    def test_prototype_is_a_local_file_opened_by_open_html(self):
        a = self.text.index('**What G1-B shows: mock-up and prototype**')
        section = self.text[a:self.text.index('**What a prototype is**')]
        self.assertIn('open-html.py', section)
        for stale in ('claude.ai', 'private artifact', 'artifact link', 'publishes it'):
            self.assertNotIn(stale, section, stale)
        self.assertNotIn('prototype link', self.section('\n### HITL gates', '\n### Agent definitions'))

    def test_check_before_anything_leaves_names_no_prototype(self):
        """The prototype is a local file, so nothing of it leaves and the check does not cover it."""
        section = self.section('**check before anything leaves**', '**remaining risk**')
        self.assert_words(section, ('after G3', 'retrospective', 'commit', 'secret patterns'))
        self.assertNotIn('three places', section)
        self.assertNotIn('prototype', section)
        self.assertNotIn('artifact', section)

    def test_run_log_kinds_name_the_guard_line(self):
        section = self.section('\n### run-log records', '\n### Task ID rules')
        self.assertIn('`guard:`', section)
        row = self.row(section, '| `guard` |')
        self.assertEqual(re.findall(r'`(\w+)`', row.split('|')[2]), list(ma_schema.GUARD_FIELDS))

    def test_g1b_section_says_a_sibling_task_folder_write_is_asked(self):
        sec = self.hard_gate()
        self.assertIn('sibling task folder', sec)
        self.assertRegex(sec, r'(?s)sibling task folder.{0,200}asked')

    def test_principles_name_the_assumption_principle_and_judge_misses(self):
        section = self.section('\n### Principles', '\n### The four-unit principle')
        self.assertIn('assumption about what the model cannot do alone', section)
        self.assertIn('Judge misses', section)
        self.assertIn('removal candidate', section)

    def test_maintenance_section_names_removal_candidate_review(self):
        section = self.section('\n### Maintenance interventions', '\n### Security')
        self.assertIn('caught nothing over several tasks is a candidate for removal', section)
        self.assertIn('Judge misses', section)

    def test_maintenance_section_states_the_feedback_recurrence_standard(self):
        section = self.section('\n### Maintenance interventions', '\n### Security')
        self.assert_words(section, ['(again: <task-id>, <task-id>)', 'met in one task', 'a new item',
                                    'the task ID is recorded on that item', 'asks for no change is not filed', 'L1 judges',
                                    'files a new item when in doubt', 'never merges by likeness of text', 'filed once',
                                    '3 or more tasks', 'is not a signal', 'Nothing closes, deletes or expires an item by itself'])
        self.assertNotIn('4 or more open items', section)

    def test_maintenance_section_says_a_broken_permission_guard_blocks_every_tool_on_antigravity(self):
        section = self.section('\n### Maintenance interventions', '\n### Security')
        self.assertIn('a broken permission-guard blocks Bash, Read, Grep, Glob and MCP tools on Claude Code and Codex, and every tool call on Antigravity', section)

    def test_hosts_says_antigravity_passes_unreadable_input_through_without_an_owned_task(self):
        text = (REPO.parents[1] / 'docs/specs/my-agent/hosts.md').read_text(encoding='utf-8')
        self.assertIn('on Antigravity, with no active task the session owns, `permission-guard.py` passes it through', text)

    def test_security_section_names_the_read_roots_and_git_mv(self):
        section = self.security()
        for word in ('data folder', 'plugin folder', 'scratchpad'):
            self.assertIn(word, section)
        self.assertIn('without a dialog and without a G2 record', self.line_of('- **Hook ask in auto mode:**'))

    def test_resume_section_gives_a_non_owner_session_no_notice(self):
        section = self.section('\n### Resume · concurrent tasks', '\n### Asynchronous HITL')
        self.assertNotIn('otherwise work as usual', section)
        self.assertIn('gets no text', section)

    def test_hooks_and_rules_apply_only_during_a_task(self):
        policy = self.section('**When the hooks and the permission rules apply**', '**The guard hooks**')
        self.assert_words(policy, ('Only while the skill is running a task', '`.active`', '`session:`',
                                   'No my-agent rule sits in the user settings', 'Codex and Antigravity'))
        named = set(re.findall(r'`([\w-]+\.py)`', policy))
        self.assertLessEqual({'plan-approved-check.py', 'verdict-fresh-check.py', 'git-guard.py', 'permission-guard.py',
                              'permission-log.py', 'session-notice.py', 'scope-guard.py', 'subagent-log.py'}, named)
        registered = {script for script, _ in hook_groups()}
        for script in named:   # every hook the policy names is a registered hook, or the script of the Cd rule
            self.assertTrue(script in registered or (L4 / 'scripts' / script).is_file(), script)
        exception = next(l for l in policy.splitlines() if l.startswith('- **No session test (intended):**'))
        self.assert_words(exception, ('`scope-guard.py`', '`subagent-log.py`'))
        # the list is applied by a hook, not merged into the settings, and holds only Read denies
        panel = self.section('**actions G2 asks about**', '**Storing the deliverable after G3')
        deny = deny_rules()
        self.assertTrue(all(rule.startswith('Read(') for rule in deny))
        self.assertIn(f'{len(deny)} `Read` rules', panel)
        self.assert_words(panel, ('permission-guard.py', 'nothing is merged into the user settings'))
        self.assertNotIn('merges by hand', panel)
        guard = self.section('**Permission guard**', '**Git guard**')
        self.assert_words(guard, ('permission-guard.py', '`bypassPermissions`', 'an ask becomes a deny'))
        matcher = dict(hook_groups())['permission-guard.py']
        hooks_row = self.row(self.section('\n### Loading as a plugin', '\n### Choosing a delegation method'), '| `PreToolUse` | `' + matcher.replace('|', '\\|'))
        self.assert_words(hooks_row, ('permission-guard.py', 'blocks'))

    def test_host_layer_section(self):
        section = self.section('\n### Host layer (Codex)', '\n### Host layer (Antigravity)')
        self.assertIn('Host layer', section.strip().splitlines()[0])
        for text in ('l1-orchestration/hosts.md', 'ma_host.py'):
            self.assertIn(text, section)
        a = section.index('**Host differences**')
        differences = section[a:].lower()
        for word in ('fallback', 'workaround'):
            self.assertNotIn(word, differences)
        self.assertIn('<codex home>/agents/', differences)
        self.assertIn('`my-agent-<role>`', differences)
        self.assertIn('--install-agents', section)
        self.assertIn('`[a-z0-9_]`', differences)
        self.assertNotIn('my_agent' + '_<role>', section)
        self.assertNotIn('not used: the main session', differences)

    def test_antigravity_host_layer_section(self):
        section = self.section('\n### Host layer (Antigravity)', '\n## Out of scope')
        self.assertIn('Host layer (Antigravity)', section.strip().splitlines()[0])
        for text in ('l1-orchestration/hosts-antigravity.md', '`rules/AGENTS.md`', 'ma_host.py', 'build-antigravity.py --write',
                     '`.antigravity-plugin/plugin.json`', '`hooks.json` at the plugin root', '--install-agents',
                     '`force_ask`', 'No task has run in Antigravity from Intake to G3', '`agy plugin validate --strict`'):
            self.assertIn(text, section)
        for path in ('l1-orchestration/hosts-antigravity.md', 'rules/AGENTS.md', '.antigravity-plugin/plugin.json',
                     'hooks.json', 'l4-tools-guards/scripts/build-antigravity.py'):
            self.assertTrue((REPO / path).is_file(), path)
        for head in ('**Host differences**', '**Limitations**', '**Not verified**'):
            self.assertIn(head, section)
        self.assertLess(section.index('**Limitations**'), section.index('**Not verified**'))
        limits = section[section.index('**Limitations**'):section.index('**Not verified**')]
        for text in ('no `SubagentStart`, `SubagentStop` or `PermissionRequest` event', 'Usage and cost are not read',
                     '`WebFetch` in an agent\'s `tools` becomes `search_web`'):
            self.assertIn(text, limits)
        for word in ('fallback', 'workaround'):
            self.assertNotIn(word, section.lower())

    def test_host_differences_name_the_question_tool(self):
        section = self.section('\n### Host layer (Codex)', '\n### Host layer (Antigravity)')
        differences = section[section.index('**Host differences**'):]
        row = self.row(differences, '| Question to the person |')
        self.assert_words(row, ('`request_user_input`', '`default_mode_request_user_input`'))
        self.assertNotIn('both with the choices', row)
        part = self.row(section, '| `l1-orchestration/hosts.md` |')
        self.assertIn('before `## Core rules`', part)
        self.assertIn('before the first question or command', part)
        # the line of SKILL.md the row describes stands before the core rules
        skill = SKILL.read_text(encoding='utf-8')
        self.assertLess(skill.index('l1-orchestration/hosts.md'), skill.index('## Core rules'))

    def test_step_ids_in_design(self):
        """The table in docs/specs/my-agent/steps-and-profiles.md and the flow text use the step IDs; old numeric lines are still read."""
        sec = self.section('\n### Common steps and profiles', '\n### HITL gates')
        rows = [l.split('|')[2].strip() for l in sec.splitlines() if l.startswith('| **') or l.startswith('| |')]
        self.assertEqual([r.split(' ')[0] for r in rows], list(ma_schema.STEP_IDS))
        ids = self.section('- **Step IDs:**', '\n### HITL gates')
        self.assert_words(ids, ('`1A`', '`4B`', '`n=1`…`n=8`', 'still read', 'mixed'))
        for pat in (r'\b[1-8]\. (Intake|Explore|Plan|Execute|Merge|Verify|Review)', r'step:? n=[1-8]\b',
                    r'\b[1-8] (Intake|Explore|Execute|Merge|Plan Review|Review →)\b', r'\bstep [1-8] ·'):
            self.assertEqual(re.findall(pat, self.text), [], pat)

    def test_no_old_gate_names_in_design_docs(self):
        """G1-A and G1-B in the design files."""
        self.assertEqual(re.findall(r'G1[ab]\b', self.text), [])
        self.assertIn('old lowercase gate names', self.section('- **Step IDs:**', '\n### HITL gates'))

    def test_task_location_without_popup_in_design(self):
        """The location order and its exceptions; no text names a location popup."""
        bullet = self.bullet('\n### Resume · concurrent tasks', '\n### Asynchronous HITL', '- **Task location without a popup')
        self.assert_words(bullet, (
            'Intake asks no popup', 'what the work is on', 'the first one when several are named',
            'only as a reference, a comparison or a cause', 'gives the repository root', 'linked worktree',
            "that worktree's own top folder", 'does not exist', 'data folder', 'plugin install cache',
            'the next one is tried', 'Otherwise the run folder', '`Location: <path> (<reason>)`',
            'names it in the request or runs the session from it', 'running-task popup', 'Git check'))
        self.assertLess(bullet.index('what the work is on'), bullet.index('Otherwise the run folder'))
        for number, line in enumerate(self.text.splitlines(), 1):
            for stale in ('Other path', 'location popup', 'Where should the task location', 'Current folder',
                          'item 2 offers', 'item 2 popup', 'Asking the location'):
                self.assertNotIn(stale, line, f'line {number}')
        self.assertNotIn('task location', self.line_of('6. **The gate questions are fixed.**'))
        # the data folder bullet does not say its line goes into a popup
        self.assertNotIn('popup', self.line_of('- **Where the data folder comes from:**'))
        # SKILL.md "Data folder" does not point to a location popup
        skill = SKILL.read_text(encoding='utf-8')
        self.assertNotIn('Use it for the popup', skill)
        self.assertIn('Use it for `projects.txt`', skill)

    def test_unit_copies_in_4_6(self):
        """docs/specs/my-agent/delegation.md names the tool, the store, the state file, the exit codes, the session guard rule and cleanup."""
        s46 = self.section('\n### Choosing a delegation method', '\n### File layout')
        self.assert_words(s46, ('`worktree.py`', '`<task folder>/copy-store`', '`<task folder>/unit-copies.json`',
                                '`sequential: <reason>`', '`Cd(/<resolved location>/.claude/worktrees/**)`',
                                '`cleanup`', '`keep`', 'Session guard before the first copy', 'sweep'))
        self.assertNotIn('only the first parallel group', s46)
        self.assertNotIn('isolation: "worktree"` in the Agent call only', s46)
        # the exit codes of the design are the ones worktree.py documents
        tool = (L4 / 'scripts' / 'worktree.py').read_text(encoding='utf-8')
        doc = ' '.join(tool[tool.index('\nexit: 0 done'):tool.index('"""', tool.index('\nexit: 0 done'))].split())
        codes = re.search(r'Exit codes: ([^.]*)\.', s46).group(1).split(', ')
        self.assertEqual([c.split(' ')[0] for c in codes], ['0', '1', '2', '3', '4', '5'])
        for code in codes:
            number, _, meaning = code.partition(' ')
            self.assertRegex(doc, rf'\b{number} `?{re.escape(meaning.strip("`"))}\b', code)

    def test_no_first_group_only_wording_and_active_lookup_names_the_copy_step(self):
        """No line says coder worktrees are used only in the first group; the `.active` lookup covers a unit copy."""
        for line in self.text.splitlines():
            self.assertNotIn('first parallel group', line)
            self.assertNotIn('only for the first group', line)
        self.assertNotIn('Put `worktree.baseRef: "head"` in `~/.claude/settings.json` (approved at install)', self.text)
        order = self.bullet('\n### Resume · concurrent tasks', '\n### Asynchronous HITL', '- **the order in which hooks find .active:**')
        self.assert_words(order, ('`ma_active.find_active`', 'linked worktree', 'main worktree',
                                  'unit copy of a non-git location'))
        self.assertIn('def find_active', (L4 / 'lib' / 'ma_active.py').read_text(encoding='utf-8'))

    def test_file_layout_names_unit_copies(self):
        """docs/specs/my-agent/file-layout.md, "File layout" lists the rule file, the state file, the store and the patch."""
        layout = self.section('\n### File layout', '\n### Skill layout')
        self.assert_words(layout, ('unit-copies.md', 'unit-copies.json', 'copy-store/', '<unit>.patch', 'worktree.py'))
        self.assertTrue((REPO / 'l1-orchestration' / 'unit-copies.md').is_file())
        self.assertTrue((L4 / 'scripts' / 'worktree.py').is_file())

    def test_file_layout_names_the_check_script_and_record(self):
        """docs/specs/my-agent/file-layout.md, "File layout" lists the check record, its folder and the script that writes them."""
        layout = self.section('\n### File layout', '\n### Skill layout')
        self.assert_words(layout, ('checks.md', 'checks/', 'check-commands.py'))
        for path in ('scripts/check-commands.py', 'lib/ma_checks.py'):
            self.assertTrue((L4 / path).is_file(), path)

    def test_verify_review_scope_and_guard_follow_the_check_record(self):
        """The step row, the scope section, the record deny, the testing rules and the host rows follow the check record."""
        row = self.line_of('| **④ Accept** | 4A Verify (with 4B Review, started together) |')
        self.assert_words(row, ('check record', 'together'))
        scope = self.section('**Verify and Review scope**', '**Commit after G3**')
        self.assert_words(scope, ('`check-commands.py`', '`checks.md`', '`Checks: current`', 'one message',
                                  'one after the other'))
        guard = self.section('**Record deny**', '**Permission modes**')
        self.assert_words(guard, ('Only `check-commands.py` writes', '`verdict-fresh-check.py`', '`scope-guard.py`',
                                  '`checks.md`', '`checks/`'))
        tests = self.section('\n### Testing', '\n### Host layer (Codex)')
        self.assertIn('six dev fixtures', self.row(tests, '| **Judge checks** |'))
        self.assert_words(tests, ('Tests do not pin the wording of record documents', '`docs/decisions/`', '`docs/backlog/`',
                                  '`docs/handoff/`', 'Tests may pin the specification'))
        codex = self.row(self.section('\n### Host layer (Codex)', '\n### Host layer (Antigravity)'), '| Unit copies and parallel work |')
        agy = self.row(self.section('\n### Host layer (Antigravity)', '\n## Out of scope'), '| Subagent start |')
        for host_row in (codex, agy):
            self.assertIn('the verifier and the reviewer start in one turn', host_row.lower())

    def test_hook_allow_dependence_and_probe_in_design(self):
        """F7 and the remaining risk in docs/specs/my-agent/security.md say what a hook allow rests on and what a late transcript does."""
        f7 = next(l for l in self.text.splitlines() if l.startswith('| F7 |'))
        self.assert_words(f7, ('does not cover a hook `ask`', '`permission-guard.py`', 'security.md, "remaining risk"'))
        risk = self.security()
        risk = risk[risk.index('**remaining risk**'):]
        allow = next(l for l in risk.splitlines() if l.startswith('- **The G3 commit allow:**'))
        self.assert_words(allow, ('no live session has confirmed', 'hook `allow` skips the prompt',
                                  '`deny` and `ask` win over `allow`'))
        lag = next(l for l in risk.splitlines() if l.startswith('- **Transcript dependence:**'))
        self.assert_words(lag, ('not yet written', 'the commit is asked', 'subagent', 'the record alone'))

    def test_hosts_commit_exception_claude_code_only(self):
        """docs/specs/my-agent/hosts.md says for both host layers the commit exception is Claude Code only and the branch cleanup is the same."""
        for start, end, words in (('\n### Host layer (Codex)', '\n### Host layer (Antigravity)', ('G2',)), ('\n### Host layer (Antigravity)', '\n## Out of scope', ('`force_ask`', '`*`'))):
            row = self.row(self.section(start, end), '| Permission guard and the G3 commit |')
            self.assert_words(row, ('`permission-guard.py`', '`g3-answer.py`', 'no commit exception',
                                    '`task-branch.py` cleanup is the same') + words)
            self.assertNotIn('is not applied', row)
        # the Antigravity hooks file registers the guard and not g3-answer.py; the Claude Code one registers both
        generated = (REPO / 'hooks.json').read_text(encoding='utf-8')
        registered = {script for script, _ in hook_groups()}
        self.assertIn('permission-guard.py', generated)
        self.assertNotIn('g3-answer.py', generated)
        for script in ('permission-guard.py', 'g3-answer.py'):
            self.assertIn(script, registered)

    def test_check_run_design_file_is_listed_and_has_detail(self):
        readme = (DESIGN / 'README.md').read_text(encoding='utf-8')
        self.assertIn('| `check-run.md` | Check run |', readme)
        self.assertIn('check-run.md', FILES)
        self.assertEqual(FILES.index('check-run.md'), FILES.index('gates-g3.md') + 1)
        text = (DESIGN / 'check-run.md').read_text(encoding='utf-8')
        self.assertTrue(any(l.startswith('Detail:') for l in text.splitlines()))
        self.assertLessEqual(len(text), 15000)

    def test_every_design_file_is_at_most_15000_characters(self):
        for name in FILES:
            size = len((DESIGN / name).read_text(encoding='utf-8'))
            self.assertLessEqual(size, 15000, (name, size))

    def test_popup_records_by_hook_and_call_counts_in_design(self):
        run_log = (DESIGN / 'run-log.md').read_text(encoding='utf-8')
        records = self.section('**Popup records', '**Guard lines**')
        who = next(l for l in records.splitlines() if l.startswith('- **Who writes (Claude Code):**'))
        self.assert_words(who, ('`popup-log.py`', '`PostToolUse` one `answer` per answered question',
                                'On Codex and Antigravity L1 writes every popup line'))
        dedupe = next(l for l in records.splitlines() if l.startswith('- **No double lines:**'))
        self.assert_words(dedupe, ('`pre-gate.py`', '`[1A]`', 'is reused', 'After a `prose=1` answer',
                                   'is a new decision'))
        mine = next(l for l in records.splitlines() if l.startswith("- **L1's lines:**"))
        self.assert_words(mine, ('`by=L1`', '`prose=1`', '`pre=1`'))
        self.assertIn('read as popup decisions, not as hook lines', run_log)
        base = next(l for l in records.splitlines() if l.startswith('- **`base`:**'))
        self.assert_words(base, ('finds `commit` and `dirty` itself', 'writes `-`'))
        hosts = (DESIGN / 'hosts.md').read_text(encoding='utf-8')
        self.assertEqual(hosts.count('L1 writes the `ask`/`answer` lines'), 2)
        self.assertNotIn('lines as usual', hosts)
        row = next(l for l in (DESIGN / 'maintenance.md').read_text(encoding='utf-8').splitlines()
                   if l.startswith('| 8 |'))
        self.assert_words(row, ('L1 call counts', 'calls with a single tool use', 'tool uses per tool kind',
                                'shell calls that run the run-log script'))
        self.assertIn('L1 call counts (`maintenance.md`)', self.line_of('**Usage snapshot:**'))
        section = self.section('\n### Loading as a plugin', '\n### Choosing a delegation method')
        rows = [l for l in section.splitlines() if 'popup-log.py' in l]
        self.assertEqual(len(rows), 1)
        self.assert_words(rows[0], ('`PreToolUse`, `PostToolUse`', '`AskUserQuestion`', '`popup-log.py pre` / `post`'))

    def test_permission_guard_hosts_in_design(self):
        guards = self.row(self.text, '| `permission-guard.py` |')
        self.assertTrue(guards.endswith('| All |'), guards)
        section = self.section('**Permission guard**', '**Git guard**')
        self.assertIn("On Codex and Antigravity a subagent's ask is a deny", section)
        self.assertIn("on Claude Code a subagent's ask stays an ask", section)
        other = next(l for l in self.security().splitlines() if l.startswith('- **Other hosts:**'))
        self.assert_words(other, ('acts on every host', "MCP rules carry Claude Code's tool names", 'not verified'))
        hosts = next(l for l in self.text.splitlines() if l.startswith('- **Hosts:** Claude Code only.'))
        self.assert_words(hosts, ('Claude Code only', 'asks about the first commit after the G3 answer like any other commit'))

    def test_g3_run_not_denied_but_not_counted_in_design(self):
        """A run of the writer in an unrecognised form is not denied, and its record does not count."""
        bullet = next(l for l in self.security().splitlines() if l.startswith('- **Forged proof:**'))
        self.assert_words(bullet, ('stops a forged record alone', 'is not denied',
                                   'counts only when the transcript agrees'))
        self.assertNotIn('neither is a run of the writer', bullet)

    def test_g3_files_in_the_file_layout(self):
        layout = self.section('\n### File layout', '\n### Skill layout')
        self.assertIn('g3-answer.json', layout)
        for path in ('hooks/g3-answer.py', 'lib/ma_g3.py', 'scripts/task-branch.py'):
            self.assertTrue((L4 / path).is_file(), path)

    def test_reference_articles_list_both_local_copies(self):
        ref = (REPO / 'docs' / 'reference.md').read_text(encoding='utf-8')
        articles = ref[ref.index('## Articles'):]
        for name in ('harness-design-long-running-apps.md', 'managed-agents.md'):
            self.assertIn(f'`{name}`', articles)


if __name__ == '__main__':
    unittest.main()
