"""Cross-surface checks for the step labels (1A..4B): no numeric step display, equal tables."""
import ast
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WEB = REPO / 'plugins/my-agent/monitor/web/index.html'
TEMPLATE = REPO / 'tools/docs-template.html'
CODES = {1: '1A', 2: '1B', 3: '2A', 4: '2B', 5: '3A', 6: '3B', 7: '4A', 8: '4B'}

DISPLAY_FILES = [
    'README.md', 'README-ko.md', 'docs/index.html', 'docs/index-ko.html',
    'tools/docs-template.html', 'plugins/my-agent/monitor/web/index.html',
    'plugins/my-agent/monitor/README.md',
]
SWEEP = [
    re.compile(r'\b[1-8]\.? (Intake|Explore|Plan|Execute|Build|Merge|Verify|Review)\b'),
    re.compile(r'\b[1-8] (접수|탐색|계획|실행|병합|검증|리뷰)'),
]
# a bare "step 5" display; checked in the two feature pages only
BARE_STEP = re.compile(r'\bstep [1-8]\b')
BARE_STEP_FILES = {'docs/index.html', 'docs/index-ko.html'}


def read(p):
    return Path(p).read_text(encoding='utf-8')


def js_table(text):
    m = re.search(r'const STEP_CODE = \{(.*?)\};', text)
    assert m, 'STEP_CODE literal not found'
    return {int(k): v for k, v in re.findall(r"'?(\d+)'?:\s*'([^']*)'", m.group(1))}


class StepLabels(unittest.TestCase):
    def test_no_numeric_step_in_display_files(self):
        files = [REPO / f for f in DISPLAY_FILES]
        hits = []
        for f in files:
            for i, line in enumerate(read(f).splitlines(), 1):
                if line.lstrip().startswith(('/*', '//')):
                    continue  # code comments are not display text
                bare = str(f.relative_to(REPO)) in BARE_STEP_FILES
                if any(p.search(line) for p in SWEEP) or (bare and BARE_STEP.search(line)):
                    hits.append(f'{f.relative_to(REPO)}:{i}: {line.strip()[:80]}')
        self.assertEqual(hits, [])

    def test_letter_tables_agree(self):
        self.assertEqual(js_table(read(WEB)), CODES)
        self.assertEqual(js_table(read(TEMPLATE)), CODES)

    def test_schema_step_ids_equal_step_code(self):
        sys.path.insert(0, str(REPO / 'plugins/my-agent/l4-tools-guards/lib'))
        import ma_schema
        ids = {i + 1: s for i, s in enumerate(ma_schema.STEP_IDS)}
        self.assertEqual(ids, CODES)
        self.assertEqual(ids, js_table(read(WEB)))


if __name__ == '__main__':
    unittest.main()
