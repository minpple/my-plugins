"""Agent definitions: report evidence, evidence files and folder removal with rm."""
import re
import unittest

from helpers import REPO

AGENTS = {
    'scope': REPO / 'l2-design-judge' / 'agents' / 'scope-reviewer.md',
    'architect': REPO / 'l2-design-judge' / 'agents' / 'architect.md',
    'plan': REPO / 'l2-design-judge' / 'agents' / 'plan-reviewer.md',
    'verifier': REPO / 'l2-design-judge' / 'agents' / 'verifier.md',
    'coder': REPO / 'l3-workers' / 'agents' / 'coder.md',
}


def line_starting(name, start):
    """The one line of an agent definition that begins with `start` (after list marks)."""
    text = AGENTS[name].read_text(encoding='utf-8')
    for line in text.splitlines():
        if line.lstrip(' -').startswith(start):
            return line
    return ''


class EvidenceAgentsTest(unittest.TestCase):
    def check11(self):
        return line_starting('scope', '11. **Report evidence:**')

    def test_scope_reviewer_flags_report_evidence(self):
        line = self.check11()
        self.assertIn("a worker's report", line)
        self.assertIn('a report not yet written', line)
        self.assertIn('SHOULD-FIX', line)
        self.assertIn('a check the verifier can run', line)
        self.assertIn('a file in the task location', line)
        self.assertIn("a file under the task folder's `work/` that the plan names", line)

    def test_scope_reviewer_finding_names_criterion_and_fix(self):
        self.assertIn('names the criterion and the fix in one line', self.check11())

    def test_scope_reviewer_leaves_deliverable_document_alone(self):
        line = self.check11()
        self.assertIn("a criterion on the deliverable's own document", line)
        self.assertIn('a decision record the task writes before G3', line)

    def test_scope_reviewer_report_as_reading_place_not_flagged(self):
        self.assertIn('only as where a person reads a result', self.check11())

    def test_scope_reviewer_person_check_not_flagged(self):
        line = self.check11()
        self.assertIn('`[check: person]`', line)
        self.assertIn('`Scope change:` line', line)

    def test_architect_names_evidence_file_by_l1_or_writer(self):
        line = line_starting('architect', 'What a coder unit finds out')
        self.assertIn('`- Evidence file: <task_dir>/<task-id>/work/<name> (criterion <n>, written by L1 or a writer unit)`', line)
        self.assertIn('written by L1 or a writer unit', line)
        self.assertIn('never a coder', line)

    def test_plan_reviewer_evidence_blockers(self):
        line = line_starting('plan', '12. **Evidence files:**')
        self.assertIn('BLOCKER', line)
        self.assertIn('`- Evidence file:` line naming its `work/` file', line)
        self.assertIn('a coder unit planned to write under the task folder', line)

    def test_verifier_takes_plan_named_work_file(self):
        line = line_starting('verifier', 'A criterion is PASS only on evidence')
        self.assertIn("a file under the task folder's `work/` that the plan names", line)
        self.assertIn('`- Evidence file:`', line)
        inp = line_starting('verifier', 'The file with the completion criteria')
        self.assertIn("the `work/` files of the plan's `- Evidence file:` lines", inp)

    def test_verifier_missing_or_empty_evidence_file_fails(self):
        line = line_starting('verifier', 'A `- Evidence file:` the plan names')
        self.assertIn('is missing or empty is FAIL', line)
        self.assertIn('evidence file <path> missing', line)
        self.assertIn('evidence file <path> empty', line)

    def test_verifier_report_is_never_evidence(self):
        line = line_starting('verifier', 'A `- Evidence file:` the plan names')
        self.assertIn("A worker's report and a later report", line)
        self.assertIn('are never evidence', line)

    def test_coder_removes_with_rm_never_git_rm(self):
        git = line_starting('coder', 'Do not commit.')
        self.assertIn('`git stash`, `git rm`', git)
        rule = line_starting('coder', "Remove a file or folder of the unit's files to change")
        self.assertIn('with `rm` (any option form, such as `rm -r <folder>`', rule)
        self.assertIn('`rm -rf` is a permission-guard ask', rule)
        self.assertIn('never with `git rm`', rule)

    def test_architect_lets_unit_list_folder_to_remove(self):
        line = line_starting('architect', "A coder's `Files to change`")
        self.assertIn('a folder its coder removes with `rm`, never `git rm`', line)


if __name__ == '__main__':
    unittest.main()
