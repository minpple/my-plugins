# The Korean-copy step writes `report-ko.json` that nothing displays

- Kind: next
- From: 261204-remove-web-monitor

Before every gate of a Korean request, L1 (at G1-A) and the writer (`plugins/my-agent/l3-workers/agents/writer.md`) still write `report-ko.json` (`plugins/my-agent/l1-orchestration/gates.md`, "Gate reports", Korean copy). Its only reader was the monitor's Report tab, which is removed. Decide whether to drop the Korean-copy step together with `report-ko.py` and `report-ko.json`, or to give the copy a reader.
