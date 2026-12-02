"""The records check: scripts/records.py, ma_records and l3-workers/records-format.md."""
import json
import tempfile
import unittest
from pathlib import Path

from helpers import L4, REPO, run_script
import ma_records

CONTRACT = REPO.parents[1] / 'docs' / 'specs' / 'my-scaffold' / 'project-layout.md'
FORMAT = REPO / 'l3-workers' / 'records-format.md'

RECORD = """# {n}: A decision

- Date: 2026-12-02
- Status: {status}

## Context

c

## Decision

d

## Alternatives considered

a

## Consequences

q
"""
ITEM = """# {n}: An item

- Kind: {kind}
- From: 261202-x

text
"""
README = """# Backlog

Open work.

- File name: `NNN-slug.md`. The next item takes the number after the highest one. The highest number used so far is {n}.
- More.
"""


def record(n, status='accepted'):
    return RECORD.format(n=n, status=status)


def item(n, kind='next'):
    return ITEM.format(n=n, kind=kind)


class RecordsCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.loc = self.root / 'proj'
        self.dec = self.loc / 'docs' / 'decisions'
        self.bl = self.loc / 'docs' / 'backlog'
        self.dec.mkdir(parents=True)
        self.bl.mkdir(parents=True)
        self.task = self.root / 'task'
        self.task.mkdir()
        self.env = {'MA_DATA_DIR': str(self.root / 'data')}

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, rel, text):
        p = self.loc / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')

    def base(self):
        self.put('docs/decisions/001-a.md', record('001'))
        self.put('docs/decisions/002-b.md', record('002'))
        self.put('docs/decisions/_TEMPLATE.md', 'template\n')
        self.put('docs/backlog/001-x.md', item('001'))
        self.put('docs/backlog/README.md', README.format(n='001'))

    def run_(self, mode, loc=None):
        return run_script(L4 / 'scripts' / 'records.py', mode, '--loc', str(loc or self.loc), '--task', str(self.task),
                          env=self.env)

    def before(self):
        return self.run_('before')

    def after(self):
        return self.run_('after')

    def step_files(self):
        return json.loads((self.task / ma_records.STEP).read_text())['files']

    def test_good_folders_ok(self):
        self.base()
        r = self.before()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('ok: decisions 2, backlog 1', r.stdout)
        self.assertIn('(highest 002)', r.stdout)
        self.assertTrue((self.task / ma_records.SNAPSHOT).exists())

    def test_bad_names_and_skipped_files(self):
        self.base()
        self.put('docs/decisions/12-x.md', record('012'))
        self.put('docs/backlog/012_X.md', item('012'))
        self.put('docs/backlog/.gitkeep', '')
        r = self.before()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/decisions/12-x.md', r.stdout)
        self.assertIn('problem: docs/backlog/012_X.md', r.stdout)
        self.assertNotIn('_TEMPLATE', r.stdout.split('problem')[-1] if 'problem' in r.stdout else '')
        self.assertNotIn('problem: docs/backlog/README.md', r.stdout)
        self.assertNotIn('.gitkeep', r.stdout)

    def test_number_used_twice(self):
        self.base()
        self.put('docs/decisions/002-c.md', record('002'))
        r = self.before()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/decisions/002-c.md the number 002 is also used', r.stdout)

    def test_item_kind_and_from(self):
        self.base()
        self.put('docs/backlog/002-a.md', '# 002: a\n\n- From: t\n\ntext\n')
        self.put('docs/backlog/003-b.md', item('003', kind='later'))
        self.put('docs/backlog/004-c.md', '# 004: c\n\n- Kind: next\n\ntext\n')
        self.put('docs/backlog/README.md', README.format(n='004'))
        out = self.before().stdout
        self.assertIn('problem: docs/backlog/002-a.md has no `- Kind:`', out)
        self.assertIn('problem: docs/backlog/003-b.md `- Kind:` is `later`', out)
        self.assertIn('problem: docs/backlog/004-c.md has no `- From:`', out)

    def test_numbering_line_lower_than_highest_item(self):
        self.base()
        self.put('docs/backlog/005-z.md', item('005'))
        r = self.before()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/backlog/README.md:5 the numbering line 001 is lower than the highest item 005',
                      r.stdout)

    def test_new_record_number_and_first_record(self):
        self.base()
        self.before()
        self.put('docs/decisions/003-c.md', record('003'))
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('wrote: docs/decisions/003-c.md', r.stdout)
        self.assertIn('ok: decisions +1, backlog +0', r.stdout)
        (self.dec / '003-c.md').unlink()
        self.put('docs/decisions/005-gap.md', record('005'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('the number is 005, the next one is 003', r.stdout)
        (self.dec / '005-gap.md').unlink()
        self.put('docs/decisions/002-again.md', record('002'))
        self.assertEqual(self.after().returncode, 1)

    def test_first_record_in_empty_folder(self):
        self.assertIn('(empty, next 001)', self.before().stdout)
        self.put('docs/decisions/001-a.md', record('001'))
        self.assertEqual(self.after().returncode, 0)
        (self.dec / '001-a.md').unlink()
        self.put('docs/decisions/002-a.md', record('002'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('the next one is 001', r.stdout)

    def test_new_item_number_and_numbering_line(self):
        self.base()
        self.put('docs/backlog/README.md', README.format(n='005'))
        self.before()
        self.put('docs/backlog/005-old.md', item('005'))     # at the numbering line: not after it
        r = self.after()
        self.assertIn('is not after 005', r.stdout)
        self.assertEqual(r.returncode, 1)
        (self.bl / '005-old.md').unlink()
        self.put('docs/backlog/006-new.md', item('006'))
        r = self.after()
        self.assertEqual(r.returncode, 1)                    # the line is not raised
        self.assertIn('the numbering line 005 is lower than the highest item 006', r.stdout)
        self.put('docs/backlog/README.md', README.format(n='006'))
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('changed: docs/backlog/README.md (numbering line 005 → 006)', r.stdout)
        self.assertIn('ok: decisions +0, backlog +1', r.stdout)

    def test_numbering_line_missing_uses_highest_file(self):
        self.base()
        self.put('docs/backlog/README.md', '# Backlog\n\nNo numbering here.\n')
        self.before()
        self.put('docs/backlog/002-new.md', item('002'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('has no numbering line', r.stdout)
        self.put('docs/backlog/README.md', '# Backlog\n\nNo numbering here.\n\nThe highest number used so far is 002.\n')
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('numbering line none → 002', r.stdout)

    def test_backlog_readme_missing(self):
        self.base()
        (self.bl / 'README.md').unlink()
        r = self.before()
        self.assertIn('missing: docs/backlog/README.md (no numbering line is written)', r.stdout)
        self.put('docs/backlog/002-new.md', item('002'))
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.put('docs/backlog/README.md', README.format(n='002'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/backlog/README.md was created by the step', r.stdout)

    def test_missing_folder_not_created(self):
        self.put('docs/decisions/001-a.md', record('001'))
        (self.bl).rmdir()
        r = self.before()
        self.assertIn('missing: docs/backlog/ (nothing is written there; the folder is not created)', r.stdout)
        self.put('docs/backlog/001-x.md', item('001'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/backlog/ the folder was created by the step', r.stdout)

    def test_off_in_the_data_folder(self):
        data = self.root / 'data'
        data.mkdir()
        r = self.run_('before', loc=data)
        self.assertEqual(r.returncode, 0)
        self.assertIn('records: off (the task location is the data folder)', r.stdout)
        self.assertFalse((self.task / ma_records.SNAPSHOT).exists())
        self.assertEqual(self.run_('after', loc=data).returncode, 0)

    def test_status_line_only(self):
        self.base()
        self.before()
        self.put('docs/decisions/001-a.md', record('001', 'superseded (→ 003)'))
        self.put('docs/decisions/003-c.md', record('003'))
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('changed: docs/decisions/001-a.md (status line)', r.stdout)
        self.put('docs/decisions/001-a.md', record('001', 'proposed'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('something other than `superseded (→ NNN)`', r.stdout)
        self.put('docs/decisions/001-a.md', record('001', 'superseded (→ 003)').replace('\nc\n', '\nchanged\n'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('beyond its status line', r.stdout)

    def test_superseded_pointer_must_be_a_new_record(self):
        self.base()
        self.before()
        self.put('docs/decisions/001-a.md', record('001', 'superseded (→ 002)'))   # 002 existed before the step
        self.put('docs/decisions/003-c.md', record('003'))
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('not a record the step added', r.stdout)
        self.put('docs/decisions/001-a.md', record('001', 'superseded (→ 009)'))   # 009 does not exist
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('not a record the step added', r.stdout)
        self.put('docs/decisions/001-a.md', record('001', 'superseded (→ 003)'))
        self.assertEqual(self.after().returncode, 0)

    def test_existing_item_and_readme_unchanged(self):
        self.base()
        self.before()
        self.put('docs/backlog/001-x.md', item('001').replace('text', 'edited'))
        self.assertIn('an existing item was changed', self.after().stdout)
        self.put('docs/backlog/001-x.md', item('001'))
        self.put('docs/backlog/README.md', README.format(n='001').replace('More.', 'Other.'))
        self.assertIn('beyond the number in the numbering line', self.after().stdout)
        self.put('docs/backlog/README.md', README.format(n='001'))
        (self.dec / '002-b.md').unlink()
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/decisions/002-b.md was deleted', r.stdout)

    def test_without_git(self):
        self.base()
        self.assertFalse((self.loc / '.git').exists())
        self.before()
        self.put('docs/decisions/003-c.md', record('003'))
        self.assertEqual(self.after().returncode, 0)

    def test_edits_before_the_snapshot_not_judged(self):
        self.base()
        self.put('docs/decisions/001-a.md', record('001', 'accepted') + '\nSuperseded in part by 002.\n')
        self.put('docs/backlog/001-x.md', item('001').replace('text', 'planned edit'))
        self.before()
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('ok: decisions +0, backlog +0', r.stdout)

    def test_old_problems_do_not_fail_after(self):
        self.base()
        self.put('docs/backlog/002-bad.md', '# 002: bad\n\ntext\n')
        self.put('docs/backlog/README.md', README.format(n='002'))
        self.assertEqual(self.before().returncode, 1)
        self.put('docs/decisions/003-c.md', record('003'))
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('old problem: docs/backlog/002-bad.md has no `- Kind:`', r.stdout)

    def test_nothing_written(self):
        self.base()
        self.before()
        r = self.after()
        self.assertEqual(r.returncode, 0)
        self.assertIn('ok: decisions +0, backlog +0', r.stdout)
        self.assertEqual(self.step_files(), {})

    def test_new_record_lines_without_template(self):
        self.base()
        (self.dec / '_TEMPLATE.md').unlink()
        self.before()
        self.put('docs/decisions/003-c.md', record('003'))
        self.assertEqual(self.after().returncode, 0)
        self.put('docs/decisions/003-c.md', record('003').replace('## Consequences\n\nq\n', ''))
        self.assertEqual(self.after().returncode, 1)
        self.put('docs/decisions/003-c.md', record('003', 'proposed | accepted'))
        self.assertEqual(self.after().returncode, 1)

    def test_old_blueprint_untouched(self):
        self.base()
        bp = self.loc / 'docs' / 'blueprint'
        bp.mkdir()
        f = bp / 'features.md'
        f.write_text('# Features\n', encoding='utf-8')
        mtime = f.stat().st_mtime_ns
        out = self.before().stdout + self.after().stdout
        self.assertNotIn('blueprint', out)
        self.assertEqual((f.read_text(), f.stat().st_mtime_ns), ('# Features\n', mtime))

    def test_snapshot_kept_on_rerun(self):
        self.base()
        self.before()
        first = (self.task / ma_records.SNAPSHOT).read_text()
        self.put('docs/decisions/003-c.md', record('003'))
        r = self.before()
        self.assertIn('snapshot: kept', r.stdout)
        self.assertIn('wrote: docs/decisions/003-c.md', r.stdout)
        self.assertEqual((self.task / ma_records.SNAPSHOT).read_text(), first)

    def test_step_list_has_only_allowed_files(self):
        self.base()
        self.before()
        self.put('docs/decisions/001-a.md', record('001', 'superseded (→ 003)'))
        self.put('docs/decisions/003-c.md', record('003'))
        self.put('docs/backlog/002-n.md', item('002'))
        self.put('docs/backlog/README.md', README.format(n='002'))
        self.put('docs/backlog/001-x.md', item('001').replace('text', 'forbidden'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        files = self.step_files()
        self.assertEqual(sorted(files), ['docs/backlog/002-n.md', 'docs/backlog/README.md',
                                         'docs/decisions/001-a.md', 'docs/decisions/003-c.md'])
        import hashlib
        self.assertEqual(files['docs/decisions/003-c.md'],
                         hashlib.sha256((self.dec / '003-c.md').read_bytes()).hexdigest())

    def test_exempt_by_content(self):
        self.base()
        self.before()
        self.put('docs/decisions/003-c.md', record('003'))
        self.put('docs/decisions/001-a.md', record('001', 'superseded (→ 003)'))
        self.after()
        got = ma_records.exempt(self.loc, self.task)
        self.assertIsNone(got[self.dec / '003-c.md'])
        self.assertIsInstance(got[self.dec / '001-a.md'], float)
        self.put('docs/decisions/003-c.md', record('003') + 'more\n')
        self.assertNotIn(self.dec / '003-c.md', ma_records.exempt(self.loc, self.task))

    def test_bad_arguments(self):
        r = run_script(L4 / 'scripts' / 'records.py', 'after', '--loc', str(self.loc), '--task', str(self.task),
                       env=self.env)
        self.assertEqual(r.returncode, 2)                   # no snapshot
        r = run_script(L4 / 'scripts' / 'records.py', 'before', '--loc', str(self.root / 'nowhere'),
                       '--task', str(self.task), env=self.env)
        self.assertEqual(r.returncode, 2)


class FormatFileTest(unittest.TestCase):
    def setUp(self):
        self.text = FORMAT.read_text(encoding='utf-8')
        self.contract = CONTRACT.read_text(encoding='utf-8')

    def test_format_file_matches_the_contract(self):
        for line in ('# NNN: <Decision title>', '- Date: YYYY-MM-DD',
                     '- Status: proposed | accepted | superseded (→ NNN)',
                     '## Context', '## Decision', '## Alternatives considered', '## Consequences',
                     'The highest number used so far is NNN.', '- Kind:', '- From:'):
            self.assertIn(line, self.contract)
            self.assertIn(line, self.text, line)
        self.assertIn('`next`', self.text)
        self.assertIn('`review`', self.text)
        self.assertIn('docs/specs/my-scaffold/project-layout.md', self.text)
        self.assertIn('relative to the repository root', self.text)

    def test_format_file_rules(self):
        t = self.text
        for phrase in ('at most one new record', 'one per `Change it`', '`accepted`',
                       'never edit an existing item', 'no record twice',
                       'one chat line', 'changed only part of',
                       'SHOULD-FIX or NITPICK of `review.md` still open',
                       'declined in `## Decisions`', '`Scope change:`', 'the task ID'):
            self.assertIn(phrase, t, phrase)


if __name__ == '__main__':
    unittest.main()
