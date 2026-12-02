"""The check-command order standard: a unit's check command is not certain to fail because of the plan's own order."""
import re
import unittest

from helpers import REPO

DESIGN_FILE = REPO.parent.parent / 'docs' / 'specs' / 'my-agent' / 'steps-and-profiles.md'
LABEL = '**Check commands and plan order (dev profile):**'


def design_bullet():
    """The text of the new bullet: from its label to the next top-level bullet or heading."""
    text = DESIGN_FILE.read_text(encoding='utf-8')
    start = text.find(LABEL)
    if start < 0:
        return None
    rest = text[start + len(LABEL):]
    end = re.search(r'^(?:- |#|Detail )', rest, re.M)
    return text[start:start + len(LABEL) + (end.start() if end else len(rest))]


class DesignTest(unittest.TestCase):
    def bullet(self):
        bullet = design_bullet()
        self.assertIsNotNone(bullet, 'steps-and-profiles.md has no "%s" bullet' % LABEL)
        return bullet

    def test_output_naming_and_resolutions(self):
        b = self.bullet()
        self.assertIn('generator or a build', b)
        self.assertIn('not every file a unit writes', b)
        self.assertIn('- Generated output:', b)
        self.assertIn('the tests the plan knows read it', b)
        self.assertIn('- Expected failure:', b)
        self.assertIn('narrowed', b)
        self.assertIn('ordered first', b)
        self.assertIn('same parallel group', b)
        self.assertIn('plan text alone', b)
        self.assertEqual(b.count('SHOULD-FIX'), 1)
        self.assertIn('plan-reviewer', b)

    def test_cases_needing_nothing(self):
        b = self.bullet()
        self.assertIn('A plan with no output needs nothing more', b)
        self.assertIn('earlier group', b)
        self.assertIn('regenerates the output itself', b)
        self.assertIn('(read by none)', b)
        self.assertIn('even when another unit', b)
        self.assertIn('outside its judgment', b)

    def test_expected_failure_flow(self):
        b = self.bullet()
        self.assertIn('does not end `PARTIAL`', b)
        self.assertIn('lists them as expected', b)
        self.assertIn('counts as passed', b)
        self.assertIn('did not happen', b)
        self.assertIn('handled as before', b)
        self.assertIn('exempts no test', b)


AGENTS = REPO / 'l2-design-judge' / 'agents'
RULE_LINE_BANNED = ['architecture', '.html', 'docs/', 'tests/', 'test_', 'tools/', 'build-docs',
                    'build-codex', 'build-antigravity', 'my-plugins', 'steps-and-profiles', 'specs/']


def dev_section(name):
    """The `### Dev (dev)` section of an agent file, up to the next `### ` or `## ` heading."""
    text = (AGENTS / name).read_text(encoding='utf-8')
    start = text.index('### Dev (dev)')
    body = start + len('### Dev (dev)')
    end = re.search(r'^#{2,3} ', text[body:], re.M)
    return text[start:body + (end.start() if end else len(text) - body)]


def line_with(section, marker):
    lines = [l for l in section.splitlines() if marker in l]
    assert len(lines) == 1, (marker, lines)
    return lines[0]


class PlannerAndJudgeTest(unittest.TestCase):
    ARCH_MARK = '- Generated output:'
    REV_MARK = '**Check commands and plan order:**'

    def arch_line(self):
        return line_with(dev_section('architect.md'), self.ARCH_MARK)

    def reviewer_item(self):
        section = dev_section('plan-reviewer.md')
        self.assertIn(self.REV_MARK, section)
        return line_with(section, self.REV_MARK)

    def test_architect_names_outputs(self):
        line = self.arch_line()
        self.assertIn('generator or a build', line)
        self.assertIn('the tests known to read it', line)

    def test_architect_three_resolutions(self):
        line = self.arch_line()
        self.assertIn('narrowed', line)
        self.assertIn('- Expected failure:', line)
        self.assertIn('goes first', line)
        self.assertIn('later or in its group', line)
        self.assertIn('another unit', line)

    def test_plan_reviewer_two_should_fix(self):
        item = self.reviewer_item()
        self.assertIn('plan text alone', item)
        self.assertEqual(item.count('SHOULD-FIX'), 2)
        self.assertNotIn('BLOCKER', item)
        self.assertNotIn('[ask person]', item)
        self.assertIn('- Generated output:', item)
        self.assertIn('- Expected failure:', item)
        self.assertIn('later or the same parallel group', item)

    def test_plan_reviewer_cases_needing_nothing(self):
        item = self.reviewer_item()
        self.assertIn('earlier group', item)
        self.assertIn('the unit itself', item)
        self.assertIn('A plan with no output needs nothing', item)
        self.assertIn('is not flagged', item)

    def test_two_producers_and_unknown_reader(self):
        item = self.reviewer_item()
        self.assertIn('regenerates the output itself', item)
        self.assertIn('even when another unit', item)
        self.assertIn('(read by none)', item)
        line = self.arch_line()
        self.assertIn('regenerates the output itself', line)
        self.assertIn('even when another unit', line)
        self.assertIn('(read by none)', line)

    def test_planner_and_judge_lines_name_no_repository_file(self):
        for text in (self.arch_line(), self.reviewer_item()):
            for word in RULE_LINE_BANNED:
                self.assertNotIn(word, text.lower())


CODER = REPO / 'l3-workers' / 'agents' / 'coder.md'
BUILD = REPO / 'l1-orchestration' / 'phases' / 'build.md'


def coder_part(heading):
    """A `## ` section of the coder definition, up to the next `## ` heading."""
    text = CODER.read_text(encoding='utf-8')
    start = text.index(heading)
    body = start + len(heading)
    end = re.search(r'^## ', text[body:], re.M)
    return text[start:body + (end.start() if end else len(text) - body)]


def lines_with(text, marker):
    return [l for l in text.splitlines() if marker in l]


class CoderAndCheckRunTest(unittest.TestCase):
    def rules(self):
        rules = coder_part('## Rules')
        self.assertTrue(lines_with(rules, '- Expected failure:'), 'coder.md Rules name no `- Expected failure:` line')
        return rules

    def test_coder_keeps_done_on_expected_failures(self):
        rules = self.rules()
        self.assertIn('does not make you end `PARTIAL`', rules)
        self.assertIn('list them as expected', rules)
        self.assertIn('Handle any other failure as before', rules)
        self.assertTrue(lines_with(coder_part('## When done'), 'Expected failures'))

    def test_coder_reports_expected_failure_that_passed(self):
        rules = self.rules()
        self.assertIn('counts as passed', rules)
        self.assertIn('it did not happen', rules)
        report = lines_with(coder_part('## When done'), 'Expected failures')
        self.assertIn('did not fail', ' '.join(report))
        self.assertIn('failed as expected', ' '.join(report))

    def test_coder_expected_failure_covers_later_order_and_same_group(self):
        line = ' '.join(lines_with(self.rules(), '- Expected failure:'))
        self.assertIn('later in the order or in the same parallel group', line)

    def test_check_run_exempts_nothing(self):
        found = lines_with(BUILD.read_text(encoding='utf-8'), 'Expected failure:')
        self.assertEqual(len(found), 1)
        self.assertIn('not exempt', found[0])
        self.assertIn('handed back', found[0])

    def test_coder_and_check_run_lines_name_no_repository_file(self):
        lines = lines_with(CODER.read_text(encoding='utf-8'), 'xpected failure')
        lines += lines_with(BUILD.read_text(encoding='utf-8'), 'Expected failure')
        self.assertTrue(lines)
        for line in lines:
            for word in RULE_LINE_BANNED:
                self.assertNotIn(word, line.lower())


if __name__ == '__main__':
    unittest.main()
