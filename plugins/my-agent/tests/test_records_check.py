"""The records check: scripts/records.py, ma_records and l3-workers/records-format.md."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from helpers import L4, REPO, run_script
import ma_records

CONTRACT = REPO.parents[1] / 'docs' / 'specs' / 'my-scaffold' / 'project-layout.md'
FORMAT = REPO / 'l3-workers' / 'records-format.md'

RECORD = """# A decision
{extra}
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
ITEM = """# An item

- Kind: {kind}
- From: 261202-x

text
"""
README = """# Backlog

Open work.

- File name: `yyyy-mm-dd-slug.md`.
- More.
"""
UNITS = ma_records.UNITS_FILE

A = '2026-12-01-a.md'
B = '2026-12-02-b.md'
X = '2026-12-01-x.md'
C = '2026-12-03-c.md'


def record(status='accepted', title='A decision', extra=''):
    return RECORD.format(status=status, extra=extra).replace('# A decision', f'# {title}', 1)


def item(kind='next'):
    return ITEM.format(kind=kind)


def unit_list(*lines):
    return '# Project units\n\n' + ''.join(f'{l}\n' for l in lines)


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

    def flat(self):
        self.put(f'docs/decisions/{A}', record())
        self.put(f'docs/decisions/{B}', record())
        self.put('docs/decisions/_TEMPLATE.md', 'template\n')
        self.put(f'docs/backlog/{X}', item())
        self.put('docs/backlog/README.md', README)

    def with_units(self, *names):
        self.put(UNITS, unit_list(*[f'- Unit: {n} <- {n}/**' for n in (names or ('api', 'web'))]))

    def units(self):
        self.with_units('api', 'web')
        self.put(f'docs/decisions/api/{A}', record())
        self.put(f'docs/decisions/common/{B}', record())
        self.put('docs/decisions/_TEMPLATE.md', 'template\n')
        self.put(f'docs/backlog/web/{X}', item())
        self.put('docs/backlog/README.md', README)

    def run_(self, mode, loc=None):
        return run_script(L4 / 'scripts' / 'records.py', mode, '--loc', str(loc or self.loc), '--task', str(self.task),
                          env=self.env)

    def before(self):
        return self.run_('before')

    def after(self):
        return self.run_('after')

    def step_files(self):
        return json.loads((self.task / ma_records.STEP).read_text())['files']

    def problems(self, r):
        return [l for l in r.stdout.splitlines() if l.startswith('problem:')]

    def test_good_project_with_units(self):
        self.units()
        r = self.before()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.problems(r), [])
        self.assertIn('ok: decisions 2, backlog 1', r.stdout)
        self.assertIn(f'decisions: {self.dec} (units api, web; common; 2 records)', r.stdout)
        self.assertIn(f'backlog: {self.bl} (units api, web; common; 1 records)', r.stdout)
        self.assertTrue((self.task / ma_records.SNAPSHOT).exists())

    def test_good_flat_project(self):
        self.flat()
        r = self.before()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('ok: decisions 2, backlog 1', r.stdout)
        self.assertIn(f'decisions: {self.dec} (flat, 2 records)', r.stdout)
        self.assertNotIn('missing: docs/backlog/README.md', r.stdout)

    def test_names_not_of_the_form(self):
        self.flat()
        self.put('docs/decisions/2026-12-3-x.md', record())
        self.put('docs/decisions/001-x.md', record())
        self.put('docs/decisions/2026-13-40-x.md', record())
        self.put('docs/backlog/.gitkeep', '')
        r = self.before()
        self.assertEqual(r.returncode, 1)
        for n in ('2026-12-3-x.md', '001-x.md', '2026-13-40-x.md'):
            self.assertIn(f'problem: docs/decisions/{n} the file name is not of the form yyyy-mm-dd-<slug>.md', r.stdout)
        self.assertEqual(len(self.problems(r)), 3, r.stdout)

    def test_name_used_twice_anywhere(self):
        self.units()
        self.put('docs/backlog/common/' + A, item())
        r = self.before()
        self.assertEqual(r.returncode, 1)
        lines = [l for l in r.stdout.splitlines() if 'also used' in l]
        self.assertEqual(lines, [f'problem: docs/backlog/common/{A} the name is also used by docs/decisions/api/{A}'])

    def test_units_project_misplaced_records(self):
        self.units()
        self.put(f'docs/decisions/{C}', record())
        self.put(f'docs/decisions/billing/{C}', record())
        r = self.before()
        self.assertEqual(r.returncode, 1)
        self.assertIn(f'problem: docs/decisions/{C} a record directly in docs/decisions/ of a project with a unit list',
                      r.stdout)
        self.assertIn('problem: docs/decisions/billing/ the folder is neither common/ nor a listed unit', r.stdout)
        self.assertNotIn(f'billing/{C} the', r.stdout)      # the files of that folder are not read as records

    def test_flat_project_subfolder_files_are_not_records(self):
        self.flat()
        self.put(f'docs/decisions/common/{C}', record())
        r = self.before()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/decisions/common/ a subfolder in a project without a unit list '
                      '(its files are not records)', r.stdout)
        self.assertIn(f'(flat, 2 records)', r.stdout)

    def test_other_readme_and_template_files_are_not_of_the_form_flat(self):
        self.flat()
        self.before()
        for rel in ('docs/decisions/README.md', 'docs/backlog/_TEMPLATE.md'):
            self.put(rel, 'x\n')
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        for rel in ('docs/decisions/README.md', 'docs/backlog/_TEMPLATE.md'):
            self.assertIn(f'problem: {rel} the file name is not of the form yyyy-mm-dd-<slug>.md', r.stdout)
        self.assertNotIn('docs/decisions/_TEMPLATE.md', r.stdout)

    def test_other_readme_and_template_files_are_not_of_the_form_with_units(self):
        self.units()
        self.before()
        rels = ('docs/decisions/common/README.md', 'docs/backlog/web/_TEMPLATE.md', 'docs/decisions/README.md')
        for rel in rels:
            self.put(rel, 'x\n')
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        for rel in rels:
            self.assertIn(f'problem: {rel} the file name is not of the form yyyy-mm-dd-<slug>.md', r.stdout)

    def test_old_readme_in_a_unit_folder_is_old_not_a_step_problem(self):
        self.units()
        self.put('docs/decisions/common/README.md', 'x\n')
        self.before()
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_unit_list_lines_not_of_the_form(self):
        self.put(UNITS, unit_list('- Unit: web <- apps/web/**', '- Unit: common <- x/**', '- Unit: My App <- a/**',
                                  '- Unit: a/b <- a/**', '- Unit: api <-', '- Unit: api <- svc/**, libs/**',
                                  '- Unit: api <- again/**'))
        self.put(f'docs/decisions/web/{A}', record())
        r = self.before()
        self.assertEqual(r.returncode, 1)
        out = r.stdout
        for n in (4, 5, 6, 7):
            self.assertIn(f'problem: {UNITS}:{n} the unit line is not of the form', out)
        self.assertIn(f'problem: {UNITS}:9 the unit api is also named on line 8', out)
        self.assertNotIn('neither common/ nor a listed unit', out)           # web is valid, so its folder is
        self.assertIn('units web, api; common; 1 records', out)

    def test_empty_unit_list(self):
        self.put(UNITS, '# Project units\n')
        self.put(f'docs/decisions/common/{A}', record())
        self.put(f'docs/decisions/{B}', record())
        r = self.before()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(f'problem: {UNITS} the unit list has no unit lines', r.stdout)
        self.assertIn(f'problem: docs/decisions/{B} a record directly in docs/decisions/', r.stdout)
        self.assertIn('common; 1 records', r.stdout)
        self.assertNotIn('Traceback', r.stdout + r.stderr)

    def test_listed_unit_without_folder(self):
        self.with_units('api')
        self.put(f'docs/decisions/common/{A}', record())
        r = self.before()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(self.problems(r), [])
        self.put(f'docs/decisions/api/{B}', record())
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(f'wrote: docs/decisions/api/{B}', r.stdout)

    def test_step_creating_a_top_folder_is_a_problem(self):
        self.with_units('api')
        self.dec.rmdir()
        r = self.before()
        self.assertIn('missing: docs/decisions/ (nothing is written there; the folder is not created)', r.stdout)
        self.put(f'docs/decisions/api/{B}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/decisions/ the folder was created by the step', r.stdout)

    def test_form_of_an_existing_record(self):
        self.units()
        self.put(f'docs/decisions/api/{C}', record(title='001: x'))
        self.put('docs/decisions/api/2026-12-04-d.md', record(extra='\n- Date: 2026-12-04'))
        self.put('docs/decisions/api/2026-12-05-e.md', record('done'))
        self.put('docs/decisions/api/2026-12-06-f.md', record('superseded (→ 7)'))
        r = self.before()
        self.assertEqual(r.returncode, 1)
        out = r.stdout
        self.assertIn(f'problem: docs/decisions/api/{C}:1 the title has a number', out)
        self.assertIn('problem: docs/decisions/api/2026-12-04-d.md has a `- Date:` line', out)
        self.assertIn('problem: docs/decisions/api/2026-12-05-e.md the line after the title is not `- Status:` '
                      'with one value', out)
        self.assertIn('problem: docs/decisions/api/2026-12-06-f.md the line after the title is not', out)

    def test_form_problems_of_a_new_record_are_problems_old_ones_are_old(self):
        self.units()
        bad = record('done')
        self.put(f'docs/decisions/api/{C}', bad)
        self.assertEqual(self.before().returncode, 1)
        self.put('docs/decisions/api/2026-12-04-d.md', bad)
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/decisions/api/2026-12-04-d.md the line after the title', r.stdout)
        self.assertIn(f'old problem: docs/decisions/api/{C} the line after the title', r.stdout)
        self.assertNotIn(f'\nproblem: docs/decisions/api/{C}', r.stdout)
        (self.dec / 'api' / '2026-12-04-d.md').unlink()
        # the old problem alone does not fail after
        self.put('docs/decisions/api/2026-12-04-d.md', record())
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_unit_list_problem_before_is_old_after(self):
        self.units()
        self.put(UNITS, unit_list('- Unit: api <- api/**', '- Unit: Bad <- x'))
        self.assertEqual(self.before().returncode, 1)
        self.put(f'docs/decisions/api/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(f'old problem: {UNITS}:4 the unit line is not of the form', r.stdout)
        self.put(UNITS, unit_list('- Unit: api <- api/**', '- Unit: Bad <- x', '- Unit: Worse <- y'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn(f'\nproblem: {UNITS}:5 the unit line is not of the form', r.stdout)

    def test_item_kind_and_from(self):
        self.units()
        self.put('docs/backlog/web/2026-12-02-a.md', '# a\n\n- From: t\n\ntext\n')
        self.put('docs/backlog/web/2026-12-03-b.md', item('later'))
        self.put('docs/backlog/common/2026-12-04-c.md', '# c\n\n- Kind: next\n\ntext\n')
        out = self.before().stdout
        self.assertIn('problem: docs/backlog/web/2026-12-02-a.md has no `- Kind:`', out)
        self.assertIn('problem: docs/backlog/web/2026-12-03-b.md `- Kind:` is `later`', out)
        self.assertIn('problem: docs/backlog/common/2026-12-04-c.md has no `- From:`', out)

    def test_new_records_and_items_need_no_numbering(self):
        self.flat()
        self.before()
        self.put(f'docs/decisions/{C}', record())
        self.put('docs/backlog/2026-01-31-old-date.md', item())
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(f'wrote: docs/decisions/{C}', r.stdout)
        self.assertIn('ok: decisions +1, backlog +1', r.stdout)

    def test_backlog_readme_change_is_a_problem(self):
        self.flat()
        self.before()
        self.put('docs/backlog/README.md', README + 'more\n')
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/backlog/README.md was changed', r.stdout)
        self.put('docs/backlog/README.md', README)
        (self.bl / 'README.md').unlink()
        r = self.after()
        self.assertNotIn('README.md was created', r.stdout)
        self.assertIn('problem: docs/backlog/README.md was deleted', r.stdout)
        self.assertEqual(r.returncode, 1)

    def test_folder_inside_a_unit_folder_is_a_step_problem(self):
        self.units()
        self.before()
        self.put(f'docs/decisions/api/old/{C}', record())
        self.put(f'docs/backlog/common/deep/er/{X}', item())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('problem: docs/decisions/api/old/ the folder is neither common/ nor a listed unit', r.stdout)
        self.assertIn('problem: docs/backlog/common/deep/er/ the folder is neither', r.stdout)
        self.assertNotIn('wrote: docs/decisions/api/old', r.stdout)

    def test_new_file_in_an_old_unrecorded_subfolder_is_a_step_problem(self):
        self.flat()
        self.put(f'docs/decisions/misc/{C}', record())
        self.before()
        self.put(f'docs/decisions/misc/{A}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(f'\nproblem: docs/decisions/misc/{A}', r.stdout)
        self.assertIn('old problem: docs/decisions/misc/ a subfolder', r.stdout)

    def test_unlisted_subfolder_empty_or_with_other_files_is_reported(self):
        self.units()
        (self.dec / 'empty').mkdir()
        self.put('docs/backlog/notes/readme.txt', 'x\n')
        r = self.before()
        self.assertEqual(r.returncode, 1)
        self.assertIn('problem: docs/decisions/empty/ the folder is neither common/ nor a listed unit', r.stdout)
        self.assertIn('problem: docs/backlog/notes/ the folder is neither common/ nor a listed unit', r.stdout)

    def test_unreadable_subfolder_does_not_crash(self):
        self.units()
        locked = self.dec / 'api' / 'locked'
        locked.mkdir()
        locked.chmod(0)
        try:
            r = self.before()
        finally:
            locked.chmod(0o755)
        self.assertIn(r.returncode, (0, 1), r.stderr)
        self.assertNotIn('Traceback', r.stderr)

    def test_off_in_the_data_folder(self):
        data = self.root / 'data'
        data.mkdir()
        r = self.run_('before', loc=data)
        self.assertEqual(r.returncode, 0)
        self.assertIn('records: off (the task location is the data folder)', r.stdout)
        self.assertFalse((self.task / ma_records.SNAPSHOT).exists())
        self.assertEqual(self.run_('after', loc=data).returncode, 0)

    def test_status_line_only(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, record(f'superseded (→ {C})'))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(f'changed: {old} (status line)', r.stdout)
        self.assertIn(old, self.step_files())
        self.put(old, record('proposed'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('something other than `superseded (→ <file name>)`', r.stdout)
        self.put(old, record(f'superseded (→ {C})').replace('\nc\n', '\nchanged\n'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn('beyond its status line', r.stdout)

    def partial_old(self, *lines, status='accepted'):
        """The old record with the given extra lines right under its status line."""
        text = record(status)
        return text.replace(f'- Status: {status}\n', f'- Status: {status}\n' + ''.join(f'{l}\n' for l in lines), 1)

    def test_partial_supersede_line_is_allowed(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, self.partial_old(f'- Superseded in part by {C}'))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(f'changed: {old} (superseded in part)', r.stdout)
        self.assertIn(old, self.step_files())
        self.assertEqual(self.step_files()[old], hashlib.sha256((self.loc / old).read_bytes()).hexdigest())
        self.assertIn(self.loc / old, ma_records.exempt(self.loc, self.task))

    def test_partial_line_without_bullet_is_allowed(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, self.partial_old(f'Superseded in part by {C}'))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(f'changed: {old} (superseded in part)', r.stdout)

    def test_partial_line_naming_a_record_not_added(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(f'docs/decisions/common/{C}', record())
        for name in (B, '2026-12-09-nowhere.md'):
            self.put(old, self.partial_old(f'- Superseded in part by {name}'))
            r = self.after()
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn('not a record the step added', r.stdout)

    def test_partial_line_with_another_change(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, self.partial_old(f'- Superseded in part by {C}').replace('\nc\n', '\nchanged\n'))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('beyond its status line', r.stdout)

    def test_second_partial_line_for_the_same_record(self):
        self.units()
        old = f'docs/decisions/api/{A}'
        self.put(old, self.partial_old(f'- Superseded in part by {C}'))
        self.before()
        self.put(old, self.partial_old(f'- Superseded in part by {C}', f'- Superseded in part by {C}'))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('already names', r.stdout)

    def test_two_inserted_partial_lines_for_one_record(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, self.partial_old(f'- Superseded in part by {C}', f'Superseded in part by {C}'))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('already names', r.stdout)

    def test_partial_line_after_a_heading_is_beyond(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, record().replace('## Consequences\n', f'## Consequences\n- Superseded in part by {C}\n', 1))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('beyond its status line', r.stdout)

    def test_invalid_status_with_a_valid_partial_line_is_not_exempt(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, self.partial_old(f'- Superseded in part by {C}', status='proposed'))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('something other than `superseded (→ <file name>)`', r.stdout)
        self.assertNotIn(old, self.step_files())

    def test_final_newline_removed_from_an_existing_record(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, record().rstrip('\n'))
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('beyond its status line', r.stdout)

    def test_partial_line_with_a_dropped_final_newline_is_beyond(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, self.partial_old(f'- Superseded in part by {C}').rstrip('\n'))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('beyond its status line', r.stdout)
        self.assertNotIn(old, self.step_files())

    def test_status_pointer_with_crlf_endings_is_beyond(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        (self.loc / old).write_bytes(record(f'superseded (→ {C})').replace('\n', '\r\n').encode('utf-8'))
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('beyond its status line', r.stdout)
        self.assertNotIn(old, self.step_files())

    def test_superseded_pointer_must_be_a_new_record(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, record(f'superseded (→ {B})'))             # B existed before the step
        self.put(f'docs/decisions/common/{C}', record())
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(f'{old}:3 `superseded (→ {B})` names {B}, not a record the step added', r.stdout)
        self.put(old, record('superseded (→ 2026-12-09-nowhere.md)'))
        r = self.after()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('not a record the step added', r.stdout)
        self.put(old, record(f'superseded (→ {C})'))
        self.assertEqual(self.after().returncode, 0)

    def test_existing_item_unchanged_and_deleted_record(self):
        self.units()
        self.before()
        self.put(f'docs/backlog/web/{X}', item().replace('text', 'edited'))
        self.assertIn('an existing item was changed', self.after().stdout)
        self.put(f'docs/backlog/web/{X}', item())
        (self.dec / 'common' / B).unlink()
        r = self.after()
        self.assertEqual(r.returncode, 1)
        self.assertIn(f'problem: docs/decisions/common/{B} was deleted', r.stdout)

    def test_without_git(self):
        self.flat()
        self.assertFalse((self.loc / '.git').exists())
        self.before()
        self.put(f'docs/decisions/{C}', record())
        self.assertEqual(self.after().returncode, 0)

    def test_edits_before_the_snapshot_not_judged(self):
        self.units()
        self.put(f'docs/decisions/api/{A}', record() + '\nSuperseded in part by 2026-12-02-b.md.\n')
        self.put(f'docs/backlog/web/{X}', item().replace('text', 'planned edit'))
        self.before()
        r = self.after()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('ok: decisions +0, backlog +0', r.stdout)

    def test_nothing_written(self):
        self.units()
        self.before()
        r = self.after()
        self.assertEqual(r.returncode, 0)
        self.assertIn('ok: decisions +0, backlog +0', r.stdout)
        self.assertEqual(self.step_files(), {})

    def test_new_record_lines_without_template(self):
        self.flat()
        (self.dec / '_TEMPLATE.md').unlink()
        self.before()
        self.put(f'docs/decisions/{C}', record())
        self.assertEqual(self.after().returncode, 0)
        self.put(f'docs/decisions/{C}', record().replace('## Consequences\n\nq\n', ''))
        self.assertEqual(self.after().returncode, 1)
        self.put(f'docs/decisions/{C}', record('proposed | accepted'))
        self.assertEqual(self.after().returncode, 1)

    def test_old_blueprint_untouched(self):
        self.flat()
        bp = self.loc / 'docs' / 'blueprint'
        bp.mkdir()
        f = bp / 'features.md'
        f.write_text('# Features\n', encoding='utf-8')
        mtime = f.stat().st_mtime_ns
        out = self.before().stdout + self.after().stdout
        self.assertNotIn('blueprint', out)
        self.assertEqual((f.read_text(), f.stat().st_mtime_ns), ('# Features\n', mtime))

    def test_snapshot_kept_on_rerun(self):
        self.units()
        self.before()
        first = (self.task / ma_records.SNAPSHOT).read_text()
        self.put(f'docs/decisions/common/{C}', record())
        r = self.before()
        self.assertIn('snapshot: kept', r.stdout)
        self.assertIn(f'wrote: docs/decisions/common/{C}', r.stdout)
        self.assertEqual((self.task / ma_records.SNAPSHOT).read_text(), first)

    def test_step_list_has_only_allowed_files(self):
        self.units()
        self.before()
        old = f'docs/decisions/api/{A}'
        self.put(old, record(f'superseded (→ {C})'))
        self.put(f'docs/decisions/common/{C}', record())
        self.put('docs/backlog/common/2026-12-04-n.md', item())
        self.put('docs/backlog/README.md', README + 'changed\n')
        self.put(f'docs/backlog/web/{X}', item().replace('text', 'forbidden'))
        r = self.after()
        self.assertEqual(r.returncode, 1)
        files = self.step_files()
        self.assertEqual(sorted(files), ['docs/backlog/common/2026-12-04-n.md', old, f'docs/decisions/common/{C}'])
        self.assertEqual(files[f'docs/decisions/common/{C}'],
                         hashlib.sha256((self.dec / 'common' / C).read_bytes()).hexdigest())

    def test_exempt_by_content_in_a_unit_folder(self):
        self.units()
        self.before()
        new = self.dec / 'api' / C
        self.put(f'docs/decisions/api/{C}', record())
        self.put(f'docs/decisions/api/{A}', record(f'superseded (→ {C})'))
        self.after()
        got = ma_records.exempt(self.loc, self.task)
        self.assertIsNone(got[new])
        self.assertIsInstance(got[self.dec / 'api' / A], float)
        self.put(f'docs/decisions/api/{C}', record() + 'more\n')
        self.assertNotIn(new, ma_records.exempt(self.loc, self.task))

    def test_bad_arguments(self):
        r = run_script(L4 / 'scripts' / 'records.py', 'after', '--loc', str(self.loc), '--task', str(self.task),
                       env=self.env)
        self.assertEqual(r.returncode, 2)                   # no snapshot
        r = run_script(L4 / 'scripts' / 'records.py', 'before', '--loc', str(self.root / 'nowhere'),
                       '--task', str(self.task), env=self.env)
        self.assertEqual(r.returncode, 2)

    def test_writer_roots(self):
        self.units()
        roots = {str(p.relative_to(self.loc)) for p in ma_records.folders(self.loc)}
        self.assertEqual(roots, {f'docs/{t}/{u}' for t in ('decisions', 'backlog') for u in ('common', 'api', 'web')})
        self.assertIsNone(ma_records.folders(self.root / 'data', str(self.root / 'data')))


class FormatFileTest(unittest.TestCase):
    def setUp(self):
        self.text = FORMAT.read_text(encoding='utf-8')
        self.contract = CONTRACT.read_text(encoding='utf-8')

    def test_format_file_matches_the_contract(self):
        for line in ('# <Decision title>', '- Status: proposed | accepted | superseded (→ <file name>)',
                     '## Context', '## Decision', '## Alternatives considered', '## Consequences',
                     'Superseded in part by <file name>', 'yyyy-mm-dd-<slug>.md', '- Kind:', '- From:'):
            self.assertIn(line, self.contract)
            self.assertIn(line, self.text, line)
        self.assertNotIn('- Date: YYYY', self.text)
        self.assertNotIn('numbering', self.text)
        self.assertIn('`next`', self.text)
        self.assertIn('`review`', self.text)
        self.assertIn('docs/specs/my-scaffold/project-layout.md', self.text)
        self.assertIn('relative to the repository root', self.text)

    def test_format_file_partial_supersede_rule(self):
        self.assertIn('- Superseded in part by <file name>', self.text)
        self.assertIn('add no second line', self.text)
        self.assertIn('(superseded in part)', self.text)
        self.assertNotIn('the records step does not add it', self.text)
        self.assertNotIn('keeps its status and gets the line', self.text)
        self.assertIn('in the folder of a unit other than the task\'s', self.text)
        self.assertNotIn('in another unit\'s folder than', self.text)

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
