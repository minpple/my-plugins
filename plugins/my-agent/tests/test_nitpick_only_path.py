"""The NITPICK-only path after a G3 `Rework`: the standard in the design files (`docs/specs/my-agent/`) and the rule files."""
import re
import unittest
from pathlib import Path

SPECS = Path(__file__).resolve().parents[3] / 'docs' / 'specs' / 'my-agent'
PLUGIN = Path(__file__).resolve().parents[1]


def read(name):
    return (SPECS / name).read_text(encoding='utf-8')


def section(text, title):
    """The text from the bold title line `**<title>**` to the next bold title line."""
    start = text.index('**%s**' % title)
    nxt = re.search(r'\n\*\*[^*\n]+\*\*\n', text[start + 1:])
    return text[start:start + 1 + nxt.start()] if nxt else text[start:]


def row(text, label):
    return next(line for line in text.splitlines() if line.startswith('| ' + label))


class NitpickOnlyPathDesignTest(unittest.TestCase):
    def setUp(self):
        self.cr = read('change-requests.md')
        self.g3 = read('gates-g3.md')
        self.back = section(self.cr, 'Back to Execute')

    def test_fix_table_has_nitpick_only_row(self):
        r = row(self.back, 'NITPICK-only path after G3')
        self.assertIn('the check script only', r)
        self.assertNotIn('Light path after G3', self.cr)
        small = row(self.back, 'Small fix')
        self.assertIn('NITPICK-only path', small)
        self.assertIn('each fix about 10 lines', small)
        self.assertIn('any number of files', small)

    def test_steps_no_judges_no_archive(self):
        self.assertIn('runs the check script', self.back)
        self.assertIn('records a `fix` line', self.back)
        self.assertIn('existing `review.md`', self.back)
        self.assertIn('No Verify, no Review, no Back to Execute and no archive', self.back)

    def test_precedence(self):
        self.assertIn('wins also when every fixed file is a document', self.back)
        self.assertIn('A round with a picked SHOULD-FIX (alone or mixed with NITPICKs) takes the SHOULD-FIX route', self.back)
        self.assertIn('A BLOCKER', self.back)
        self.assertIn('take the existing routes', self.back)

    def test_typed_rework_maps_to_one_nitpick_line(self):
        r = row(self.back, 'NITPICK-only path after G3')
        self.assertIn('exactly one NITPICK line', r)
        self.assertIn('`<path>:<line>`', r)
        self.assertIn('quoting its text', r)
        self.assertIn('maps to no NITPICK line or to more than one', self.back)

    def test_larger_fix_and_failing_check_go_back(self):
        self.assertIn('larger than about 10 lines', self.back)
        self.assertIn('A failing check command', self.back)
        self.assertIn('Back to Execute with both judges', self.back)
        self.assertIn('Only the units tied to the fixed files go back', self.back)
        self.assertIn('the picked NITPICK locations and the failing command', self.back)

    def test_generated_outputs_not_counted(self):
        self.assertIn('regenerates the generated outputs the fix made stale', self.back)
        self.assertIn('count toward neither the size nor the file count', self.back)

    def test_plan_finding_popup_first(self):
        pf = section(self.cr, 'Plan findings (Review)')
        self.assertIn('before the small fix, the NITPICK-only path, the light path and Back to Execute', pf)
        caps = section(self.cr, 'Caps')
        self.assertIn('A NITPICK-only round counts as one G3 `Rework` round (cap of 3 under delegated approval', caps)
        self.assertNotIn('A light-path round counts', caps)

    def test_applied_lines_same_section_and_location(self):
        self.assertIn('`- <what was fixed> (<path>:<line>)`', self.back)
        self.assertIn('as `review.md` writes it', self.back)
        self.assertIn('same `## Applied after review` section', self.back)
        self.assertIn('appends', self.back)

    def test_g3_shows_applied_and_delegated_take(self):
        ch = section(self.g3, 'G3 choices')
        self.assertIn('G3 after the fix shows the Applied lines in the findings table', ch)
        self.assertIn('answers it as it answers any G3 with no open item', ch)
        self.assertIn('one of the 3 G3 fix rounds', ch)
        self.assertIn('NITPICK-only path (no rerun of either judge)', ch)

    def test_rework_line_for_all_nitpick_set(self):
        ch = section(self.g3, 'G3 choices')
        self.assertIn('plain line', ch)
        self.assertIn('report row', ch)
        self.assertIn('fixes them, runs the checks and returns to G3 without Verify or Review', ch)

    def test_freshness_check_and_limit(self):
        fr = section(self.g3, 'Verdict freshness')
        self.assertIn('A `verify.md` older than a change is accepted when `review.md` is newer than every change and has `## Applied after review`', fr)
        self.assertIn('no reviewer call in the run-log is newer than the newest changed file', fr)
        self.assertIn('matches a BLOCKER or SHOULD-FIX finding of the same `review.md` voids the exception', fr)
        self.assertIn('a file-only line matches every finding in that file', fr)
        self.assertIn('does not match another line of the file', fr)
        self.assertIn('naming the line and the finding', fr)
        self.assertIn('cannot be caught mechanically', fr)

    def test_small_fix_exception_named_in_overview(self):
        l1 = row(read('overview.md'), '**L1 orchestration**')
        self.assertIn('NITPICK-only path', l1)
        self.assertIn('each fix about 10 lines, any number of files', l1)


def rule(relative):
    """A rule file of the plugin, by its path below the plugin folder."""
    return (PLUGIN / relative).read_text(encoding='utf-8')


class NitpickOnlyPathRulesTest(unittest.TestCase):
    def setUp(self):
        self.accept = rule('l1-orchestration/phases/accept.md')
        self.item7 = self.accept[self.accept.index('7. **Rework:**'):self.accept.index('8. **Abort:**')]
        self.gates = rule('l1-orchestration/gates.md')
        self.changes = rule('l1-orchestration/changes.md')
        self.recorder = rule('l1-orchestration/recorder.md')

    def test_accept_item_7_nitpick_only_steps(self):
        for word in ('NITPICK-only path', 'every item sent back is a NITPICK line of `review.md`', 'L1 fixes them',
                     'runs the check script', 'records the `fix` line', 'at the end of the existing `review.md`',
                     'No archive, no Verify, no Review, no Back to Execute', 'goes to G3 (item 4)'):
            self.assertIn(word, self.item7, word)
        self.assertNotIn('gets only Review again with the list of files L1 fixed', self.item7)

    def test_accept_item_7_precedence(self):
        self.assertIn('wins also when every changed file is a document', self.item7)
        self.assertIn("A picked SHOULD-FIX (alone or mixed with NITPICKs) takes item 3's documents-only route", self.item7)
        self.assertIn('a BLOCKER', self.item7)
        self.assertIn('take the existing routes', self.item7)
        self.assertIn('picked item', self.item7)
        self.assertNotIn('every open item is a NITPICK', self.item7)

    def test_accept_typed_rework_mapping(self):
        self.assertIn('exactly one NITPICK line by `<path>:<line>` or by its quoted text', self.item7)
        self.assertIn('an unmapped typed shortfall', self.item7)

    def test_accept_failure_routes(self):
        for word in ('larger than about 10 lines', 'a failing check command', 'edits stay',
                     '"Back to Execute" with both judges', 'the units tied to the fixed files',
                     '`back=` naming the picked NITPICK locations and the failing command'):
            self.assertIn(word, self.item7, word)

    def test_accept_generated_outputs(self):
        self.assertIn('regenerates the outputs the fix made stale', self.item7)
        self.assertIn('count toward neither size nor file count', self.item7)

    def test_accept_applied_line_form_and_same_section(self):
        self.assertIn('`- <what was fixed> (<path>:<line>)`', self.item7)
        self.assertIn('same `## Applied after review` section', self.item7)
        self.assertIn('no second heading', self.item7)
        self.assertIn('counts as one G3 Rework round', self.item7)

    def test_changes_popup_before_nitpick_only_path(self):
        self.assertIn('The popup comes before the small fix, the NITPICK-only path, the light path or "Back to Execute"', self.changes)
        self.assertIn('item 7: NITPICK-only path, light path or "Back to Execute"', self.changes)
        self.assertIn('the NITPICK-only path (item 7)', self.changes)

    def test_gates_delegated_take_and_round_count(self):
        self.assertIn('each NITPICK-only round (accept.md item 7) counts as one G3 Rework round', self.gates)
        self.assertIn('its Applied lines close the items, so item 2 applies', self.gates)
        self.assertIn('followed by the `## Applied after review` lines of `review.md`', self.gates)

    def test_gates_popup_line_all_nitpick(self):
        for line in (next(l for l in self.gates.splitlines() if l.startswith('  - With open items the question has one plain line')),
                     next(l for l in self.gates.splitlines() if l.startswith('  - Rework: fix all open items:'))):
            self.assertIn('every open item is a NITPICK', line)
            self.assertIn('fixes them, runs the checks and returns to G3 without Verify or Review', line)
        self.assertNotIn('If every open item is a NITPICK small fix', self.gates)

    def test_writer_g3_row_all_nitpick(self):
        writer = rule('l3-workers/agents/writer.md')
        self.assertIn('every open item is a NITPICK', writer)
        self.assertIn('`Rework: fix all open items` has L1 fix them, run the checks and return to G3 without Verify or Review', writer)

    def test_recorder_rows_name_nitpick_only_path(self):
        self.assertIn('(the NITPICK-only path writes neither 4A nor 4B; a Review-only rerun writes no 4A)', self.recorder)
        self.assertIn('the G3 NITPICK-only path (`accept.md` item 7) skips it', self.recorder)
        self.assertNotIn('a light path without Verify writes none', self.recorder)

    def test_skill_level_table_names_nitpick_only_exception(self):
        row = next(l for l in rule('skills/my-agent/SKILL.md').splitlines() if l.startswith('| L1 |'))
        self.assertIn('NITPICK-only path', row)
        self.assertIn('each fix about 10 lines, any number of files', row)

    def test_no_rule_file_says_nitpick_round_reruns_review(self):
        for name, text in (('accept', self.accept), ('gates', self.gates), ('changes', self.changes), ('recorder', self.recorder)):
            self.assertNotIn('gets only Review again with the list of files L1 fixed', text, name)
            self.assertNotIn('If every open item is a NITPICK small fix', text, name)
            self.assertNotIn('When every open item is a NITPICK small fix', text, name)
            self.assertNotIn('Take the light path in two cases', text, name)


if __name__ == '__main__':
    unittest.main()
