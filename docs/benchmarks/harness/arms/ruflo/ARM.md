# Arm: ruflo (competitor) - DRAFT, NOT EXECUTED

Pinned version: 3.87.0 (latest release when the research was done, 2026-12-11). The package was formerly named claude-flow.

Documented setup: run `npx ruflo@<version> init` in the project folder. It adds agents, hooks, memory and an MCP server
definition to the project (`.claude/`, an instructions file, `.mcp.json`; the exact file list is unverified).

Open points before this arm can run (need a separate go-ahead):
- `npx` downloads a large dependency tree from the network and may start background workers; check for stray processes
  after every run.
- The documented `claude mcp add ...` variant writes to the user config; do not use it. If the project `.mcp.json` is
  produced, pass it to the run as the arm's own MCP config and record that in `env.json`.
- No uninstall command is documented; the work dir is deleted after the run.
- It is a framework that expands the instructions file and the agent list, so a loss on "new" tokens is plausible and
  will be reported as such.

Stop rule: the runner stops this arm once its runs reach 300,000 "new" tokens.
