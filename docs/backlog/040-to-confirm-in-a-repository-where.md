# 040: To confirm

- Kind: next
- From: 261128-g3-commit-branch-return

To confirm: in a repository where `<task_dir>/` is not git-ignored, older task folders under it count as uncommitted changes in the cleanup's leftover check and keep the work branch with one line; the scope leaves out only this task's own folder → decide whether to leave out `<task_dir>/` as a whole
