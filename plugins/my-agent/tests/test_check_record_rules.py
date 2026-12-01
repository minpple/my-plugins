"""The check run standard in the design files (`docs/specs/my-agent/gates-g3.md`, "Check run") and the places that cite it."""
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
        self.run = section(self.g3, 'Check run')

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
        self.words(self.run, ('any round', 'every changed path is a document', 'the first check', 'failed base',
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
        self.assertNotIn('Check run', verdict)
        self.assertIn('"Check run"', scope)

    def test_change_requests_cites_check_run(self):
        r = row(read('change-requests.md'), 'Documents-only small fix')
        self.assertIn('gates-g3.md, "Check run"', r)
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
    """The rule files that tell L1 to run the check script agree with the design (`gates-g3.md`, "Check run")."""

    def test_build_item_5_names_the_document_set_and_skip(self):
        build = rule('phases', 'build.md')
        item = build[build.index('\n5. Check run'):build.index('\n6. Change `phase:`')]
        for w in ('gates-g3.md, "Check run"', 'selects', 'skips each single-file unittest command',
                  'wider discover command', 'its first line counts them', '`settings file … ignored`'):
            self.assertIn(w, item)
        self.assertNotIn('that read them', item)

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
