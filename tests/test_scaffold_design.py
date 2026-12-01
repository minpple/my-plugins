"""The my-scaffold design folder holds its README table and four topic files, and every citation of it names what exists.

The checks are functions of a root folder, so the same code runs on the real tree and on temporary trees:
- the folder holds exactly the README and the four topic files, with lowercase hyphenated names;
- the README table and the files match one to one, and each Sections cell names section titles of its file;
- each topic file has a `Detail:` line whose backticked paths exist, and each file is at most 15,000 characters;
- a citation of a folder file (inside the folder, or from a tracked file outside it) names an existing file and
  existing section titles, with the same title rule as the design files of my-agent;
- the design files never write the specs folder of a set-up project as a path of this repository's design files.
"""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DESIGN = REPO / 'docs' / 'specs' / 'my-scaffold'
README = 'README.md'
OVERVIEW = 'overview.md'
PROCEDURE = 'procedure.md'
CREATED = 'created-files.md'
LAYOUT = 'project-layout.md'
TOPICS = [OVERVIEW, PROCEDURE, CREATED, LAYOUT]
FILES = [README] + TOPICS
LIMIT = 15000
HEADER = '| File | Sections | Topic |'
SKIPPED_FOLDERS = ('docs/decisions/', 'docs/backlog/', 'docs/archive/')     # and the plugin folders of docs/specs/
THIS_FILE = 'tests/test_scaffold_design.py'     # holds the planted forms as data

HEADING = re.compile(r'^(#{1,6})\s+(.*?)\s*$')
BOLD_LABEL = re.compile(r'\*\*(.+?)\*\*')
LIST_OR_ROW_MARK = re.compile(r'^\s*(?:[-*+]\s+|\d+[.)]\s+|\|\s*)*')
TOPIC_NAME = re.compile(r'^[a-z]+(?:-[a-z]+)*\.md$')
INSIDE_CITATION = re.compile(r'(?<![/\w-])([A-Za-z0-9_-]+)\.md`?((?:,\s*"[^"\n]+")+)')
OUTSIDE_CITATION = re.compile(r'docs/specs/my-scaffold/([A-Za-z0-9_-]+)\.md`?((?:,\s*"[^"\n]+")*)')
ANY_SPECS_PATH = re.compile(r'docs/specs/((?:[A-Za-z0-9_-]+/)?[A-Za-z0-9_-]+)\.md')
QUOTED = re.compile(r'"([^"]+)"')
BACKTICKED = re.compile(r'`([^`\n]+)`')


def design_dir(root):
    return Path(root) / 'docs' / 'specs' / 'my-scaffold'


def read(root, name):
    return (design_dir(root) / name).read_text(encoding='utf-8')


def label_of(name):
    return 'docs/specs/my-scaffold/' + name


def missing_folder(root):
    return [] if design_dir(root).is_dir() else ['docs/specs/my-scaffold: no design folder']


def title_forms(title):
    """A cited title matches the full title, or the title without a trailing parenthesised part and `:` or `.`."""
    bare = re.sub(r'\s*\([^()]*\)\s*$', '', title)
    return {t for base in (title, bare) for t in (base, base.rstrip(':. '))}


def section_titles(text):
    """Every title a citation may use: headings, and bold labels that open a paragraph, item or row."""
    found, fenced = set(), False
    for line in text.splitlines():
        if line.lstrip().startswith('```'):
            fenced = not fenced
            continue
        if fenced:
            continue
        m = HEADING.match(line)
        if m:
            found.add(m.group(2))
            continue
        label = BOLD_LABEL.match(LIST_OR_ROW_MARK.sub('', line, count=1))
        if label:
            found.add(label.group(1).strip())
    return {form for t in found for form in title_forms(t)}


def folder_problems(root):
    gone = missing_folder(root)
    if gone:
        return gone
    names = sorted(p.name for p in design_dir(root).iterdir())
    found = [label_of(n) + ': not one of the design files' for n in names if n not in FILES]
    found += [label_of(n) + ': missing' for n in FILES if n not in names]
    found += [label_of(n) + ': not lowercase English with hyphens' for n in names
              if n != README and not TOPIC_NAME.match(n)]
    return found


def table_rows(text):
    """(line number, file name, [section names]) of each table row after the header."""
    lines = text.splitlines()
    rows, started = [], False
    for n, line in enumerate(lines, 1):
        if line.strip() == HEADER:
            started = True
            continue
        if not started:
            continue
        if not line.startswith('|'):
            break
        if set(line.replace('|', '').strip()) <= set('-: '):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        name = cells[0].strip('`')
        sections = [s.strip() for s in cells[1].split(',')] if len(cells) > 1 else []
        rows.append((n, name, sections))
    return rows


def table_problems(root):
    gone = missing_folder(root)
    if gone:
        return gone
    label = label_of(README)
    if not (design_dir(root) / README).is_file():
        return [label + ': missing']
    text = read(root, README)
    if HEADER not in [line.strip() for line in text.splitlines()]:
        return [label + ': no table header ' + HEADER]
    rows = table_rows(text)
    found, listed = [], []
    for n, name, sections in rows:
        listed.append(name)
        if not (design_dir(root) / name).is_file() or name == README:
            found.append('%s:%d: table lists %s, which the folder lacks' % (label, n, name))
            continue
        titles = section_titles(read(root, name))
        found += ['%s:%d: %s: "%s" is no section title of %s' % (label, n, name, s, name)
                  for s in sections if s not in titles]
    for name in TOPICS:
        if (design_dir(root) / name).is_file() and listed.count(name) != 1:
            found.append('%s: %s is listed %d times, not once' % (label, name, listed.count(name)))
    return found


def detail_problems(root):
    gone = missing_folder(root)
    if gone:
        return gone
    found = []
    for name in TOPICS:
        if not (design_dir(root) / name).is_file():
            found.append(label_of(name) + ': missing')
            continue
        lines = [line for line in read(root, name).splitlines() if line.startswith('Detail:')]
        if not lines:
            found.append(label_of(name) + ': no Detail: line')
            continue
        for line in lines:
            paths = BACKTICKED.findall(line)
            if not paths:
                found.append(label_of(name) + ': Detail: line names no path')
            found += ['%s: Detail: %s does not exist' % (label_of(name), p)
                      for p in paths if not (Path(root) / p).exists()]
    return found


def size_problems(root):
    gone = missing_folder(root)
    if gone:
        return gone
    found = []
    for name in FILES:
        if (design_dir(root) / name).is_file() and len(read(root, name)) > LIMIT:
            found.append('%s: %d characters, over %d' % (label_of(name), len(read(root, name)), LIMIT))
    return found


def inside_problems(root):
    """Bare `<file>.md, "<title>"` citations in the folder's files name a file of the folder and its titles."""
    gone = missing_folder(root)
    if gone:
        return gone
    found = []
    for name in FILES:
        if not (design_dir(root) / name).is_file():
            continue
        text = read(root, name)
        for m in INSIDE_CITATION.finditer(text):
            target, chain = m.group(1) + '.md', m.group(2)
            where = '%s:%d' % (label_of(name), text.count('\n', 0, m.start()) + 1)
            if target not in FILES or not (design_dir(root) / target).is_file():
                found.append('%s: %s%s: no such file in the folder' % (where, target, chain.split('"')[0].rstrip()))
                continue
            titles = section_titles(read(root, target))
            found += ['%s: %s, "%s": no such title in %s' % (where, target, t, target)
                      for t in QUOTED.findall(chain) if t not in titles]
    return found


def outside_problems(root, files):
    """Citations of a folder file in `files` ((path, text) pairs) name an existing file and existing titles."""
    found = []
    for rel, text in files:
        for m in OUTSIDE_CITATION.finditer(text):
            target, chain = m.group(1) + '.md', m.group(2)
            where = '%s:%d' % (rel, text.count('\n', 0, m.start()) + 1)
            if not (design_dir(root) / target).is_file():
                found.append('%s: %s: no such design file' % (where, label_of(target)))
                continue
            titles = section_titles(read(root, target))
            found += ['%s: %s, "%s": no such title in %s' % (where, label_of(target), t, label_of(target))
                      for t in QUOTED.findall(chain) if t not in titles]
    return found


def specs_path_problems(root):
    """A `docs/specs/<name>.md` path written in the folder's files must name a file of this repository's design
    folders: the specs folder of a set-up project is not written as such a path."""
    gone = missing_folder(root)
    if gone:
        return gone
    found = []
    for name in FILES:
        if not (design_dir(root) / name).is_file():
            continue
        text = read(root, name)
        for m in ANY_SPECS_PATH.finditer(text):
            if not (Path(root) / 'docs' / 'specs' / (m.group(1) + '.md')).is_file():
                found.append('%s:%d: docs/specs/%s.md names no design file of this repository'
                             % (label_of(name), text.count('\n', 0, m.start()) + 1, m.group(1)))
    return found


def caps_problems(root):
    gone = missing_folder(root)
    if gone:
        return gone
    if not (design_dir(root) / CREATED).is_file():
        return [label_of(CREATED) + ': missing']
    text = read(root, CREATED)
    return [label_of(CREATED) + ': does not state ' + what for what, needle in
            (('the 200-line cap of the created CLAUDE.md', '200 lines'),
             ('the 40,000-character cap of a library file', '40,000 characters')) if needle not in text]


def tracked_texts(root):
    """(path, text) of every git-tracked file outside the record folders and the plugin folders of `docs/specs/`."""
    raw = subprocess.run(['git', 'ls-files', '-z'], cwd=str(root), check=True, stdout=subprocess.PIPE).stdout
    out = []
    for rel in raw.decode('utf-8').split('\0'):
        in_plugin_folder = rel.startswith('docs/specs/') and rel.count('/') > 2
        if not rel or rel.startswith(SKIPPED_FOLDERS) or in_plugin_folder or rel == THIS_FILE:
            continue
        path = os.path.join(str(root), rel)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, 'rb') as f:
                out.append((rel, f.read().decode('utf-8')))
        except UnicodeDecodeError:
            continue
    return out


class RealTreeTest(unittest.TestCase):
    def test_folder_holds_readme_and_four_topic_files(self):
        self.assertEqual(folder_problems(REPO), [])

    def test_files_are_read_from_the_design_folder(self):
        for name in FILES:
            self.assertTrue((DESIGN / name).is_file(), name)

    def test_table_and_files_match_one_to_one(self):
        self.assertEqual(table_problems(REPO), [])

    def test_each_topic_file_has_a_detail_line_with_existing_paths(self):
        self.assertEqual(detail_problems(REPO), [])

    def test_each_file_is_within_the_size_limit(self):
        self.assertEqual(size_problems(REPO), [])

    def test_inside_citations_name_existing_titles(self):
        self.assertEqual(inside_problems(REPO), [])

    def test_outside_citations_name_existing_files_and_titles(self):
        self.assertEqual(missing_folder(REPO), [])
        self.assertEqual(outside_problems(REPO, tracked_texts(REPO)), [])

    def test_no_specs_path_names_a_file_this_repository_lacks(self):
        self.assertEqual(specs_path_problems(REPO), [])

    def test_created_files_state_the_two_caps(self):
        self.assertEqual(caps_problems(REPO), [])


GOOD = {
    README: '# Design\n\nHow it works.\n\n' + HEADER + '\n|---|---|---|\n'
            '| `overview.md` | Summary, Rules | Purpose |\n'
            '| `procedure.md` | Steps | The steps |\n'
            '| `created-files.md` | Files, Caps | What is created |\n'
            '| `project-layout.md` | Folders | The shared layout |\n',
    OVERVIEW: '# Overview\n\n### Summary\n\nText.\n\n### Rules\n\n- **Own rule:** text, see procedure.md, "Steps".\n\n'
              'Detail: `plugins/x/SKILL.md`\n',
    PROCEDURE: '# Procedure\n\n### Steps\n\nThe `docs/specs/` folder of the project. An `<area>.md` file.\n\n'
               'Detail: `plugins/x/SKILL.md`\n',
    CREATED: '# Created files\n\n### Files\n\nText.\n\n### Caps (summary)\n\n200 lines and 40,000 characters.\n\n'
             'Detail: `plugins/x/SKILL.md`\n',
    LAYOUT: '# Project layout\n\n### Folders\n\nThe `docs/decisions/` folder.\n\n'
            'Detail: `plugins/x/SKILL.md`\n',
}


def build_tree(tmp, **changes):
    """A small valid tree under `tmp`; `changes` replaces a file's text (None removes the file)."""
    folder = design_dir(tmp)
    folder.mkdir(parents=True)
    (Path(tmp) / 'plugins' / 'x').mkdir(parents=True)
    (Path(tmp) / 'plugins' / 'x' / 'SKILL.md').write_text('skill\n', encoding='utf-8')
    texts = dict(GOOD)
    for key, value in changes.items():
        texts[{'readme': README, 'overview': OVERVIEW, 'procedure': PROCEDURE, 'created': CREATED,
               'layout': LAYOUT}[key]] = value
    for name, text in texts.items():
        if text is not None:
            (folder / name).write_text(text, encoding='utf-8')
    return Path(tmp)


def all_problems(root, outside=()):
    return (folder_problems(root) + table_problems(root) + detail_problems(root) + size_problems(root)
            + inside_problems(root) + outside_problems(root, list(outside)) + specs_path_problems(root)
            + caps_problems(root))


def folder_problems_of(**changes):
    with tempfile.TemporaryDirectory() as tmp:
        return folder_problems(build_tree(tmp, **changes))


class PlantedMistakeTest(unittest.TestCase):
    def check(self, outside=(), **changes):
        with tempfile.TemporaryDirectory() as tmp:
            return all_problems(build_tree(tmp, **changes), outside)

    def test_a_good_tree_has_no_problem(self):
        self.assertEqual(self.check(), [])

    def test_a_missing_folder_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(folder_problems(tmp), ['docs/specs/my-scaffold: no design folder'])

    def test_a_table_row_without_a_file_is_flagged(self):
        readme = GOOD[README] + '| `missing.md` | A | B |\n'
        found = self.check(readme=readme)
        self.assertEqual(len(found), 1, found)
        self.assertIn('table lists missing.md, which the folder lacks', found[0])

    def test_a_file_without_a_row_is_flagged(self):
        readme = GOOD[README].replace('| `procedure.md` | Steps | The steps |\n', '')
        found = self.check(readme=readme)
        self.assertEqual(len(found), 1, found)
        self.assertIn('procedure.md is listed 0 times', found[0])

    def test_a_file_listed_twice_is_flagged(self):
        found = self.check(readme=GOOD[README] + '| `procedure.md` | Steps | again |\n')
        self.assertEqual(len(found), 1, found)
        self.assertIn('procedure.md is listed 2 times', found[0])

    def test_a_wrong_section_name_in_the_table_is_flagged(self):
        found = self.check(readme=GOOD[README].replace('Summary, Rules', 'Summary, Nope'))
        self.assertEqual(len(found), 1, found)
        self.assertIn('"Nope" is no section title of overview.md', found[0])

    def test_a_missing_header_is_flagged(self):
        found = self.check(readme=GOOD[README].replace(HEADER, '| File | Topic |'))
        self.assertTrue(any('no table header' in p for p in found), found)

    def test_an_extra_or_badly_named_file_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = build_tree(tmp)
            (design_dir(root) / 'Extra_File.md').write_text('# x\n', encoding='utf-8')
            found = folder_problems(root)
            self.assertEqual(len(found), 2, found)
            self.assertIn('not one of the design files', found[0])
            self.assertIn('not lowercase English with hyphens', found[1])

    def test_a_missing_topic_file_is_flagged(self):
        found = folder_problems_of(procedure=None)
        self.assertEqual(found, ['docs/specs/my-scaffold/procedure.md: missing'])

    def test_a_topic_file_without_detail_is_flagged(self):
        found = self.check(procedure=GOOD[PROCEDURE].replace('Detail:', 'See:'))
        self.assertEqual(found, ['docs/specs/my-scaffold/procedure.md: no Detail: line'])

    def test_a_detail_path_that_does_not_exist_is_flagged(self):
        found = self.check(procedure=GOOD[PROCEDURE].replace('plugins/x/SKILL.md', 'plugins/x/GONE.md'))
        self.assertEqual(found, ['docs/specs/my-scaffold/procedure.md: Detail: plugins/x/GONE.md does not exist'])

    def test_a_file_over_the_limit_is_flagged(self):
        found = self.check(overview=GOOD[OVERVIEW] + 'x' * LIMIT)
        self.assertEqual(len(found), 1, found)
        self.assertIn('overview.md: ', found[0])
        self.assertIn('over 15000', found[0])

    def test_a_wrong_inside_title_is_flagged(self):
        found = self.check(overview=GOOD[OVERVIEW].replace('"Steps"', '"Nope"'))
        self.assertEqual(len(found), 1, found)
        self.assertIn('overview.md:9: procedure.md, "Nope": no such title in procedure.md', found[0])

    def test_an_inside_citation_of_a_foreign_file_is_flagged(self):
        found = self.check(overview=GOOD[OVERVIEW].replace('procedure.md, "Steps"', 'SKILL.md, "Steps"'))
        self.assertEqual(len(found), 1, found)
        self.assertIn('SKILL.md', found[0])
        self.assertIn('no such file in the folder', found[0])

    def test_a_wrong_outside_file_and_title_are_flagged(self):
        path = 'docs/specs/' + 'my-scaffold/'
        found = self.check(outside=[('CLAUDE.md', 'See ' + path + 'no-such.md here.\n')])
        self.assertEqual(found, ['CLAUDE.md:1: ' + path + 'no-such.md: no such design file'])
        found = self.check(outside=[('CLAUDE.md', 'See ' + path + 'overview.md, "Nope" here.\n')])
        self.assertEqual(found, ['CLAUDE.md:1: ' + path + 'overview.md, "Nope": no such title in '
                                 + path + 'overview.md'])

    def test_a_right_outside_citation_is_not_flagged(self):
        path = 'docs/specs/' + 'my-scaffold/'
        text = 'See `' + path + 'overview.md`, "Summary" and ' + path + 'README.md and ' + path + 'created-files.md, "Caps".\n'
        self.assertEqual(self.check(outside=[('CLAUDE.md', text)]), [])

    def test_a_specs_path_of_the_set_up_project_is_flagged(self):
        found = self.check(procedure=GOOD[PROCEDURE].replace('An `<area>.md`', 'See docs/specs/' + '_TEMPLATE.md. An `<area>.md`'))
        self.assertEqual(len(found), 1, found)
        self.assertIn('names no design file of this repository', found[0])

    def test_placeholders_and_bare_folders_are_not_flagged(self):
        text = GOOD[PROCEDURE] + '\nAn `<area>.md` file, the `docs/specs/` and `docs/decisions/` folders, `docs/specs/**`.\n'
        self.assertEqual(self.check(procedure=text), [])

    def test_every_title_of_an_inside_citation_is_checked(self):
        joined = 'procedure.md, "Steps", "Nope"'
        found = self.check(overview=GOOD[OVERVIEW].replace('procedure.md, "Steps"', joined))
        self.assertEqual(len(found), 1, found)
        self.assertIn('procedure.md, "Nope": no such title in procedure.md', found[0])

    def test_a_second_table_after_the_file_table_is_not_read_as_file_rows(self):
        readme = GOOD[README] + '\n| Other | Cells |\n|---|---|\n| `bogus.md` | x |\n'
        self.assertEqual(self.check(readme=readme), [])

    def test_a_missing_cap_is_flagged(self):
        found = self.check(created=GOOD[CREATED].replace('40,000 characters', 'many'))
        self.assertEqual(len(found), 1, found)
        self.assertIn('40,000-character cap', found[0])


if __name__ == '__main__':
    unittest.main()
