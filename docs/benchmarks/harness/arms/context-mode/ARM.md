# Arm: context-mode (competitor) - DRAFT, NOT EXECUTED

Pinned version: v2.2.17 (latest release when the research was done, 2026-12-12). Requires Node >= 24.15.0.

Documented setup (from the project's own instructions):
1. `claude plugin marketplace add mksglu/context-mode`
2. `claude plugin install context-mode@context-mode`

What it adds: an MCP server (ctx_execute, ctx_search, ctx_index, ctx_batch, ctx_stats, ctx_resume), hooks that redirect
large reads and fetches, and skills. It writes to the user plugin cache and to a per-project database under the home folder.

Open points before this arm can run (need a separate go-ahead):
- The default install scope is the user. The benchmark uses `--setting-sources project`, so `setup.sh` passes
  `--scope project`; whether that flag is accepted and whether the plugin's MCP server then loads in headless mode is
  unverified.
- The plugin clones from the network and writes outside the work dir; check which files change and restore them afterwards.
- Licence: ELv2. Read it before publishing numbers.
- Use the arm's own MCP config if the plugin does not register its server; record that in `env.json`.

Teardown: `claude plugin uninstall`, `claude plugin marketplace remove context-mode`, and delete its state folder.
Stop rule: the runner stops this arm once its runs reach 300,000 "new" tokens.
