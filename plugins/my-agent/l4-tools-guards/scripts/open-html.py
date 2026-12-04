#!/usr/bin/env python3
"""Open a local HTML file (a prototype at G1-A or G1-B) in the default browser (docs/specs/my-agent/gates.md, the prototype row).

usage: open-html.py <absolute path of an HTML file>

Prints exactly one line and always exits 0, so the Router carries on: `opened <path>` or `failed: <reason>`.
Takes no data folder and reads no settings; writes nothing. Nothing is published: the file opens as a file:// URL.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))

from ma_opener import open_url  # noqa: E402

SUFFIXES = ('.html', '.htm')
USAGE = 'failed: usage: open-html.py <absolute path of an HTML file>'


def open_file(args, **opener_kw) -> str:
    """The one output line for the command-line arguments."""
    try:
        if len(args) != 1:
            return USAGE
        path = args[0]
        if not Path(path).is_absolute():
            return f'failed: not an absolute path {path}'
        if not Path(path).is_file():
            return f'failed: no such file {path}'
        if Path(path).suffix.lower() not in SUFFIXES:
            return f'failed: not an HTML file {path}'
        if not open_url(Path(path).resolve().as_uri(), **opener_kw):
            return 'failed: no browser opened'
        return f'opened {path}'
    except Exception as exc:   # one line and exit 0 whatever happens
        return f'failed: {type(exc).__name__}: {exc}'


def main(argv=None, **opener_kw) -> int:
    """`opener_kw` (run, platform, web_open) go to open_url; the tests use them."""
    print(open_file(sys.argv[1:] if argv is None else argv, **opener_kw), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
