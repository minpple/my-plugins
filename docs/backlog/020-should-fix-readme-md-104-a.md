# 020: SHOULD-FIX README.md:104 "A task run outside any project keeps no blueprint" (also…

- Kind: review
- From: 261126-popup-intake-cdguard

SHOULD-FIX README.md:104 "A task run outside any project keeps no blueprint" (also README-ko.md:104; docs/index.html:1004 and docs/index-ko.html:1004 add "in the data folder"), while the design says a task whose location is the data folder keeps none, and a plain folder outside git with no other named target now gets that folder as its location; the person left it out at the plan-finding popup and README text was a non-goal → if the person takes it up, align the sentence with the design wording in all four files
