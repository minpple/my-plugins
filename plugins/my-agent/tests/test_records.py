"""Project records and coder notes (docs/specs/my-agent/records-and-coder-notes.md): the design text of the records step, the guards and the read side."""
import re
import unittest

from helpers import REPO

DESIGN = REPO.parent.parent / 'docs' / 'specs' / 'my-agent' / 'records-and-coder-notes.md'


def design():
    return DESIGN.read_text(encoding='utf-8')


def records_section():
    arch = design()
    assert '### Project records' in arch, 'no "Project records" section'
    part = arch[arch.index('### Project records'):arch.index('### Coder notes')]
    return part


def bullet(sec, label):
    """The list item of the section that opens with the bold label."""
    for line in sec.splitlines():
        if line.startswith(f'- **{label}'):
            return line
    raise AssertionError(f'no item {label!r}')


class RecordsDesignTest(unittest.TestCase):
    """The "Project records" section states the step, its checks, the guards and the read side."""

    def setUp(self):
        self.sec = records_section()

    def test_step_terms_filter_and_open_work(self):
        sec = self.sec
        for text in ('the take', 'at most one new record', 'one record per accepted decision a `Change it` answer changed',
                     'status `accepted`',
                     'a SHOULD-FIX or NITPICK of `review.md` still open at the take',
                     'a Scope Review or Plan Review finding declined in `## Decisions` as left for later work',
                     'a criterion whose `Scope change:` line says it is checked by the user later',
                     'adds items and never edits an existing one',
                     'does not record again a decision or open work the task already recorded as planned work',
                     'no file is written and one chat line says so',
                     'not a work unit', 'no judge reads what it writes',
                     'No criterion that only L1 can meet after G3 (the records step, the final save path)'):
            self.assertIn(text, sec)
        self.assertIn('after the take', bullet(sec, 'When and who'))

    def test_no_rewrite_and_contract_cited(self):
        sec = self.sec
        rewrite = bullet(sec, 'No rewrite')
        self.assertIn('sets only the old record\'s status line to `superseded (→ <file name>)`', rewrite)
        self.assertIn('`Superseded in part by <file name>`', rewrite)
        self.assertIn('never twice for the same record', rewrite)
        self.assertIn('docs/specs/my-scaffold/project-layout.md', sec)
        lang = bullet(sec, 'Language and paths')
        self.assertIn('English', lang)
        self.assertIn('relative to the repository root', lang)
        self.assertIn('also when `docs/decisions/_TEMPLATE.md` is absent', lang)
        self.assertIsNone(re.search(r'[가-힣]', sec))

    def test_missing_folders_and_data_folder(self):
        sec = self.sec
        folder = bullet(sec, 'Missing folder')
        self.assertIn('never created', folder)
        self.assertIn('one chat line names it', folder)
        self.assertIn('the task location is the data folder', folder)
        self.assertIn('there is no step', folder)
        self.assertIn('a top folder is never created', folder)
        self.assertIn('a listed unit\'s or `common/` folder may be', folder)

    def test_units_names_and_citations(self):
        """Criteria 3-5 as my-agent carries them: unit folders, date names, file-name citations, no numbering."""
        sec = self.sec
        for text in ('.claude/rules/project-units.md', 'unit folders', '`common/`', 'flat folders',
                     '`yyyy-mm-dd-<slug>.md`', 'cited by file name', '`superseded (→ <file name>)`',
                     'whole repository', '`-b` / `-c`', 'other unit', 'owner'):
            self.assertIn(text, sec)
        self.assertIn('names that record', bullet(sec, 'Report'))
        self.assertIn('no numbering check', bullet(sec, 'The records check'))
        self.assertIn('every decision record read', bullet(sec, 'The records check'))
        self.assertNotIn('NNN', sec)
        self.assertNotIn('numbering line', sec)
        guards = bullet(sec, 'Guards')
        self.assertIn('listed unit folders', guards)
        self.assertIn('`common/`', guards)
        self.assertIn('`yyyy-mm-dd-*.md`', bullet(sec, 'Read'))

    def test_no_blueprint_and_no_feature_list(self):
        sec = self.sec
        item = bullet(sec, 'No feature list')
        self.assertIn('no counterpart of a feature list', item)
        self.assertIn('`docs/blueprint/`', item)
        self.assertIn('is not read, moved or deleted', item)

    def test_guards(self):
        guards = bullet(self.sec, 'Guards')
        for text in ('only while the snapshot `records-before.json` exists',
                     'The coder has no denial on the record folders',
                     'planned work',
                     'by content', '`records-step.json`', 'its mtime from `records-before.json`',
                     'a file the step added does not count',
                     'a record a coder changed after the verdicts still counts'):
            self.assertIn(text, guards)

    def test_read_side(self):
        read = bullet(self.sec, 'Read')
        for text in ('`## Records`', 'In every profile', 'status is `accepted`', '`Superseded in part`',
                     'the newer one settles the point', 'one popup per record', '`Keep it`', '`Change it`',
                     '`proposed`', 'no readable status line', 'a superseded record', 'settle nothing', 'BLOCKER',
                     'the settled-popup rule, gates.md'):
            self.assertIn(text, read)

    def test_commit_by_profile(self):
        commit = bullet(self.sec, 'Commit')
        self.assertIn('In the dev profile the record files join the task\'s one commit', commit)
        self.assertIn('In other profiles, in a git location, they stay uncommitted and one chat line says so', commit)

    def test_check_runs_twice_and_never_undoes(self):
        check = bullet(self.sec, 'The records check')
        for text in ('before and after the writer', 'without git', 'Old problems found before the writer are shown and the step goes on',
                     'only problems the step caused trigger one writer rerun', 'what remains is shown',
                     'A problem never undoes the take', 'The snapshot is kept on a rerun'):
            self.assertIn(text, check)


class RecordsRulesTest(unittest.TestCase):
    def test_define_size_kept(self):
        size = len(REPO.joinpath('l1-orchestration', 'phases', 'define.md').read_text(encoding='utf-8'))
        self.assertLessEqual(size, 14750, f'define.md: {size} characters')


class NoBlueprintCodeTest(unittest.TestCase):
    """The plugin no longer writes or reads docs/blueprint/ (docs/specs/my-agent/records-and-coder-notes.md, "Project records")."""

    SAYS_NOT_READ = ('not read', 'never', 'no trigger', 'not moved', 'not deleted', 'left alone')

    def test_no_plugin_file_writes_the_blueprint(self):
        found = []
        for path in sorted(REPO.rglob('*')):
            rel = path.relative_to(REPO)
            if not path.is_file() or rel.parts[0] in ('tests', 'docs') or '__pycache__' in rel.parts:
                continue
            try:
                lines = path.read_text(encoding='utf-8').splitlines()
            except UnicodeDecodeError:
                continue
            for n, line in enumerate(lines, 1):
                low = line.lower()
                if 'features.md' in low or ('docs/blueprint' in low and not any(m in low for m in self.SAYS_NOT_READ)):
                    found.append(f'{rel}:{n}')
        self.assertEqual(found, [])

    def test_blueprint_files_are_gone(self):
        for rel in ('l4-tools-guards/lib/ma_blueprint.py', 'l4-tools-guards/scripts/blueprint.py',
                    'l3-workers/blueprint-format.md', 'tests/test_blueprint.py'):
            self.assertFalse(REPO.joinpath(rel).exists(), rel)


class CoderNotesDesignTest(unittest.TestCase):
    """docs/specs/my-agent/records-and-coder-notes.md, "Coder notes": the dropped-approach line in the coder notes."""

    def section(self):
        arch = design()
        self.assertIn('### Coder notes', arch)
        part = arch[arch.index('### Coder notes'):]
        return part[:part.index('\nDetail (under')]

    def test_dropped_approach_line_form(self):
        sec = self.section()
        self.assertIn('`criterion <n>: <approach tried> → <why it failed>`', sec)
        self.assertIn('dropped because it did not work', sec)
        self.assertIn('`criterion 2, 3: …`', sec)

    def test_dropped_approach_lines_come_first(self):
        sec = self.section()
        self.assertIn('These lines come first in the notes part', sec)
        self.assertIn('the ones kept when the part is longer than 10 lines', sec)
        self.assertIn('It cuts an entry after 10 lines', sec)

    def test_other_dropped_approach_is_an_ordinary_note(self):
        self.assertIn('An approach dropped for another reason, or for no criterion, is an ordinary note', self.section())

    def test_rest_of_coder_notes_kept(self):
        sec = self.section()
        for text in ('in at most 10 lines', 'A unit with nothing to pass writes no notes part',
                     'appends the notes as written', '`## rev<rev> u<n> <name>`',
                     'no entry is replaced or removed', 'No other agent gets the file',
                     'the plan and the file list win'):
            self.assertIn(text, sec)


if __name__ == '__main__':
    unittest.main()
