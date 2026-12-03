"""The check run standard in the design files (`docs/specs/my-agent/check-run.md`) and the places that cite it."""
import re
import unittest
from pathlib import Path

SPECS = Path(__file__).resolve().parents[3] / 'docs' / 'specs' / 'my-agent'


def read(name):
    return (SPECS / name).read_text(encoding='utf-8')


def section(text, title):
    """The text from the bold title line `**<title>**` to the next bold title line."""
    start = text.index('**%s**' % title)
    nxt = re.search(r'\n\*\*[^*\n]+\*\*\n', text[start + 1:])
    return text[start:start + 1 + nxt.start()] if nxt else text[start:]


def row(text, label):
    return next(line for line in text.splitlines() if line.startswith('| ' + label))


class CheckRunDesignTest(unittest.TestCase):
    def setUp(self):
        self.g3 = read('gates-g3.md')
        self.run = read('check-run.md')

    def words(self, text, words):
        for w in words:
            self.assertIn(w, text)

    def test_document_set_common(self):
        self.words(self.run, ('`CLAUDE.md`', '`README*.md`', 'project root', '`docs` folder segment', '`tests`',
                              'below the project root'))
        self.assertIn('not in the common set', self.run)

    def test_settings_file(self):
        self.words(self.run, ('`.claude/my-agent/checks.json`', '`documents`', '`**`', '`*`', '`.md`', '`.toml`',
                              'test folder', 'silent', 'empty, invalid or unreadable', 'named in the output'))

    def test_when_a_run_narrows(self):
        self.words(self.run, ('any round', 'every changed path is a document', 'the first check', 'same tree',
                              'moved HEAD', 'deleted or renamed document', 'settings file'))
        self.assertIn('runs every command in full', self.run)

    def test_rerun_rule_for_named_files(self):
        self.words(self.run, ('reader analysis', 'file name', '`git ls-files`', '`os.walk`', '`os.listdir`',
                              '`Path.iterdir`', '`glob`', '`rglob`', 'non-unittest',
                              'inside the repository', 'temporary folder', '`str(<path>)`'))

    def test_covered_single_file_skip(self):
        self.words(self.run, ('full run', 'single-file', 'wider', 'discover command', 'same file',
                              'first in record order', 'unrecognised form', 'covered by'))
        bullet = next(l for l in self.run.splitlines() if l.startswith('- **Covered single-file commands'))
        self.assertIn('same interpreter', bullet.split('Among single-file commands')[1])

    def test_skipped_line_counts_only_on_passing_cover(self):
        self.words(self.run, ('fails or times out', 'not run', 'not a passing base',
                              '`skipped: covered by <nn>`', 'no record'))
        self.assertNotIn('does not run', self.run)
        self.assertNotIn('did not run', self.run)

    def test_skipped_base_line_in_narrowed_run(self):
        self.words(self.run, ('base line', 'carried', 'narrowed', 'skips nothing'))

    def test_summary_counts_skips(self):
        self.words(self.run, ('skipped', '**Summary:**', '`Result:`'))

    def test_verdict_file_written_once(self):
        scope = section(self.g3, 'Verify and Review scope')
        self.assertIn('**Verdict file:**', scope)
        self.words(scope, ('writes `verify.md` once', 'after judging every criterion', 'does not rewrite it'))
        verdict = next(l for l in scope.splitlines() if l.startswith('- **Verdict file:**'))
        self.assertNotIn('check-run.md', verdict)
        self.assertIn('check-run.md', scope)

    def test_gate_file_points_to_check_run(self):
        self.assertNotIn('**Check run**', self.g3)
        self.assertIn('check-run.md', section(self.g3, 'Verify and Review scope'))
        self.assertNotIn('"Check run"', self.g3)

    def test_check_run_file_form(self):
        lines = self.run.splitlines()
        self.assertEqual(lines[0], '# Check run')
        self.assertEqual([l for l in lines if l.startswith('#')], ['# Check run', '### Check run'])
        detail = next(l for l in lines if l.startswith('Detail:'))
        for path in ('plugins/my-agent/l4-tools-guards/scripts/check-commands.py',
                     'plugins/my-agent/l4-tools-guards/lib/ma_checks.py',
                     'plugins/my-agent/l4-tools-guards/lib/ma_readers.py',
                     'plugins/my-agent/l1-orchestration/phases/build.md'):
            self.assertIn(path, detail)

    def test_commands_read(self):
        self.words(self.run, ('`- Check commands:`', '`## Check commands`', 'first backticked span', 'is prose',
                              'not run', '`not a command, not run:`', 'One command per line', 'starts with its command',
                              'three or more backticks', 'three or more tildes', 'info word', 'indented',
                              'not starting with `#`', 'ending in `\\`', 'comment lines only', '`unclosed fence:`',
                              'text after the key', '`- Check commands (run in order):`'))

    def test_folder(self):
        self.words(self.run, ('`in <folder>`', 'relative to the task location', 'absolute path inside it',
                              'resolve to', 'same command as a bare one', 'text and its folder',
                              '`failed: folder does not exist`', '`failed: folder is outside the task location`',
                              'A backticked folder is not prose', 'counts as failed', 'Environment line',
                              'in every folder'))
        self.assertIn('`<command>` in `<folder relative to the task location>`', self.run)

    def test_same_tree(self):
        self.words(self.run, ('fingerprint (head and files)', 'A failed record counts too', 'every passing line',
                              'narrowed and carried lines', 'skipped line whose cover is kept',
                              'same command text and folder', 'log can be read', '`fails before`', 'timeout',
                              'time-limit rule', '`not run here`', '`replaced by`', "replacement's text", 'dropped',
                              'unreadable record', 'no fingerprint', 'moved head', 'changed non-document path',
                              'changed settings file', 'documents-only narrowed run is unchanged',
                              '`carried from <id>/<nn>`', '`checks/kept/<id>/`', 'keeps its own reference',
                              '`, <m> kept`', '`same tree: …`', '`current`', '`docs-only (checked; …)`',
                              'three log checks', 'no command'))

    def test_time_limit(self):
        self.words(self.run, ("twice the command's measured duration", 'record present at the start', '`(<n> s)`',
                              '600 s', 'never a value taken from other commands', 'passing full line',
                              'names a full run', 'names a narrowed run', 'timed out',
                              'twice the limit it timed out at', '60 s and 1200 s', "not the coder's limit",
                              'agents.md, "Check commands and time limits"'))

    def test_change_requests_cites_check_run(self):
        r = row(read('change-requests.md'), 'Documents-only small fix')
        self.assertIn('check-run.md', r)
        self.assertNotIn('gates-g3.md', r)
        self.assertNotIn('`docs` segment', r)

    def test_file_layout_names_settings_file(self):
        self.assertIn('<task project>/.claude/my-agent/checks.json', read('file-layout.md'))

    def test_testing_names_six_dev_fixtures(self):
        self.assertIn('six dev fixtures', read('testing.md'))


L1 = Path(__file__).resolve().parents[1] / 'l1-orchestration'


def rule(*parts):
    return L1.joinpath(*parts).read_text(encoding='utf-8')


def table_row(text, label):
    return next(line for line in text.splitlines() if line.startswith('| ' + label))


class CheckRunRulesTest(unittest.TestCase):
    """The rule files that tell L1 to run the check script agree with the design (`check-run.md`)."""

    def test_build_item_5_names_the_document_set_and_skip(self):
        build = rule('phases', 'build.md')
        item = build[build.index('\n5. Check run'):build.index('\n6. Change `phase:`')]
        for w in ('docs/specs/my-agent/check-run.md', 'selects', 'skips each single-file unittest command',
                  'wider discover command', 'its first line counts them', '`settings file … ignored`'):
            self.assertIn(w, item)
        self.assertNotIn('that read them', item)

    def test_build_item_5_names_the_same_tree_run_and_the_printed_lines(self):
        build = rule('phases', 'build.md')
        item = build[build.index('\n5. Check run'):build.index('\n6. Change `phase:`')]
        for w in ('same-tree run', '`same tree:`', 'counts the kept lines', '`not a command, not run:`',
                  '`unclosed fence:`', 'one chat line each'):
            self.assertIn(w, item)
        self.assertNotIn('the rerun after a failure is a full run', item)
        self.assertIn('keeps the passing lines when the tree has not changed', item)

    def test_dev_rows_1b_and_2a_carry_the_check_command_writing_rules(self):
        dev = rule('profiles', 'dev.md')
        for label in ('1B Explore', '2A Plan'):
            r = table_row(dev, label)
            for w in ('one command per line', 'starting with its backticked command', 'no other backticked text',
                      '`in <folder>`'):
                self.assertIn(w, r, label)
        self.assertIn('`(<n> s)`', table_row(dev, '1B Explore'))

    def test_accept_documents_only_fix_uses_the_script_set(self):
        accept = rule('phases', 'accept.md')
        self.assertIn('counts as a document for the check script', accept)
        for path in L1.rglob('*.md'):
            self.assertNotIn('a `docs` folder segment, no `tests` one', path.read_text(encoding='utf-8'), str(path))

    def test_dev_rows_selected_and_skip(self):
        dev = rule('profiles', 'dev.md')
        r3, r4 = table_row(dev, '3B Merge'), table_row(dev, '4A Verify')
        self.assertIn('selected for the changed documents', r3)
        self.assertIn('a single-file command a wider one covers is skipped', r3)
        self.assertIn('selected for the changed documents', r4)
        self.assertNotIn('that read the changed documents', r3 + r4)


if __name__ == '__main__':
    unittest.main()
