# 024: `changed-files.py` does not read `Scope change:` lines of `plan.md`, so a file that…

- Kind: next
- From: direct-261127-maintenance-split

`changed-files.py` does not read `Scope change:` lines of `plan.md`, so a file that only such a line adds to a unit maps as `unmapped` and forces `Re-judge: all` (safe, but every criterion is judged again) → map those files to their unit
