"""Bundled review items: the standard in the design files (`docs/specs/my-agent/`) and the rule files (`l1-orchestration/`)."""
import re
import unittest
from pathlib import Path

SPECS = Path(__file__).resolve().parents[3] / 'docs' / 'specs' / 'my-agent'


def read(name):
    return (SPECS / name).read_text(encoding='utf-8')


def section(text, title):
    """The text from the bold title line `**<title>**` to the next bold title line."""
    start = text.index('**%s**' % title)
    nxt = re.search(r'\n\*\*[^*\n]+\*\*\n', text[start + 1:])
    return text[start:start + 1 + nxt.start()] if nxt else text[start:]


def bullet(text, label):
    """The one bullet line that starts with `- **<label>`."""
    return next(line for line in text.splitlines() if line.startswith('- **%s' % label))


def row(text, label):
    return next(line for line in text.splitlines() if line.startswith('| ' + label))


class BundledReviewItemsDesignTest(unittest.TestCase):
    def setUp(self):
        self.g3 = read('gates-g3.md')
        self.cr = read('change-requests.md')
        self.has_block = '**Bundled review items**' in self.g3
        self.block = section(self.g3, 'Bundled review items') if self.has_block else ''

    def need_block(self):
        self.assertTrue(self.has_block, 'gates-g3.md has no "Bundled review items" block')

    def outcome(self):
        return bullet(section(self.g3, 'Verify and Review scope'), 'Outcome')

    def test_design_states_bundling_under_delegated_approval(self):
        self.need_block()
        for phrase in ('only under delegated approval', 'Verify FAIL', 'Review BLOCKER',
                       'open SHOULD-FIX and NITPICK items of that round\'s review',
                       'units tied to each bundled item\'s files'):
            self.assertIn(phrase, self.block)
        self.assertNotIn('BLOCKERs only; SHOULD-FIX and NITPICK wait for G3.', self.g3)
        self.assertIn('under delegated approval', self.outcome())
        self.assertNotIn('SHOULD-FIX and NITPICK items are fixed only after the person picks them at G3.', self.cr)
        self.assertIn('Bundled review items', self.cr)

    def test_design_without_delegation_or_failure_items_go_to_g3(self):
        self.need_block()
        self.assertIn('Without delegated approval', self.block)
        self.assertIn('in a round with no FAIL and no BLOCKER', self.block)
        self.assertIn('open items go to G3', self.block)

    def test_design_left_out_items(self):
        self.need_block()
        for phrase in ('small-fix limit', 'narrow to documents', 'before the fix starts',
                       'never turns a small fix into Back to Execute', 'light path',
                       'a bundled SHOULD-FIX always keeps a judge'):
            self.assertIn(phrase, self.block)

    def test_design_small_fix_and_rejudge_statement_names_no_record(self):
        self.assertIn('together with the bundled items that keep the fix inside the small-fix limit', self.outcome())
        self.assertIn('bundled items included', row(self.cr, 'Small fix'))
        maps = bullet(section(self.g3, 'Verify and Review scope'), 'Changed-files map')
        self.assertIn('criteria tagged on the bundled SHOULD-FIX lines', maps)
        for text in (self.g3, self.cr):
            self.assertNotIn('2026-11-30-gates-and-popups', text)
            self.assertNotIn('2026-11-30-accept-verify-review', text)

    def test_design_review_runs_whenever_verify_runs(self):
        self.need_block()
        self.assertIn('Review runs in every round in which Verify runs', self.block)
        self.assertIn('A round with no current review bundles nothing', self.block)

    def test_design_bundled_should_fix_criteria_rejudged(self):
        self.need_block()
        self.assertIn('Its criteria are judged again', self.block)
        self.assertIn('light verifier judgment runs for them as well', self.block)

    def test_design_applied_lines_for_bundled_items(self):
        self.need_block()
        self.assertIn('one `## Applied after review` line per bundled item that was fixed', self.block)
        self.assertIn('that the new review no longer raises', self.block)
        self.assertIn('A bundled item the reviewer still raises stays open', self.block)

    def test_design_caps_and_plan_items(self):
        self.need_block()
        self.assertIn('counts as one round of the Verify FAIL or Review BLOCKER loop', self.block)
        self.assertIn('not as one of the 3 G3 fix rounds', self.block)
        self.assertIn('`[plan]` items are not bundled', self.block)
        caps = section(self.cr, 'Caps')
        self.assertIn('A bundling round counts as one round of its Verify FAIL or Review BLOCKER loop', caps)
        self.assertIn('not as a G3 `Rework` round', caps)

    def test_design_g3_answered_rework_has_no_writer_report(self):
        rec = bullet(self.g3, 'G3 recommendation')
        self.assertIn('has no gate report', rec)
        self.assertIn('no writer call', rec)
        self.assertIn('keep the writer report', rec)
        self.assertIn('E popup keeps its own report', rec)
        self.assertIn('comes before the general rule', rec)
        self.assertIn('`gates.md`', rec)

    def test_design_delegation_turned_off_bundles_nothing(self):
        self.need_block()
        self.assertIn('also after `delegate state=off how=person`', self.block)

    def test_design_no_open_item_round_runs_as_before(self):
        self.need_block()
        self.assertIn('round with no open item runs as before', self.block)

    def test_design_item_needing_plan_change_stays_open(self):
        self.need_block()
        self.assertIn('need a plan change stays open and goes to G3', self.block)
        self.assertIn('no plan unit (or `Scope change:` line) covers', self.block)

    def test_design_revise_answer_fixes_no_bundled_item(self):
        self.need_block()
        self.assertIn('no bundled item is fixed in that round', self.block)

    def test_design_untagged_bundled_should_fix_rejudges_all(self):
        self.need_block()
        self.assertIn('no valid `[criterion <n>]` tag makes the next Verify judge every criterion again', self.block)

    def test_design_third_fail_still_goes_to_e(self):
        self.need_block()
        self.assertIn('The third Verify FAIL in a row still goes to E', self.block)
        self.assertIn('loop cap of 5 still applies', self.block)

    def test_design_no_report_for_l1_rework_g3(self):
        rec = bullet(self.g3, 'G3 recommendation')
        self.assertIn('no earlier report file is shown as this G3\'s report', rec)
        self.assertIn('no Korean copy', rec)


L1 = Path(__file__).resolve().parents[1] / 'l1-orchestration'


def rule(*parts):
    return (L1.joinpath(*parts)).read_text(encoding='utf-8')


def line_starting(text, start):
    return next(line for line in text.splitlines() if line.lstrip().startswith(start))


class BundledReviewItemsRulesTest(unittest.TestCase):
    def setUp(self):
        self.gates = rule('gates' + '.md')   # the rule file, not the design file of the same name
        self.accept = rule('phases', 'accept.md')
        self.changes = rule('changes.md')
        self.dev = rule('profiles', 'dev.md')
        self.bundling = ''
        if '- **Bundling**' in self.gates:
            start = self.gates.index('- **Bundling**')
            end = self.gates.index('\n## ', start)
            self.bundling = self.gates[start:end]

    def need_bundling(self):
        self.assertTrue(self.bundling, 'gates.md has no "Bundling" bullet')

    def g3_item(self, n):
        return line_starting(self.gates, '%d. ' % n if n != 4 else '4. Otherwise')

    def back_item(self, n):
        back = self.accept.split('## Back to Execute')[1].split('\n## ')[0]
        return line_starting(back, '%d. ' % n)

    def test_accept_fail_row_names_bundled_items(self):
        fail = line_starting(self.accept, '| FAIL | any')
        self.assertIn('the review\'s BLOCKER lines and, under delegated approval, the bundled items (gates.md "Bundling")', fail)
        self.assertIn('the other SHOULD-FIX and NITPICK items stay for G3', fail)

    def test_back_execute_hand_off_names_bundled_locations(self):
        self.need_bundling()
        self.assertIn('`bundled: <severity> <path>:<line>, …`', self.back_item(1))
        self.assertIn('the bundled locations', self.back_item(2))
        self.assertIn('`bundled: <severity> <path>:<line>, …`', self.bundling)
        self.assertIn('`--units` adds the units tied to the bundled items\' files', self.bundling)

    def test_bundling_chat_line_counts_items(self):
        self.need_bundling()
        self.assertIn('`Bundled with <Verify FAIL criteria …> / <n> BLOCKER: <s> SHOULD-FIX, <k> NITPICK '
                      '(delegated approval); left for G3: <m>`', self.bundling)
        self.assertIn('`Nothing bundled: no current review`', self.bundling)

    def test_rules_small_fix_and_documents_only_limits(self):
        self.need_bundling()
        self.assertIn('minus those `gates-g3.md` leaves out, decided before the fix', self.bundling)
        item3 = line_starting(self.accept, '3. With 1 BLOCKER or more')
        self.assertIn('gates.md "Bundling"', item3)

    def test_rules_small_fix_bundles_within_limit_names_no_record(self):
        item3 = line_starting(self.accept, '3. With 1 BLOCKER or more')
        self.assertIn('together with the bundled items that keep the fix inside the small-fix limit', item3)
        for text in (self.accept, self.gates):
            self.assertNotIn('2026-11-30-gates-and-popups', text)
            self.assertNotIn('2026-11-30-accept-verify-review', text)

    def test_rules_bundle_only_from_current_review(self):
        self.need_bundling()
        self.assertIn('`findings.py --task "<absolute task folder>" --file review`', self.bundling)
        self.assertIn('On `findings: FAIL`', self.bundling)
        self.assertIn('nothing is bundled', self.bundling)

    def test_rules_changed_files_gets_bundled_should_fix(self):
        item = line_starting(self.accept, '- Write the changed-file map')
        self.assertIn('one `--rework-finding "<path>:<line>"` per bundled SHOULD-FIX line', item)
        self.assertIn('`bundled:` part of that `back=`', item)
        self.assertIn('also passes `--previous` and `--review`', item)
        docs = line_starting(self.accept, '- **Documents-only small fix**')
        self.assertIn('criteria of bundled SHOULD-FIX lines', docs)
        # the bullet's own argument list carries the bundled values, so those criteria reach `Re-judge:`
        self.assertIn('after a Rework or a bundling small fix, its Rework arguments (`--rework-…`, 4A item 1)', docs)

    def test_rules_map_rule_cites_no_script_line_numbers(self):
        item = line_starting(self.accept, '- Write the changed-file map')
        self.assertNotRegex(item, r'changed-files\.py:\d')

    def test_rules_applied_lines_are_location_precise_in_a_bundling_round(self):
        # a bare file token closes every finding of that file (ma_schema.finding_applied)
        small = line_starting(self.accept, '- Any other small fix')
        self.assertIn('in a round that bundled items, write every fix as `(<path>:<line>)`, not `(<file>)`', small)

    def test_rules_bundled_locations_written_as_the_review_wrote_them(self):
        self.need_bundling()
        self.assertIn('`bundled: <locations>` (as the review wrote them)', self.bundling)

    def test_rules_dev_g3_template_note_for_delegated_rework(self):
        template = line_starting(self.dev, '- `python3 "${CLAUDE_PLUGIN_ROOT}/l4-tools-guards/scripts/pre-gate.py" --gate G3')
        self.assertIn('without `--report-text` when L1 answers `Rework: fix all open items`', template)

    def test_rules_applied_lines_written_by_l1_after_judgment(self):
        self.need_bundling()
        self.assertIn('L1 uses Edit to append `- <what was fixed> (<path>:<line>)`', self.bundling)
        self.assertIn('`## Applied after review`', self.bundling)
        self.assertIn('the new review no longer raises', self.bundling)
        self.assertIn('An item still raised, or one not fixed, stays open', self.bundling)

    def test_rules_caps_and_plan_items(self):
        self.need_bundling()
        self.assertIn('`[plan]` items are never bundled', self.bundling)
        self.assertIn('not in the G3 cap', self.bundling)
        item1 = line_starting(self.changes, '1. **When:**')
        self.assertIn('never bundled (gates.md "Bundling")', self.changes[self.changes.index(item1):])

    def test_rules_delegated_rework_g3_has_no_writer_call(self):
        item3 = self.g3_item(3)
        self.assertIn('no Korean copy and no G3 writer call', item3)
        self.assertIn('the E popup keeps its own report', item3)
        item4 = self.g3_item(4)
        self.assertIn('before the Korean copy and the writer call', item4)
        self.assertIn('`pre-gate.py` runs without `--report-text`', item4)
        writer = line_starting(self.gates, '- **Writer**')
        self.assertIn('None at a G3 that L1 answers `Rework: fix all open items`', writer)
        korean = line_starting(self.gates, '- **Korean copy.**')
        self.assertIn('Skipped with the writer call of that G3', korean)
        item4b = line_starting(self.accept, '4. **G3 report (chat):**')
        self.assertIn('no Korean copy and no writer call (gates.md "G3 under delegated approval")', item4b)
        self.assertIn('the reviewer check comes first', self.dev)
        self.assertIn('the Korean copy and the writer call are skipped (gates.md "G3 under delegated approval")', self.dev)

    def test_rules_delegation_off_bundles_nothing(self):
        self.need_bundling()
        self.assertIn('only while delegated approval is on', self.bundling)
        self.assertIn('after `delegate state=off how=person` nothing is', self.bundling)

    def test_changes_revise_leaves_bundled_items_open(self):
        self.assertIn('The bundled items of that round are not fixed and stay open for the revised task', self.changes)

    def test_rules_no_earlier_report_shown(self):
        self.assertIn('no earlier `report/G3.md` is printed', self.g3_item(4))

    def test_rules_findings_fail_sends_g3_to_person_with_writer(self):
        line = line_starting(self.gates, '- The `rec=` of a G3')
        for phrase in ('prints `findings: FAIL` after all', 'G3 goes to the person', 'runs the Korean copy',
                       'the writer', 'new `report/G3.md`', 'is not run again'):
            self.assertIn(phrase, line)


if __name__ == '__main__':
    unittest.main()
