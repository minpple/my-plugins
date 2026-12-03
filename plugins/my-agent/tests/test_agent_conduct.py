"""Agent definitions: coder conduct, base-run mark, explorer full commands and touched files, plan check 13."""
import unittest

from helpers import REPO

AGENTS = {
    'architect': REPO / 'l2-design-judge' / 'agents' / 'architect.md',
    'plan': REPO / 'l2-design-judge' / 'agents' / 'plan-reviewer.md',
    'coder': REPO / 'l3-workers' / 'agents' / 'coder.md',
    'explorer': REPO / 'l3-workers' / 'agents' / 'explorer.md',
}


def line_starting(name, start):
    """The one line of an agent definition that begins with `start` (after list marks)."""
    text = AGENTS[name].read_text(encoding='utf-8')
    for line in text.splitlines():
        if line.lstrip(' -').startswith(start):
            return line
    return ''


class AgentConductTest(unittest.TestCase):
    def test_coder_edits_only_with_edit_and_write(self):
        line = line_starting('coder', 'Change files only with Edit and Write')
        self.assertIn('Change files only with Edit and Write', line)
        self.assertIn('heredoc', line)
        self.assertIn('`sed -i`', line)
        self.assertIn('redirection', line)
        self.assertIn('Removing planned files with `rm` stays as below', line)
        self.assertIn('with `rm` (any option form', line_starting('coder', "Remove a file or folder"))

    def test_coder_one_plain_command_per_call(self):
        line = line_starting('coder', 'Every Bash call is one plain command')
        self.assertIn('one plain command with absolute paths', line)
        for s in ('`cd`', '`;`', '`&&`', '`|`', 'variable assignment', 'command substitution'):
            self.assertIn(s, line)

    def test_coder_command_marked_in_folder(self):
        line = line_starting('coder', 'A command marked `in <folder>`')
        self.assertIn('runs with an option of the tool that names the folder by absolute path', line)
        self.assertIn('`Not run: <command> in <folder> (needs its folder)`', line)
        self.assertIn('keeps `DONE`', line)
        self.assertIn('the 3B check run runs it there', line)

    def test_coder_denied_read_only_check_is_rerun(self):
        line = line_starting('coder', 'When a read-only check')
        self.assertIn('denied after the unit\'s work is done', line)
        self.assertIn('rerun it as plain commands', line)
        self.assertIn('no reason for `PARTIAL`', line)

    def test_coder_run_before_the_change(self):
        text = AGENTS['coder'].read_text(encoding='utf-8')
        self.assertIn('The failing run comes from the code before the change', text)
        self.assertIn('already in the tree: <what>', text)
        self.assertIn('do not switch new code off to simulate the before state', text)
        self.assertIn('L1 makes that run against the base commit', text)
        done = text.split('## When done')[1]
        self.assertIn('already in the tree: <what>', done)

    def test_coder_size_cuts(self):
        line = line_starting('coder', 'To fit a size limit')
        self.assertIn('each sentence keeps its meaning', line)
        self.assertIn('a reason clause is dropped first', line)
        self.assertIn('never join two lines', line)
        self.assertIn('re-read each shortened line', line)
        self.assertIn('quote each cut', line)
        self.assertIn('`Size cuts:`', line)
        done = line_starting('coder', 'Size cuts:')
        self.assertIn('`none`', done)
        self.assertIn('"<before>" → "<after>"', done)

    def test_coder_copy_commands_use_absolute_paths_without_cd(self):
        text = AGENTS['coder'].read_text(encoding='utf-8')
        self.assertIn("the copy's absolute paths (no `cd`)", text)
        self.assertNotIn('cd <path> &&', text)

    def test_coder_copy_folder_dependent_command_counts_as_in_copy(self):
        line = line_starting('coder', 'Do not read or write files outside the scope')
        self.assertIn('count a command that depends on its working folder and has no `in <folder>` mark as `in <copy path>`', line)
        self.assertIn('a command marked `in <folder>` as that folder under the copy', line)
        self.assertIn('follows the rule for a command marked `in <folder>`', line)

    def test_architect_base_run_mark(self):
        line = line_starting('architect', 'A changed test that pins replaced text or behaviour')
        self.assertIn('(base run by L1)', line)
        self.assertIn('`- Evidence file:`', line)
        self.assertIn('`base-run.py`', line)
        self.assertIn('not the coder', line)

    def test_explorer_full_commands(self):
        line = line_starting('explorer', 'Write each check command line for the check script')
        self.assertIn('Write each command in full, as it runs', line)
        self.assertIn('no `...` or `…` placeholder', line)
        self.assertIn('no `cd <folder> &&` prefix (use `in <folder>`)', line)

    def test_explorer_touched_files_and_replaced_records(self):
        text = AGENTS['explorer'].read_text(encoding='utf-8')
        line = line_starting('explorer', 'For a request that changes behaviour')
        self.assertIn('`## Related files`', line)
        self.assertIn('`- <path>:<line> describes: <what>`', line)
        self.assertIn(' — replaced by the request (whole | in part)', line)
        fmt = text.split('## Report format')[1].split('```text')[1]
        self.assertIn(' — replaced by the request (whole | in part)', fmt)

    def test_plan_reviewer_touched_files_should_fix(self):
        line = line_starting('plan', '13. **Touched files:**')
        self.assertIn('SHOULD-FIX', line)
        self.assertIn('`describes:`', line)
        self.assertIn('neither in a unit\'s files to change nor named in the plan as unchanged with a reason', line)
        self.assertIn(' — replaced by the request', line)
        self.assertIn('for the records step', line)
        self.assertIn('Without such lines, the check adds nothing', line)


if __name__ == '__main__':
    unittest.main()
