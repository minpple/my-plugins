"""The Review rerun narrows to the changed parts: design standard, reviewer rules, L1 call lines."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins" / "my-agent"
GATES = ROOT / "docs" / "specs" / "my-agent" / "gates-g3.md"
REVIEWER = PLUGIN / "l2-design-judge" / "agents" / "reviewer.md"
ACCEPT = PLUGIN / "l1-orchestration" / "phases" / "accept.md"


def flat(path):
    return re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))


def section(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


class ReviewRerunScopeTest(unittest.TestCase):
    def design_scope(self):
        return section(flat(GATES), "**Verify and Review scope**", "**Commit after G3**")

    def reviewer(self):
        return flat(REVIEWER)

    def accept_4b(self):
        text = flat(ACCEPT)
        return text[text.index("## 4B Review"):]

    def test_design_states_review_rerun_standard(self):
        s = self.design_scope()
        for phrase in (
            "**Review reruns:**",
            "with a previous Review of the current revision, the reviewer looks for new findings only in the parts changed since it",
            "checks each of its BLOCKER and SHOULD-FIX findings again",
            "listing one still present and dropping one that is gone",
            "The first Review, and a rerun that cannot tell what changed, judge the whole deliverable",
        ):
            self.assertIn(phrase, s)

    def test_design_keeps_verifier_rerun_sentence(self):
        self.assertIn(
            "- **Reruns:** the verifier judges again the failed criteria and those on the `Re-judge:` line, on new evidence, and carries the other PASS lines.",
            self.design_scope())

    def test_reviewer_rerun_changed_parts_only(self):
        r = self.reviewer()
        for phrase in (
            "look for new findings only in the changed parts",
            "the files L1 fixed when its call says `Review-only rerun`",
            "the map rows whose `Since previous` is `changed`",
            "raise a new finding only for a break the change causes, such as a caller of changed code",
        ):
            self.assertIn(phrase, r)

    def test_reviewer_rechecks_open_findings_anywhere(self):
        r = self.reviewer()
        for phrase in (
            "check every BLOCKER and SHOULD-FIX line of the previous `review.md` again wherever it is",
            "List one that is still present again; drop one that is gone",
            "lines `## Applied after review` lists",
        ):
            self.assertIn(phrase, r)

    def test_reviewer_carries_unchanged_nitpick(self):
        self.assertIn(
            "a NITPICK of the previous `review.md` in a part that did not change is listed as `(carried)` without a new look",
            self.reviewer())

    def test_reviewer_first_review_and_format_kept(self):
        r = self.reviewer()
        self.assertIn(
            "With no previous `review.md` (the first Review call of the task), list every finding seen in the reviewed files.", r)
        for line in (
            "- BLOCKER <path>:<line> <problem> → <how to fix> [criterion <n>]",
            "- NITPICK <path>:<line> <problem> (new)",
            "| 1 | <n> | <n> | <n> |",
        ):
            self.assertIn(line, r)

    def test_accept_passes_map_on_path_a(self):
        a = self.accept_4b()
        item2 = section(a, "2. Hand it to `my-agent:reviewer`", "3. With 1 BLOCKER")
        self.assertIn("narrows to the changed parts", item2)
        self.assertIn("gates-g3.md", item2)
        self.assertIn("Verify and Review scope", item2)
        self.assertIn("`changed-files.md` path", item2)

    def test_accept_passes_fixed_files_on_review_only_rerun(self):
        a = self.accept_4b()
        item3 = section(a, "3. With 1 BLOCKER", "4. **G3 report")
        self.assertGreaterEqual(item3.count("`Review-only rerun`"), 2)
        self.assertIn("the list of files L1 fixed", item3)

    def test_reviewer_whole_without_previous_review(self):
        self.assertIn("there is no previous `review.md`", self.reviewer())
        self.assertIn("Judge the whole deliverable, as on the first Review", self.reviewer())

    def test_reviewer_whole_on_map_without_previous_column(self):
        r = self.reviewer()
        self.assertIn("there is no map or its `Previous:` line is `none`", r)
        self.assertIn("the first Review of a new revision gets such a map", r)

    def test_stale_review_copy_judges_whole(self):
        self.assertIn("`review not read`", self.accept_4b())
        self.assertIn("`Changed parts: unknown`", self.accept_4b())
        self.assertIn("L1's call says `Changed parts: unknown`", self.reviewer())

    def test_reviewer_same_file_not_searched(self):
        r = self.reviewer()
        self.assertIn("A `same` file is not searched for new findings", r)

    def test_reviewer_reverted_counts_as_changed(self):
        self.assertIn("a `reverted` row is one", self.reviewer())

    def test_reviewer_drops_finding_in_deleted_file(self):
        self.assertIn("and one whose file was deleted since", self.reviewer())

    def test_reviewer_whole_on_empty_fixed_list(self):
        self.assertIn(
            "on a Review-only rerun the list of files L1 fixed is empty or missing", self.reviewer())


if __name__ == "__main__":
    unittest.main()
