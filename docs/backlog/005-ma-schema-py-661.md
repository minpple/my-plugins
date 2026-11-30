# 005: plugins/my-agent/l4-tools-guards/lib/ma_schema.py:661 `review_state` open items carry…

- Kind: review
- From: 261120-g3-findings-auto

NITPICK plugins/my-agent/l4-tools-guards/lib/ma_schema.py:661 `review_state` open items carry a `mark` field that `findings.py` ignores; harmless because `report.py` uses the same tuple shape
