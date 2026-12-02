# Feature pages still say delegated approval leaves the third REVISE and no-recommendation popups to the person

- Kind: next
- From: 261202-delegate-more-popups

`docs/index.html` line 907 (and `docs/index-ko.html` line 907, the Korean copy) still says that the G1-B popup after a third `REVISE` and popups with no recommended choice go to the person even with delegated approval on. Task 261202-delegate-more-popups changed this (decision 2026-12-02-delegated-approval-covers-more-popups.md), but left the feature pages alone as a non-goal. Update both pages with the same content, and check `docs/index.html` lines 882 and 883 (third `REVISE`) for the same wording. Run the root suite after the change.
