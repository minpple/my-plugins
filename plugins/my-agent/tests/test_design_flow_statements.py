"""The design files state the commit-after-G3 dependence, the Scope change map, the end-of-task
cost line, the worker check, the check reader's refusals and the request-file removal."""
import unittest

from helpers import REPO

DESIGN = REPO.parents[1] / 'docs' / 'specs' / 'my-agent'


def read(file):
    return (DESIGN / file).read_text(encoding='utf-8')


def part(file, head):
    """The text from `head` to the end of its line."""
    text = read(file)
    start = text.find(head)
    assert start >= 0, f'{file}: no part {head}'
    end = text.find('\n', start)
    return text[start:end if end >= 0 else len(text)]


class DesignFlowStatements(unittest.TestCase):
    def test_commit_after_delegated_g3_asks(self):
        asked = part('gates-g3.md', '- **Still asked (on Claude Code):**')
        self.assertIn('a commit after a G3 that L1 answered under delegated approval', asked)
        dep = part('gates-g3.md', '- **Unprobed dependence:**')
        self.assertIn("host's permission mode may resolve that `ask` without", dep)
        self.assertIn('dialog', dep)

    def test_scope_change_files_mapped(self):
        line = part('change-requests.md', '- The `Scope change:` line is part of the approval')
        self.assertIn('the changed-file map maps them to that unit', line)

    def test_end_of_task_cost_line(self):
        row = part('maintenance.md', '| 2 | An end-of-task `cost:` line')
        self.assertIn('gate-tally.md', row)
        self.assertIn('`run-log.py cost`', row)
        self.assertIn('`gate-report.py tally`', row)
        line = part('maintenance.md', '- A stretch is cut at `cost:` lines.')
        self.assertIn('writes a `cost:` line right before the tally', line)
        self.assertIn('without a readable cost it stays `not recorded`', line)
        rec = part('failure-handling.md', '- **Record:**')
        self.assertIn('the retrospective writes one right before the tally', rec)

    def _row(self):
        return part('failure-handling.md', '| The person asks about a running background worker |')

    def test_worker_check_row(self):
        row = self._row()
        for phrase in ('once', 'modification time only', '15 minutes or more',
                       '`Stop and rerun`', 'as a new call',
                       'under delegated approval L1 answers it like the other non-gate popups',
                       'No monitor, interval check or background wait'):
            self.assertIn(phrase, row)

    def test_worker_output_missing(self):
        row = self._row()
        self.assertIn('No output file found: L1 says so and asks nothing more', row)

    def test_check_reader_refuses_cd_and_placeholder(self):
        text = part('check-run.md', '- **Commands read:**')
        for phrase in ('starts with `cd `', '`...` or `…`', 'a word of its own',
                       'names its file and line and why', '`a...b`', 'is no placeholder'):
            self.assertIn(phrase, text)

    def test_request_file_removed(self):
        text = part('skill-layout.md', '- A request file inside the data folder')
        self.assertIn('after a successful create', text)
        self.assertIn('a create call that fails leaves it', text)
        self.assertIn('a file outside the data folder is never removed', text)


if __name__ == '__main__':
    unittest.main()
