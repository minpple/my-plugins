"""The shared project layout is stated once, in the my-scaffold design folder, and my-scaffold creates what it states.

`docs/specs/my-scaffold/project-layout.md` holds the paths and formats that tools working in a scaffolded project rely
on. These tests check that the design file states each of them, and that the templates of the my-scaffold skill
document name the same paths and write the same formats.
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LAYOUT = REPO / 'docs' / 'specs' / 'my-scaffold' / 'project-layout.md'
SKILL = REPO / 'plugins' / 'my-scaffold' / 'skills' / 'my-scaffold' / 'SKILL.md'

PATHS = ['docs/specs/', 'docs/decisions/', 'docs/decisions/_TEMPLATE.md', 'docs/backlog/', 'docs/backlog/README.md']
DATE_LINE = '- Date: YYYY-MM-DD'
STATUS_LINE = '- Status: proposed | accepted | superseded (→ NNN)'
RECORD_HEADINGS = ['## Context', '## Decision', '## Alternatives considered', '## Consequences']
NUMBER_LINE = re.compile(r'The highest number used so far is (\d{3})\.')
KIND_LINE = re.compile(r'`?- Kind:`?.*`next`.*`review`')
FROM_LINE = '- From:'
COMMANDS = '## Commands'


def read(path):
    return path.read_text(encoding='utf-8')


def template(text, title):
    """The fenced block under the `### <title>` heading of the skill document."""
    start = text.index('### ' + title + '\n')
    block = text[start:]
    opened = block.index('~~~markdown\n') + len('~~~markdown\n')
    return block[opened:block.index('\n~~~', opened)]


class LayoutDesignTest(unittest.TestCase):
    def setUp(self):
        self.text = read(LAYOUT)

    def test_names_every_shared_path(self):
        for path in PATHS:
            self.assertIn('`' + path + '`', self.text, path)

    def test_states_the_record_file_name_and_template_lines(self):
        self.assertIn('`NNN-slug.md`', self.text)
        for line in [DATE_LINE, STATUS_LINE] + RECORD_HEADINGS:
            self.assertIn(line, self.text, line)

    def test_states_the_record_rules(self):
        self.assertIn('never reused', self.text)
        self.assertIn('An accepted record is not rewritten', self.text)
        self.assertIn('`superseded (→ NNN)`', self.text)

    def test_states_the_backlog_numbering_and_item_lines(self):
        self.assertIn('The highest number used so far is NNN.', self.text)
        self.assertRegex(self.text, KIND_LINE)
        self.assertIn('`' + FROM_LINE + '`', self.text)
        self.assertIn('Delete the file when the item is settled', self.text)

    def test_states_the_commands_section(self):
        self.assertIn('`' + COMMANDS + '`', self.text)


class SkillFollowsLayoutTest(unittest.TestCase):
    def setUp(self):
        self.text = read(SKILL)

    def test_tree_lists_the_backlog_readme(self):
        tree = self.text[self.text.index('```\nproject/'):]
        tree = tree[:tree.index('\n```', 4)]
        self.assertIn('backlog/README.md', tree)
        self.assertIn('decisions/_TEMPLATE.md', tree)

    def test_decision_template_writes_the_layout_lines(self):
        block = template(self.text, 'docs/decisions/_TEMPLATE.md')
        for line in [DATE_LINE, STATUS_LINE] + RECORD_HEADINGS:
            self.assertIn(line, block, line)

    def test_backlog_readme_template_writes_the_layout_lines(self):
        block = template(self.text, 'docs/backlog/README.md')
        match = NUMBER_LINE.search(block)
        self.assertIsNotNone(match, block)
        self.assertEqual(match.group(1), '000')
        self.assertIn('`NNN-slug.md`', block)
        self.assertRegex(block, KIND_LINE)
        self.assertIn('`' + FROM_LINE + '`', block)
        self.assertIn('Delete the file when the item is settled', block)

    def test_claude_md_template_has_commands_and_names_both_record_folders(self):
        block = template(self.text, 'CLAUDE.md')
        self.assertIn('\n' + COMMANDS + '\n', '\n' + block)
        self.assertIn('`docs/decisions/`', block)
        self.assertIn('`docs/backlog/`', block)

    def test_workflow_rule_sends_open_work_to_the_backlog(self):
        block = template(self.text, '.claude/rules/workflow.md (no paths, always loaded)')
        self.assertIn('docs/backlog/', block)


if __name__ == '__main__':
    unittest.main()
