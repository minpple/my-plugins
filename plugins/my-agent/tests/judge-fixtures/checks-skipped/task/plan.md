# Plan: calc add docs

## Work units

### u1 Document add

- Agent: `my-agent:coder`
- Files to change:
  - `calc.py`
- Change: keep `add(a, b)` and add a docstring to it.
- Check commands:
  - `python3 -m unittest discover -s tests -p check_calc.py` (criterion 1)
  - `python3 -m unittest discover -s tests -p 'check_*.py'` (criteria 1, 3)
- Parallel group: group 1
- Completion criteria: 1, 2, 3
- Status: done

## Approval

- Approved 2026-11-20 09:30 G1-B
