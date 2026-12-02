# 046: Live-session check of `popup-log.py` on the first task after the 0.38.5 release

- Kind: next
- From: 261130-l1-call-reduction

Live-session check of `popup-log.py` on the first task after the 0.38.5 release: that the hook fires for `AskUserQuestion`, that its `PostToolUse` `additionalContext` reaches L1 (without it every approval takes the fallback Read of the last `answer` line), the form of a typed Other answer and a multi-select answer in `tool_response.answers`, and whether `PostToolUse` fires on a cancelled popup or a prose reply; the replay used transcript entries, not live hook inputs
