"""The design files carry no section numbers, and a citation of a design file or section names what exists.

Two checks over the design files (`docs/specs/`) and every other tracked file except the record folders:
- the number scanner flags a design section number standing as a reference (`architecture 4.5`, `(4.4)`, `§6`);
- the citation check flags a cited design file that does not exist and a quoted title that is not a section title
  of the cited file. A section title is a heading, or a bold label that opens a paragraph, list item or table row.
"""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import REPO

ROOT = REPO.parent.parent                        # the repository root
SPECS = REPO.parent.parent / 'docs' / 'specs'    # the design files
README = SPECS / 'README.md'
DESIGN_FILES = [
    'overview.md', 'platform-facts.md', 'steps-and-profiles.md', 'gates.md', 'gates-guards.md', 'gates-g3.md',
    'agents.md', 'delegation.md', 'file-layout.md', 'skill-layout.md', 'run-log.md', 'monitor.md',
    'blueprint-and-coder-notes.md', 'failure-handling.md', 'change-requests.md', 'resume-and-task-location.md',
    'maintenance.md', 'security.md', 'testing.md', 'hosts.md', 'out-of-scope.md',
]
SKIPPED_FOLDERS = ('docs/decisions/', 'docs/backlog/', 'docs/archive/', 'docs/specs/')
FOREIGN_SPECS = ('plugins/my-scaffold/',)          # names the `docs/specs/` of another project
THIS_FILE = 'plugins/my-agent/tests/test_design_citations.py'     # holds the old forms as planted data

# (file, level, title) of the headings that used to carry a section number
FORMER_NUMBERED = [
    ('overview.md', 2, 'Summary'),
    ('overview.md', 3, 'Principles'),
    ('overview.md', 3, 'The four-unit principle (Cowan 4±1)'),
    ('overview.md', 3, 'Structure: four levels'),
    ('platform-facts.md', 2, 'Platform facts that shape the design'),
    ('steps-and-profiles.md', 3, 'Common steps and profiles'),
    ('gates.md', 3, 'HITL gates'),
    ('agents.md', 3, 'Agent definitions (`agents/` in the level folders)'),
    ('agents.md', 3, 'Loading as a plugin'),
    ('delegation.md', 3, 'Choosing a delegation method'),
    ('file-layout.md', 3, 'File layout'),
    ('skill-layout.md', 3, 'Skill layout (`SKILL.md`)'),
    ('run-log.md', 3, 'run-log records: hooks record subagent calls automatically'),
    ('run-log.md', 3, 'Task ID rules'),
    ('monitor.md', 3, 'Running the monitor'),
    ('blueprint-and-coder-notes.md', 3, 'Project blueprint'),
    ('blueprint-and-coder-notes.md', 3, 'Coder notes'),
    ('failure-handling.md', 3, 'Failure handling'),
    ('change-requests.md', 3, 'Change requests during a task'),
    ('resume-and-task-location.md', 3, 'Resume · concurrent tasks · abort · task location'),
    ('resume-and-task-location.md', 3, 'Asynchronous HITL'),
    ('resume-and-task-location.md', 3, 'Example run'),
    ('maintenance.md', 3, 'Maintenance interventions'),
    ('security.md', 3, 'Security'),
    ('testing.md', 3, 'Testing'),
    ('hosts.md', 3, 'Host layer (Codex)'),
    ('hosts.md', 3, 'Host layer (Antigravity)'),
    ('out-of-scope.md', 2, 'Out of scope'),
]

HEADING = re.compile(r'^(#{1,6})\s+(.*?)\s*$')
BOLD_LABEL = re.compile(r'\*\*(.+?)\*\*')
LIST_OR_ROW_MARK = re.compile(r'^\s*(?:[-*+]\s+|\d+[.)]\s+|\|\s*)*')
SVG_TAG = re.compile(r'<(?:svg|path|rect|circle|line|polyline|polygon|ellipse|g|use)\b[^>]*>')
SECTION_NUMBER = re.compile(r'(?<![\d.vV$A-Za-z])4\.(?:1[0-5]|[1-9])(?:\.[1-9])*(?![\d%])(?!\.\d)')
ANCHORED_NUMBER = re.compile(r'(?i:architecture(?:\s+doc(?:ument)?)?\s*|§\s*|\b(?:section|chapter)\s+)(?:0|2|5|6)(?!\d|\.\d)')
OUTSIDE_CITATION = re.compile(r'docs/specs/([A-Za-z0-9_-]+)\.md`?((?:,\s*"[^"\n]+")*)')
INSIDE_CITATION = re.compile(r'(?<![/\w-])([A-Za-z0-9_-]+)\.md`?((?:,\s*"[^"\n]+")+)')
QUOTED = re.compile(r'"([^"]+)"')


def headings(text):
    """(line number, level, title) of every Markdown heading outside fenced blocks."""
    out, fenced = [], False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith('```'):
            fenced = not fenced
            continue
        m = None if fenced else HEADING.match(line)
        if m:
            out.append((n, len(m.group(1)), m.group(2)))
    return out


def title_forms(title):
    """A cited title matches the full title, or the title without a trailing parenthesised part and `:` or `.`."""
    bare = re.sub(r'\s*\([^()]*\)\s*$', '', title)
    return {t for base in (title, bare) for t in (base, base.rstrip(':. '))}


def section_titles(text):
    """Every title a citation of this file may use: headings and bold labels that open a paragraph, item or row."""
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


def number_hits(text):
    """The design section numbers standing as a reference in one line of text."""
    line = SVG_TAG.sub(' ', text)
    hits = [m.group(0) for m in ANCHORED_NUMBER.finditer(line)]
    for m in SECTION_NUMBER.finditer(line):
        if re.search(r'=\s*["\']$', line[:m.start()]):
            continue                                  # an attribute value (a coordinate), not a reference
        hits.append(m.group(0))
    return hits


def number_problems(label, text):
    return ['%s:%d: %s' % (label, n, line.strip()[:160])
            for n, line in enumerate(text.splitlines(), 1) if number_hits(line)]


def citation_problems(label, text, specs_dir):
    """The cited design files and quoted titles in `text` that do not exist in `specs_dir`.

    Outside `docs/specs/` the form is `docs/specs/<file>.md[, "<title>"...]`; inside, a bare `<file>.md, "<title>"`.
    """
    inside = label.startswith('docs/specs/')
    pattern = INSIDE_CITATION if inside else OUTSIDE_CITATION
    found = []
    for m in pattern.finditer(text):
        name, chain = m.group(1), m.group(2)
        where = '%s:%d' % (label, text.count('\n', 0, m.start()) + 1)
        path = os.path.join(str(specs_dir), name + '.md')
        if not os.path.isfile(path):
            found.append('%s: %s%s.md: no such design file' % (where, '' if inside else 'docs/specs/', name))
            continue
        titles = None
        for title in QUOTED.findall(chain):
            if titles is None:
                with open(path, encoding='utf-8') as f:
                    titles = section_titles(f.read())
            if title not in titles:
                found.append('%s: %s.md, "%s": no such title in %s.md' % (where, name, title, name))
    return found


def normalised(text):
    """Quotes written as `\\"` (embedded JSON) or `&quot;` (HTML) read as `"`."""
    return text.replace('\\"', '"').replace('&quot;', '"')


def problems_in(rel, text, specs_dir):
    """Number and citation problems of one file; inside `docs/specs/` the bare `<file>.md, "<title>"` form counts."""
    return number_problems(rel, text) + citation_problems(rel, text, specs_dir)


def spec_texts():
    return {name: (SPECS / name).read_text(encoding='utf-8') for name in DESIGN_FILES}


def spec_texts_with_readme():
    texts = spec_texts()
    texts['README.md'] = README.read_text(encoding='utf-8')
    return texts


def outside_texts():
    """(repo-relative path, text) of every tracked file outside the skipped folders that decodes as UTF-8."""
    raw = subprocess.run(['git', 'ls-files', '-z'], cwd=str(ROOT), check=True, stdout=subprocess.PIPE).stdout
    out = []
    for rel in raw.decode('utf-8').split('\0'):
        if not rel or rel.startswith(SKIPPED_FOLDERS) or rel == THIS_FILE:
            continue
        path = os.path.join(str(ROOT), rel)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, 'rb') as f:
                out.append((rel, f.read().decode('utf-8')))
        except UnicodeDecodeError:
            continue
    return out


class HeadingTest(unittest.TestCase):
    def test_no_design_heading_starts_with_a_number(self):
        hits = ['docs/specs/%s:%d: %s' % (name, n, '#' * level + ' ' + title)
                for name, text in spec_texts_with_readme().items()
                for n, level, title in headings(text) if title[:1].isdigit()]
        self.assertEqual(hits, [], '\n' + '\n'.join(hits))

    def test_former_numbered_headings_keep_title_and_level(self):
        texts = spec_texts()
        missing = ['%s: level %d, "%s"' % (name, level, title) for name, level, title in FORMER_NUMBERED
                   if (level, title) not in [(lv, t) for _n, lv, t in headings(texts[name])]]
        self.assertEqual(missing, [], '\n' + '\n'.join(missing))


class DesignFilesTest(unittest.TestCase):
    def test_no_section_number_in_design_files(self):
        hits = [p for name, text in spec_texts_with_readme().items()
                for p in problems_in('docs/specs/' + name, text, SPECS) if ': no such' not in p]
        self.assertEqual(hits, [], '\n' + '\n'.join(hits))

    def test_part_of_names_gates_md(self):
        for name in ('gates-guards.md', 'gates-g3.md'):
            lines = spec_texts()[name].splitlines()
            self.assertTrue(any(line.startswith('Part of gates.md') for line in lines), name)


class OutsideTest(unittest.TestCase):
    def test_no_section_number_outside_specs(self):
        hits = [p for rel, text in outside_texts() for p in number_problems(rel, text)]
        self.assertEqual(hits, [], '\n' + '\n'.join(hits))


class ScannerTest(unittest.TestCase):
    def test_scanner_flags_every_old_form(self):
        flagged = [
            '(4.4 G1-B)', '(4.4 G3)', 'see the rule, 4.7.5)', '4.4 "remaining risk"', '4.12 remaining risk',
            '"""4.7.5:', '# 4.12:', 'Named in 4.4 as', '4.12 secret blocking', 'the 4.3 table', '4.5.1 / 4.7.2',
            "'arch 4.2'", 'design section 4.13', '의 4.14절', '| 4.8.1 |', 'Part of 4.4', '(4.5, 4.12)',
            'architecture 4.5', 'architecture doc 4.7.4', '§6', 'section 4.14', 'in the 4.7.2 format',
            'docs/specs/run-log.md (4.7.2)', 'docs/specs/ (4.15)', '(design v0.18, 4.5)',
            'architecture 4.5 "read and write path limits", 4.12 "limiting read paths too"',
            'architecture 0', 'architecture 2', 'section 5', 'Section 6', '§0', '(architecture 4.4 G3, P11)',
            '(chapter 5)', 'Chapter 2',
            '<small>architecture 4.3</small>', 'architecture doc 4.7.4', 'from 4.1 to 4.15',
        ]
        not_flagged = [
            'Q6', 'P9', 'C1', 'F18', '4A', 'v0.18', '0.39.1', 'monitor spec 6.1', 'spec 5.1', 'y="4.5"',
            '3.5l7 2.8v5.2', '(3.1, 3.2절)', '6. **Three hosts.**', 'spec 5.3', 'monitor design 5.4',
            '<path d="M12 3.5l7 2.8v5.2c0 4.3-2.9 7.6-7 9.5-4.1-2.1"/>', 'costs $4.50', '4.4%', 'version 1.4.4',
        ]
        for text in flagged:
            self.assertTrue(number_hits(text), 'not flagged: %r' % text)
        for text in not_flagged:
            self.assertEqual(number_hits(text), [], 'flagged: %r' % text)


def citing_files():
    """The outside files whose `docs/specs/` names are this repository's design files: my-scaffold writes about the
    `docs/specs/` of the project it sets up."""
    return [(rel, text) for rel, text in outside_texts() if not rel.startswith(FOREIGN_SPECS)]


class CitationTest(unittest.TestCase):
    def test_cited_design_files_exist(self):
        hits = [p for rel, text in citing_files() for p in citation_problems(rel, normalised(text), SPECS)
                if ': no such design file' in p]
        self.assertEqual(hits, [], '\n' + '\n'.join(hits))

    def test_cited_titles_exist(self):
        hits = [p for rel, text in citing_files() for p in citation_problems(rel, normalised(text), SPECS)
                if ': no such title' in p]
        hits += [p for name, text in spec_texts_with_readme().items()
                 for p in citation_problems('docs/specs/' + name, text, SPECS) if ': no such' in p]
        self.assertEqual(hits, [], '\n' + '\n'.join(hits))

    def test_check_flags_planted_mistakes(self):
        with tempfile.TemporaryDirectory() as tmp:
            specs = os.path.join(tmp, 'docs', 'specs')
            os.makedirs(specs)
            with open(os.path.join(specs, 'a.md'), 'w', encoding='utf-8') as f:
                f.write('# Title A\n\n### Agent definitions (`agents/` in the level folders)\n\n'
                        '**Permission guard:** the rule\n\n- **Plan gaps** and more\n\n| **Row label** | x |\n')
            with open(os.path.join(specs, 'README.md'), 'w', encoding='utf-8') as f:
                f.write('# Readme\n')

            def check(rel, text):
                return citation_problems(rel, normalised(text), Path(specs))

            outside = 'note.py'
            wrong_file = check(outside, 'x = "docs/specs/no-such.md"\n')
            self.assertEqual(len(wrong_file), 1, wrong_file)
            self.assertIn('note.py:1: docs/specs/no-such.md: no such design file', wrong_file[0])
            wrong_title = check(outside, '# docs/specs/a.md, "Not a title"\n')
            self.assertEqual(len(wrong_title), 1, wrong_title)
            self.assertIn('no such title in a.md', wrong_title[0])
            self.assertEqual(len(check(outside, 'docs/specs/a.md, "Agent"\n')), 1)         # a title start alone
            self.assertEqual(len(check(outside, 'docs/specs/a.md, "agent definitions"\n')), 1)   # case-sensitive
            for ok in ('docs/specs/a.md, "Agent definitions (`agents/` in the level folders)"',
                       'docs/specs/a.md, "Agent definitions"', 'docs/specs/a.md, "Permission guard"',
                       '`docs/specs/a.md`, "Plan gaps"', 'docs/specs/a.md, "Title A", "Row label"',
                       'docs/specs/a.md and docs/specs/README.md', 'docs/specs/*.md and docs/specs/<file>.md',
                       'docs/specs/a.md, \\"Permission guard\\"', 'docs/specs/a.md, &quot;Plan gaps&quot;'):
                self.assertEqual(check(outside, ok + '\n'), [], ok)
            self.assertEqual(len(check(outside, 'docs/specs/a.md, "Title A", "Nope"\n')), 1)
            inside = 'docs/specs/b.md'
            wrong_inside = check(inside, 'See a.md, "Wrong" for it.\n')
            self.assertEqual(len(wrong_inside), 1, wrong_inside)
            self.assertIn('a.md, "Wrong": no such title in a.md', wrong_inside[0])
            self.assertEqual(check(inside, 'See a.md, "Plan gaps" for it.\n'), [])
            self.assertEqual(check(inside, 'The bare hosts.md here, and gates.md without a title.\n'), [])
            self.assertEqual(check(inside, 'In l1-orchestration/gates.md, "X" of the rule files.\n'), [])
            self.assertEqual(len(check(inside, 'See no-such.md, "X".\n')), 1)


class ReaderListTest(unittest.TestCase):
    def test_claude_md_names_this_reader(self):
        with open(os.path.join(str(ROOT), 'CLAUDE.md'), encoding='utf-8') as f:
            rows = [line for line in f.read().splitlines() if line.startswith('| `docs/specs/*.md`')]
        self.assertEqual(len(rows), 1, rows)
        self.assertIn('test_design_citations', rows[0])


if __name__ == '__main__':
    unittest.main()
