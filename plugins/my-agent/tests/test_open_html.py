"""l4-tools-guards/scripts/open-html.py: opens one local HTML file, prints one line, always exits 0."""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

import helpers

SCRIPT = helpers.L4 / 'scripts' / 'open-html.py'
USAGE = 'failed: usage: open-html.py <absolute path of an HTML file>'


def load():
    spec = importlib.util.spec_from_file_location('open_html_under_test', SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Result:
    def __init__(self, returncode=0):
        self.returncode = returncode


class OpenHtmlTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name).resolve()
        self.page = self.dir / 'index.html'
        self.page.write_text('<p>x</p>', encoding='utf-8')

    def script(self, *args):
        p = helpers.run_script(SCRIPT, *args)
        self.assertEqual(p.returncode, 0, p.stderr)
        lines = p.stdout.splitlines()
        self.assertEqual(len(lines), 1, p.stdout)
        return lines[0]

    def call(self, args, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = load().main(args, **kw)
        return rc, out.getvalue().splitlines()

    def test_opens_a_local_html_file_on_macos(self):
        seen = []

        def run(argv, **kw):
            seen.append(argv)
            return Result(0)
        rc, lines = self.call([str(self.page)], run=run, platform='darwin')
        self.assertEqual(rc, 0)
        self.assertEqual(lines, [f'opened {self.page}'])
        self.assertEqual(seen, [['open', self.page.as_uri()]])

    def test_opens_through_the_default_browser_elsewhere(self):
        urls = []

        def web_open(url):
            urls.append(url)
            return True
        rc, lines = self.call([str(self.page)], platform='linux', web_open=web_open)
        self.assertEqual(rc, 0)
        self.assertEqual(lines, [f'opened {self.page}'])
        self.assertEqual(urls, [self.page.as_uri()])

    def test_takes_no_data_folder(self):
        self.assertEqual(self.script('--data-dir', '/tmp/x', str(self.page)), USAGE)

    def test_missing_file(self):
        path = self.dir / 'none.html'
        self.assertEqual(self.script(str(path)), f'failed: no such file {path}')

    def test_not_an_html_file(self):
        path = self.dir / 'notes.md'
        path.write_text('x', encoding='utf-8')
        self.assertEqual(self.script(str(path)), f'failed: not an HTML file {path}')

    def test_no_path(self):
        self.assertEqual(self.script(), USAGE)

    def test_relative_path(self):
        self.assertEqual(self.script('prototype/index.html'), 'failed: not an absolute path prototype/index.html')

    def test_no_browser_opened(self):
        def raises(argv, **kw):
            raise OSError('no open')
        cases = [
            dict(run=lambda argv, **kw: Result(1), platform='darwin'),
            dict(run=raises, platform='darwin'),
            dict(platform='linux', web_open=lambda url: False),
        ]
        for kw in cases:
            with self.subTest(kw=sorted(kw)):
                rc, lines = self.call([str(self.page)], **kw)
                self.assertEqual(rc, 0)
                self.assertEqual(lines, ['failed: no browser opened'])


if __name__ == '__main__':
    unittest.main()
