"""Main-session token usage per step, from the session transcript, and its snapshot in the task folder.

The usage of each assistant response in `<projects>/*/<session>.jsonl` (counted once per response ID) is summed per
model inside each step window: from a `step:` line to the next `step:` line; the last window of a finished task ends
1 second after the last run-log line (monitor design 5.3). Claude Code deletes transcripts after `cleanupPeriodDays`
(default 30 days), so at the end of a task L1 runs `usage-snapshot.py`, which writes the same sums to
`<task>/main-usage.json` (docs/specs/my-agent/resume-and-task-location.md, "Task records over time"). The monitor reads that file for a finished task.
The monitor also uses `parse_entry` and `windows` here, so both count the same way.
`write_snapshot` returns a message with the cost from `ma_prices` (the same table and override as the monitor); the
scripts print it.

A Codex session's record (`ma_host.codex_record`) is read when no Claude transcript exists for the session id. Its
`token_usage_record` lines of the session's own thread (`payload.thread_id` = session) are one response each and are
all summed, in the same four keys: Codex counts cached and cache-written tokens inside `input_tokens`
(`total_tokens` = input + output), so `input_tokens` here is the input less those two, as Claude counts it. The model
of a record is the `turn_context` model of its turn. Codex has no per-response cost, so cost is tokens times
`prices.json`; a model without a row has no cost.

The snapshot also counts the L1 calls of a task (`count_calls`): over the step windows, on every Claude session of
the task, the main-chain assistant entries (`isSidechain` true is skipped) give the distinct `message.id` (L1 calls),
the calls with exactly one `tool_use` block, the tool uses per tool name and the `Bash` uses that run `run-log.py`.
The blocks of one message sit on several lines, so each is counted once by its `tool_use` id. They are saved under
the top-level key `calls` of `main-usage.json`. A Codex record has no such entries: it adds no counts and the
message names the session.
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

import ma_host
import ma_prices
import ma_schema

KEYS = ('input_tokens', 'output_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')
SNAPSHOT = 'main-usage.json'


def parse_entry(raw):
    """(message id or None, local naive time, model, usage) of an assistant transcript line with usage, else None."""
    try:
        e = json.loads(raw)
        msg = e.get('message') or {}
        if e.get('type') != 'assistant' or not msg.get('usage'):
            return None
        ts = datetime.fromisoformat(e['timestamp'].replace('Z', '+00:00')).astimezone().replace(tzinfo=None)
        usage = {k: msg['usage'].get(k) or 0 for k in KEYS}
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    return msg.get('id'), ts, msg.get('model'), usage


def codex_usage(u) -> dict:
    """The four KEYS from a Codex `usage` object."""
    n = {k: int(u.get(k) or 0) for k in ('input_tokens', 'output_tokens', 'cached_input_tokens', 'cache_write_input_tokens')}
    return {'input_tokens': max(n['input_tokens'] - n['cached_input_tokens'] - n['cache_write_input_tokens'], 0),
            'output_tokens': n['output_tokens'],
            'cache_creation_input_tokens': n['cache_write_input_tokens'],
            'cache_read_input_tokens': n['cached_input_tokens']}


def read_codex(path: Path, thread) -> list:
    """(ts, model, usage) per `token_usage_record` of `thread` in a Codex record; the model is that of the turn."""
    out, models, last = [], {}, None
    with open(path, 'rb') as fh:
        for raw in fh:
            if b'"turn_context"' not in raw and b'"token_usage_record"' not in raw:
                continue
            try:
                e = json.loads(raw)
                kind, p = e.get('type'), e['payload']
                if kind == 'turn_context':
                    last = models[p.get('turn_id')] = p.get('model')
                elif kind == 'token_usage_record' and p.get('thread_id') == thread:
                    ts = datetime.fromisoformat(e['timestamp'].replace('Z', '+00:00')).astimezone().replace(tzinfo=None)
                    out.append((ts, models.get(p.get('turn_id')) or last, codex_usage(p['usage'])))
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
    return out


def codex_cost(session, prices):
    """(usd, None) of a Codex session's main thread at list prices, else (None, reason)."""
    path = ma_host.codex_record(session)
    if path is None:
        return None, f'no Codex record for session {session}'
    total, seen = 0.0, False
    for _, model, usage in read_codex(path, session):
        seen = True
        usd = ma_prices.cost(prices, model, usage)
        if usd is None:
            return None, f'{model or "unknown model"} not in prices.json'
        total += usd
    return (total, None) if seen else (None, 'no token usage in the Codex record')


def step_enter(lines) -> list:
    """(time, step, rev, session) per `step:` line; `lines` are (datetime, kind, fields). rev carries forward."""
    out, rev = [], 0
    for ts, kind, f in lines:
        if kind != 'step':
            continue
        n = ma_schema.step_index(f.get('n'))
        if n is None:
            continue
        try:
            rev = int(f['rev'])
        except (KeyError, TypeError, ValueError):
            pass
        out.append((ts, n, rev, f.get('session')))
    return out


def windows(enter, last, running) -> list:
    """(session, start, end or None, (rev, step)) per step entry; a finished task's last window ends at last + 1 s."""
    out = []
    for i, (ts, n, rev, sess) in enumerate(enter):
        if i + 1 < len(enter):
            end = enter[i + 1][0]
        else:
            end = None if running or last is None else last + timedelta(seconds=1)
        out.append((sess, ts, end, (rev, n)))
    return out


def sum_windows(msgs, wins) -> dict:
    """{key: {model: usage}} of the (ts, model, usage) values in `msgs` that fall in each (start, end, key) window."""
    out = {}
    for start, end, key in wins:
        for ts, model, usage in msgs:
            if ts >= start and (end is None or ts < end):
                acc = out.setdefault(key, {}).setdefault(model, dict.fromkeys(KEYS, 0))
                for k in KEYS:
                    acc[k] += usage[k]
    return out


def claude_cost(session, root: Path, prices):
    """(usd, None) of a Claude session at list prices, from its transcript and its subagent transcripts
    (`<root>/*/<session>.jsonl`, `<root>/*/<session>/subagents/agent-*.jsonl`), else (None, reason). For a session
    without a statusline file (a cloud session has none). A response with no tokens is skipped; a model with tokens
    and no row in `prices.json` gives no cost."""
    mains = find_transcripts(root, session)
    if not mains:
        return None, f'no transcript for session {session}'
    total, seen = 0.0, False
    for paths in (mains, *([p] for p in sorted(Path(root).glob(f'*/{session}/subagents/agent-*.jsonl')))):
        try:
            msgs = read_transcripts(paths)
        except OSError:
            continue
        for _, model, usage in msgs:
            if not any(usage.values()):
                continue
            usd = ma_prices.cost(prices, model, usage)
            if usd is None:
                return None, f'{model or "unknown model"} not in prices.json'
            total, seen = total + usd, True
    return (total, None) if seen else (None, 'no token usage in the transcript')


def find_transcripts(root: Path, session) -> list:
    """Every `<root>/*/<session>.jsonl`: a session whose working folder changed has one file per project folder."""
    return sorted(Path(root).glob(f'*/{session}.jsonl')) if session else []


def find_transcript(root: Path, session):
    hits = find_transcripts(root, session)
    return hits[0] if hits else None


def raw_lines(path, cache=None) -> list:
    """The lines of a transcript as bytes. With a `cache` dict the file is read once and later calls reuse the lines."""
    if cache is not None and path in cache:
        return cache[path]
    with open(path, 'rb') as fh:
        lines = fh.readlines()
    if cache is not None:
        cache[path] = lines
    return lines


def read_transcripts(paths, cache=None) -> list:
    """(ts, model, usage) per response of the transcripts together, the last line of a response ID winning."""
    msgs = {}
    for path in paths:
        for i, raw in enumerate(raw_lines(path, cache)):
            got = parse_entry(raw)
            if got:
                mid, ts, model, usage = got
                msgs[mid or f'{path}@{i}'] = (ts, model, usage)
    return list(msgs.values())


def read_transcript(path: Path) -> list:
    """`read_transcripts` of one file."""
    return read_transcripts([path])


def read_log(log: Path) -> list:
    """(datetime, kind, fields) of every readable run-log line; [] when the file is missing."""
    try:
        text = Path(log).read_text(encoding='utf-8', errors='replace')
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        parsed = ma_schema.split_line(line)
        if parsed:
            try:
                out.append((datetime.strptime(parsed[0], '%Y-%m-%d %H:%M:%S'), parsed[1], parsed[2]))
            except ValueError:
                pass
    return out


def task_windows(task_dir: Path) -> list:
    """`windows` of a task treated as finished."""
    lines = read_log(Path(task_dir) / 'run-log.md')
    return windows(step_enter(lines), lines[-1][0] if lines else None, running=False)


def count_calls(paths, wins, seen, cache=None):
    """Add the L1 calls of the Claude transcripts `paths` that fall in `wins` ((start, end, key) windows) to `seen`:
    {'msgs': {message id: set of tool_use ids}, 'tools': {tool_use id: (name, runs run-log.py)}}."""
    for path in paths:
        for raw in raw_lines(path, cache):
            if b'"assistant"' not in raw:
                continue
            try:
                e = json.loads(raw)
                msg = e.get('message') or {}
                if e.get('type') != 'assistant' or e.get('isSidechain') or not msg.get('id'):
                    continue
                ts = datetime.fromisoformat(e['timestamp'].replace('Z', '+00:00')).astimezone().replace(tzinfo=None)
                content = msg.get('content')
                blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            if not any(ts >= s and (en is None or ts < en) for s, en, _ in wins):
                continue
            ids = seen['msgs'].setdefault(msg['id'], set())
            for b in blocks:
                if b.get('type') == 'tool_use' and b.get('id'):
                    ids.add(b['id'])
                    cmd = b['input'].get('command') if isinstance(b.get('input'), dict) else None
                    seen['tools'][b['id']] = (str(b.get('name')), b.get('name') == 'Bash'
                                              and isinstance(cmd, str) and 'run-log.py' in cmd)


def measure_calls(task_dir: Path, root: Path, cache=None):
    """({'l1', 'single_tool', 'run_log', 'tools'}, Codex session ids) of a task treated as finished. A session with
    no Claude transcript adds no counts; one with a Codex record is returned in the second value. `cache` is the
    dict of `raw_lines`."""
    wins = task_windows(task_dir)
    seen, codex = {'msgs': {}, 'tools': {}}, []
    for sess in sorted({w[0] for w in wins if w[0]}):
        paths = find_transcripts(root, sess)
        if paths:
            count_calls(paths, [(s, e, k) for ss, s, e, k in wins if ss == sess], seen, cache)
        elif ma_host.codex_record(sess) is not None:
            codex.append(sess)
    tools = {}
    for name, _ in seen['tools'].values():
        tools[name] = tools.get(name, 0) + 1
    calls = {'l1': len(seen['msgs']), 'single_tool': sum(1 for ids in seen['msgs'].values() if len(ids) == 1),
             'run_log': sum(1 for _, rl in seen['tools'].values() if rl),
             'tools': dict(sorted(tools.items(), key=lambda x: (-x[1], x[0])))}
    return calls, codex


def calls_text(calls, codex) -> str:
    """The counts part of the snapshot message, and a note for each Codex session."""
    parts = []
    if calls['l1'] or not codex:
        parts.append(f'L1 calls {calls["l1"]} (single tool {calls["single_tool"]}, run-log {calls["run_log"]})')
        if calls['tools']:
            parts.append('tools: ' + ', '.join(f'{k} {v}' for k, v in calls['tools'].items()))
    parts += [f'calls not counted for Codex session {s}' for s in codex]
    return '; '.join(parts)


def measure(task_dir: Path, root: Path, cache=None):
    """(sessions, missing sessions, {(rev, step): {model: usage}}) of a task treated as finished. `cache` is the dict
    of `raw_lines`."""
    wins = task_windows(task_dir)
    sessions = sorted({w[0] for w in wins if w[0]})
    missing, out = [], {}
    for sess in sessions:
        paths = find_transcripts(root, sess)
        codex = None if paths else ma_host.codex_record(sess)
        if not paths and codex is None:
            missing.append(sess)
            continue
        msgs = read_transcripts(paths, cache) if paths else read_codex(codex, sess)
        got = sum_windows(msgs, [(s, e, k) for ss, s, e, k in wins if ss == sess])
        for key, models in got.items():
            for model, usage in models.items():
                acc = out.setdefault(key, {}).setdefault(model, dict.fromkeys(KEYS, 0))
                for k in KEYS:
                    acc[k] += usage[k]
    return sessions, missing, out


def to_json(sessions, usage, now: datetime, calls=None) -> dict:
    rows = [{'rev': rev, 'step': n, 'model': model, 'usage': u}
            for (rev, n), models in sorted(usage.items()) for model, u in sorted(models.items(), key=lambda x: str(x[0]))]
    data = {'written': now.strftime('%Y-%m-%d %H:%M:%S'), 'sessions': sessions, 'windows': rows}
    if calls is not None:
        data['calls'] = calls
    return data


def read_snapshot(task_dir: Path):
    """{(rev, step): {model: usage}} from `<task>/main-usage.json`, or None when it is missing or unreadable."""
    try:
        data = json.loads((Path(task_dir) / SNAPSHOT).read_text(encoding='utf-8'))
        out = {}
        for row in data['windows']:
            usage = {k: int(row['usage'].get(k) or 0) for k in KEYS}
            out.setdefault((int(row['rev']), int(row['step'])), {})[row.get('model')] = usage
        return out
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def write_snapshot(task_dir: Path, root: Path, now: datetime, prices=None):
    """(0, message) after writing `<task>/main-usage.json`, or (3, cause) when nothing was written. The message is one
    line: the rows and cost, then the call counts (`calls_text`).

    `prices` is a `models` table; None loads the shared one (bundled, or the data folder override)."""
    task_dir = Path(task_dir)
    cache = {}
    sessions, missing, usage = measure(task_dir, root, cache)
    target = task_dir / SNAPSHOT
    if not sessions:
        return 3, f'{task_dir / "run-log.md"} has no step line with a session; nothing written'
    if missing:
        return 3, f'no transcript for session {", ".join(missing)}; nothing written'
    calls, codex = measure_calls(task_dir, root, cache)
    data = to_json(sessions, usage, now, calls)
    try:
        target.write_text(json.dumps(data, indent=1) + '\n', encoding='utf-8')
    except OSError as exc:
        return 3, f'cannot write {target}: {exc}'
    if prices is None:
        prices = ma_prices.load_prices(ma_prices.prices_file())
    costs = [ma_prices.cost(prices, w['model'], w['usage']) for w in data['windows']]
    costs = [c for c in costs if c is not None]
    shown = f', ≈ ${round(sum(costs), 2):.2f}' if costs else ''
    return 0, f'saved: {target} ({len(data["windows"])} rows{shown}); {calls_text(calls, codex)}'
