"""Find the active my-agent task for a folder (docs/specs/my-agent/resume-and-task-location.md, "the order in which hooks find .active").

1. the git root of `cwd` (nearest ancestor with a `.git` entry, file or folder) → `<root>/<task_dir>/.active` (`ma_data.task_dir()`, default `.my-agent`);
   when that root is a linked worktree (`.git` file, e.g. an isolation:worktree agent in
   `<loc>/.claude/worktrees/agent-<id>`, probe r2) and has no `.active`, the `.active` of the checkout that
   contains it (the nearest ancestor with a `.git` entry of the same repository, main or linked), then the main
   worktree's `.active`, then (no checkout above it) the location `X` of a unit copy `<X>/.claude/worktrees/my-agent-*`
   whose repository lies inside `X` (the store of a non-git location); a root whose `.git` is a folder never looks at parent folders;
   outside any git repo, the nearest of `cwd` and its ancestors with `<task_dir>/.active` (a location such as
   the data folder run from itself, which Intake writes no index line for);
2. `<tasks_dir>/active-index.json` (`{"<run folder>": "<task location>"}`): inside a git repo, only the entry for
   its root (or containing / main checkout), so a run folder such as ~/dev never reaches the repos below it; outside git, the
   entry for `cwd` or its nearest ancestor.

`.active` is four `key: value` lines: task, phase, session, started (docs/specs/my-agent/run-log.md, "Task ID rules").
"""
import json
from pathlib import Path
from typing import NamedTuple

import ma_data
import ma_path


class Active(NamedTuple):
    """`location` is as given (not resolved); `task_dir` is resolved (the records folder may be a link), so it compares
    equal to resolved tool paths. The records folder is `task_dir.parent`."""
    location: Path
    task: str
    phase: str
    session: str
    started: str
    task_dir: Path
    log: Path


BROKEN = ('my-agent: {path} has no `task:` line, so it cannot be read as the active task. As it is, the G1-B and '
          'verdict-freshness hooks do not apply. Fix or delete `.active`.')


def in_subagent(inp: dict) -> bool:
    """True when the hook input comes from inside a subagent (it has `agent_id`). The gate hooks skip such calls;
    scope-guard.py covers subagents. A session started with `--agent` has `agent_id` on its main thread too, so the
    gate hooks skip that whole session."""
    return bool(inp.get('agent_id'))


def owns(active: 'Active', inp: dict) -> bool:
    """False only when `.active` `session:` and the input `session_id` are both set and differ: another session of
    the same repo is not this task's session, so the gate hooks let it through (fail open, as session-notice.py
    compares). If either side is empty the hook applies (closed side)."""
    mine, theirs = active.session, inp.get('session_id')
    return not (mine and theirs and mine != theirs)


def default_tasks_dir() -> Path:
    return ma_data.data_dir()


def read_active(location: Path, broken: list = None, sub: str = None):
    """The Active task of `location`, or None. A `.active` that exists but cannot be read or has no usable `task:` line (empty, `.`, `..`, or with a separator) is
    appended to `broken` (C9: hooks warn instead of passing silently). `sub` is the raw `--task-dir` value."""
    root = ma_data.task_root(location, sub)
    path = root / '.active'
    try:
        text = path.read_text(encoding='utf-8')
    except (FileNotFoundError, NotADirectoryError):
        return None
    except (OSError, UnicodeDecodeError):   # there, but unreadable
        text = ''
    f = {}
    for line in text.splitlines():
        key, sep, value = line.partition(':')
        if sep:
            f[key.strip()] = value.strip()
    task = f.get('task', '')
    if not task or '/' in task or '\\' in task or task in ('.', '..'):   # empty or a path: never derive from it
        if broken is not None:
            broken.append(path)
        return None
    try:
        root = root.resolve()
    except (OSError, RuntimeError):
        pass
    task_dir = root / task
    return Active(location, task, f.get('phase', ''), f.get('session', ''), f.get('started', ''),
                  task_dir, task_dir / 'run-log.md')


def git_root(start: Path):
    for d in (start, *start.parents):
        if (d / '.git').exists():
            return d
    return None


def common_dir(root: Path):
    """The repository's common git dir for the checkout `root`: `root/.git` when that is a folder, the `commondir`
    of the `gitdir:` file when it is a linked worktree, else None."""
    git = root / '.git'
    if git.is_dir():
        return git.resolve()
    try:
        text = git.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return None
    if not text.startswith('gitdir:'):
        return None
    gitdir = (root / text[len('gitdir:'):].strip()).resolve()
    try:
        return (gitdir / (gitdir / 'commondir').read_text(encoding='utf-8').strip()).resolve()
    except (OSError, UnicodeDecodeError):
        return gitdir.parent.parent if gitdir.parent.name == 'worktrees' else None


def main_worktree(root: Path):
    """The main worktree of a linked worktree `root` (its `.git` is a `gitdir:` file), else None."""
    if not (root / '.git').is_file():
        return None
    common = common_dir(root)
    return common.parent if common is not None and common.name == '.git' else None


def containing_checkout(root: Path):
    """For a linked worktree `root` (e.g. an isolation:worktree agent in `<loc>/.claude/worktrees/agent-<id>`), the
    nearest ancestor checkout of the same repository (main or linked), else None. It stops at the first ancestor
    with a `.git` entry."""
    if not (root / '.git').is_file():
        return None
    common = common_dir(root)
    if common is None:
        return None
    for d in (root.parent, *root.parent.parents):
        if (d / '.git').exists():
            other = common_dir(d)
            return d if other is not None and ma_path.same(other, common) else None
    return None


def copy_location(root: Path):
    """For a linked worktree `root` named `my-agent-*` directly under `<X>/.claude/worktrees/` whose common git folder
    lies inside `X` (a unit copy of a non-git location: its repository is the store under the task folder), `X`, else
    None."""
    if not root.name.startswith('my-agent-') or not (root / '.git').is_file():
        return None
    if root.parent.name != 'worktrees' or root.parent.parent.name != '.claude':
        return None
    X, common = root.parent.parent.parent, common_dir(root)
    return X if common is not None and ma_path.under(common, X) else None


def find_active(cwd: str, tasks_dir: Path = None, broken: list = None, sub: str = None):
    """The Active task for `cwd`, or None. Never raises. `broken` collects `.active` files it met without a task."""
    try:
        start = Path(cwd).expanduser().resolve()
    except (OSError, RuntimeError, TypeError, ValueError):
        return None
    root = git_root(start)
    if root is not None:
        found = read_active(root, broken, sub)
        if found:
            return found
        container = containing_checkout(root)
        found = read_active(container, broken, sub) if container is not None else None
        if found:
            return found
        main = main_worktree(root)
        found = read_active(main, broken, sub) if main is not None else None
        if found:
            return found
        home = copy_location(root) if container is None and main is None else None   # a store-backed unit copy
        found = read_active(home, broken, sub) if home is not None else None
        if found:
            return found
        candidates = []   # a repo never takes a parent's index entry
        for d in (root, container, main, home):
            if d is not None and d not in candidates:
                candidates.append(d)
    else:
        for d in (start, *start.parents):
            found = read_active(d, broken, sub)
            if found:
                return found
        candidates = [start, *start.parents]
    try:
        index = json.loads((Path(tasks_dir or default_tasks_dir()) / 'active-index.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if not isinstance(index, dict):
        return None
    keys = {}
    for k, v in index.items():
        try:
            keys[Path(k).expanduser().resolve()] = v
        except (OSError, RuntimeError, TypeError, ValueError):
            pass
    for d in candidates:
        if d in keys and isinstance(keys[d], str):
            return read_active(Path(keys[d]).expanduser().resolve(), broken, sub)
    return None
