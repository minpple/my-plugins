"""L1 rules: base runs by L1, the end-of-task cost line, the one-time check of a background worker."""
import unittest

from helpers import REPO

L1 = REPO / 'l1-orchestration'
LIMIT = 15000


def read(*parts):
    return L1.joinpath(*parts).read_text(encoding='utf-8')


def line_containing(text, start):
    for line in text.splitlines():
        if start in line:
            return line
    return ''


class BaseRunCostWorkerRulesTest(unittest.TestCase):
    def test_define_base_run_criterion(self):
        line = line_containing(read('phases', 'define.md'), 'A test changed because the design changed')
        for word in ('A test changed because the design changed', 'already in the tree', '`base-run.py`',
                     'the plan-named `work/` file', 'not from the coder', "says the run is L1's"):
            self.assertIn(word, line, word)

    def test_build_says_when_l1_runs_it(self):
        line = line_containing(read('phases', 'build.md'), '- Evidence lines:')
        for word in ('`(base run by L1)`', 'already in the tree', 'right after the unit and before Verify',
                     'dev.md "Base run"'):
            self.assertIn(word, line, word)

    def test_dev_base_run_command(self):
        text = read('profiles', 'dev.md')
        self.assertIn('## Base run (3A Execute)', text)
        section = text.split('## Base run (3A Execute)')[1].split('\n## ')[0]
        for word in ('l4-tools-guards/scripts/base-run.py" --task', '--out', '--test', ' -- ',
                     'Exit 0', 'exit 1', 'the written block as the evidence', 'On exit 3'):
            self.assertIn(word, section, word)
        self.assertIn('E.', section.split('On exit 3')[1])

    def test_retro_cost_line_before_tally(self):
        text = read('retro.md')
        section = text.split('\n## Retrospective')[1]
        item = next(l for l in section.splitlines() if l.startswith('1. '))
        self.assertIn('run-log.py" cost', item)
        self.assertIn('gate-report.py" tally', item)
        self.assertLess(item.index('run-log.py" cost'), item.index('gate-report.py" tally'))
        self.assertIn('run-log: no cost line', item)

    def test_retro_exit_codes_name_the_tally(self):
        item = next(l for l in read('retro.md').split('\n## Retrospective')[1].splitlines() if l.startswith('1. '))
        for word in ('On tally exit 1', 'On tally exit 3', 'If the cost command fails', 'not recorded'):
            self.assertIn(word, item, word)

    def test_dev_base_run_test_path_is_absolute(self):
        self.assertIn('--test <absolute test path>', read('profiles', 'dev.md'))

    def test_recorder_cost_row(self):
        row = next(l for l in read('recorder.md').splitlines() if l.startswith('|') and 'run-log.py" cost' in l)
        self.assertIn('only at retro.md "Retrospective" item 1', row)

    def worker_row(self):
        return next(l for l in read('recorder.md').splitlines()
                    if l.startswith('| The person asks about a running background worker'))

    def test_recorder_worker_check_row(self):
        row = self.worker_row()
        for word in ('`date -r "<output file>" +%s`', '`date +%s`', '15 minutes', '`Stop and rerun (Recommended)`',
                     'gate `Q`', 'Under delegated approval L1 answers it like the other non-gate popups',
                     'as a new call, never a resume', 'Start no monitor, interval check or background wait'):
            self.assertIn(word, row, word)

    def test_recorder_worker_output_missing(self):
        self.assertIn('No output file found: say so and ask nothing more', self.worker_row())

    def test_edited_l1_files_stay_under_the_limit(self):
        for parts in (('phases', 'define.md'), ('phases', 'build.md'), ('profiles', 'dev.md'),
                      ('retro.md',), ('recorder.md',)):
            self.assertLessEqual(len(read(*parts)), LIMIT, parts)


if __name__ == '__main__':
    unittest.main()
