"""The design files say the explorer writes explore.md itself and L1 does not save the report."""
import re
import tempfile
import unittest
from pathlib import Path

from helpers import CLAUDE_HOOK_ENV, REPO, make_task, run_hook

SPECS = REPO.parent.parent / 'docs' / 'specs' / 'my-agent'


def spec(name):
    return (SPECS / name).read_text(encoding='utf-8')


def explore_result_bullet():
    text = spec('steps-and-profiles.md')
    match = re.search(r'^- \*\*Explore result:\*\*.*?(?=^- \*\*|\Z)', text, re.S | re.M)
    assert match, 'steps-and-profiles.md has no "Explore result" bullet'
    return match.group(0)


class DesignTest(unittest.TestCase):
    def test_agents_explorer_row_and_path_limit(self):
        text = spec('agents.md')
        row = next(line for line in text.splitlines() if line.startswith('| L3 | `my-agent:explorer`'))
        self.assertIn('Write (`explore.md` only)', row)
        bullets = [line for line in text.splitlines() if line.startswith('  - ') and 'explorer' in line
                   and '`explore.md`' in line and 'only' in line]
        self.assertTrue(any('writes only `explore.md`' in line and 'Bash only reads' in line for line in bullets),
                        'no path-limit bullet for the explorer')

    def test_security_explorer_row(self):
        row = next(line for line in spec('security.md').splitlines() if line.startswith('| explorer |'))
        self.assertIn('explore.md', row)
        self.assertNotIn('Nothing', row)
        self.assertIn('Bash only reads', row)

    def test_spec_bullet_standard(self):
        bullet = explore_result_bullet()
        for part in ('does not save the report', 'removes an `explore.md` left by an earlier run',
                     '## Check commands', '`DONE` or `PARTIAL <reason>`', 'worker stopped once',
                     'first line counts', 'never adds to an existing file'):
            self.assertIn(part, bullet)

    def test_no_spec_says_explorer_writes_nothing_or_l1_saves(self):
        for path in sorted(SPECS.glob('*.md')):
            text = path.read_text(encoding='utf-8')
            self.assertNotRegex(text, r'(?i)explorer writes no files?', path.name)
            self.assertNotRegex(text, r'(?i)L1 saves the (explore|report)', path.name)
        self.assertNotIn('| explorer | As the first row | Nothing |', spec('security.md'))

    def test_skipped_case(self):
        self.assertIn('`Skipped: <reason>`', explore_result_bullet())

    def test_inline_case(self):
        self.assertIn('inline explorer', explore_result_bullet())

    def test_host_case(self):
        self.assertIn('guard cannot limit the explorer', explore_result_bullet())


def agent(name):
    return (REPO / 'l3-workers' / 'agents' / f'{name}.md').read_text(encoding='utf-8')


def l1(*parts):
    return (REPO / 'l1-orchestration' / Path(*parts)).read_text(encoding='utf-8')


def explore_item():
    text = l1('phases', 'define.md')
    match = re.search(r'^2\. \*\*Explore:\*\*.*?(?=^3\. )', text, re.S | re.M)
    assert match, 'define.md has no Explore item'
    return match.group(0)


class ExplorerDefinitionTest(unittest.TestCase):
    def test_writes_one_whole_file_bash_read_only(self):
        text = agent('explorer')
        self.assertRegex(text, r'(?m)^tools: Read, Grep, Glob, Bash, Write$')
        self.assertNotIn('read-only', text.split('---')[1])
        self.assertIn('write exactly one file, the `explore.md` path L1 gives, as one whole file', text)
        self.assertIn('Use Bash only to read and to check', text)
        self.assertIn('Do not use commands that change files or git state', text)
        self.assertNotIn('write no files', text)

    def test_report_format_keeps_every_section(self):
        text = agent('explorer')
        part = text.split('## Report format', 1)[1].split('\n## Final message', 1)[0]
        self.assertIn('DONE | PARTIAL <reason>', part)
        for heading in ('## Related files', '## Current behavior', '## Constraints', '## Project rules',
                        '## Records', '## Check commands', '## Uncommitted changes', '## Unverified'):
            self.assertIn(heading, part)

    def test_final_message_part(self):
        text = agent('explorer')
        self.assertIn('## Final message', text)
        part = text.split('## Final message', 1)[1]
        self.assertIn("the first line (the same as the file's)", part)
        self.assertIn('the file path', part)
        self.assertIn('at most 10 lines', part)
        for item in ('number of files the request is likely to change', 'each check command that fails or cannot run',
                     'each project-rule line or settled record the request goes against', 'what is unverified'):
            self.assertIn(item, part)
        self.assertIn('the one place where you name lines the request goes against', part)

    def test_partial_both_first_lines(self):
        self.assertIn('both first lines say `PARTIAL <reason>`', agent('explorer'))


class L1RulesTest(unittest.TestCase):
    def test_define_procedure(self):
        item = explore_item()
        self.assertIn('<task_dir>/<task-id>/explore.md', item)
        self.assertIn('rm -f "<task_dir>/<task-id>/explore.md"', item)
        self.assertIn('first line is `DONE` or `PARTIAL <reason>`', item)
        self.assertIn('`## Check commands`', item)
        self.assertIn('small-task judgement, the Environment popups and the Scope interview', item)
        self.assertNotIn('L1 saves it as is', item)

    def test_missing_file_or_bad_first_line_is_worker_stopped_once(self):
        item = explore_item()
        self.assertIn('recorder.md "Failure handling" "Worker stopped once"', item)
        self.assertIn('missing file, another first line, or no `## Check commands`', item)

    def test_nothing_taken_from_message_and_file_first_line_counts(self):
        item = explore_item()
        self.assertIn('Take nothing from the final message beyond its first line', item)
        self.assertIn("the file's first line counts when the two differ", item)

    def test_l1_writes_file_only_in_three_cases(self):
        item = explore_item()
        self.assertIn('`Skipped: <reason>`', item)
        self.assertIn('inline explorer', item)
        self.assertIn('host file says the explorer cannot be limited to that file', item)

    def test_profile_rows(self):
        for name in ('dev', 'general', 'research'):
            row = next(l for l in l1('profiles', f'{name}.md').splitlines() if l.startswith('| `my-agent:explorer`'))
            self.assertIn('the explorer writes `explore.md`', row, name)
            self.assertNotIn('L1 saves', row, name)

    def test_rm_of_explore_md_passes_the_plan_gate_before_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            task = make_task(root / 'proj', task='261025-probe-task')
            (root / 'data').mkdir()
            env = dict(CLAUDE_HOOK_ENV, MA_DATA_DIR=str(root / 'data'), MA_GATE_REPORT_DIR=str(root / 'gate'))
            payload = {'hook_event_name': 'PreToolUse', 'tool_name': 'Bash', 'session_id': 's-test',
                       'tool_input': {'command': f'rm -f "{task}/explore.md"'}}
            r = run_hook('plan-approved-check.py', None, payload, root / 'proj', env=env)
            self.assertEqual((r.returncode, r.stdout), (0, ''), r.stderr)

    def test_artifact_label_in_generator(self):
        text = (REPO.parent.parent / 'tools' / 'build-docs.py').read_text(encoding='utf-8')
        self.assertIn("'my-agent:explorer · L1 (Skipped line, inline run)'", text)
        self.assertNotIn('L1 saves the report', text)


if __name__ == '__main__':
    unittest.main()
