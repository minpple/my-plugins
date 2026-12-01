"""The person's G3 answer as a hook-written record, and the checks built on it (docs/specs/my-agent/gates-guards.md, "Permission guard", and
docs/specs/my-agent/gates-g3.md, Q49). Standard library only.

`<task folder>/g3-answer.json` is written by the hook `g3-answer.py` (the popup's question before it is shown, the
answer after) and by the permission guard's use-up step, always through a temporary file and a rename. Shared by
`g3-answer.py`, `permission-guard.py`, `verdict-fresh-check.py` and `scope-guard.py`:

- the record: `read`, `write`, `live`, `mark_used`, `use_up`, and the popup and answer tests `is_g3_question`, `bare_label`, `counted`;
- the command tests: `commit_shaped`, `qualifying_commit` (the one `git commit -m` form the person's answer covers),
  `runs_writer` and `writes_record` (the record deny);
- the proof: `transcript_confirms` reads the session transcript Claude Code writes (the JSONL file at the hook input's
  `transcript_path`) and `evidence` puts every condition of the commit exception together;
- `deny_reason`: the record deny of verdict-fresh-check and scope-guard in one call (`RECORD_DENY`, `UNKNOWN_DENY`).

No helper raises. permission-guard and verdict-fresh-check exit 2 on an exception (their `onFailure: block`), so a raise
here would block the commit or every Bash call of a task. Each helper catches its own errors and returns the safe value:
None, False or `(False, why)`. A record that is unreadable or malformed is neither allowed nor blocked.
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path

import ma_active
import ma_bash
import ma_host
from ma_path import same

RECORD = 'g3-answer.json'
WRITER = 'g3-answer.py'
FORMAT = 1
G3_LABEL = re.compile(r'\[[^\]\n]+\] [^\n]+ · G3')
SUFFIX = ' (Recommended)'
COUNTED = re.compile(r'Commit|Commit and push|Commit and merge into \S+')
USED_HOW = ('allowed', 'asked')
# git subcommands that never write a file under the task folder: `git add` before the commit is not an unknown target
GIT_SAFE = {'add', 'commit', 'status', 'diff', 'log', 'show', 'rev-parse', 'rev-list', 'ls-files', 'check-ignore',
            'symbolic-ref', 'branch', 'fetch', 'push'}
# command words that run a script or code given as an argument
RUNNERS = re.compile(r'python[\d.]*|uv|node|ruby|perl|sh|bash|zsh|dash|ksh|env|exec|source|\.|eval')
# a flag that may take code, read as a superset from its shape alone (`-c`, `-e`, `-p`, `-S`, any cluster that holds one
# of them such as `-lc` or `-euo`, and `--eval`, `--print`, `--split-string`), the attached forms (`-c'code'`,
# `--eval=code`), a `key=value` argument, and what the writer's file name shows in code
CODE_FLAG = re.compile(r'-[A-Za-z0-9]*[ceEpS][A-Za-z0-9]*|--(?:eval|print|split-string)')
CODE_ATTACHED = re.compile(r'--(?:eval|print|split-string)=|-[^-]')
KEY_VALUE = re.compile(r'[A-Za-z_][\w.-]*=')
OPTION_TEXT = re.compile(r'--[\w-]+=')
NAME = 'g3-answer'
# commands that only read, list or move files: the writer's path behind one of them (after a prefix word) is not a run
READ_TOOLS = {'cat', 'grep', 'rg', 'egrep', 'fgrep', 'head', 'tail', 'ls', 'sed', 'awk', 'wc', 'git', 'less', 'more', 'file',
              'stat', 'diff', 'cmp', 'shasum', 'bat', 'xxd', 'od', 'strings', 'cp', 'mv', 'rm', 'chmod', 'chown', 'touch', 'ln'}
WHY_MAX = 120  # the longest `used.why` kept

RECORD_DENY = ('Only the my-agent G3 hook writes g3-answer.json (task {task}); '
               'the person\'s G3 answer comes from the popup itself')
UNKNOWN_DENY = ('While the person\'s G3 answer is unused, a command whose write targets cannot be told is not run '
                '(task {task}); write it with literal paths, or commit first')


def now() -> str:
    return datetime.now().strftime('%Y-%m-%dT%H:%M:%S')


# ---- the record ----------------------------------------------------------------------------------------------------

def _str(v) -> bool:
    return isinstance(v, str)


def _well_formed(rec) -> bool:
    """The record's fields and types (docs/specs/my-agent/gates-g3.md). A list as `answer` or a string as `used` is malformed."""
    if not isinstance(rec, dict) or type(rec.get('format')) is not int or rec['format'] != FORMAT:
        return False
    if not all(_str(rec.get(k)) for k in ('task', 'session', 'tool_use_id', 'question', 'asked')):
        return False
    if not isinstance(rec.get('prefilled'), bool):
        return False
    if not all(rec.get(k) is None or _str(rec.get(k)) for k in ('answer', 'answered')):
        return False
    used = rec.get('used')
    return used is None or (isinstance(used, dict) and _str(used.get('at')) and used.get('how') in USED_HOW
                            and (used.get('why') is None or _str(used['why'])))


def read(task_dir):
    """The record dict, or None when it is missing, unreadable or malformed."""
    try:
        rec = json.loads((Path(task_dir) / RECORD).read_text(encoding='utf-8'))
        return rec if _well_formed(rec) else None
    except Exception:
        return None


def write(task_dir, rec) -> bool:
    """Write the record through a temporary file and a rename; False when that fails (the old record stays)."""
    tmp = None
    try:
        d = Path(task_dir)
        text = json.dumps(rec, ensure_ascii=False) + '\n'
        tmp = d / f'.{RECORD}.{os.getpid()}.tmp'
        tmp.write_text(text, encoding='utf-8')
        os.replace(tmp, d / RECORD)
        return True
    except Exception:
        try:
            if tmp is not None:
                tmp.unlink()
        except Exception:
            pass
        return False


def is_g3_question(text) -> bool:
    """The question's first line is the G3 label `[<step ID>] <step name> · G3`."""
    try:
        return _str(text) and G3_LABEL.fullmatch(text.split('\n', 1)[0]) is not None
    except Exception:
        return False


def bare_label(answer) -> str:
    """The answer with one trailing ` (Recommended)` stripped ('' for a value that is not text)."""
    if not _str(answer):
        return ''
    return answer[:-len(SUFFIX)] if answer.endswith(SUFFIX) else answer


def counted(answer) -> bool:
    """The answer approves a commit: `Commit`, `Commit and push` or `Commit and merge into <branch>` (after `bare_label`;
    a label typed in Other counts the same way). The take labels are English by rule, so a translated label (`커밋`) is
    not counted. `Rework`, `Abort` and any other text do not."""
    try:
        return _str(answer) and COUNTED.fullmatch(bare_label(answer)) is not None
    except Exception:
        return False


def _live(rec) -> bool:
    return rec is not None and rec['answer'] is not None and counted(rec['answer']) and not rec['prefilled'] \
        and rec['used'] is None


def live(task_dir) -> bool:
    """The record is readable and well formed, its answer is counted, `prefilled` is false and `used` is null."""
    return _live(read(task_dir))


def mark_used(task_dir, how, why=None, tool_use_id=None):
    """Set `used` on a live record (read again just before the write) and return the record as written; None when the
    record is not live or the write fails. `why` (the reason an `asked` use was not allowed, cut to `WHY_MAX`) is kept in
    `used` when given. With `tool_use_id` (the popup call of the record the evidence was for) the record is marked only
    when it is still that one; a record another popup replaced since is left live and None is returned. This is a check,
    not a lock: the read and the rename are two steps."""
    try:
        rec = read(task_dir)
        if not _live(rec) or how not in USED_HOW:
            return None
        if tool_use_id is not None and rec['tool_use_id'] != tool_use_id:
            return None
        rec['used'] = {'at': now(), 'how': how}
        if _str(why) and why:
            rec['used']['why'] = why[:WHY_MAX]
        return rec if write(task_dir, rec) else None
    except Exception:
        return None


def use_up(task_dir, how, why=None) -> bool:
    """`mark_used` as a yes or no: False when the record is not live or the write fails."""
    return mark_used(task_dir, how, why) is not None


# ---- the commands --------------------------------------------------------------------------------------------------

def _simples(cmd):
    """The simple commands of `cmd`, or None when it does not tokenize."""
    try:
        return ma_bash._commands(cmd)
    except Exception:
        return None


def commit_shaped(cmd) -> bool:
    """`git commit` is in the command, or it does not tokenize and has that shape (`ma_bash.git_subcommands`)."""
    try:
        return _str(cmd) and any(s in ('commit', '?') for s in ma_bash.git_subcommands(cmd))
    except Exception:
        return False


def _plain_text(cmd: str) -> bool:
    """No `$`, backtick or `<<` outside single quotes (and none of the other characters the shell expands or
    redirects with, outside any quote), and every quote closed. A backslash makes the next character literal."""
    quote, i, n = None, 0, len(cmd)
    while i < n:
        c = cmd[i]
        if quote == "'":
            quote = None if c == "'" else quote
        elif c == '\\':
            i += 1
        elif quote == '"':
            if c == '"':
                quote = None
            elif c in '$`':
                return False
        elif c in '\'"':
            quote = c
        elif c in '$`<>*?[{~()':
            return False
        i += 1
    return quote is None


def qualifying_commit(cmd) -> bool:
    """One simple command, `git commit` and one or more `-m <message>` pairs, nothing else: no redirect, assignment or
    prefix word, no separator, and no `$`, backtick or `<<` outside single quotes."""
    try:
        if not _str(cmd):
            return False
        cmd = cmd.strip()
        if not _plain_text(cmd):
            return False
        cmds = _simples(cmd)
        if not cmds or len(cmds) != 1:
            return False
        c = cmds[0]
        if c.redirects or c.inputs or c.sep or c.after or c.raw != c.words or c.xargs:
            return False
        w = c.words
        if len(w) < 4 or w[0] != 'git' or w[1] != 'commit' or len(w) % 2:
            return False
        return all(w[i] == '-m' for i in range(2, len(w), 2))
    except Exception:
        return False


def _runner(c):
    """`(runner word, the words after it, the words of an `env` before it)` of a simple command, read from its raw words
    (`bash -c <code>` keeps its code there: `_commands` reads that code into simple commands of its own and cuts the
    words to the shell). After leading assignments the first word is the command word; when it is a prefix word of
    `ma_bash.PREFIX` (`env`, `sudo`, `timeout`, `exec`, …) the runner is the first word after it with a runner's
    basename, whatever options and option values come between, so no option table of the prefix words is needed. None
    when the command word is no runner. `env` has a code flag of its own (`-S`), so its words are kept apart."""
    raw = list(c.raw or c.words)
    i = 0
    while i < len(raw) and (KEY_VALUE.match(raw[i]) or raw[i] in ma_bash.RESERVED):
        i += 1
    if i >= len(raw):
        return None
    lead = os.path.basename(raw[i])
    if lead not in ma_bash.PREFIX:
        return (lead, raw[i + 1:], []) if RUNNERS.fullmatch(lead) else None
    j = next((k for k in range(i + 1, len(raw)) if RUNNERS.fullmatch(os.path.basename(raw[k]))
              and os.path.basename(raw[k]) not in ('env', 'exec')), len(raw))
    e = next((k for k in range(i, j) if os.path.basename(raw[k]) == 'env'), None)
    env = raw[e + 1:j] if e is not None else []
    return (os.path.basename(raw[j]), raw[j + 1:], env) if j < len(raw) else ('', [], env)


def _names(a) -> bool:
    return NAME in a.lower()


def _script_operand(a, after_run) -> bool:
    """A literal script path: no `$` (a `${CLAUDE_PLUGIN_ROOT}` prefix aside), no space, none of the characters code is made
    of and a path is not (a quote, a parenthesis, `;`, `|`, `&`, `<`, `>`, a backtick: `require("/x/g3-answer.py")` holds a
    `/` and is no path), not an option, not `-`, not a `key=value` word, not a runner's own name, and shaped like a file (a
    `/`, or an extension) or, as the word after `uv run` or `-m`, the tool or module the runner runs (`uv run pytest`)."""
    w = a.replace('${CLAUDE_PLUGIN_ROOT}', '')
    if not w or w.startswith('-') or re.search(r'[\s$"\'`();|&<>]', w) or KEY_VALUE.match(w) \
            or RUNNERS.fullmatch(os.path.basename(w)):
        return False
    return after_run or '/' in w or re.search(r'\.\w+$', w) is not None


# options known to take no value, per runner family (`_family`): the letters of a short cluster (`-B`, `-BEs`, `-OO`) and
# the long names. Every other option word is read as taking the next word as its value (`_takes_value`), because a value
# read as the script operand would switch the spaced-code reading off, while an operand read as a value only leaves more
# words read as code. A letter or name is listed only when it takes no value in every runner of its family.
NO_VALUE = {
    'python': ('BEIOPRSbdiqsuvx', ()),
    'shell': ('efilnrsuvx', ('--norc', '--noprofile', '--posix', '--login', '--restricted', '--verbose', '--debug')),
    'node': ('hiv', ('--check', '--use-strict', '--harmony', '--expose-gc', '--trace-warnings', '--trace-deprecation',
                     '--enable-source-maps')),
    'ruby': ('dsvwy', ()),
    'perl': ('TUWXstuw', ()),
    'uv': ('qv', ('--quiet', '--verbose', '--frozen', '--locked', '--isolated', '--offline', '--no-project', '--no-sync',
                  '--no-cache', '--no-dev', '--no-progress')),
}
NODE_NEGATION = re.compile(r'--no-[a-z][a-z-]*')    # every `--no-<flag>` of node is a boolean
PYTHON_M = re.compile(r'-[BEIOPRSbdiqsuvx]*m(.*)')   # `-m` of python only: alone or ending a cluster, or with the module attached


def _family(name) -> str:
    base = os.path.basename(name).lower()
    return 'python' if base.startswith('python') else 'shell' if base in ('sh', 'bash', 'zsh', 'dash', 'ksh') else base


def _takes_value(family, a) -> bool:
    """The option word `a` may take the next word as its value: it starts with `-`, is not `-` or `--`, has no `=`, and is
    not a flag `NO_VALUE` lists for the runner family. A word that is no option takes none."""
    if not a.startswith('-') or a in ('-', '--') or '=' in a:
        return False
    letters, names = NO_VALUE.get(family, ('', ()))
    if a.startswith('--'):
        return not (a in names or (family == 'node' and NODE_NEGATION.fullmatch(a)))
    return not (a[1:].isalpha() and all(ch in letters for ch in a[1:]))


def _variable_option(a) -> bool:
    """An option word that holds a `$` (a `${CLAUDE_PLUGIN_ROOT}` prefix aside): `-$F`, `-X$F`, `"-$F"` can be `-c`, so
    before the first operand it is read as a code flag, not as an option that takes the code for its value."""
    w = a.lstrip('"\'')
    return w.startswith('-') and '=' not in w and '$' in w.replace('${CLAUDE_PLUGIN_ROOT}', '')


def _code_names_writer(name, args, spaced=True) -> bool:
    """An argument of a runner that is code names `g3-answer`. Code reaches a runner as the words after a code flag (before
    the first operand an option word that holds a `$`, `-$F`, may be one: `_variable_option`), the
    words of `eval`, a spaced word (the body of `uv run '…'`, of `sh`, or the code of a flag the shell hides in a variable)
    and every word after a hidden script (below). The position of a code flag is not read: every word after one counts,
    whatever options and option values come before it, and a `key=value` word counts there too (code can start with an
    assignment). Outside that, a `key=value` word, an `--option=<spaced text>` word (`--eval=`, `--print=` and
    `--split-string=` are code), a spaced word after a literal script path (`_script_operand`: the script's own text) and a
    plain word that is not the writer's path (a task folder `…-g3-answer-foo`) are text for a script, not code.

    The script path is only the runner's first operand: the first word that is not an option, not the value of one
    (`_takes_value`: `--rcfile /x/rc`, `--directory /x/y`, `-W ignore::x.Warning`, whatever the value looks like; a flag
    `NO_VALUE` lists takes none, so `python3 -B tools/x.py` has its script), not a `key=value` word, not the `run` of
    `uv` and not a nested runner's name (`uv run python3`, whose options are then read for that runner). For `python3` the
    word after `-m` (or the rest of `-mmodule`) is that operand, the module, read like the tool after `uv run`; for no
    other runner (the `-m` of `uv run` is an option that takes a value, like any unlisted one). When the
    operand is a literal script path or module the reading of text words ends there. When it is anything else (a `$` word
    such as `"$F"`, a spaced word, a word with code characters, a word that is no path) the script is hidden or unknown:
    no later word becomes the script, and the operand itself and every later word that names `g3-answer`, one word or
    spaced, is code (what a hidden `-c` would run). Each word is read once, in order, one of four ways: after a code flag,
    after a hidden script, after a literal script, or before any operand, so no word that names the writer falls between
    them."""
    if name == 'eval':
        return any(_names(a) for a in args)
    seen = script = first = ran = hidden = module = False   # `first`: the first operand is passed (a script path or not);
    prev, family = None, _family(name)                       # `ran`: `uv run`; `module`: the next word is the `-m` module
    for a in args:
        m = PYTHON_M.fullmatch(a) if family == 'python' and not (seen or first or module) else None
        if m is not None:
            if m.group(1):
                script, first = _script_operand(m.group(1), True), True
                hidden = spaced and not script
            else:
                module = True
        else:
            if CODE_FLAG.fullmatch(a) or (not first and _variable_option(a)):
                seen = True
            elif _names(a) and (seen or hidden or CODE_ATTACHED.match(a) or (spaced and not script and re.search(r'\s', a)
                                                                             and not KEY_VALUE.match(a)
                                                                             and not OPTION_TEXT.match(a))):
                return True
            if module:
                module, first, script = False, True, _script_operand(a, True)
                hidden = spaced and not script
            elif not (seen or first or (a.startswith('-') and a != '-') or KEY_VALUE.match(a)
                      or (prev is not None and _takes_value(family, prev))):
                if family == 'uv' and a == 'run' and not ran:
                    ran = True
                elif RUNNERS.fullmatch(os.path.basename(a)):
                    family, ran = _family(a), False
                else:
                    script, first = _script_operand(a, ran), True
                    hidden = spaced and not script
        if hidden and _names(a):
            return True
        prev = a
    return False


def _env_hides_command(env) -> bool:
    """The words of an `env` with no listed runner after it: a `$` word (or a word with a space or code characters) where
    its command would stand can be the hidden code flag `-S` (`env "$F" 'python3 /x/g3-answer.py post'`), so that word and
    every later word that names `g3-answer` is code, as after a hidden script (`_code_names_writer`). A literal command
    word (`env X=1 git commit -m '… g3-answer …'`, `env ./run.sh …`) ends the reading: its words are text. Options and
    their values are skipped as for any runner (`_takes_value`)."""
    prev = None
    for k, a in enumerate(env):
        if not ((a.startswith('-') and a != '-') or KEY_VALUE.match(a) or (prev is not None and _takes_value('env', prev))):
            hidden = re.search(r'[\s$"\'`();|&<>]', a.replace('${CLAUDE_PLUGIN_ROOT}', '')) is not None
            return hidden and any(_names(b) for b in env[k:])
        prev = a
    return False


def _writer_after_prefix(raw) -> bool:
    """After a prefix word with no runner (`exec -a x ./g3-answer.py`, `sudo --user x ./g3-answer.py`): a bare word with
    the writer's basename counts unless a command that only reads or moves files comes before it (`sudo grep -n x
    g3-answer.py`). `ma_bash` knows the value options of the prefix words only in part, so the command word is not read."""
    for w in raw:
        if os.path.basename(w) in READ_TOOLS:
            return False
        if os.path.basename(w).lower() == WRITER and not KEY_VALUE.match(w):
            return True
    return False


def _runs_script(c) -> bool:
    """A simple command runs the writer: its command word, or a bare argument (or input file) of a command word that
    runs scripts, has the basename `g3-answer.py` in any case (a `key=value` argument is not a path); such a command
    word carries code that names `g3-answer` (`_code_names_writer`, also for the code of an `env -S` before it); an `env`
    with no listed runner after it has a `$` word for its command (`_env_hides_command`)."""
    if c.words and os.path.basename(c.words[0]).lower() == WRITER:
        return True
    found = _runner(c)
    if found is None:
        return False
    name, args, env = found
    if os.path.basename(name).lower() == WRITER or _code_names_writer('env', env, spaced=False):
        return True
    if not name:   # a prefix word and no runner: the writer can still be the command word behind an option value
        return _env_hides_command(env) or _writer_after_prefix(c.raw or c.words)
    return any(os.path.basename(a).lower() == WRITER for a in [a for a in args if not KEY_VALUE.match(a)] + c.inputs) \
        or _code_names_writer(name, args)


def _untokenizable_names_writer(cmd) -> bool:
    """A command that does not tokenize: it names `g3-answer.py`, or it names `g3-answer` and has a runner's name as a
    word (`node -e "require('./g3-answer')" "$(true)"`). The second reading is not applied to a commit-shaped command, so
    a commit message with a heredoc that names the hook is not denied."""
    low = cmd.lower()
    if WRITER in low:
        return True
    return NAME in low and not commit_shaped(cmd) and any(
        w != '.' and RUNNERS.fullmatch(os.path.basename(w)) for w in re.split(r'[\s;&|()<>`"\']+', low))


# the pieces of an operator token (`shlex` groups `;&|()<>` characters): redirects first, then the separators and parens
OP_PIECE = re.compile(r'<<<|[<>]\(|&>>?|[<>]&|>>|>\||<>|[<>]|&&|\|\||\|&|;;&|;;|;&|[;&|()\n]')
OPENERS = {'if': 'if', 'while': 'loop', 'until': 'loop', 'for': 'loop', 'select': 'loop', 'case': 'case', '{': 'brace'}
CLOSERS = {'fi': 'if', 'done': 'loop', 'esac': 'case', '}': 'brace'}
COMMAND_LEAD = ma_bash.RESERVED | {'time'}      # words a command can start with before its own first word


def _redirects_feed_runner(text, bodies) -> bool:
    """A heredoc or a here-string whose text names `g3-answer` feeds a listed runner. `text` is the command as
    `ma_bash._pair_heredocs` leaves it (each heredoc a `< __MAHEREDOCn__` input redirect, its lines in `bodies[n]`), read
    token by token: a redirect belongs to the simple command it stands on, and that counts only when that command is a
    runner (`cat >> notes.md <<'EOF'`, `cat <<< '…'`, `grep g3-answer <<< "$x"` are not runs, whatever runs after them).
    A redirect on a compound command (`( bash ) <<< …`, `{ bash; } <<< …`, `while … done <<< …`, `if … fi`, `case … esac`)
    belongs to the compound and counts only when a listed runner stands inside it. That is told by a stack of the open
    compounds: a simple command that is a runner marks every compound open at that moment and no other, so a runner before
    a compound opened, or after it closed, never reaches it, and the redirect is read at the word or paren that closes the
    compound, when the compound is complete. A process substitution (`<(`, `>(`) keeps the words of the command around it."""
    toks, i = ma_bash._tokens(text), 0
    words, texts, stack, closed = [], [], [], None    # `closed`: the compound just closed holds a runner (None: none just closed)

    def end() -> bool:
        """A simple command ends: it is a runner, so every open compound holds one, and a text on it feeds it."""
        nonlocal words, texts
        found = False
        if words and _runner(ma_bash.Simple(list(words), False, [], [], raw=list(words))) is not None:
            for frame in stack:
                frame[1] = True
            found = bool(texts)
        words, texts = [], []
        return found

    while i < len(toks):
        t = toks[i]
        i += 1
        if not ma_bash._is_op(t):
            if t in CLOSERS and not words:
                at = next((k for k in range(len(stack) - 1, -1, -1) if stack[k][0] == CLOSERS[t]), None)
                if at is not None:
                    closed = stack[at][1]
                    del stack[at:]
                    continue
            if closed is not None and t.isdigit() and i < len(toks) and ma_bash._is_op(toks[i]) and toks[i][0] in '<>':
                continue         # the fd number of a redirect on the compound just closed (`( bash ) 2>&1 <<< …`)
            if t in OPENERS and all(w in COMMAND_LEAD for w in words):
                stack.append([OPENERS[t], False, None])
            words.append(t)
            closed = None
            continue
        pieces = OP_PIECE.findall(t)
        for k, p in enumerate(pieces):
            if p in ('<(', '>('):
                stack.append(['sub', False, (words, texts)])
                words, texts, closed = [], [], None
            elif p == ')':
                if end():
                    return True
                if stack and stack[-1][0] in ('(', 'sub'):
                    frame = stack.pop()
                    if frame[0] == 'sub':
                        words, texts = frame[2]
                    closed = frame[1] if frame[0] == '(' else None
                else:
                    closed = None
            elif p == '(' or not (p[0] in '<>' or p.startswith('&>')):
                if end():
                    return True
                if p == '(':
                    stack.append(['(', False, None])
                closed = None
            else:
                target = toks[i] if k == len(pieces) - 1 and i < len(toks) and not ma_bash._is_op(toks[i]) else None
                i += 1 if target is not None else 0
                if k == 0 and words and words[-1].isdigit():
                    words.pop()      # the fd number of `2>`
                mark = ma_bash.HEREDOC_MARKED.match(target) if p == '<' and target is not None else None
                lines = [target] if p == '<<<' and target is not None else bodies[int(mark.group(1))] if mark else []
                if any(_names(line) for line in lines):
                    if closed:
                        return True
                    if closed is None:
                        texts.append(target)
    return end()


def _heredoc_runs_writer(cmd) -> bool:
    """Code fed by a heredoc or a here-string (its text is not among the words): the text feeds a listed runner, or a
    compound command that holds one, and names `g3-answer` (`_redirects_feed_runner`). Both forms are the same class (a
    redirect that feeds code to a runner), so text that feeds another command is not counted, whatever runs after it."""
    if '<<' not in cmd or not _names(cmd):
        return False
    try:
        text, bodies = ma_bash._pair_heredocs(cmd)
        return _redirects_feed_runner(text, bodies)
    except ValueError:      # the pairing fails where the tokenizing would: read the whole command, as for a run
        return any((_runner(c) or ('',))[0] for c in _simples(cmd) or [])


def runs_writer(cmd) -> bool:
    """The command runs `g3-answer.py` (any input). Read forms (`cat`, `grep`, `rg`, `head`, `tail`, `sed -n`, `ls`, `git
    diff`, `show`, `log`) of the file are not runs. A command that does not tokenize and names `g3-answer.py` counts."""
    try:
        if not _str(cmd):
            return False
        cmds = _simples(cmd)
        if cmds is None:
            return _untokenizable_names_writer(cmd)
        if any(_runs_script(c) for c in cmds):
            return True
        return _heredoc_runs_writer(cmd)
    except Exception:
        return _untokenizable_names_writer(cmd) if _str(cmd) else False


def _is_record(p, task_dir) -> bool:
    try:
        target = Path(task_dir) / RECORD
        return same(p, target) or same(Path(p).resolve(), target.resolve())
    except Exception:
        return False


def _only_safe_git(cmds) -> bool:
    """Every simple command is `git <subcommand in GIT_SAFE>`, or a `cd` or `pushd` in front of one (`cd <loc> && git add a`)."""
    return bool(cmds) and all(
        c.words and (c.words[0] in ma_bash.CD or (os.path.basename(c.words[0]) == 'git'
                                                    and ma_bash._git_sub(c.words[1:])[0] in GIT_SAFE)) for c in cmds)


def _copies_from_variable(cmd) -> bool:
    """A cp, mv, rsync, install or ln has an argument with a `$` (an unexpanded variable). `ma_bash.write_targets` names the
    literal last argument of `cp $F somewhere`, but what the copy writes is built from a variable: not a known target."""
    cmds = _simples(cmd)
    return bool(cmds) and any(
        c.words and os.path.basename(c.words[0]) in ma_bash.LAST_ARG | ma_bash.COPY and any('$' in a for a in c.words[1:])
        for c in cmds)


def _redirect_targets(cmd, cwd):
    """The output redirect targets of every simple command (the git commands `write_targets` gives no target for
    included), or None when one cannot be told."""
    walked = ma_bash._walk(cmd, Path(cwd))
    if walked is None:
        return None
    out = []
    for c, cwds in walked:
        for tok in c.redirects:
            ps = ma_bash._resolve_all(tok, cwds)
            if ps is None:
                return None
            out += ps
    return out


def _file_path(ti, cwd):
    raw = ti.get('file_path') or ti.get('notebook_path') or ti.get('path') or ''
    if not _str(raw) or not raw:
        return None
    p = Path(os.path.expanduser(raw))
    return (p if p.is_absolute() else Path(cwd) / p).resolve()


def writes_record(tool, tool_input, cwd, task_dir):
    """True when a known write target is `<task folder>/g3-answer.json` (an Edit, Write, NotebookEdit or apply_patch
    path, or a Bash target from `ma_bash.write_targets`, `ma_bash.interpreter_writes` or a redirect); None when a Bash
    command's targets cannot be told and it is neither commit-shaped nor made only of `GIT_SAFE` git commands; else
    False."""
    try:
        ti = tool_input if isinstance(tool_input, dict) else {}
        if tool in ('Edit', 'Write', 'NotebookEdit', 'apply_patch'):
            p = _file_path(ti, cwd)
            return p is not None and _is_record(p, task_dir)
        if tool != 'Bash' or not _str(ti.get('command')):
            return False
        cmd, cwd = ti['command'], Path(cwd)
        found, inline = ma_bash.write_targets(cmd, cwd), ma_bash.interpreter_writes(cmd, cwd)
        if any(_is_record(p, task_dir) for p in (found or []) + (inline or [])):
            return True
        if _copies_from_variable(cmd):
            return None
        if found is not None and inline is not None:
            return False
        redirected = _redirect_targets(cmd, cwd)
        if redirected and any(_is_record(p, task_dir) for p in redirected):
            return True
        if commit_shaped(cmd) or _only_safe_git(_simples(cmd)):
            return False
        return None
    except Exception:
        return False


def deny_reason(tool, tool_input, cwd, active):
    """The record deny of verdict-fresh-check and scope-guard: `RECORD_DENY` when the call writes `g3-answer.json` or runs
    the writer, `UNKNOWN_DENY` when its write targets cannot be told while the record is live, else None."""
    try:
        ti = tool_input if isinstance(tool_input, dict) else {}
        wrote = writes_record(tool, ti, cwd, active.task_dir)
        if wrote is True or (tool == 'Bash' and runs_writer(ti.get('command'))):
            return RECORD_DENY.format(task=active.task)
        if wrote is None and live(active.task_dir):
            return UNKNOWN_DENY.format(task=active.task)
    except Exception:
        pass
    return None


# ---- the proof -----------------------------------------------------------------------------------------------------

def _blocks(entry):
    msg = entry.get('message')
    content = msg.get('content') if isinstance(msg, dict) else None
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def _questions(block) -> list:
    inp = block.get('input')
    qs = inp.get('questions') if isinstance(inp, dict) else None
    return [q.get('question') for q in qs if isinstance(q, dict)] if isinstance(qs, list) else []


def transcript_confirms(transcript_path, rec, current_id) -> bool:
    """The session transcript agrees with the record (docs/specs/my-agent/gates-g3.md, "The transcript check"). True only when the
    call entry of `rec['tool_use_id']` (main session, the record's session, an AskUserQuestion `tool_use` whose input
    holds the record's question and no non-empty `answers`) exists, a later result entry for that id gives the same
    answer after `bare_label`, no later main-session AskUserQuestion holds a G3 question, and after the result no
    main-session Bash `tool_use` is commit-shaped except the block `current_id` (the commit being judged). A missing or
    empty path, an unreadable file, a missing result entry (the transcript lags) or another shape is False; there is
    no retry. A line that is not JSON is skipped."""
    try:
        if not _well_formed(rec) or not _str(transcript_path) or not transcript_path or rec['answer'] is None:
            return False
        uid, question = rec['tool_use_id'], rec['question']
        called = resulted = False
        with open(transcript_path, encoding='utf-8', errors='replace') as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(e, dict):
                    continue
                main = e.get('isSidechain') is not True
                if e.get('type') == 'assistant':
                    for b in _blocks(e):
                        if b.get('type') != 'tool_use' or not main:
                            continue
                        if b.get('name') == 'AskUserQuestion':
                            if b.get('id') == uid and not called and e.get('sessionId') == rec['session']:
                                inp = b.get('input')
                                if question not in _questions(b) or (isinstance(inp, dict) and inp.get('answers')):
                                    return False
                                called = True
                            elif called and any(is_g3_question(q) for q in _questions(b)):
                                return False
                        elif b.get('name') == 'Bash' and resulted and b.get('id') != current_id:
                            inp = b.get('input')
                            if isinstance(inp, dict) and commit_shaped(inp.get('command')):
                                return False
                elif e.get('type') == 'user' and called and not resulted:
                    if any(b.get('type') == 'tool_result' and b.get('tool_use_id') == uid for b in _blocks(e)):
                        res = e.get('toolUseResult')
                        answers = res.get('answers') if isinstance(res, dict) else None
                        got = answers.get(question) if isinstance(answers, dict) else None
                        if not _str(got) or bare_label(got) != bare_label(rec['answer']):
                            return False
                        resulted = True
        return called and resulted
    except Exception:
        return False


def evidence(active, inp):
    """`(True, 'ok')` when the person's G3 answer approves this commit, else `(False, why)`: Claude Code, a call the task
    owns, no `agent_id`, a `permission_mode` other than `bypassPermissions`, a qualifying commit, a live record of this
    task and session (`prefilled` false, answer counted) and a transcript that confirms it."""
    try:
        if not isinstance(inp, dict) or active is None:
            return False, 'no hook input or no task'
        if ma_host.hook_host(inp) != 'claude':
            return False, 'not Claude Code'
        if not ma_active.owns(active, inp):
            return False, 'another session'
        if inp.get('agent_id'):
            return False, 'a subagent call'
        if inp.get('permission_mode') == 'bypassPermissions':
            return False, 'bypassPermissions'
        ti = inp.get('tool_input')
        if inp.get('tool_name') != 'Bash' or not isinstance(ti, dict) or not qualifying_commit(ti.get('command')):
            return False, 'not a qualifying commit'
        rec = read(active.task_dir)
        if rec is None:
            return False, 'no readable record'
        if rec['prefilled']:
            return False, 'the popup call carried prefilled answers'
        if rec['used'] is not None:
            return False, 'the record is used'
        if rec['answer'] is None or not counted(rec['answer']):
            return False, 'the answer is not counted'
        sid = inp.get('session_id')
        if rec['task'] != active.task or not sid or rec['session'] != sid or active.session != sid:
            return False, 'the record is of another task or session'
        if not transcript_confirms(inp.get('transcript_path'), rec, inp.get('tool_use_id')):
            return False, 'the session transcript does not confirm the record'
        return True, 'ok'
    except Exception as exc:
        return False, f'error: {type(exc).__name__}'
