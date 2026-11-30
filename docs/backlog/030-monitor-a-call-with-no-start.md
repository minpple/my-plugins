# 030: Monitor

- Kind: next
- From: direct-261127-maintenance-split

Monitor: a `call:` with no `start:` (an agent that was denied or failed to start) stays "running" (`events.py` keeps it live), and an empty partial's `result=-` shows as `-` in the result column
