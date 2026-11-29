# Rules

The design of my-agent and the policies of this repository, one topic per file.

- `design/`: how my-agent is designed to work. A change to my-agent's behavior changes the design file first, then the runtime rule files (`plugins/my-agent/skills/`, `l1-orchestration/`, the agent definitions, the hooks).
- `policy/`: principles for working in this repository that `CLAUDE.md` does not already state as a procedure.

Not here:

- Commands, generators, versioning and conventions: `CLAUDE.md`.
- What each task delivered, the decisions later tasks must keep, and the open work: `docs/blueprint/`.
- How to install and use the plugins: `README.md`.

The word "rule file" elsewhere in this repository means a runtime rule file of the plugin, not a file in this folder.
