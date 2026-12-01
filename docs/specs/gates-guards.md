# G2 and the guards

Part of gates.md. G2 is the sum of the guard hooks: each gives a deny, or an ask that the person answers in the host's permission dialog. What is asked and denied is listed in gates.md, "actions G2 asks about".

**When the hooks and the permission rules apply**

- Only while the skill is running a task: a `.active` is found for the folder of the call (resume-and-task-location.md) and the call comes from the session in its `session:` line, the main thread or its subagents.
- A session that has the plugin on but runs no task gets no verdict, no record and no notice. The hooks are still registered there (F18); with no task they read `.active`, find none and end.
- No my-agent rule sits in the user settings, and my-agent never edits them. A rule the person put there acts in every session.
- **Session test:** `plan-approved-check.py`, `verdict-fresh-check.py`, `git-guard.py`, `permission-guard.py`, `permission-log.py` and `popup-log.py` give no output for another session's call. `session-notice.py` speaks to the owner session only.
- **No session test (intended):** `scope-guard.py` and `subagent-log.py` act on every `my-agent:*` agent of an active task, because a subagent's hook input may carry another session id (hosts.md).
- **Broken `.active`:** the gate hooks pass, with a one-line warning from `plan-approved-check.py` and `verdict-fresh-check.py`; scope-guard denies a my-agent agent, because a task record exists and cannot be read.
- **Outside this limit:** the one line that names the plugin, data and task folders at session start on Codex and Antigravity (hosts.md), and the broken-`.active` warning.
- **The `Cd(...)` rule of `cd-guard.py`:** the one setting my-agent writes into a person's own file (`<task location>/.claude/settings.local.json`, delegation.md, "Session folder guard"). Its lifetime is the task's: the task folder records the rule, and every path that deletes `.active` removes exactly the recorded rule.

**The guard hooks**

| Hook | Calls it judges | Verdicts | Hosts |
|---|---|---|---|
| `plan-approved-check.py` | Main session of the task | Before approval: the hard gate (`gates.md`). After approval: asks about a write outside the task location | All |
| `verdict-fresh-check.py` | Main session; the G3 record deny also covers subagents | Stale judgment: asks about a commit, denies a deliver (`gates-g3.md`). Denies writes of the check record and the G3 record | All |
| `git-guard.py` | Main session and subagents | Denies and asks about `git push` and `git commit` forms | All |
| `permission-guard.py` | Main session and subagents | The `ask` and `deny` list; allows the person's G3 commit (Claude Code only) | All |
| `scope-guard.py` | `my-agent:*` agents | Read and write roots per role, secret paths (agents.md, security.md) | All |

- Every gate hook is a plugin `PreToolUse` hook with `onFailure: block`: an error or a timeout blocks the call. In return a hook with no task ends at once, so a hook bug does not block unrelated work.
- A deny wins over an ask, and the first deny wins.
- A deny writes one `guard:` line where run-log.md lists the hook; an ask is recorded by `permission-log.py` as a G2 `ask` (run-log.md, "G2 records").
- **Hosts:** Claude Code shows the ask as its permission dialog, in the main session also for a subagent's call (F3). Codex shows no dialog: an ask stops the call, the hook writes the `ask: gate=G2` line and L1's popup asks (hosts.md, "Host layer (Codex)"). Antigravity gets `deny` or `force_ask` (hosts.md, "Host layer (Antigravity)").

**Permission guard**

- `permission-guard.py` applies `permissions/permissions.json`. A plugin cannot carry permission rules, and rules in the user settings would act in every session; a hook can look at `.active` first.
- **Rule forms:** `Bash(<text>:*)` (a simple command that is the text or starts with it), `Bash(<text with *>)`, `Read(//<path>)` and `Read(~/<path>)`, and a bare tool name. Any other form is an error.
- **Bash rules** are compared with every simple command of the line, with assignments and prefix words removed and `sh -c` and `eval` bodies read in place. A command that does not tokenize is cut at its separators and each piece compared.
- **Read rules** cover the path of `Read`, `Grep` and `Glob` and every path a Bash command names, compared without case, as written and as resolved.
- **Verdicts:** a `deny` rule denies; an `ask` rule is a G2 ask. The one exception is the person's own G3 commit (`gates-g3.md`).
- **Host delivery:** the same list and verdicts on every host, through `ma_host`. On Codex and Antigravity a subagent's ask is a deny, because nobody can answer it there; on Claude Code a subagent's ask stays an ask, shown in the main session (F3).
- **`bypassPermissions`:** on any host whose input carries the mode, an ask becomes a deny, because Claude Code may run a hook ask there without a prompt. A task cannot commit, push or install in that mode.

**Git guard**

- `git-guard.py` reads the command as the `ma_bash` tokenizer does, so a real form is stopped and a plain text mention (a commit message, an `echo` argument) passes.
- A form is judged the same after prefix words and git global options, inside `sh -c` and `eval` bodies, inside command substitutions, and wherever the shell can start a command.
- **Deny on `git push`:** a force option in any position or cluster, a `+` refspec, `--mirror`, and the forms that delete remote refs (`:ref`, `--delete`, `-d`, `--prune`).
- **Deny on `git commit`:** `-n` in any position or cluster.
- **Deny on any git subcommand:** the long hook-skipping option, and a hooks-path override through a config option or a `GIT_CONFIG_*` assignment on the command line.
- **Ask:** `--force-with-lease` alone; a push or commit with a substitution or a word the check cannot decide in an option, refspec or pathspec slot; a push- or commit-shaped command that does not tokenize and shows no deny form. Such a command is asked, not passed.
- **An ask with nobody to answer it is a deny:** a subagent's ask, because workers never push or commit (L1 makes the commit and the remote take), and any ask under `bypassPermissions`.
- Apart from that the verdicts do not depend on the permission mode.

**Record deny**

- Only `check-commands.py` writes `checks.md` and `checks/` of a task folder. `verdict-fresh-check.py` denies any other write there for the main session and `scope-guard.py` for every `my-agent:` role, whatever the role's write roots.
- The G3 record has the same protection (gates-g3.md, "Record deny for the G3 answer").

**Permission modes**

- **The recommended mode is auto:** the classifier blocks only actions that go beyond the request, so parallel subagents raise the fewest permission popups. The `deny` rules, the hard gate's deny of delegation and scope-guard do not depend on the mode; the asks of the plan gate and the freshness hook stay asks in every mode.
- **Other modes:** manual raises a popup for every edit of a parallel subagent; acceptEdits still asks per Bash command; bypass is not used (out-of-scope.md), and the git guard and the permission guard turn an ask into a deny there.
- **Auto mode and a hook ask:** the asks of the guards rest on the dialog being shown; whether auto mode always shows it is a remaining risk (security.md, "remaining risk").
- **Record:** the `stop:` lines carry the permission mode (F23); the retrospective looks at a run in another mode than auto.

**Workflow run approval prompt**

- It is not G1 (F5). The plan approved at G1-B states the number of workflow steps and agents; at run time L1 only checks that the run stays within that.

**Accepted limits**

The guards read a command's text; they do not run it. These gaps are accepted under principle 2 (prompt instructions are only an aid) and checked by looking at the diff at G3.

- **Writes the tokenizer cannot name pass.** A script file's contents, a program that starts another program and dynamic code are not followed. The plan gate and the freshness logic do not read inline interpreter code; scope-guard and the record denies do (security.md, "Inline interpreter code").
- **What cannot be followed is not passed silently before approval:** a command substitution, an unclosed heredoc or a path built from a variable makes the target "cannot tell", which is asked (main session) or blocked (scope-guard).
- **After approval** a Bash command whose write target cannot be told is not asked about.
- **Reads:** a secret read through a variable, a glob-built name, a script, or a `Grep` or `Glob` over a folder that holds the file passes the permission guard.
- **Text patterns:** `rm -fr` is not `rm -rf`; a non-commit command that names `commit` or `push` after `git` costs one prompt.
- **Git guard:** not judged are a plain `$VAR` word in an option, refspec or pathspec slot and words that arrive by data flow (`xargs` input, a script piped into a shell, a heredoc given to a shell); not covered are a config variable set before the command, another config file, a persistent `git config core.hooksPath`, aliases, scripts and wrapper programs outside its prefix list.
- **Deliver forms:** only `cp`, `mv`, `rsync` and writes into `deliverable/` count as a deliver; `install`, `tar`, `ln` and `tee` do not.
- **The G3 record:** a run of its writer that does not show the file name in the command is not seen; the transcript check stops a forged record, and a forged transcript is not stopped (`gates-g3.md`).
- **Auto mode:** a hook ask may be approved without a dialog and without a G2 record (security.md).
- **Antigravity:** a subagent input with another `conversationId` fails the owner test open (hosts.md).
- **A broken hook script** blocks its tools in every session that has the plugin on; the way out is `claude plugin disable` (maintenance.md).
- **Another session** of the same repository is not gated until it takes the task over with `continue`; the `SessionStart` notice covers that gap (resume-and-task-location.md).
- **cd rule:** a rule of the person's own that is exactly the guard's rule is removed with the task.

Detail (under `plugins/my-agent/`): `l4-tools-guards/hooks/hooks.json`, `plan-approved-check.py`, `verdict-fresh-check.py`, `git-guard.py`, `permission-guard.py`, `permission-log.py`, `scope-guard.py`, `session-notice.py`; `l4-tools-guards/lib/ma_bash.py`, `ma_active.py`, `ma_g2.py`, `ma_host.py`; `l4-tools-guards/scripts/cd-guard.py`, `check-commands.py`; `l4-tools-guards/permissions/permissions.json`; `l1-orchestration/hosts.md`
