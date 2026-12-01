# 035: `ma_bash.py` (docstring lines 4, 798, 822 and 1578) still says only scope-guard calls…

- Kind: next
- From: direct-261127-maintenance-split

`ma_bash.py` (docstring lines 4, 798, 822 and 1578) still says only scope-guard calls `interpreter_writes`, but `verdict-fresh-check.py` and `ma_g3.py` call it for the record denies (the design, `docs/specs/my-agent/gates-guards.md`, says so) → align the docstrings with the code
