"""task-branch.py: the work branch and the task worktree a task made are cleaned up after the commit (criteria 7, 8, 9).

Every test runs on scratch git repositories in temp folders. `make_repo` fails the test when a folder is inside this
repository or its main checkout, so no test can move the real repository's branches or worktrees."""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import L4, run_script

sys.path.insert(0, str(L4 / 'lib'))
from ma_path import under  # noqa: E402

SCRIPT = L4 / 'scripts' / 'task-branch.py'
INTAKE = L4 / 'scripts' / 'intake.py'
HERE = Path(__file__).resolve()
FORBIDDEN = [HERE.parents[3]] + ([HERE.parents[5]] if HERE.parents[3].parent.name == 'worktrees' else [])
ID = '261201-foo'
BRANCH = f'my-agent-task/{ID}'
GIT_ENV = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1',
           'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t',
           'GIT_TERMINAL_PROMPT': '0'}


def git(repo, *args, check=True):
    return subprocess.run(['git', '-C', str(repo), *args], check=check, capture_output=True, text=True)


def out(repo, *args):
    return git(repo, *args).stdout.strip()


def sha(repo, ref='HEAD'):
    return out(repo, 'rev-parse', '--short', ref)


def head(repo):
    return out(repo, 'branch', '--show-current')


def common_dir(repo):
    """The repository's `.git` folder, absolute (git prints it relative to `repo`)."""
    return (Path(repo) / out(repo, 'rev-parse', '--git-common-dir')).resolve()


def commit(repo, name, text='x', message=None):
    (Path(repo) / name).write_text(text, encoding='utf-8')
    git(repo, 'add', name)
    git(repo, 'commit', '-q', '-m', message or f'add {name}')


def keys(repo, branch=BRANCH):
    r = git(repo, 'config', '--get-regexp', rf'^branch\.{branch}\.', check=False)
    return dict(line.split(' ', 1) for line in r.stdout.splitlines())


class Scratch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        patch = mock.patch.dict(os.environ, GIT_ENV)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(self.tmp.cleanup)

    def make_repo(self, name='proj', branch='main'):
        path = self.root / name
        for bad in FORBIDDEN:
            self.assertFalse(under(path, bad), f'{path} is inside {bad}')
        path.mkdir()
        git(path, 'init', '-q')
        git(path, 'symbolic-ref', 'HEAD', f'refs/heads/{branch}')
        self.assertEqual(Path(out(path, 'rev-parse', '--show-toplevel')).resolve(), path)
        for bad in FORBIDDEN:
            self.assertFalse(under(common_dir(path), bad))
        commit(path, 'f.txt', 'first', 'first')
        self.ignore(path, '.my-agent/', '.claude/worktrees/')
        return path

    def ignore(self, repo, *lines):
        with open(common_dir(repo) / 'info' / 'exclude', 'a', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')

    def unignore(self, repo, line):
        p = common_dir(repo) / 'info' / 'exclude'
        p.write_text(''.join(x for x in p.read_text(encoding='utf-8').splitlines(True) if x.strip() != line), encoding='utf-8')

    def work(self, repo, base='main', task=ID, delivered=True, record=True, change='a.txt'):
        """The task: a work branch with one commit, its record, and a task folder with the Delivered line."""
        branch = f'my-agent-task/{task}'
        git(repo, 'switch', '-q', '-c', branch)
        if record:
            self.record(repo, branch, task, base)
        commit(repo, change)
        self.task_folder(repo, task, delivered)
        return branch

    def record(self, repo, branch, task, base, worktree=None):
        git(repo, 'config', f'branch.{branch}.my-agent-base', base)
        if worktree:
            git(repo, 'config', f'branch.{branch}.my-agent-worktree', str(worktree))
        git(repo, 'config', f'branch.{branch}.my-agent-task', task)

    def task_folder(self, repo, task=ID, delivered=True, commit_sha=None):
        """The task folder with intake.md; its `Delivered:` line carries `commit_sha`, by default the commit HEAD is at."""
        folder = Path(repo) / '.my-agent' / task
        folder.mkdir(parents=True, exist_ok=True)
        text = 'Status: done\n' + (f'Delivered: commit:{commit_sha or sha(repo)}\n' if delivered else '')
        (folder / 'intake.md').write_text(text, encoding='utf-8')
        return folder

    def cleanup(self, location, task=ID, task_folder=None):
        return run_script(SCRIPT, 'cleanup', '--location', str(location),
                          '--task', str(task_folder or Path(location) / '.my-agent' / task), cwd=self.root)

    def traced_cleanup(self, location):
        """The cleanup's result and the arguments (after `git -C <folder>`) of every git call the script made."""
        trace = self.root / f'git-{len(list(self.root.glob("git-*.trace")))}.trace'
        with mock.patch.dict(os.environ, {'GIT_TRACE2_EVENT': str(trace)}):
            r = self.cleanup(location)
        events = [json.loads(x) for x in trace.read_text(encoding='utf-8').splitlines()]
        return r, [e['argv'][3:] for e in events if e['event'] == 'start' and e['argv'][1:2] == ['-C']]

    def line(self, r, code):
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        self.assertEqual(len(r.stdout.splitlines()), 1, r.stdout)
        return r.stdout.strip()

    def kept(self, r):
        line = self.line(r, 1)
        self.assertTrue(line.startswith('task-branch: kept '), line)
        return line

    def untouched(self, repo, branch, main_sha, main='main'):
        self.assertEqual(head(repo), branch)
        self.assertEqual(sha(repo, main), main_sha)
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{branch}', check=False).returncode, 0)


class WorkBranchCleanupTest(Scratch):
    def test_fast_forwards_switches_and_deletes(self):
        repo = self.make_repo()
        first = sha(repo)
        branch = self.work(repo)
        tip = sha(repo)
        r = self.cleanup(repo)
        self.assertEqual(self.line(r, 0), f'task-branch: fast-forwarded main to {tip}, switched to main, deleted {branch}')
        self.assertEqual(head(repo), 'main')
        self.assertEqual(sha(repo, 'main'), tip)
        self.assertEqual(len(out(repo, 'rev-list', '--parents', '-n1', 'main').split()), 2)   # one parent: no merge commit
        self.assertEqual(out(repo, 'rev-parse', '--short', 'main~1'), first)
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{branch}', check=False).returncode, 1)
        self.assertEqual(keys(repo), {})   # `git branch -d` took the record along
        self.assertTrue((repo / '.my-agent' / ID / 'intake.md').is_file())

    def test_main_already_holds_the_commit(self):
        """The remote take: the commit was pushed and `git fetch origin main:main` moved main (a bare scratch remote)."""
        repo = self.make_repo()
        remote = self.root / 'remote.git'
        git(self.root, 'init', '-q', '--bare', str(remote))
        git(repo, 'remote', 'add', 'origin', str(remote))
        git(repo, 'push', '-q', 'origin', 'main')
        branch = self.work(repo)
        tip = sha(repo)
        git(repo, 'push', '-q', 'origin', 'HEAD:main')
        git(repo, 'fetch', '-q', 'origin', 'main:main')
        self.assertEqual(sha(repo, 'main'), tip)
        r = self.cleanup(repo)
        self.assertEqual(self.line(r, 0), f'task-branch: switched to main (already at {tip}), deleted {branch}')
        self.assertEqual((head(repo), sha(repo, 'main')), ('main', tip))
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{branch}', check=False).returncode, 1)

    def test_returns_to_the_recorded_base_whatever_its_name(self):
        for name in ('master', 'feature/x', 'release/2.x'):
            with self.subTest(base=name):
                repo = self.make_repo(name.replace('/', '-'), branch=name)
                branch = self.work(repo, base=name)
                tip = sha(repo)
                r = self.cleanup(repo)
                self.assertEqual(self.line(r, 0), f'task-branch: fast-forwarded {name} to {tip}, switched to {name}, deleted {branch}')
                self.assertEqual((head(repo), sha(repo, name)), (name, tip))

    def detached_start(self, name, remote_default=True, local_main=True):
        repo = self.make_repo(name)
        if remote_default:
            git(repo, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
            git(repo, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main')
        git(repo, 'checkout', '-q', '--detach')
        branch = self.work(repo, base='(detached)')
        if not local_main:
            git(repo, 'branch', '-q', '-D', 'main')
        return repo, branch

    def test_detached_start_returns_to_the_remote_default_branch(self):
        repo, branch = self.detached_start('d1')
        tip = sha(repo)
        r = self.cleanup(repo)
        self.assertEqual(self.line(r, 0), f'task-branch: fast-forwarded main to {tip}, switched to main, deleted {branch}')
        self.assertEqual(head(repo), 'main')

    def test_detached_start_without_a_remote_default_is_kept(self):
        repo, branch = self.detached_start('d2', remote_default=False)
        before = sha(repo, 'main')
        line = self.kept(self.cleanup(repo))
        self.assertEqual(line, f'task-branch: kept {branch}: started from a detached HEAD and origin has no default branch')
        self.untouched(repo, branch, before)

    def test_detached_start_without_the_local_default_branch_is_kept(self):
        repo, branch = self.detached_start('d3', local_main=False)
        line = self.kept(self.cleanup(repo))
        self.assertIn(f'kept {branch}: started from a detached HEAD', line)
        self.assertEqual(head(repo), branch)

    def test_the_branch_checked_out_is_not_the_recorded_one(self):
        repo = self.make_repo()
        branch = self.work(repo)
        git(repo, 'switch', '-q', 'main')   # the person switched by hand
        before = sha(repo, 'main')
        r = self.cleanup(repo)
        self.assertEqual(self.line(r, 0), 'task-branch: nothing to do (not a branch this task made)')
        self.assertEqual((head(repo), sha(repo, 'main')), ('main', before))
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{branch}', check=False).returncode, 0)

    def test_base_has_commits_the_task_commit_lacks(self):
        repo = self.make_repo()
        git(repo, 'switch', '-q', '-c', 'tmp')
        branch = self.work(repo)   # made from tmp, recorded base main
        git(repo, 'switch', '-q', 'main')
        commit(repo, 'other.txt')
        git(repo, 'switch', '-q', branch)
        before = sha(repo, 'main')
        line = self.kept(self.cleanup(repo))
        self.assertEqual(line, f'task-branch: kept {branch}: main has 1 commits the task commit lacks')
        self.untouched(repo, branch, before)

    def test_leftover_changes_keep_the_branch(self):
        for case in ('tracked', 'untracked', 'staged'):
            with self.subTest(case=case):
                repo = self.make_repo(case)
                branch = self.work(repo)
                before = sha(repo, 'main')
                if case == 'tracked':
                    (repo / 'f.txt').write_text('changed')
                elif case == 'untracked':
                    (repo / 'notes.txt').write_text('n')
                else:
                    (repo / 'staged.txt').write_text('s')
                    git(repo, 'add', 'staged.txt')
                line = self.kept(self.cleanup(repo))
                self.assertIn(f'kept {branch}: uncommitted changes (1 paths: ', line)
                self.untouched(repo, branch, before)

    def test_ignored_files_and_the_task_folder_are_not_leftovers(self):
        repo = self.make_repo()
        self.ignore(repo, '*.log')
        branch = self.work(repo)
        (repo / 'build.log').write_text('ignored')
        (repo / '.my-agent' / ID / 'work').mkdir()
        (repo / '.my-agent' / ID / 'work' / 'note.md').write_text('n')
        r = self.cleanup(repo)
        self.assertIn('switched to main, deleted', self.line(r, 0))
        self.assertTrue((repo / 'build.log').is_file())

    def test_task_folder_does_not_count_when_it_is_not_git_ignored(self):
        repo = self.make_repo()
        self.unignore(repo, '.my-agent/')
        branch = self.work(repo)
        self.assertIn('?? .my-agent/', out(repo, 'status', '--porcelain', '-uall'))
        r = self.cleanup(repo)
        self.assertIn(f'switched to main, deleted {branch}', self.line(r, 0))
        self.assertTrue((repo / '.my-agent' / ID / 'intake.md').is_file())   # still on disk after the switch

    def test_a_rename_is_one_path(self):
        repo = self.make_repo()
        branch = self.work(repo)
        git(repo, 'mv', 'a.txt', 'b.txt')
        line = self.kept(self.cleanup(repo))
        self.assertIn(f'kept {branch}: uncommitted changes (1 paths: b.txt', line)

    def test_base_checked_out_in_another_worktree_refuses_the_fast_forward(self):
        repo = self.make_repo()
        branch = self.work(repo)
        git(repo, 'worktree', 'add', '-q', str(self.root / 'other'), 'main')
        before = sha(repo, 'main')
        line = self.kept(self.cleanup(repo))
        self.assertIn(f'kept {branch}: fast-forward of main refused: ', line)
        self.untouched(repo, branch, before)

    def test_refused_branch_delete_names_the_step_and_keeps_the_fast_forward(self):
        repo = self.make_repo()
        git(repo, 'branch', 'old')
        branch = self.work(repo)
        git(repo, 'branch', '-q', '--set-upstream-to=old', branch)   # `branch -d` then judges against `old`, which lacks the commit
        tip = sha(repo)
        line = self.kept(self.cleanup(repo))
        self.assertIn(f'kept {branch}: git branch -d refused: ', line)
        self.assertIn(f'main was fast-forwarded to {tip}', line)
        self.assertEqual((head(repo), sha(repo, 'main')), ('main', tip))
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{branch}', check=False).returncode, 0)

    def test_refused_switch_names_the_step(self):
        repo = self.make_repo()
        branch = self.work(repo)
        git(repo, 'branch', '-q', '-f', 'main', branch)   # main holds the commit: no fast-forward is tried
        git(repo, 'worktree', 'add', '-q', str(self.root / 'other'), 'main')   # but it is checked out there: the switch is refused
        tip = sha(repo)
        line = self.kept(self.cleanup(repo))
        self.assertIn(f'kept {branch}: git switch main refused: ', line)
        self.untouched(repo, branch, tip)

    def test_nothing_to_do_cases(self):
        repo = self.make_repo('a')
        branch = self.work(repo, record=False)   # a branch the person made
        before = sha(repo, 'main')
        self.assertEqual(self.line(self.cleanup(repo), 0), 'task-branch: nothing to do (not a branch this task made)')
        self.untouched(repo, branch, before)
        proceed = self.make_repo('b')   # `Proceed as is`: the task stayed on main
        self.task_folder(proceed)
        self.assertEqual(self.line(self.cleanup(proceed), 0), 'task-branch: nothing to do (not a branch this task made)')
        self.assertEqual(head(proceed), 'main')
        nodel = self.make_repo('c')   # no Delivered line
        branch = self.work(nodel, delivered=False)
        line = self.line(self.cleanup(nodel), 0)
        self.assertTrue(line.startswith('task-branch: nothing to do ('), line)
        self.assertIn('Delivered', line)
        self.untouched(nodel, branch, sha(nodel, 'main'))
        other = self.make_repo('d')   # the record names another task
        branch = self.work(other, task='261201-bar')
        self.task_folder(other, ID)
        self.assertEqual(self.line(self.cleanup(other), 0), 'task-branch: nothing to do (not a branch this task made)')
        self.untouched(other, branch, sha(other, 'main'))
        self.assertTrue(keys(other, branch))

    def test_not_a_git_folder_is_nothing_to_do(self):
        folder = self.root / 'plain'
        folder.mkdir()
        self.assertTrue(self.line(self.cleanup(folder), 0).startswith('task-branch: nothing to do ('))

    def test_bad_arguments_are_exit_2(self):
        repo = self.make_repo()
        cases = [('cleanup', '--location', 'relative', '--task', str(repo / '.my-agent' / ID)),
                 ('cleanup', '--location', str(self.root / 'missing'), '--task', str(repo / '.my-agent' / ID)),
                 ('cleanup', '--location', str(repo), '--task', '.my-agent/x'),
                 ('cleanup', '--location', str(repo)),
                 ('worktree', '--location', str(repo), '--task-id', 'bad id'),
                 ('worktree', '--location', 'relative', '--task-id', ID),
                 ('nonsense',)]
        for args in cases:
            with self.subTest(args=args):
                r = run_script(SCRIPT, *args, cwd=self.root)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertEqual(r.stdout, '')
        self.assertEqual(head(repo), 'main')

    def test_end_to_end_with_intake_work_branch(self):
        repo = self.make_repo()
        data = self.root / 'data'
        data.mkdir()
        r = run_script(INTAKE, 'work-branch', '--loc', str(repo), '--slug', 'foo', '--data-dir', str(data),
                       '--task-dir', '.my-agent', cwd=self.root,
                       drop=('MA_TASK_DIR', 'CLAUDE_PLUGIN_OPTION_TASK_DIR', 'MA_PROJECTS_FILE'))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        branch = r.stdout.split('switched to ')[1].split(' ')[0]
        task = branch.split('/', 1)[1]
        commit(repo, 'a.txt')
        tip = sha(repo)
        self.task_folder(repo, task)
        line = self.line(self.cleanup(repo, task), 0)
        self.assertEqual(line, f'task-branch: fast-forwarded main to {tip}, switched to main, deleted {branch}')

    def test_the_fetch_is_local_and_never_recurses_into_submodules(self):
        repo = self.make_repo()
        branch = self.work(repo)
        r, calls = self.traced_cleanup(repo)
        self.assertIn('fast-forwarded main', self.line(r, 0))
        self.assertEqual([c for c in calls if 'fetch' in c],
                         [['fetch', '--no-recurse-submodules', '.', f'{branch}:refs/heads/main']])

    def test_the_script_never_forces_pushes_or_goes_to_the_network(self):
        src = SCRIPT.read_text(encoding='utf-8')
        words = [n.value for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        for bad in ('-D', '--force', '-f', 'push', 'pull', 'clone', 'ls-remote', 'origin', 'remote'):
            self.assertNotIn(bad, words)
        self.assertEqual([w for w in words if w.startswith('+')], [])
        self.assertIn("'fetch', '--no-recurse-submodules', '.'", src)   # the only fetch is the local one
        self.assertEqual(src.count("'fetch'"), 1)

    # ---- the task commit: the sha of `Delivered: commit:<sha>` must be the tip of the branch ----

    def test_a_commit_after_the_delivered_one_keeps_the_branch(self):
        repo = self.make_repo()
        branch = self.work(repo)
        commit(repo, 'later.txt')   # made by the person after the task commit
        before = sha(repo, 'main')
        line = self.kept(self.cleanup(repo))
        self.assertEqual(line, f'task-branch: kept {branch}: {branch} has commits after the task commit')
        self.untouched(repo, branch, before)
        self.assertTrue(keys(repo, branch))

    def test_a_commit_after_the_delivered_one_keeps_the_branch_when_the_base_holds_the_delivered_commit(self):
        repo = self.make_repo()
        branch = self.work(repo)
        git(repo, 'branch', '-q', '-f', 'main', branch)   # the delivered commit is already on main
        commit(repo, 'later.txt')
        before = sha(repo, 'main')
        line = self.kept(self.cleanup(repo))
        self.assertEqual(line, f'task-branch: kept {branch}: {branch} has commits after the task commit')
        self.untouched(repo, branch, before)

    def test_an_amended_or_reset_branch_keeps_the_branch_with_its_own_reason(self):
        for how in ('amend', 'reset'):
            with self.subTest(how=how):
                repo = self.make_repo(how)
                branch = self.work(repo)
                if how == 'amend':
                    git(repo, 'commit', '-q', '--amend', '-m', 'reworded')   # a new commit; the delivered one is off the branch
                else:
                    git(repo, 'reset', '-q', '--hard', 'HEAD~1')   # the tip is now older than the delivered commit
                before = sha(repo, 'main')
                line = self.kept(self.cleanup(repo))
                self.assertEqual(line, f'task-branch: kept {branch}: {branch} no longer holds the task commit (amended or reset)')
                self.untouched(repo, branch, before)
                self.assertTrue(keys(repo, branch))

    def test_an_unresolvable_sha_keeps_the_branch(self):
        for bad in ('0123456789abcdef0123456789abcdef01234567', 'deadbee'):
            with self.subTest(sha=bad):
                repo = self.make_repo(f'u{len(bad)}')
                branch = self.work(repo)
                self.task_folder(repo, commit_sha=bad)
                before = sha(repo, 'main')
                line = self.kept(self.cleanup(repo))
                self.assertEqual(line, f'task-branch: kept {branch}: the task commit {bad} cannot be resolved')
                self.untouched(repo, branch, before)

    def test_a_short_and_a_full_sha_are_both_the_task_commit(self):
        for form in ('short', 'min', 'full'):
            with self.subTest(form=form):
                repo = self.make_repo(form)
                branch = self.work(repo)
                full = out(repo, 'rev-parse', 'HEAD')
                self.task_folder(repo, commit_sha={'short': sha(repo), 'min': full[:4], 'full': full}[form])
                self.assertEqual(self.line(self.cleanup(repo), 0),
                                 f'task-branch: fast-forwarded main to {sha(repo, "main")}, switched to main, deleted {branch}')
                self.assertEqual(out(repo, 'rev-parse', 'main'), full)

    def pile_up(self, repo):
        """Many commits on `pile` through one `git fast-import`, until two share their first four hex digits.
        Returns that prefix; the history is fixed, so the pair is the same on every run."""
        count = 1500
        stream = ''.join(f'commit refs/heads/pile\ncommitter t <t@t> {1700000000 + i} +0000\ndata 6\nc{i:05d}\n'
                         for i in range(count))
        subprocess.run(['git', '-C', str(repo), 'fast-import', '--quiet'], input=stream, text=True, check=True)
        seen = {}
        for full in out(repo, 'rev-list', 'pile').split():
            if full[:4] in seen:
                return full[:4]
            seen[full[:4]] = full
        self.fail('no two commits share their first four hex digits')

    def test_an_ambiguous_abbreviated_sha_keeps_the_branch(self):
        repo = self.make_repo()
        prefix = self.pile_up(repo)
        branch = self.work(repo)
        self.task_folder(repo, commit_sha=prefix)
        self.assertNotEqual(git(repo, 'rev-parse', '--verify', '-q', f'{prefix}^{{commit}}', check=False).returncode, 0)
        before = sha(repo, 'main')
        line = self.kept(self.cleanup(repo))
        self.assertEqual(line, f'task-branch: kept {branch}: the task commit {prefix} cannot be resolved')
        self.untouched(repo, branch, before)

    def test_with_several_delivered_lines_the_last_one_counts(self):
        repo = self.make_repo()
        first = out(repo, 'rev-parse', 'HEAD')
        branch = self.work(repo)
        tip = out(repo, 'rev-parse', 'HEAD')
        intake = repo / '.my-agent' / ID / 'intake.md'
        intake.write_text(f'Status: done\nDelivered: commit:{first}\nDelivered: commit:{tip}\n', encoding='utf-8')
        self.assertEqual(self.line(self.cleanup(repo), 0),
                         f'task-branch: fast-forwarded main to {sha(repo, "main")}, switched to main, deleted {branch}')
        repo = self.make_repo('b')   # an older line last: the branch is past it
        first = out(repo, 'rev-parse', 'HEAD')
        branch = self.work(repo)
        tip = out(repo, 'rev-parse', 'HEAD')
        intake = repo / '.my-agent' / ID / 'intake.md'
        intake.write_text(f'Status: done\nDelivered: commit:{tip}\nDelivered: commit:{first}\n', encoding='utf-8')
        before = sha(repo, 'main')
        self.assertEqual(self.kept(self.cleanup(repo)), f'task-branch: kept {branch}: {branch} has commits after the task commit')
        self.untouched(repo, branch, before)


class TaskWorktreeTest(Scratch):
    def make_worktree(self, task=ID, name='proj'):
        repo = self.make_repo(name)
        r = run_script(SCRIPT, 'worktree', '--location', str(repo), '--task-id', task, cwd=self.root)
        wt = repo / '.claude' / 'worktrees' / f'task-{task}'
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return repo, wt, r

    def deliver(self, repo, wt, task=ID, copy=True, copy_name=None):
        """A commit in the worktree, its task folder with the Delivered line, and the task log copy in the main checkout."""
        commit(wt, 'a.txt')
        folder = self.task_folder(wt, task)
        if copy:
            shutil.copytree(folder, repo / '.my-agent' / (copy_name or task))
        return folder

    def test_worktree_creates_the_folder_the_branch_and_the_record(self):
        repo, wt, r = self.make_worktree()
        self.assertEqual(r.stdout.strip(), f'task-worktree: created {wt} on {BRANCH} (from main)')
        self.assertTrue((wt / '.git').is_file())
        self.assertEqual(head(wt), BRANCH)
        self.assertEqual(keys(repo), {f'branch.{BRANCH}.my-agent-task': ID, f'branch.{BRANCH}.my-agent-base': 'main',
                                      f'branch.{BRANCH}.my-agent-worktree': str(wt)})

    def test_worktree_from_a_detached_head_records_detached(self):
        repo = self.make_repo()
        git(repo, 'checkout', '-q', '--detach')
        r = run_script(SCRIPT, 'worktree', '--location', str(repo), '--task-id', ID, cwd=self.root)
        self.assertIn('(from (detached))', self.line(r, 0))
        self.assertEqual(keys(repo)[f'branch.{BRANCH}.my-agent-base'], '(detached)')

    def test_worktree_failure_prints_not_created(self):
        repo, wt, _ = self.make_worktree()
        r = run_script(SCRIPT, 'worktree', '--location', str(repo), '--task-id', ID, cwd=self.root)
        line = self.line(r, 1)
        self.assertTrue(line.startswith('task-worktree: not created: '), line)
        self.assertEqual(head(repo), 'main')
        self.assertEqual(head(wt), BRANCH)

    def test_worktree_config_failure_is_reported(self):
        repo = self.make_repo()
        (repo / '.git' / 'config.lock').write_text('')
        r = run_script(SCRIPT, 'worktree', '--location', str(repo), '--task-id', ID, cwd=self.root)
        line = self.line(r, 0)
        self.assertIn(f'task-worktree: created {repo}/.claude/worktrees/task-{ID} on {BRANCH} (from main); not recorded: ', line)

    def test_cleanup_fast_forwards_removes_the_worktree_and_deletes_the_branch(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        tip = sha(wt)
        r = self.cleanup(wt)
        self.assertEqual(self.line(r, 0), f"task-branch: removed worktree {wt} and deleted {BRANCH}; this session's folder is gone, close this session")
        self.assertFalse(wt.exists())
        self.assertEqual((head(repo), sha(repo, 'main')), ('main', tip))
        self.assertEqual(len(out(repo, 'rev-list', '--parents', '-n1', 'main').split()), 2)
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{BRANCH}', check=False).returncode, 1)
        self.assertEqual(keys(repo), {})
        self.assertTrue((repo / '.my-agent' / ID / 'intake.md').is_file())
        self.assertNotIn('worktrees/task', out(repo, 'worktree', 'list'))

    def test_the_new_session_may_have_another_task_id(self):
        repo, wt, _ = self.make_worktree(task='261201-foo')
        self.deliver(repo, wt, task='261202-bar')
        r = self.cleanup(wt, task='261202-bar')
        self.assertIn('removed worktree', self.line(r, 0))
        self.assertFalse(wt.exists())

    def assert_kept(self, repo, wt, r, reason, main_sha):
        line = self.kept(r)
        self.assertEqual(line.split(': ', 2)[:2], ['task-branch', f'kept worktree {wt} and {BRANCH}'], line)
        self.assertIn(reason, line)
        self.assertTrue(wt.is_dir())
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{BRANCH}', check=False).returncode, 0)
        self.assertEqual(sha(repo, 'main'), main_sha)

    def test_kept_when_the_main_checkout_is_on_another_branch(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        git(repo, 'switch', '-q', '-c', 'feature/x')
        r = self.cleanup(wt)
        self.assert_kept(repo, wt, r, 'the main checkout is on feature/x, not main', sha(repo, 'main'))

    def test_kept_when_the_main_checkout_has_a_leftover_change(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        (repo / 'f.txt').write_text('changed')
        r = self.cleanup(wt)
        self.assert_kept(repo, wt, r, 'uncommitted changes (1 paths: f.txt', sha(repo, 'main'))

    def test_task_log_copy_in_the_main_checkout_does_not_count_as_leftover(self):
        repo, wt, _ = self.make_worktree()
        self.unignore(repo, '.my-agent/')   # the main checkout does not ignore the copy
        (wt / '.my-agent').mkdir()
        (wt / '.my-agent' / '.gitignore').write_text('*\n')   # the worktree does
        self.deliver(repo, wt)
        self.assertIn('?? .my-agent/', out(repo, 'status', '--porcelain'))
        self.assertIn('removed worktree', self.line(self.cleanup(wt), 0))

    def test_kept_when_main_cannot_be_fast_forwarded(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        commit(repo, 'other.txt')
        r = self.cleanup(wt)
        self.assert_kept(repo, wt, r, 'main has 1 commits the task commit lacks', sha(repo, 'main'))

    def test_kept_when_the_task_log_copy_is_missing(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt, copy=False)
        r = self.cleanup(wt)
        self.assert_kept(repo, wt, r, 'the main checkout has no task log copy', sha(repo, 'main'))

    def test_kept_when_the_worktree_holds_an_untracked_file(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        (wt / 'notes.txt').write_text('n')   # untracked, not ignored: `git worktree remove` refuses
        tip = sha(wt)
        line = self.kept(self.cleanup(wt))
        self.assertIn(f'kept worktree {wt} and {BRANCH}: git worktree remove refused: ', line)
        self.assertIn(f'main was fast-forwarded to {tip}', line)
        self.assertTrue(wt.is_dir())
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{BRANCH}', check=False).returncode, 0)

    def test_the_person_s_git_config_cannot_hide_an_untracked_file(self):
        for key, value in (('status.showUntrackedFiles', 'no'), ('status.showUntrackedFiles', 'false'),
                           ('status.ignoreSubmodules', 'all'), ('diff.ignoreSubmodules', 'all'),
                           ('core.untrackedCache', 'true'), ('status.renames', 'false')):
            with self.subTest(config=f'{key}={value}'):
                repo, wt, _ = self.make_worktree(name=f'{key}-{value}')
                git(repo, 'config', '--local', key, value)
                self.deliver(repo, wt)
                tip = sha(wt)
                (wt / 'notes.txt').write_text('n')
                if key == 'status.showUntrackedFiles':
                    self.assertEqual(out(wt, 'status', '--porcelain'), '')   # the config hides it from a plain `git status`
                line = self.kept(self.cleanup(wt))
                self.assertIn(f'kept worktree {wt} and {BRANCH}: git worktree remove refused: ', line)
                self.assertIn(f'main was fast-forwarded to {tip}', line)
                self.assertNotIn('close this session', line)
                self.assertTrue((wt / 'notes.txt').is_file())
                self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{BRANCH}', check=False).returncode, 0)

    # ---- the base already holds the task commit (criterion 9: the main checkout is not touched) ----

    def base_holds(self, repo, where):
        """The base `main` holds the task commit, moved there by hand; the main checkout is `where`:
        `on-base` (fast-forwarded in place), `other` (on a branch that lacks the commit) or `detached`."""
        if where == 'on-base':
            git(repo, 'merge', '-q', '--ff-only', BRANCH)
            return
        if where == 'other':
            git(repo, 'switch', '-q', '-c', 'feature/x')
        else:
            git(repo, 'switch', '-q', '--detach')
        git(repo, 'fetch', '-q', '.', f'{BRANCH}:refs/heads/main')   # main is not checked out anywhere: allowed
        self.assertNotEqual(git(repo, 'merge-base', '--is-ancestor', BRANCH, 'HEAD', check=False).returncode, 0)

    def assert_removed(self, repo, wt, r):
        self.assertEqual(self.line(r, 0), f"task-branch: removed worktree {wt} and deleted {BRANCH}; this session's folder is gone, close this session")
        self.assertFalse(wt.exists())
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{BRANCH}', check=False).returncode, 1)
        self.assertEqual(keys(repo), {})
        self.assertNotIn('worktrees/task', out(repo, 'worktree', 'list'))
        self.assertTrue((repo / '.my-agent' / ID / 'intake.md').is_file())

    def test_base_holds_the_commit_and_the_main_checkout_is_on_it_and_clean(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        tip = sha(wt)
        self.base_holds(repo, 'on-base')
        self.assertEqual((head(repo), sha(repo, 'main')), ('main', tip))
        self.assert_removed(repo, wt, self.cleanup(wt))
        self.assertEqual((head(repo), sha(repo, 'main')), ('main', tip))   # no move
        self.assertEqual(out(repo, 'status', '--porcelain'), '')

    def test_base_holds_the_commit_and_the_main_checkout_is_on_another_branch(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        tip = sha(wt)
        self.base_holds(repo, 'other')
        other = sha(repo, 'feature/x')
        self.assert_removed(repo, wt, self.cleanup(wt))
        self.assertEqual((head(repo), sha(repo, 'feature/x'), sha(repo, 'main')), ('feature/x', other, tip))

    def test_base_holds_the_commit_and_the_main_checkout_is_detached(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        tip = sha(wt)
        self.base_holds(repo, 'detached')
        at = sha(repo)
        self.assert_removed(repo, wt, self.cleanup(wt))
        self.assertEqual((head(repo), sha(repo), sha(repo, 'main')), ('', at, tip))

    def test_base_holds_the_commit_and_the_main_checkout_has_a_leftover_change(self):
        for where in ('on-base', 'other', 'detached'):
            for name in ('f.txt', 'notes.txt'):   # tracked, untracked
                with self.subTest(where=where, changed=name):
                    repo, wt, _ = self.make_worktree(name=f'{where}-{name}')
                    self.deliver(repo, wt)
                    tip = sha(wt)
                    self.base_holds(repo, where)
                    (repo / name).write_text('changed')
                    before = (out(repo, 'status', '--porcelain'), head(repo), sha(repo))
                    self.assertNotEqual(before[0], '')
                    self.assert_removed(repo, wt, self.cleanup(wt))
                    self.assertEqual((out(repo, 'status', '--porcelain'), head(repo), sha(repo)), before)
                    self.assertEqual((repo / name).read_text(), 'changed')   # the change is left as it was
                    self.assertEqual(sha(repo, 'main'), tip)

    def test_base_holds_the_commit_and_has_moved_further(self):
        for where in ('on-base', 'other'):
            with self.subTest(where=where):
                repo, wt, _ = self.make_worktree(name=where)
                self.deliver(repo, wt)
                self.base_holds(repo, where)
                checked_out = head(repo)
                git(repo, 'switch', '-q', 'main')
                commit(repo, 'later.txt')
                further = sha(repo)
                git(repo, 'switch', '-q', checked_out)
                self.assert_removed(repo, wt, self.cleanup(wt))
                self.assertEqual((head(repo), sha(repo, 'main')), (checked_out, further))

    def test_base_holds_the_commit_but_the_task_log_copy_is_missing(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt, copy=False)
        self.base_holds(repo, 'other')
        r = self.cleanup(wt)
        self.assert_kept(repo, wt, r, 'the main checkout has no task log copy', sha(repo, 'main'))
        self.assertEqual(head(repo), 'feature/x')
        self.assertIn(f'branch.{BRANCH}.my-agent-worktree', ' '.join(keys(repo)))

    def test_base_holds_the_commit_but_the_worktree_holds_an_untracked_file(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        tip = sha(wt)
        self.base_holds(repo, 'other')
        (wt / 'notes.txt').write_text('n')
        line = self.kept(self.cleanup(wt))
        self.assertIn(f'kept worktree {wt} and {BRANCH}: git worktree remove refused: ', line)
        self.assertNotIn('fast-forwarded', line)   # nothing was moved
        self.assertTrue(wt.is_dir())
        self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{BRANCH}', check=False).returncode, 0)
        self.assertEqual((head(repo), sha(repo, 'main'), sha(wt)), ('feature/x', tip, tip))
        self.assertEqual(len(keys(repo)), 3)

    def test_base_lacks_the_commit_and_the_main_checkout_is_detached(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        git(repo, 'switch', '-q', '--detach')
        r = self.cleanup(wt)
        self.assert_kept(repo, wt, r, 'the main checkout is on (detached), not main', sha(repo, 'main'))

    def test_base_lacks_the_commit_and_the_main_checkout_branch_holds_it(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        git(repo, 'switch', '-q', '-c', 'feature/x', BRANCH)
        r = self.cleanup(wt)   # only the recorded base counts
        self.assert_kept(repo, wt, r, 'the main checkout is on feature/x, not main', sha(repo, 'main'))

    # ---- the task commit: the sha of `Delivered: commit:<sha>` must be the tip of the branch ----

    def assert_nothing_moved(self, repo, wt, r, reason, main_sha, main_head='main'):
        self.assert_kept(repo, wt, r, reason, main_sha)
        self.assertNotIn('removed', r.stdout)
        self.assertNotIn('fast-forwarded', r.stdout)
        self.assertEqual(head(repo), main_head)
        self.assertEqual(len(keys(repo)), 3)

    def test_a_commit_after_the_delivered_one_keeps_the_worktree(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        commit(wt, 'later.txt')
        r = self.cleanup(wt)
        self.assert_nothing_moved(repo, wt, r, f'{BRANCH} has commits after the task commit', sha(repo, 'main'))
        self.assertTrue(r.stdout.strip().endswith(f'{BRANCH}: {BRANCH} has commits after the task commit'), r.stdout)

    def test_a_commit_after_the_delivered_one_keeps_the_worktree_when_the_base_holds_the_delivered_commit(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        tip = sha(wt)
        self.base_holds(repo, 'other')
        commit(wt, 'later.txt')
        r = self.cleanup(wt)
        self.assert_nothing_moved(repo, wt, r, f'{BRANCH} has commits after the task commit', tip, 'feature/x')

    def test_a_commit_after_the_delivered_one_comes_before_the_task_log_copy_check(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt, copy=False)
        commit(wt, 'later.txt')
        r = self.cleanup(wt)
        self.assert_nothing_moved(repo, wt, r, f'{BRANCH} has commits after the task commit', sha(repo, 'main'))

    def test_an_amended_or_reset_branch_keeps_the_worktree_with_its_own_reason(self):
        for how in ('amend', 'reset'):
            with self.subTest(how=how):
                repo, wt, _ = self.make_worktree(name=how)
                self.deliver(repo, wt)
                if how == 'amend':
                    git(wt, 'commit', '-q', '--amend', '-m', 'reworded')
                else:
                    git(wt, 'reset', '-q', '--hard', 'HEAD~1')
                r = self.cleanup(wt)
                reason = f'{BRANCH} no longer holds the task commit (amended or reset)'
                self.assert_nothing_moved(repo, wt, r, reason, sha(repo, 'main'))
                self.assertTrue(r.stdout.strip().endswith(f'{BRANCH}: {reason}'), r.stdout)

    def test_an_unresolvable_sha_keeps_the_worktree(self):
        for bad in ('0123456789abcdef0123456789abcdef01234567', 'deadbee'):
            with self.subTest(sha=bad):
                repo, wt, _ = self.make_worktree(name=f'u{len(bad)}')
                self.deliver(repo, wt)
                folder = self.task_folder(wt, commit_sha=bad)
                shutil.copy(folder / 'intake.md', repo / '.my-agent' / ID / 'intake.md')
                r = self.cleanup(wt)
                self.assert_nothing_moved(repo, wt, r, f'the task commit {bad} cannot be resolved', sha(repo, 'main'))

    def test_a_short_sha_is_the_task_commit_in_a_worktree(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        self.task_folder(wt, commit_sha=out(wt, 'rev-parse', 'HEAD')[:4])
        self.assertIn('removed worktree', self.line(self.cleanup(wt), 0))

    def test_the_delete_compares_with_the_base_and_writes_no_config(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        self.base_holds(repo, 'other')   # HEAD lacks the commit: a plain `-d` would refuse

        def rest():
            return [x for x in out(repo, 'config', '--local', '--list').splitlines() if not x.startswith(f'branch.{BRANCH}.')]
        before = rest()
        r, calls = self.traced_cleanup(wt)
        self.assert_removed(repo, wt, r)
        self.assertEqual(rest(), before)
        self.assertEqual([c for c in calls if 'branch' in c and '--show-current' not in c],
                         [['-c', f'branch.{BRANCH}.remote=.', '-c', f'branch.{BRANCH}.merge=refs/heads/main', 'branch', '-d', BRANCH]])
        configs = [c for c in calls if c[0] == 'config']
        self.assertTrue(configs)
        self.assertEqual([c for c in configs if c[1] != '--get'], [])

    def test_a_branch_with_an_upstream_of_its_own_gets_no_c_options(self):
        for upstream, deleted in (('holds', True), ('lacks', False), ('gone', False)):
            with self.subTest(upstream=upstream):
                repo, wt, _ = self.make_worktree(name=upstream)
                remote = self.root / f'{upstream}.git'
                git(self.root, 'init', '-q', '--bare', str(remote))
                git(repo, 'remote', 'add', 'origin', str(remote))
                git(wt, 'push', '-q', '-u', 'origin', BRANCH)
                self.deliver(repo, wt)
                if upstream == 'holds':
                    git(wt, 'push', '-q')
                elif upstream == 'gone':   # still configured, but the remote branch is gone: git falls back to HEAD
                    git(repo, 'push', '-q', 'origin', '--delete', BRANCH)
                    self.assertNotEqual(git(wt, 'rev-parse', '-q', '--verify', '@{upstream}', check=False).returncode, 0)
                self.base_holds(repo, 'other')
                r, calls = self.traced_cleanup(wt)
                self.assertEqual([c for c in calls if 'branch' in c and '--show-current' not in c], [['branch', '-d', BRANCH]])
                if deleted:
                    self.assert_removed(repo, wt, r)
                else:
                    line = self.kept(r)
                    self.assertIn(f'kept {BRANCH}: git branch -d refused: ', line)
                    self.assertIn(f'worktree {wt} removed', line)
                    self.assertTrue(line.endswith("; this session's folder is gone, close this session"), line)
                    self.assertEqual(len(line.splitlines()), 1)
                    self.assertEqual(git(repo, 'rev-parse', '--verify', '-q', f'refs/heads/{BRANCH}', check=False).returncode, 0)

    def test_a_worktree_with_no_record_is_nothing_to_do(self):
        repo = self.make_repo()
        wt = repo / '.claude' / 'worktrees' / 'task-x'
        git(repo, 'worktree', 'add', '-q', '-b', 'my-agent-task/x', str(wt))
        self.deliver(repo, wt, task='x')
        r = self.cleanup(wt, task='x')
        self.assertEqual(self.line(r, 0), 'task-branch: nothing to do (not a branch this task made)')
        self.assertTrue(wt.is_dir())

    def test_a_record_for_another_worktree_path_is_nothing_to_do(self):
        repo, wt, _ = self.make_worktree()
        self.deliver(repo, wt)
        git(repo, 'config', f'branch.{BRANCH}.my-agent-worktree', str(self.root / 'elsewhere'))
        self.assertIn('nothing to do', self.line(self.cleanup(wt), 0))
        self.assertTrue(wt.is_dir())

    def test_no_delivered_line_is_nothing_to_do(self):
        repo, wt, _ = self.make_worktree()
        commit(wt, 'a.txt')
        self.task_folder(wt, ID, delivered=False)
        line = self.line(self.cleanup(wt), 0)
        self.assertTrue(line.startswith('task-branch: nothing to do ('), line)
        self.assertTrue(wt.is_dir())


if __name__ == '__main__':
    unittest.main()
