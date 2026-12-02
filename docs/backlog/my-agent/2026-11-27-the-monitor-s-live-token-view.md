# 033: The monitor's live token view (`monitor/monitor/transcript.py`) follows one transcript…

- Kind: next
- From: direct-261127-maintenance-split

The monitor's live token view (`monitor/monitor/transcript.py`) follows one transcript per session (`ma_usage.find_transcript`), so a session whose working folder changed shows only part of its usage there, while `run-log.py` and the usage snapshot read every project folder's transcript
