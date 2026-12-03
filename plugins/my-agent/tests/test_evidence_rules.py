"""The L1 phase files point criterion evidence to plan-named work files."""
import unittest

from helpers import REPO

PHASES = REPO / 'l1-orchestration' / 'phases'


def line(file, head):
    text = (PHASES / file).read_text(encoding='utf-8')
    for ln in text.splitlines():
        if ln.lstrip().startswith(head):
            return ln
    raise AssertionError(f'{file}: no line starting {head}')


class EvidenceRules(unittest.TestCase):
    def test_define_points_evidence_to_plan_named_work_file(self):
        ln = line('define.md', '- A criterion\'s evidence is something the verifier receives')
        self.assertIn("`work/` that the plan names", ln)
        self.assertIn("never to a worker's report or a later report", ln)

    def test_build_copies_verbatim_run_lines_after_the_unit(self):
        ln = line('build.md', '- Evidence lines:')
        self.assertIn('`- Evidence file:`', ln)
        self.assertIn('right after its report', ln)
        self.assertIn('appends', ln)
        self.assertIn('failing run from before the change', ln)
        self.assertIn('command and result lines', ln)
        self.assertIn('verbatim', ln)

    def test_accept_passes_evidence_files_to_verifier(self):
        ln = line('accept.md', '3. Hand it to `my-agent:verifier`.')
        self.assertIn('`- Evidence file:`', ln)

    def test_accept_missing_pre_change_run_rework_or_e(self):
        ln = line('accept.md', '6. On FAIL')
        self.assertIn('from the code before the change', ln)
        self.assertIn('`Change scope`', ln)


if __name__ == '__main__':
    unittest.main()
