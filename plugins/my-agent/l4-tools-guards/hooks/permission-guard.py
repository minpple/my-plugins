#!/usr/bin/env python3
"""Plugin hook (hooks.json, PreToolUse: Bash, Read, Grep, Glob and MCP tools; every tool on Antigravity): apply the
`ask` and `deny` rules of `permissions/permissions.json` while a task is active (docs/specs/my-agent/gates-guards.md, "Permission guard").

A plugin cannot ship permission rules, and rules merged into the user settings would act in every session. This hook
reads the list and gives the verdict itself, so the rules act only during a my-agent task: for a call of the session
that owns the active task, the main thread and its subagents. No task, a broken `.active` and another session's call
give no output (on Antigravity the pass-through answer `{"decision":"allow"}`).

Rules, in the permission rule syntax (a rule in any other form is an error):
- `Bash(<text>:*)`: a simple command that is `<text>` or starts with `<text>` and a space.
- `Bash(<text with *>)`: `*` is any text; a trailing ` *` also matches the bare end when it is the only wildcard.
  Both forms are compared with every simple command of the line as `ma_bash.command_texts` gives it.
- `Read(//<path>)` (from the file system root) and `Read(~/<path>)` (from home): `**` crosses folders, `*` stays in
  one name; compared without case with the path as written and as resolved. It covers the `file_path` of Read, the
  `path` of Grep and Glob, and every path `ma_bash.read_paths` names in a Bash command (a read it cannot name gives no
  verdict).
- a bare tool name (an MCP tool): that tool.

Verdicts: a `deny` rule is a deny and wins over any ask; an `ask` rule is a G2 ask. With `permission_mode`
`bypassPermissions` an ask becomes a deny (Claude Code may run a hook ask there without a prompt).

On Codex and Antigravity a subagent's ask (a call with `agent_id`) is a deny, as nobody can answer it there (the text
says L1 handles the action); a main-session ask is exit 2 with a G2 `ask` line on Codex and `force_ask` on Antigravity.

The one exception to "every `git commit` asks" (docs/specs/my-agent/gates-g3.md, "Commit after G3"; Q49), on Claude Code only (the G3
record is neither read nor used on another host): after the deny rules and in front of the ask rules, a commit-shaped
Bash command while the G3 record `g3-answer.json` is live (the person's counted popup answer, written by the hook
`g3-answer.py`) gets `allow` when `ma_g3.evidence` holds (a qualifying `git commit -m '…'`, this task and session, no
subagent, not `bypassPermissions`, and a session transcript that confirms the record) and `ma_g3.use_up` could mark the
record used. The first commit attempt uses the answer up, allowed or asked. Every other case, an error included, falls
through to the ask rules. Pushes are never touched.

Hosts go through `ma_host` as in `git-guard.py`: Claude Code gets the hook JSON; Codex gets the deny JSON with exit 0
and an ask as exit 2 with a G2 `ask` run-log line; Antigravity gets `deny` or `force_ask`. Parsing first leaves the
Codex hook-health mark. A tool is judged by the name the host gives it (MCP rules carry Claude Code's names). Any error
→ exit 2 with `permission-guard: <Type>: <message>`, so the call is blocked. One exception: on Antigravity an input
the adapter refuses gets the pass-through answer when the session has no active task it owns (the hook runs for every
tool there); with such a task it stays blocked.
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lib'))
import ma_active  # noqa: E402
import ma_bash  # noqa: E402
import ma_g3  # noqa: E402
import ma_host  # noqa: E402

RULES = Path(__file__).resolve().parents[1] / 'permissions' / 'permissions.json'
PATH_TOOLS = {'Read': 'file_path', 'Grep': 'path', 'Glob': 'path'}
TEXT_MAX = 200

DENY = 'my-agent permission rules: `{rule}` denies {what}; not allowed during a my-agent task'
ASK = 'my-agent permission rules: `{rule}` asks before {what} (G2)'
ALLOW = ('my-agent permission rules: the person\'s G3 answer `{answer}` ({at}) approves this one commit (task {task})')
BYPASS = ('my-agent permission rules: `{rule}` asks before {what}; the bypassPermissions mode may run an ask without '
          'the G2 dialog, so it is denied')
SUBAGENT = ('my-agent permission rules: `{rule}` asks before {what}; a subagent\'s ask cannot be answered on this host, '
            'so it is denied: report it to L1, which handles the action')


def load(path: Path = RULES) -> dict:
    """{'ask': [...], 'deny': [...]} from permissions.json."""
    perms = json.loads(path.read_text(encoding='utf-8'))['permissions']
    return {kind: list(perms.get(kind, [])) for kind in ('ask', 'deny')}


def split(rule: str) -> tuple:
    """(tool, pattern) of a rule; the pattern is None for a bare tool name."""
    m = re.fullmatch(r'(\w+)\((.+)\)', rule, re.S)
    if m:
        if m.group(1) not in ('Bash', 'Read'):
            raise ValueError(f'unknown rule form: {rule}')
        return m.group(1), m.group(2)
    if not re.fullmatch(r'\w+', rule):
        raise ValueError(f'unknown rule form: {rule}')
    return rule, None


def bash_match(pattern: str, text: str) -> bool:
    if pattern.endswith(':*'):
        head = pattern[:-2]
        return text == head or text.startswith(head + ' ')
    if re.fullmatch('.*'.join(re.escape(part) for part in pattern.split('*')), text, re.S):
        return True
    return pattern.endswith(' *') and pattern.count('*') == 1 and text == pattern[:-2]


def read_regex(pattern: str):
    if pattern.startswith('//'):
        pattern = pattern[1:]
    elif pattern.startswith('~/'):
        pattern = str(Path.home()) + pattern[1:]
    else:
        raise ValueError(f'a Read rule must start with // or ~/: {pattern}')
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out.append('(?:.*/)?')
            i += 3
        elif pattern.startswith('**', i):
            out.append('.*')
            i += 2
        elif pattern[i] == '*':
            out.append('[^/]*')
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile(''.join(out), re.I | re.S)


def forms(raw: str, cwd: Path) -> list:
    """The spellings of one path a Read rule is compared with: as written (made absolute) and resolved; each also with
    a trailing `/`, so a folder given to Grep, Glob or a command matches a `<folder>/**` rule."""
    p = Path(os.path.expanduser(raw))
    p = p if p.is_absolute() else cwd / p
    out = [os.path.normpath(str(p))]
    try:
        out.append(str(p.resolve()))
    except (OSError, RuntimeError):
        pass
    return [f + tail for f in dict.fromkeys(out) for tail in ('', '/')]


def targets(inp: dict, cwd: Path) -> tuple:
    """(command texts, read paths) of the call."""
    tool = inp.get('tool_name')
    ti = inp.get('tool_input') if isinstance(inp.get('tool_input'), dict) else {}
    if tool == 'Bash':
        cmd = ti.get('command')
        if not isinstance(cmd, str) or not cmd.strip():
            return [], []
        return ma_bash.command_texts(cmd), [str(p) for p in ma_bash.read_paths(cmd, cwd) or []]
    raw = ti.get(PATH_TOOLS.get(tool, ''))
    return [], [raw] if isinstance(raw, str) and raw else []


def hit(rule: str, tool, texts: list, paths: list, cwd: Path):
    """What `rule` matches in the call (a short text for the reason), or None."""
    name, pattern = split(rule)
    if pattern is None:
        return f'the tool `{tool}`' if name == tool else None
    if name == 'Bash':
        for text in texts:
            if bash_match(pattern, text):
                return '`' + (text if len(text) <= TEXT_MAX else text[:TEXT_MAX - 1] + '…') + '`'
        return None
    rx = read_regex(pattern)
    for raw in paths:
        if any(rx.fullmatch(f) for f in forms(raw, cwd)):
            return f'a read of `{raw}`'
    return None


def output(decision: str, reason: str) -> dict:
    return {'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': decision,
                                   'permissionDecisionReason': reason}}


def g3_commit(inp: dict, active):
    """The person's G3 answer approves one commit (docs/specs/my-agent/gates-g3.md, Q49): for a commit-shaped Bash command while the
    record `g3-answer.json` is live, test the evidence (`ma_g3.evidence`) and use the record up (`allowed` when it held,
    else `asked`: the first commit attempt after the answer uses it up, and the reason the evidence gave is kept as
    `used.why`). Returns an `allow` output only when the evidence held and the record was marked used; None otherwise, so
    the ask rules run unchanged. `mark_used` reads the record again and marks it only when it is still the record the
    evidence was for (the same `tool_use_id`); a record another popup replaced in between is not used up and the commit
    is asked. It is a check, not a lock. The allow text comes from the record `mark_used` wrote, not from an earlier
    read. Any error gives None."""
    try:
        ti = inp.get('tool_input')
        if inp.get('tool_name') != 'Bash' or not isinstance(ti, dict) or not ma_g3.commit_shaped(ti.get('command')):
            return None
        T = active.task_dir
        before = ma_g3.read(T)
        if before is None or not ma_g3.live(T):
            return None
        ok, why = ma_g3.evidence(active, inp)
        uid = before['tool_use_id']
        rec = ma_g3.mark_used(T, 'allowed', None, uid) if ok else ma_g3.mark_used(T, 'asked', why, uid)
        if rec is None or not ok:
            return None
        return output('allow', ALLOW.format(answer=ma_g3.bare_label(rec['answer']), at=(rec['answered'] or '')[11:16],
                                            task=active.task))
    except Exception:
        return None


def judge(inp: dict, rules: dict = None):
    """Hook output (allow, deny or ask) for one Claude-shaped (adapted) input, or None to let the call through. The host
    comes from `ma_host.hook_host(inp)`, not from `parse`, which gives `claude` for a Codex main-session Bash input."""
    cwd = inp.get('cwd') or os.getcwd()
    active = ma_active.find_active(cwd)
    if active is None or not ma_active.owns(active, inp):
        return None
    rules = load() if rules is None else rules
    cwd = Path(cwd)
    tool = inp.get('tool_name')
    texts, paths = targets(inp, cwd)
    for rule in rules['deny']:
        what = hit(rule, tool, texts, paths, cwd)
        if what:
            return output('deny', DENY.format(rule=rule, what=what))
    host = ma_host.hook_host(inp)
    allowed = g3_commit(inp, active) if host == 'claude' else None
    if allowed:
        return allowed
    for rule in rules['ask']:
        what = hit(rule, tool, texts, paths, cwd)
        if what:
            if host != 'claude' and ma_active.in_subagent(inp):
                return output('deny', SUBAGENT.format(rule=rule, what=what))
            if inp.get('permission_mode') == 'bypassPermissions':
                return output('deny', BYPASS.format(rule=rule, what=what))
            return output('ask', ASK.format(rule=rule, what=what))
    return None


def no_owned_task(inp) -> bool:
    """True when `inp` (a parsed hook input the adapter refused) is for Antigravity and the session has no active task
    it owns. It reads only the session and `cwd`; any error gives False, so the call stays blocked."""
    try:
        if ma_host.hook_host(inp) != 'antigravity':
            return False
        inp = ma_host.record_input(inp) if isinstance(inp, dict) else {}
        active = ma_active.find_active(inp.get('cwd') or os.getcwd())
        return active is None or not ma_active.owns(active, inp)
    except Exception:
        return False


def main() -> int:
    try:
        raw = sys.stdin.read() or '{}'
        inp = None
        try:
            inp = json.loads(raw)
            if not isinstance(inp, dict):
                raise ValueError('hook input is not an object')
            call = ma_host.parse(raw)
        except Exception:
            if inp is not None and no_owned_task(inp):
                print('{"decision":"allow"}')
                return 0
            raise
        out = None
        for inp in call.inps:
            out = ma_host.stronger(out, judge(inp))
            if ma_host.decision(out) == 'deny':
                break
        return ma_host.emit(call, out)
    except Exception as e:   # block the call: exit 2 is a blocking error for PreToolUse
        print(f'permission-guard: {type(e).__name__}: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
