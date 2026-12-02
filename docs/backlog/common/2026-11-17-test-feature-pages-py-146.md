# 001: tests/test_feature_pages.py:146 The regex that finds the card is tied to the card…

- Kind: review
- From: 261117-notepads-learnings-handoff

NITPICK tests/test_feature_pages.py:146 The regex that finds the card is tied to the card layout, so a layout change in the page gives a "no card" message that hides the cause → look for `coder-notes.md` inside one card block, or cut the card out with the file's existing helper
