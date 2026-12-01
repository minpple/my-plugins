"""explorer copies the project rule lines that apply to the request into `## Project rules` of explore.md, and the planner and the judges keep them."""
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
REPO = PLUGIN.parents[1]


def text(*parts):
    return PLUGIN.joinpath(*parts).read_text(encoding='utf-8')


class ProjectRulesTest(unittest.TestCase):
    def test_design_file_states_the_standard(self):
        design = (REPO / 'docs' / 'specs' / 'my-agent' / 'steps-and-profiles.md').read_text(encoding='utf-8')
        line = next(l for l in design.splitlines() if l.startswith('- **Project rules:**'))
        for token in ('`CLAUDE.md`', '`.claude/rules/`', '`## Project rules`', 'as written', '`path:line`', 'BLOCKER'):
            self.assertIn(token, line)

    def test_explorer_reads_and_reports_them(self):
        explorer = text('l3-workers', 'agents', 'explorer.md')
        given = explorer[explorer.index('## Input'):explorer.index('## Report format')]
        for token in ('`CLAUDE.md`', '`.claude/rules/`', '`## Project rules`'):
            self.assertIn(token, given)
        report = explorer[explorer.index('## Report format'):]
        self.assertIn('## Project rules\n- <the rule line as written> (<path>:<line>)\n', report)
        self.assertLess(report.index('## Constraints'), report.index('## Project rules'))
        self.assertLess(report.index('## Project rules'), report.index('## Blueprint'))
        note = next(l for l in report.splitlines() if l.startswith('- `## Project rules` lists'))
        self.assertIn('do not judge', note)
        self.assertIn('`- none`', note)

    def test_l1_asks_for_them_without_forcing_explore(self):
        define = text('l1-orchestration', 'phases', 'define.md')
        passed = next(l for l in define.splitlines() if l.strip().startswith('- Pass: the `intake.md` path'))
        self.assertIn('project rules', passed)
        self.assertIn('`CLAUDE.md`', passed)
        self.assertIn('`.claude/rules/`', passed)
        skip = next(l for l in define.splitlines() if 'Skipped: <reason>' in l)
        self.assertIn('If the request alone is enough, do not delegate', skip)
        blueprint = next(l for l in define.splitlines() if '**Blueprint:**' in l)
        self.assertIn('`## Project rules`', blueprint)

    def test_planner_and_judges_keep_them(self):
        architect = text('l2-design-judge', 'agents', 'architect.md')
        self.assertIn('Keep the lines under `## Project rules` in `explore.md`', architect)
        for name in ('scope-reviewer.md', 'plan-reviewer.md'):
            judge = text('l2-design-judge', 'agents', name)
            item = next(l for l in judge.splitlines() if '**Blueprint:**' in l)
            self.assertIn('`## Project rules`', item, name)
            self.assertIn('BLOCKER', item, name)


if __name__ == '__main__':
    unittest.main()
