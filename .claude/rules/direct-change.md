---
paths:
  - "plugins/my-agent/**"
  - "docs/specs/**"
---

# Changing my-agent without a my-agent task

The order for a change to how my-agent behaves that is made in a normal session. Each step names the `CLAUDE.md` section that holds the rule; this file adds only the order.

1. Show the plan and wait for the person's go-ahead: the files to change and each choice with its reason.
2. Read the design file for the topic (`docs/specs/my-agent/README.md` lists them) and change it first ("Conventions": my-agent behaves only as designed).
3. Write the test and see it fail for the expected reason ("Conventions": the three test lines).
4. Change the rule files, agent definitions, hooks or scripts. Measure every file that has a size limit before and after the edit ("Conventions": the size line).
5. Run the generators the change needs ("After a change": "Generated files and pairs").
6. Run the suites the change needs ("After a change": "Which tests a change needs"), and report each with its result line.
7. Write a decision record or a backlog item when the change has one to keep, with the ID `direct-<yymmdd>-<slug>` ("Records").
8. Stop before the version, the commit, the tag and the push: propose the version and ask ("Versioning").
