# Check record: 261025-judge
Fingerprint: head=4f2b9c0d7e1a3b5c6d8e9f0a1b2c3d4e5f6a7b8c files=2d63098a6b13 paths=1
Taken: 2026-11-20 11:00:00
Result: 1 run, 0 failed, 0 not run, 1 skipped

- 01 `python3 -m unittest discover -s tests -p check_calc.py` (explore, u1) → skipped: covered by 02 `python3 -m unittest discover -s tests -p 'check_*.py'`
- 02 `python3 -m unittest discover -s tests -p 'check_*.py'` (explore, u1) → exit 0 | Ran 4 tests in 0.001s, OK | 1 s | checks/02.log

## Fingerprint paths

- calc.py 6e60fa9ebd23
