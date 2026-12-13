# R1: ruvnet/ruflo vs mksglu/context-mode (read 2026-12-13)
Raw files (READMEs, release lists, star series, user guide): not published.

## 1. Repo stats (`gh api repos/O/R`)
| | ruflo | context-mode |
|---|---|---|
| stars/forks/open issues | 84,215 / 9,900 / 623 | 38,419 / 2,750 / 26 |
| created | 2025-06-02 | 2026-02-23 |
| last push | 2026-12-13 | 2026-12-13 |
| license | MIT | NOASSERTION in API; LICENSE = Elastic License 2.0 (source-available, README License section) |
| latest release | v3.87.0, 2026-12-11 | v2.2.17, 2026-12-12 |
| releases (`gh api repos/O/R/releases --paginate`) | 1,779 (incl. junk tags like session-session-2025...); Jul-25 70, Aug-25 1096, Sep 284, then ~20-70/month in 2026 | 259; Feb 5, Mar 77, Apr 47, May 54, Jun 12, Oct 16, Nov 35, Dec 13 |
| homepage | cognitum.one/ruPro (commercial upsell) | contextmode.ai |
Topics ruflo: agent-orchestration, claude-code, mcp, swarm, hnsw... Topics context-mode: claude-code, claude-code-plugins, claude-code-hooks, mcp, skills, codex, cursor-plugin...
Ruflo was renamed from claude-flow (search result, single source: rename at v3.5, 2026-02-27; unverified).

## 2. Star growth
- Stargazers REST endpoint returns 404 for every repo with this gh token (even cli/cli) and GraphQL stargazers edges are empty. Sampling pages as instructed was IMPOSSIBLE. 
- context-mode: the repo publishes its own daily cumulative series (embedded in https://contextmode.ai/open-source/stats; raw files not published; 292 days; README says it comes from GraphQL starredAt). First day 2026-02-23 (5). Reached: 100 on 2026-02-25, 1k on 2026-03-01, 5k 2026-03-18, 10k 2026-04-26, 20k 2026-08-28, 30k 2026-10-16. Daily series: 02-24 10, 02-25 199, 02-26 215, 02-27 219, 02-28 396, 03-01 1286, 03-02 1907. Biggest single-day gains: +1018 (2026-12-12), +944 (10-13), +890 (03-01), +885 (10-14), +699 (10-15), +698 (03-13). 1k stars took 6 days.
- ruflo: UNKNOWN. No timestamps obtainable. (Only 3 stars-adjacent sources: none give milestones.)

## 3. README structure
ruflo (534 lines, 4,081 words; raw files not published): centered hero = animated neon GIF + ruPro workspace banner + 2 CTA buttons to cognitum.one (commercial), pitch "**An agent meta-harness for Claude Code and Codex.**", 4 for-the-badge badges (npm, MIT, stars, follow @rUv) + 6 SVG badges (first-commit, 120.95M npm downloads, Claude plugin, directory, Codex, ChatGPT), ruOS Desktop ad. Headings: Run your first task / CLI Install / MCP Server / Mission Control (Install and open the console, Create a mission) / Phone connector / Choose your next capability (Core, Memory, Intelligence, Code Quality, Security, Architecture, DevOps, Extensibility, Domain) / How Ruflo works (reuse, federation) / Explore the ecosystem / Documentation / Support / License. Has "With vs Without Ruflo" table, architecture overview, benchmark links. No FAQ, no limitations section, no demo video (SVG/GIF only).
Quickstart: 1 command: `npx ruflo@latest init`, then open Claude Code and prompt "Use a ruflo swarm to review this repo...". Alt: `claude mcp add claude-flow -- npx ruflo@latest mcp start`.
context-mode (700 lines, 6,743 words): title, bold pitch "**A free, local plugin for 11 coding agents. It keeps tool output out of your agent's context window and keeps all usage data on your machine. The plugin is free forever.**", 3 badges (npm downloads, stars, Discord), "38K stars - 1.1M npm downloads" line, hero image with 99.4% claim. Headings: Why / Adoption: stars and npm downloads (star chart, HN, Trending) / Install (per-agent collapsible, each with update/check/remove) / Try it (4 prompts with measured numbers, See the saving) / Use cases / Benchmarks (Longer sessions, Speed) / How it works / Tools / Security and privacy (table of every network call) / Context Mode Gateway (paid hosted upsell) / License / Community. No FAQ, no demo video. Limitations partly (security notes: ctx_execute runs on host).
Quickstart Claude Code: 2 commands: `claude plugin marketplace add mksglu/context-mode` ; `claude plugin install context-mode@context-mode`. Needs Node >= 24.15.0.

## 4. Token/cost claims (verbatim) and reproducibility
context-mode:
- "Small replies. On the 36 bench rows with 10 KB or more of raw output, the plugin's median reply is 99.4% smaller than the raw output." Table: Sandbox 99.5%, Retrieval 77.2%, Batch 93.1%, Externalize 98.3%, Hook redirect 99.8%, Session total 98.8%. Bench 2.0.0-next.23, macOS arm64, 2026-11-01. Metric is BYTES of tool output, not billed tokens; token figure is an estimate "at 4 B per token" ("281,261 B raw to 3,266 B in context, about 70K to 817 tokens").
- Longer sessions: 442,893 B transcript vs 2,019 B ctx_resume block; 666,796 B log -> 3,380 B in context.
- Try-it examples: 96.5%, 99.96%, 99.7%, 95.7% saved (model claude-haiku-5-5).
- Original HN title: "MCP server that reduces Claude Code context consumption by 98%"; Show HN "315 KB of MCP output becomes 5.4 KB".
- Reproducible: YES. `cd bench && node run.mjs` (offline, plain Node), https://github.com/mksglu/context-mode/blob/main/bench/README.md, results https://github.com/mksglu/context-mode/blob/main/bench/results/2026-11-01-darwin-arm64.md, evidence bench/evidence/try-it-2026-11-02/. Caveat: measures bytes, not task success/quality or billed cost; HN commenter said savings apply to built-in tools/CLI wrappers, not third-party MCP responses (from web search summary of HN thread, unverified by me).
ruflo (README has NO token-saving headline; claims are in docs/USERGUIDE.md, raw files not published):
- "compress tokens to reduce API costs by 30-50%" (line 294); table "Token Optimizer ... Reduces token usage 30-50%"; "ReasoningBank retrieval -32%, Agent Booster edits -15%, Cache (95% hit rate) -10%, Optimal batch size -20%, Combined 30-50%, Stacks multiplicatively" (lines ~378-388).
- "API Cost Reduction | 75% lower costs by using right-sized models" (3-tier routing, line 1018); "extend your Claude Code usage by 250%" (line 321); "cost-based ... 85%+ savings" (line 2276); README: "Intelligent routing (89% accuracy)".
- Only measured, reproducible item found: docs/benchmarks/context-delegation.md: "Coordinator payload reduction About 97.6%" (9.31 MB -> 0.23 MB), explicitly "makes no claim about live model accuracy, billed savings, token counts or inference latency"; uses oracle worker; raw results v3/@claude-flow/cli/benchmarks/context-delegation/results.json. Total boundary bytes actually rose 3.8%.
- SOTA gist (cold start 3.93 ms, "1.3x-1953x" vs LangGraph/AutoGen/CrewAI) measures framework overhead with stub LLM, not token savings. README vector memory bench: "~1.9x faster at N=20k" with scripts/benchmark-intelligence.mjs.
- No published methodology/raw data for the 30-50% / 75% / 250% figures that I could find (searched README + USERGUIDE only).

## 5. Docs / examples / plugin manifests / install
ruflo: docs/ folder (USERGUIDE.md 7.8k lines, compare.md, many), GitHub Pages site https://ruvnet.github.io/ruflo (has_pages true), `.claude-plugin/marketplace.json` (name "ruflo", 49 plugins) and plugin.json, plugins/ (48 native Claude Code plugins), listed in Claude plugin directory. Install: `npx ruflo@latest init`, `curl -fsSL https://cdn.jsdelivr.net/gh/ruvnet/ruflo@main/scripts/install.sh | bash`, `npm i -g ruflo@latest`, `claude mcp add claude-flow -- npx ruflo@latest mcp start`, `/plugin install ruflo-federation@ruflo`.
context-mode: docs at https://contextmode.ai/docs/engine/*, `.claude-plugin/{marketplace.json,plugin.json}` (v2.2.17; mcpServers context-mode via `node ${CLAUDE_PLUGIN_ROOT}/start.mjs`; skills ./skills/), hooks/, bench/, plugins/ (per-agent). Install: Claude plugin marketplace (above) or `npm i -g context-mode`.

## 6. Launch channels
context-mode (verified): HN "Show HN: Context Mode - 315 KB of MCP output becomes 5.4 KB in Claude Code" 2026-02-25, 84 pts / 23 comments (https://news.ycombinator.com/ ; algolia query). HN "MCP server that reduces Claude Code context consumption by 98%" (blog mksg.lu/blog/context-mode) 2026-02-28, 570 pts, 107 comments, item 47193064 (README + algolia items API). Star series: +199 on 02-25 (Show HN day), +396 on 02-28, +1286 on 03-01, +1907 on 03-02 => 1k stars on 2026-03-01 coincides with the 570-pt front-page post. Later spikes 2026-10-12..15 (+588, +944, +885, +699) and 12-12 (+1018): cause UNKNOWN (README mentions GitHub Trending, 14 days 2026-04-24..2026-10-17, via uibm/trending-watcher). Reddit/X/Product Hunt: not found (WebSearch only; unknown). awesome-claude-code issue #829 requested listing.
ruflo/claude-flow: HN has only tiny posts (2025-07-10 "Claude Flow multi agent coding swarm" 3 pts; 2025-07-22 v2.0.0 Alpha 1 pt; 2026-07-25 3 pts). No HN-driven spike. Launch channel for the first 1k stars: UNKNOWN (stargazer timestamps unavailable; no Reddit/X evidence found; founder's own X/LinkedIn promotion is plausible but unverified). Dev.to posts exist (stevengonsalvez, arshkharbanda2010).

## 7. Documented setup for a headless benchmark (`claude -p`)
context-mode: `claude plugin marketplace add mksglu/context-mode` + `claude plugin install context-mode@context-mode`. Adds: MCP server (ctx_execute, ctx_search, ctx_index, ctx_batch, ctx_stats, ctx_resume ...), hooks (PreToolUse redirect of big Read/curl/WebFetch, session/compaction hooks), skills (e.g. /ctx-stats). Writes to `~/.claude/plugins` (plugin cache, settings) and `~/.context-mode/<project>/context.db`. No account/API key; "zero telemetry"; network only for URL fetches and doctor/upgrade. Needs Node >= 24.15.0. Uninstall: `claude plugin marketplace remove context-mode` and `claude plugin uninstall`, `ctx_purge`, delete ~/.context-mode. Throwaway HOME: feasible (all state under HOME); risk: plugin install clones from GitHub (needs network + git), headless hook trust behavior not verified by me; ELv2 license.
ruflo: `npx ruflo@latest init` in the project folder. Adds (README): agents, hooks, memory, MCP server into the project (.claude/, CLAUDE.md, .mcp.json etc; exact file list not verified), `claude mcp add claude-flow -- npx ruflo@latest mcp start` writes to ~/.claude.json. Optional: plugin marketplace (`/plugin`), curl|bash installer (writes outside project; not inspected). No API key needed for init; multi-provider features need keys. Reduce tool schema bloat via `CLAUDE_FLOW_MCP_TOOLS=memory` or `--tools`. Uninstall: no documented command found; remove project files and `claude mcp remove claude-flow`. Throwaway HOME: feasible with npx (downloads from npm, large dependency tree, background workers/daemon may start; not verified). Note package name still `claude-flow` in places. Heavy and expands CLAUDE.md/agents, so it is a framework, not a token-saver.

## Could not verify
Ruflo star milestones/launch; Reddit/X/Product Hunt for both; ruflo init exact file writes and uninstall; headless-mode behavior of either; rename date (single secondary source).
