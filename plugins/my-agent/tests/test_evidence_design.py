"""The design files state the evidence rule and the folder-removal rule."""
import re
import unittest

from helpers import REPO

DESIGN = REPO.parents[1] / 'docs' / 'specs' / 'my-agent'


def bullet(file, head):
    """The text of the bullet that starts with `head`, with its sub-bullets."""
    text = (DESIGN / file).read_text(encoding='utf-8')
    start = text.find(head)
    assert start >= 0, f'{file}: no bullet {head}'
    end = text.find('\n- ', start + 1)
    end2 = text.find('\n\n', start)
    ends = [e for e in (end, end2) if e >= 0]
    return text[start:min(ends)] if ends else text[start:]


def evidence():
    return bullet('steps-and-profiles.md', '- **Criterion evidence:**')


def report():
    return bullet('records-and-coder-notes.md', '- **Evidence from a report:**')


def rm_rule():
    text = (DESIGN / 'security.md').read_text(encoding='utf-8')
    start = text.find('- A coder removes files and folders with `rm`')
    assert start >= 0, 'security.md: no rm bullet'
    return text[start:text.find('\n- ', start + 1)]


class EvidenceDesign(unittest.TestCase):
    def test_criterion_evidence_kinds(self):
        text = evidence()
        for phrase in ('a command result', 'a file in the task location', 'a fetched page',
                       'the `Scope change:` line', 'a `work/` file the plan names',
                       "A worker's final report and a later report",
                       'a gate report, the final report'):
            self.assertIn(phrase, text)
        self.assertIn('are not evidence', text)

    def test_evidence_written_by_l1_or_writer_never_coder(self):
        text = report()
        self.assertIn('`work/` file the plan names', text)
        self.assertIn('L1 or a writer unit writes it', text)
        self.assertIn('never a coder', text)

    def test_judge_never_gets_coder_notes_only_verbatim_lines(self):
        text = report()
        self.assertIn("A judge never gets a coder's notes, explanations or judgment", text)
        self.assertIn('L1 copies only the verbatim command and result lines', text)
        self.assertIn('cannot reproduce after the change', text)
        self.assertIn('right after the unit, before Verify', text)

    def test_design_names_the_review_flags(self):
        self.assertIn('scope-reviewer flags', evidence())
        self.assertIn('SHOULD-FIX', evidence())
        text = report()
        self.assertIn('plan-reviewer flags each of these as a BLOCKER', text)
        self.assertIn('a criterion that needs saved evidence with no `work/` file named', text)
        self.assertIn('a coder unit planned to write under the task folder', text)

    def test_design_missing_or_empty_evidence_file_fails(self):
        self.assertIn('judges a missing or empty one as FAIL', report())

    def test_design_missing_pre_change_run(self):
        text = report()
        self.assertIn('lacks a failing run from before the change, the criterion fails', text)
        self.assertIn('makes that run from the code before the change', text)
        self.assertIn('E (`Change scope`)', text)

    def test_design_person_check_keeps_scope_change_line(self):
        self.assertIn('the `Scope change:` line', evidence())

    def test_design_coder_removes_with_rm_never_git_rm(self):
        text = rm_rule()
        self.assertIn('in any option form', text)
        self.assertIn("paths in its unit's files to change", text)
        self.assertIn('may name a folder to remove', text)
        self.assertIn('never runs `git rm`', text)

    def test_design_guard_refuses_git_rm_naming_rm(self):
        text = rm_rule()
        self.assertIn("refuses a coder's `git rm` in every form", text)
        self.assertIn('in the main tree and in a unit copy', text)
        self.assertIn('names `rm -r`', text)
        self.assertIn('reads no plan file list', text)
        self.assertIn('judged by the write area alone', text)
        self.assertIn('`rm -rf` stays an ask of the permission guard', text)

    def test_design_text_names_no_record(self):
        for text in (evidence(), report(), rm_rule()):
            self.assertNotIn('2026-12-01-coder-notes-name-failed-approaches', text)
            self.assertIsNone(re.search(r'\b20\d\d-\d\d-\d\d\b', text))


if __name__ == '__main__':
    unittest.main()
