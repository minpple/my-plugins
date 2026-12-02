# 031: `monitor-up.py start` reuses any healthy monitor server of ours with no code-version…

- Kind: next
- From: direct-261127-maintenance-split

`monitor-up.py start` reuses any healthy monitor server of ours with no code-version check, so after a my-agent update an old server can serve old report JSON to the new page; diagnose with `ps -o lstart= -p <pid>` and restart the server
