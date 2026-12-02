"""The shared project layout is stated once, in the my-scaffold design folder, and my-scaffold creates what it states.

`docs/specs/my-scaffold/project-layout.md` holds the paths and formats that tools working in a scaffolded project rely
on. These tests check that the design file states each of them, that the other design files agree, and that the
templates of the my-scaffold skill document name the same paths and write the same formats.
"""
import json
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DESIGN = REPO / 'docs' / 'specs' / 'my-scaffold'
LAYOUT = DESIGN / 'project-layout.md'
CREATED = DESIGN / 'created-files.md'
PROCEDURE = DESIGN / 'procedure.md'
OVERVIEW = DESIGN / 'overview.md'
SKILL = REPO / 'plugins' / 'my-scaffold' / 'skills' / 'my-scaffold' / 'SKILL.md'
MANIFEST = REPO / 'plugins' / 'my-scaffold' / '.claude-plugin' / 'plugin.json'

PATHS = ['docs/specs/', 'docs/decisions/', 'docs/decisions/_TEMPLATE.md', 'docs/backlog/', 'docs/backlog/README.md',
         '.claude/rules/', '.claude/rules/project-units.md', '.claude/skills/', '.claude/agents/']
DATE_LINE = '- Date:'
STATUS_LINE = '- Status: proposed | accepted | superseded (→ <file name>)'
DECISION_TITLE = '# <Decision title>'
UNIT_LINE = '- Unit: <name> <- <path pattern>, <path pattern>'
RECORD_HEADINGS = ['## Context', '## Decision', '## Alternatives considered', '## Consequences']
NAME_FORM = '`yyyy-mm-dd-<slug>.md`'
KIND_LINE = re.compile(r'`?- Kind:`?.*`next`.*`review`')
FROM_LINE = '- From:'
COMMANDS = '## Commands'
OLD_NAMES = ['NNN', 'The highest number used so far', 'never reused', 'YYYY-MM-slug']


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

    def test_states_the_unit_folders(self):
        self.assertIn('one folder per unit plus `common/`', self.text)
        self.assertIn('Only the unit list file `.claude/rules/project-units.md` sits directly in `.claude/rules/`',
                      self.text)
        self.assertIn('`.claude/skills/` and `.claude/agents/` are not split', self.text)
        self.assertIn('A project without the unit list keeps the flat folders', self.text)

    def test_states_the_unit_list_file(self):
        self.assertIn('`' + UNIT_LINE + '`', self.text)
        self.assertIn('always loaded (no `paths`)', self.text)
        self.assertIn('ownership belongs in CODEOWNERS', self.text)
        self.assertIn('area of my-scaffold', self.text)

    def test_states_the_names(self):
        self.assertIn(NAME_FORM, self.text)
        self.assertIn('unique in the whole repository', self.text)
        self.assertIn('`-b`, `-c`', self.text)
        self.assertIn('checks the whole repository for the name', self.text)
        self.assertIn('cited by its file name', self.text)
        self.assertIn('holds no numbering line', self.text)
        for old in OLD_NAMES:
            self.assertNotIn(old, self.text, old)

    def test_states_the_record_template_lines(self):
        for line in [DECISION_TITLE, STATUS_LINE] + RECORD_HEADINGS:
            self.assertIn(line, self.text, line)
        self.assertIn('There is no `- Date:` line', self.text)
        self.assertNotIn(DATE_LINE + ' ', self.text)
        self.assertIn('Superseded in part by <file name>', self.text)
        self.assertIn('`# <Title>`', self.text)

    def test_states_the_record_rules(self):
        self.assertIn('An accepted record is not rewritten', self.text)
        self.assertIn('`superseded (→ <file name>)`', self.text)

    def test_states_the_item_lines(self):
        self.assertRegex(self.text, KIND_LINE)
        self.assertIn('`' + FROM_LINE + '`', self.text)
        self.assertIn('Delete the file when the item is settled', self.text)

    def test_states_where_a_record_goes(self):
        self.assertIn('folder of the unit whose files the task changed', self.text)
        self.assertIn('several units, or of none, puts it in `common/`', self.text)
        self.assertIn('without the unit list puts it directly in the flat folder', self.text)
        self.assertIn("another unit's folder names that record in its final report", self.text)

    def test_states_the_commands_section(self):
        self.assertIn('`' + COMMANDS + '`', self.text)

    def test_states_the_old_numbered_format_only_in_the_overview(self):
        self.assertNotIn('old numbered format', self.text)
        self.assertEqual(read(OVERVIEW).count('old numbered format'), 1)


class OtherDesignFilesTest(unittest.TestCase):
    def test_created_files_place_the_rule_files_by_unit(self):
        text = read(CREATED)
        self.assertIn('`.claude/rules/common/`', text)
        self.assertIn('`.claude/rules/<unit>/<unit>.md`', text)
        for name in ['workflow', 'testing', 'specs', 'library']:
            self.assertIn(name, text)

    def test_procedure_writes_the_areas_as_the_unit_list_file(self):
        text = read(PROCEDURE)
        self.assertIn('`.claude/rules/project-units.md`', text)
        self.assertIn('yyyy-mm-dd-<slug>.md', text)

    def test_created_files_and_procedure_have_no_numbering_left(self):
        for text in (read(CREATED), read(PROCEDURE)):
            for old in ['numbered names', 'NNN', 'YYYY-MM-slug', 'a number and a slug', 'numbering line, starting']:
                self.assertNotIn(old, text, old)
        self.assertNotIn('date, status', read(CREATED))

    def test_overview_versioning_holds_the_migration_rule_before_1_0_0(self):
        text = read(OVERVIEW)
        self.assertIn('Before 1.0.0 a change that makes projects scaffolded by earlier versions need migration raises '
                      'the minor part', text)
        self.assertIn('From 1.0.0 on it raises the major part', text)
        self.assertIn('The old numbered format is not supported', text)

    def test_layout_has_a_blank_line_before_the_units_heading(self):
        self.assertIn('\n\n### Units\n', read(LAYOUT))

    def test_overview_tree_says_a_project_without_areas_keeps_flat_folders(self):
        text = read(OVERVIEW)
        self.assertRegex(text, r'(?i)without areas[^\n]*flat')

    def test_overview_tree_lists_the_unit_folders(self):
        text = read(OVERVIEW)
        self.assertIn('project-units.md', text)
        self.assertIn('common/', text)


class SkillFollowsLayoutTest(unittest.TestCase):
    def setUp(self):
        self.text = read(SKILL)

    def tree(self):
        tree = self.text[self.text.index('```\nproject/'):]
        return tree[:tree.index('\n```', 4)]

    def test_tree_lists_the_backlog_readme(self):
        self.assertIn('backlog/README.md', self.tree())
        self.assertIn('decisions/_TEMPLATE.md', self.tree())

    def test_tree_lists_the_unit_list_and_the_rule_folders(self):
        tree = self.tree()
        self.assertIn('project-units.md', tree)
        self.assertIn('├── common/', tree)
        self.assertIn('<unit>/<unit>.md', tree)

    def test_areas_step_names_the_unit_list(self):
        step = self.text[self.text.index('**Areas**'):self.text.index('**Existing source material**')]
        self.assertIn('unit list', step)
        self.assertIn('.claude/rules/project-units.md', self.text)

    def test_spec_template_title(self):
        block = template(self.text, 'docs/' + 'specs/_TEMPLATE.md')    # not written as a path of this repository's specs
        self.assertTrue(block.startswith('# <Title>\n'), block)
        self.assertNotIn('NNN', block)

    def test_decision_template_writes_the_layout_lines(self):
        block = template(self.text, 'docs/decisions/_TEMPLATE.md')
        for line in [DECISION_TITLE, STATUS_LINE] + RECORD_HEADINGS:
            self.assertIn(line, block, line)
        self.assertNotIn(DATE_LINE, block)
        self.assertNotIn('NNN', block)

    def test_backlog_readme_template_writes_the_layout_lines(self):
        block = template(self.text, 'docs/backlog/README.md')
        self.assertIn(NAME_FORM, block)
        self.assertRegex(block, KIND_LINE)
        self.assertIn('`' + FROM_LINE + '`', block)
        self.assertIn('Delete the file when the item is settled', block)
        for old in ['NNN', 'highest number', 'numbering']:
            self.assertNotIn(old, block, old)

    def test_rules_text_names_the_date_form_and_no_numbered_records(self):
        block = template(self.text, '.claude/rules/specs.md')
        self.assertIn('yyyy-mm-dd-<slug>.md', block)
        self.assertIn('superseded (→ <file name>)', block)
        self.assertNotIn('NNN', block)
        self.assertNotIn('never reused', block)

    def test_changelog_gets_no_new_version_line(self):
        newest = re.search(r'^- (\d+\.\d+\.\d+) ', self.text[self.text.index('## Changelog'):], re.M).group(1)
        self.assertEqual(newest, json.loads(read(MANIFEST))['version'])

    def test_claude_md_template_has_commands_and_names_both_record_folders(self):
        block = template(self.text, 'CLAUDE.md')
        self.assertIn('\n' + COMMANDS + '\n', '\n' + block)
        self.assertIn('`docs/decisions/`', block)
        self.assertIn('`docs/backlog/`', block)

    def test_claude_md_template_layout_names_the_rule_file_path_with_units(self):
        block = template(self.text, 'CLAUDE.md')
        self.assertIn('.claude/rules/common/testing.md', block)
        self.assertNotIn('rules: .claude/rules/testing.md', block)
        note = self.text[self.text.index('## Templates'):self.text.index('### CLAUDE.md')]
        self.assertIn('.claude/rules/common/', note)
        self.assertIn('without areas', note.lower())

    def test_backlog_readme_and_decision_rule_state_the_flat_case(self):
        backlog = template(self.text, 'docs/backlog/README.md')
        self.assertRegex(backlog, r'(?i)without areas.*directly in')
        decision = template(self.text, '.claude/rules/specs.md')
        decision = decision[decision.index('# Decision record rules'):]
        self.assertRegex(decision, r'(?i)without areas.*directly in')

    def test_changelog_note_follows_the_before_1_0_0_rule(self):
        note = self.text[self.text.index('## Changelog'):self.text.index('- 0.2.0')]
        self.assertNotIn('Major (x.0.0)', note)
        self.assertIn('Before 1.0.0', note)

    def test_workflow_rule_sends_open_work_to_the_backlog(self):
        block = template(self.text, '.claude/rules/workflow.md (no paths, always loaded)')
        self.assertIn('docs/backlog/', block)


if __name__ == '__main__':
    unittest.main()
