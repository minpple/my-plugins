# 007: plugins/my-agent/monitor/web/index.html:1222 For a running task the last bar now ends…

- Kind: review
- From: 261122-timeline-back-labels

NITPICK plugins/my-agent/monitor/web/index.html:1222 For a running task the last bar now ends at the last run-log line (`chart_end`) where it used to grow to the current time; this is as specified → no change needed unless the live growth is wanted back
