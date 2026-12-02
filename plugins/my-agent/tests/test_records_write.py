"""The write side of the project records: the L1 records step (retro.md), accept.md, dev.md, writer.md and coder.md."""
import re
import unittest

from helpers import REPO

L1 = REPO / 'l1-orchestration'
SCRIPTS = '${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts'


def read(*parts) -> str:
    return REPO.joinpath(*parts).read_text(encoding='utf-8')


def section(text: str, head: str) -> str:
    start = text.index(head)
    nxt = re.search(r'^## ', text[start + len(head):], re.M)
    return text[start:start + len(head) + nxt.start()] if nxt else text[start:]


def item(sec: str, n: int) -> str:
    lines = sec.splitlines()
    first = next(i for i, l in enumerate(lines) if l.startswith(f'{n}. '))
    out = [lines[first]]
    for l in lines[first + 1:]:
        if re.match(r'\d+\. ', l):
            break
        out.append(l)
    return '\n'.join(out)


class RecordsStepTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retro = read('l1-orchestration', 'retro.md')
        cls.sec = section(cls.retro, '## Project records')

    def has(self, text, *words):
        for word in words:
            self.assertIn(word, text, word)

    def test_records_step_commands(self):
        """Criterion 1."""
        self.has(self.sec,
                 f'python3 "{SCRIPTS}/records.py" before --loc "<task location>" --task "<absolute task folder>" --data-dir "<data folder>"',
                 f'python3 "{SCRIPTS}/records.py" after',
                 'my-agent:writer', 'no `Work unit:` line', '`Project records`',
                 '${CLAUDE_PLUGIN_ROOT}/l3-workers/records-format.md')
        files = item(self.sec, 2)
        self.has(files, '`.claude/rules/project-units.md`', '`intake.md`', '`explore.md`', '`scope.md`', '`scope-review.md`', '`plan.md`', '`plan-review.md`',
                 '`verify.md`', '`review.md`', '`changed-files.md`', 'date of the G3 `answer` line', 'kept-snapshot lines')
        self.assertLess(self.sec.index('records.py" before'), self.sec.index('my-agent:writer'))
        self.assertLess(self.sec.index('my-agent:writer'), self.sec.index('records.py" after'))
        self.assertIn('project records', self.retro.splitlines()[0])
        self.assertIn('decision records', self.retro)
        self.assertIn('unit folders', self.sec)

    def test_records_step_missing_and_off(self):
        """Criterion 5 (exceptions: task location is the data folder; a record folder is missing)."""
        one = item(self.sec, 1)
        self.has(one, '`records: off', 'skip the section', 'each `missing:` line', '`problem:` lines', 'in the chat',
                 'both folders missing, skip the writer')

    def test_records_step_rerun_and_no_undo(self):
        """Criterion 4 (exceptions: problems after one rerun; problems found before the writer)."""
        one, three = item(self.sec, 1), item(self.sec, 3)
        self.has(one, 'and go on')
        self.has(three, 'records.py" after', '`problem:` lines', '`PARTIAL`', 'one new writer call', 'run `after` again',
                 'never undoes the take')

    def test_chat_lines(self):
        """Criterion 1 (exception: nothing in the task qualifies)."""
        four = item(self.sec, 4)
        self.has(four, '`ok:` line', '`wrote:` / `changed:` lines', "writer's reason none was written",
                 'Outside the dev profile', 'uncommitted', 'one chat line', '`other unit:` lines')

    def test_accept_order(self):
        """Criterion 9."""
        accept = read('l1-orchestration', 'phases', 'accept.md')
        six = item(section(accept, '## 4B Review → Deliver'), 6)
        self.assertNotIn('## Blueprint update', accept)
        self.assertNotIn('lueprint', accept)
        deliver, step, done = six.index('deliver path=<path>'), six.index('retro.md "Project records"'), six.index('`Status: done`')
        self.assertLess(deliver, step)
        self.assertLess(step, done)
        self.assertIn('uncommitted', six[step:done])

    def test_dev_commit_includes_records(self):
        """Criterion 9."""
        dev = read('l1-orchestration', 'profiles', 'dev.md')
        sec = section(dev, '## G3 in the dev profile')
        self.assertNotIn('lueprint', dev)
        self.has(item(sec, 2), 'record files of item 4')
        self.has(item(sec, 3), 'the records step')
        four = item(sec, 4)
        step = four.index('retro.md "Project records"')
        self.assertLess(step, four.index('Check before anything leaves'))
        self.assertLess(four.index('Check before anything leaves'), four.index('git add <files>'))
        self.has(four[step:], 'record files it wrote join this commit')

    def test_snapshot_deleted_when_the_step_ends(self):
        """Criterion 7: the writer's window over the record folders closes."""
        rm = 'rm "<absolute task folder>/records-before.json"'
        five = item(self.sec, 5)
        self.has(five, rm, 'after item 4', 'dev')
        dev = read('l1-orchestration', 'profiles', 'dev.md')
        four = item(section(dev, '## G3 in the dev profile'), 4)
        self.has(four, rm)
        self.assertLess(four.index('git commit'), four.index(rm))
        self.assertLess(four.index(rm), four.index('`Status: done`'))

    def test_other_rule_files_use_the_records_words(self):
        """Criterion 1."""
        self.assertIn('Commit → records step, one commit, retrospective', read('l1-orchestration', 'gates.md'))
        self.assertIn('What is worth keeping goes into the project\'s decision records and backlog, so committing it is not recommended.',
                      read('l1-orchestration', 'new-task.md'))
        skill = read('skills', 'my-agent', 'SKILL.md')
        row = next(l for l in skill.splitlines() if l.startswith('| `retro.md`'))
        self.has(row, 'before the records step', 'Project records')
        for rel in (('l1-orchestration', 'gates.md'), ('l1-orchestration', 'new-task.md'), ('skills', 'my-agent', 'SKILL.md')):
            self.assertNotIn('docs/blueprint', read(*rel))


class RecordsFormatTest(unittest.TestCase):
    def test_format_names_unit_folders_names_and_report(self):
        t = read('l3-workers', 'records-format.md')
        for phrase in ('`common/`', 'unit folder', '.claude/rules/project-units.md', 'flat', '`yyyy-mm-dd-<slug>.md`',
                       'whole repository', '`-b`', '`-c`', 'Cite a record by its file name', 'other unit: <path> (unit <name>)',
                       'may create'):
            self.assertIn(phrase, t, phrase)
        for gone in ('NNN', 'numbering', 'highest number'):
            self.assertNotIn(gone, t, gone)


class WriterAndCoderTest(unittest.TestCase):
    def test_writer_and_coder_know_their_part(self):
        """Criterion 7."""
        writer = read('l3-workers', 'agents', 'writer.md')
        coder = read('l3-workers', 'agents', 'coder.md')
        self.assertIn('Project records (after G3)', writer)
        self.assertIn('records-format.md', writer)
        self.assertIn('`docs/decisions/` and `docs/backlog/`', writer)
        self.assertNotIn('lueprint', writer)
        self.assertIn('unit folders', writer)
        self.assertIn('`common/`', writer)
        self.assertNotIn('docs/blueprint', coder)
        self.assertIn('records', coder.split('## Input')[0])
        self.assertIn('planned work of its unit', coder)


if __name__ == '__main__':
    unittest.main()
