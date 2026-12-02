"""Git repositories the tests make do not read this machine's global or system git config (CLAUDE.md: each test stands alone)."""
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent

# A global config that breaks a plain `git commit` and hides untracked files, as a person's machine might.
HOSTILE = textwrap.dedent('''\
    [commit]
    \tgpgsign = true
    [tag]
    \tgpgsign = true
    [gpg]
    \tprogram = /usr/bin/false
    [status]
    \tshowUntrackedFiles = no
    [core]
    \thooksPath = /nonexistent-hooks
    [user]
    \tname = Machine Owner
    \temail = owner@example.invalid
''')

# Run after `import helpers`, as a test file does: a fresh repository, a commit, and a status of an untracked file.
CHILD = textwrap.dedent('''\
    import subprocess, sys, tempfile
    sys.path.insert(0, sys.argv[1])
    import helpers  # noqa: F401
    repo = tempfile.mkdtemp()
    def git(*a):
        return subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True)
    git('init', '-q')
    open(repo + '/a.txt', 'w').write('a')
    git('add', 'a.txt')
    c = git('commit', '-q', '-m', 'one')
    print('commit', c.returncode, c.stderr.strip().replace(chr(10), ' '))
    print('author', git('log', '-1', '--format=%an <%ae>').stdout.strip())
    open(repo + '/b.txt', 'w').write('b')
    print('status', git('status', '--porcelain').stdout.strip() or '-')
    print('global', git('config', '--global', '--get', 'commit.gpgsign').stdout.strip() or '-')
''')


class GitIsolationTest(unittest.TestCase):
    def run_child(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: subprocess.run(['rm', '-rf', str(tmp)]))
        hostile = tmp / 'gitconfig'
        hostile.write_text(HOSTILE, encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env['GIT_CONFIG_GLOBAL'] = str(hostile)
        r = subprocess.run([sys.executable, '-c', CHILD, str(TESTS)], capture_output=True, text=True, env=env,
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return dict(line.split(' ', 1) for line in r.stdout.splitlines())

    def test_a_commit_in_a_test_repository_ignores_the_machines_signing_setup(self):
        out = self.run_child()
        self.assertEqual(out['commit'].split(' ')[0], '0', out['commit'])

    def test_the_test_identity_is_used_not_the_machine_owners(self):
        out = self.run_child()
        self.assertNotIn('Machine Owner', out['author'])
        self.assertNotIn('owner@example.invalid', out['author'])

    def test_untracked_files_show_whatever_the_machine_config_says(self):
        out = self.run_child()
        self.assertEqual(out['status'], '?? b.txt')

    def test_the_machines_global_config_is_not_read(self):
        out = self.run_child()
        self.assertEqual(out['global'], '-')


if __name__ == '__main__':
    unittest.main()
