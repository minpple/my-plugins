"""Read side of the project records: define.md, explorer, architect and the judges (docs/specs/my-agent/records-and-coder-notes.md, "Project records")."""
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]


def text(*parts):
    return PLUGIN.joinpath(*parts).read_text(encoding='utf-8')


def records_item():
    define = text('l1-orchestration', 'phases', 'define.md')
    return next(l for l in define.splitlines() if '**Records:**' in l)


class DefineRecordsTest(unittest.TestCase):
    def test_define_hands_explore_on_records(self):
        item = records_item()
        self.assertIn('docs/decisions/`', item)
        self.assertIn('docs/backlog/`', item)
        self.assertIn('`yyyy-mm-dd-*.md`', item)
        self.assertNotIn('NNN', item)
        for part in ('unit folder', '`common/`', 'directly in a flat project', '.claude/rules/project-units.md'):
            self.assertIn(part, item)
        self.assertIn('in every profile', item)
        self.assertIn('`docs/blueprint/` is no trigger', item)
        self.assertNotIn('**Blueprint:**', text('l1-orchestration', 'phases', 'define.md'))

    def test_settled_states(self):
        item = records_item()
        for part in ('status is `accepted`', '`Superseded in part`', 'the newer one settles the point',
                     'the part it replaces settles nothing', 'A `proposed` record', 'no readable status line',
                     'a superseded record settle nothing', 'L1 does not ask what a settled record answers'):
            self.assertIn(part, item)

    def test_records_popup(self):
        item = records_item()
        self.assertIn('one popup per record', item)
        self.assertIn('`Keep it` / `Change it`', item)
        self.assertIn('`(Recommended)`', item)
        self.assertIn('Recommend `Change it` when', item)
        self.assertNotIn('`Keep it` (Recommended)', item)
        self.assertIn('On `Change it`, write the change into the scope', item)
        self.assertNotIn('ask gate=', item)
        self.assertIn('`## Project rules`', item)

    def test_other_define_lines(self):
        define = text('l1-orchestration', 'phases', 'define.md')
        self.assertIn('(the final save path, the records step)', define)
        self.assertNotIn('blueprint update', define)
        bg = next(l for l in define.splitlines() if '**Background questions:**' in l)
        self.assertIn('records', bg)
        self.assertNotIn('blueprint', bg)


class ExplorerRecordsTest(unittest.TestCase):
    def test_explorer_records_section(self):
        explorer = text('l3-workers', 'agents', 'explorer.md')
        report = explorer[explorer.index('## Report format'):explorer.index('## Final message')]
        self.assertLess(report.index('## Project rules'), report.index('## Records'))
        self.assertLess(report.index('## Records'), report.index('## Check commands'))
        self.assertIn('- docs/decisions/<unit or common>/yyyy-mm-dd-<slug>.md: <accepted | accepted, superseded in part '
                      'by <file name> | proposed | superseded (→ <file name>) | no status line> — <gist>', report)
        self.assertIn('- docs/backlog/<unit or common>/yyyy-mm-dd-<slug>.md: open item (<next|review>) — <gist>', report)
        self.assertNotIn('NNN', explorer)
        given_rule = explorer[explorer.index('## Input'):explorer.index('## Report format')]
        for part in ('`yyyy-mm-dd-*.md`', '.claude/rules/project-units.md', '`common/`', 'never a subfolder of a flat project'):
            self.assertIn(part, given_rule)
        self.assertIn('flat path', report)
        self.assertIn('`- none (no record folders)`', report)
        self.assertIn('`- none (no matching records)`', report)
        note = next(l for l in report.splitlines() if l.startswith('- `## Records` lists'))
        self.assertIn('do not judge', note)
        given = explorer[explorer.index('## Input'):explorer.index('## Report format')]
        self.assertIn('`## Records`', given)
        self.assertNotIn('## Blueprint', explorer)
        self.assertIn('do not read `docs/blueprint/`', explorer)
        final = explorer.split('## Final message', 1)[1]
        self.assertIn('each project-rule line or settled record the request goes against', final)


class JudgesAndArchitectTest(unittest.TestCase):
    def test_judges_and_architect(self):
        for name, label in (('scope-reviewer.md', 'a criterion'), ('plan-reviewer.md', 'a work unit')):
            judge = text('l2-design-judge', 'agents', name)
            self.assertNotIn('**Blueprint:**', judge, name)
            self.assertNotIn('blueprint', judge, name)
            item = next(l for l in judge.splitlines() if '**Records:**' in l)
            self.assertIn(label, item, name)
            self.assertIn('settled record', item, name)
            self.assertIn('BLOCKER', item, name)
            self.assertIn('`## Project rules`', item, name)
            self.assertIn('(the final save path, the records step)', judge, name)
        architect = text('l2-design-judge', 'agents', 'architect.md')
        self.assertIn('Keep the settled records under `## Records` in `explore.md`, unless the scope says one changes.',
                      architect)
        self.assertNotIn('blueprint', architect)
        self.assertIn('(the final save path, the records step)', architect)


if __name__ == '__main__':
    unittest.main()
