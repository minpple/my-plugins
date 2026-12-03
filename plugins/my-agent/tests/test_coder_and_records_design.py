"""The design file states the coder conduct, the base-run evidence, the partial-supersede line and the touched-file lists."""
import re
import unittest

from helpers import REPO

DESIGN = REPO.parents[1] / 'docs' / 'specs' / 'my-agent'
FILE = 'records-and-coder-notes.md'
LABELS = ('- **Commands and edits:**', '- **Run before the change:**', '- **Size cuts:**',
          '- **Files the change touches:**')


def bullet(head):
    """The text of the bullet that starts with `head`."""
    text = (DESIGN / FILE).read_text(encoding='utf-8')
    start = text.find(head)
    assert start >= 0, f'{FILE}: no bullet {head}'
    end = text.find('\n- ', start + 1)
    end2 = text.find('\n\n', start)
    ends = [e for e in (end, end2) if e >= 0]
    return text[start:min(ends)] if ends else text[start:]


class CoderAndRecordsDesign(unittest.TestCase):
    def test_commands_and_edits(self):
        text = bullet('- **Commands and edits:**')
        for phrase in ('only with Edit and Write', 'heredoc', '`sed -i`', 'one plain command per Bash call',
                       '`cd`', '`&&`', 'never a reason for `PARTIAL`', 'security.md, "limiting read paths too"'):
            self.assertIn(phrase, text)

    def test_command_in_another_folder(self):
        text = bullet('- **Commands and edits:**')
        for phrase in ('`in <folder>`', 'option of the tool that names the folder by absolute path',
                       '`Not run: <command> in <folder> (needs its folder)`', 'keeps `DONE`', '3B check run'):
            self.assertIn(phrase, text)

    def test_run_before_the_change(self):
        text = bullet('- **Run before the change:**')
        for phrase in ('the code before the change', 'already in the tree', 'never switches new code off'):
            self.assertIn(phrase, text)

    def test_size_cuts(self):
        text = bullet('- **Size cuts:**')
        for phrase in ("keeps each sentence's meaning", 'a reason clause is dropped first', 'never joins two lines',
                       're-reads', 'before and after'):
            self.assertIn(phrase, text)

    def test_base_run_evidence(self):
        text = bullet('- **Evidence from a report:**')
        for phrase in ('`base-run.py`', 'a design change', 'already in the tree', 'from the working tree',
                       'the base commit', '`work/` file'):
            self.assertIn(phrase, text)

    def test_partial_supersede_line(self):
        rewrite = bullet('- **No rewrite:**')
        for phrase in ('the scope or the plan', '`Superseded in part by <file name>`', 'never twice for the same record'):
            self.assertIn(phrase, rewrite)
        check = bullet('- **The records check:**')
        for phrase in ('an added `Superseded in part by` line naming a record the step added',
                       'a file that is not a record the step added', 'a second line for the same record'):
            self.assertIn(phrase, check)
        self.assertIn('adds a `Superseded in part by` line to', bullet('- **Report:**'))

    def test_files_the_change_touches(self):
        text = bullet('- **Files the change touches:**')
        for phrase in ('`describes:`', 'the accepted records it replaces', 'SHOULD-FIX', 'for the records step'):
            self.assertIn(phrase, text)

    def test_new_bullets_name_no_record(self):
        for label in LABELS:
            text = bullet(label)
            self.assertNotIn('docs/decisions/', text)
            self.assertIsNone(re.search(r'\b20\d\d-\d\d-\d\d\b', text))


if __name__ == '__main__':
    unittest.main()
