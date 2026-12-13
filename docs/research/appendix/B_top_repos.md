# R2: How the most-starred Claude Code presets earned their stars
Date of data: 2026-12-13. Raw files and collection scripts: not published.

## 0. Method limits (read first)
- `gh api repos/O/R/stargazers` (with and without the star+json header) returns **HTTP 404 for every repo with stars** (also torvalds/linux); GraphQL `stargazers.edges` returns empty. The requested page-1/2/10/50/100/200/400 sampling was therefore impossible. Substitute: curve parsed from the star-history.com SVG . Its sample spacing is coarse (about 1-3 weeks early on), so "days to 1k" is an UPPER BOUND (first sample at or above 1k), not exact. First-point date is within about 1 day of the repo creation date for all 11.
- Search missed obra/superpowers (found via seed list); other large repos may also be missed by the 5 search queries. Star counts are taken at face value; I could not audit them for inflation.
- README feature flags (benchmark, comparison, FAQ...) were regex-scanned plus manual reading of the first screen, headings and install lines. Treat "no" as "not found", not proof of absence.

## 1. Candidates (stars, 2026-12-13) and decisions
Search (raw files not published), top hits kept/dropped:
| Repo | Stars | Decision |
|---|---|---|
| obra/superpowers | 337,067 | KEEP (#1; missed by search, found from seed list) |
| affaan-m/ECC (was everything-claude-code) | 322,133 | KEEP |
| multica-ai/andrej-karpathy-skills (single CLAUDE.md; sources say a copy of forrestchang's repo) | 240,809 | KEEP |
| DietrichGebert/ponytail | 211,235 | KEEP |
| stablyai/orca (agent fleet / IDE wrapper) | 178,760 | KEEP (orchestration layer, desktop app) |
| nextlevelbuilder/ui-ux-pro-max-skill | 163,163 | KEEP |
| farion1231/cc-switch | 160,869 | KEEP (config/provider manager for Claude Code) |
| Graphify-Labs/graphify | 160,427 | KEEP |
| github/spec-kit | 155,397 | DROP: multi-agent toolkit, Claude Code incidental (borderline) |
| garrytan/gstack | 143,833 | KEEP |
| Leonxlnx/taste-skill | 128,854 | KEEP (#10) |
| JuliusBrussee/caveman | 126,487 | KEEP as 11th (token-saving, closest to our topic) |
| addyosmani/agent-skills 124k, thedotmack/claude-mem 122,757, rtk-ai/rtk 89.7k, ruvnet/ruflo 84k (excluded by brief) | | below cut |
| morluto/rea 497,931, hermes-agent 271k, dify 163k, RuView 107k, system-prompts repos 145k/75k, anthropics/* | | DROP: not Claude Code presets / Anthropic / incidental. (rea at 498k stars is an unrelated reverse-engineering tool; the number looks anomalous, unverified.) |
Seeds not in top 10: gsd 64,043; BMAD 56,619; wshobson/agents 43,536; oh-my-claudecode 41,341; claude-code-router 38,585; davila7 templates 34,981; serena 32,174; task-master 28,619; SuperClaude 24,001; ccusage 19,863.
Distribution channels (stars only): ComposioHQ/awesome-claude-skills 81,559; hesreallyhim/awesome-claude-code 59,953.

## 2. Per-repo facts (all from `gh api repos/O/R`, `/releases`, `/readme`; curve from star-history SVG)
| Repo | Created | Last push | License | Topics | Releases (total) | Latest tag (date) | Median gap last 10 rel (days) | Forks |
|---|---|---|---|---|---|---|---|---|
| superpowers | 2025-10-09 | 2026-12-12 | MIT | 8 | 18 | v7.1.0 (12-12) | 13.7 | 30,092 |
| ECC | 2026-01-18 | 2026-12-10 | MIT | 8 | 19 | v2.2.3 (10-01) | 15.6 | 47,142 |
| karpathy-skills | 2026-01-27 | 2026-04-20 | none | 0 | 0 | none | n/a | 23,940 |
| ponytail | 2026-06-12 | 2026-12-13 | MIT | 10 | 31 | v5.4.0 (12-12) | 1.5 | 12,619 |
| orca | 2026-03-17 | 2026-12-13 | MIT | 20 | 1069 | v1.4.309 (12-13) | 0.41 | 11,533 |
| ui-ux-pro-max | 2025-11-30 | 2026-12-12 | MIT | 19 | 41 | v2.15.0 (08-13) | 1.1 | 17,140 |
| cc-switch | 2025-08-04 | 2026-12-13 | MIT | 19 | 109 | v4.0.53 (12-12) | 1.6 | 10,466 |
| graphify | 2026-04-03 | 2026-12-12 | Apache-2.0 | 20 | 273 | v0.9.129 (12-09) | 1.4 | 15,471 |
| gstack | 2026-03-11 | 2026-12-13 | MIT | 5 | 35 | v1.111.0.0 (12-12) | 1.0 | 21,360 |
| taste-skill | 2026-02-19 | 2026-12-13 | MIT | 11 | 9 | v2.5.1 (11-07) | 1.8 | 8,740 |
| caveman | 2026-04-04 | 2026-12-08 | Apache-2.0 | 10 | 63 | v5.1.0 (11-30) | 0.02 (bursts) | 7,395 |

Star curve (approximate, raw files not published): stars at ~day 30 / ~day 90, days to 1k (upper bound), shape:
| Repo | d30 | d90 | days to 1k (<=) | days to 10k (<=) | Shape |
|---|---|---|---|---|---|
| superpowers | 6.0k | 11.2k | 26 | 77 | slow climb (long tail to 337k) |
| ECC | 39k | 134k | 20 | 20 | spike |
| karpathy-skills | 5.8k | 13.7k | 20 | 76 | slow-medium climb |
| ponytail | 71.6k | 128k | 12 | 12 | spike (49k by day 14) |
| orca | 0.6k | 4.3k | 36 | 114 | slow climb |
| ui-ux-pro-max | 2.1k | 27.8k | 25 | 47 | climb then burst |
| cc-switch | 0.2k | 1.8k | 67 | 181 | slowest climb (months) |
| graphify | 30.7k | 67.8k | 18 | 18 | spike |
| gstack | 51k | 103k | 17 | 17 | spike |
| taste-skill | 2.6k | 17.6k | 20 | 72 | climb |
| caveman | 37.9k | 79.6k | 16 | 16 | spike |
Spikes (>=10k within 20 days of the first star): 5 of 11 (ECC, ponytail, graphify, gstack, caveman). Every one of the 11 is at or above 1k within 67 days; 10 of 11 within 36 days. I cannot say "<7 days to 1k" for any repo (resolution).

## 3. README facts
| Repo | Lines/words | Pitch (verbatim, top of README) | Quickstart cmds | Hero media |
|---|---|---|---|---|
| superpowers | ~170/1,965 | "Superpowers is a complete software development methodology for your coding agents, built on top of a set of composable skills and some initial instructions that make sure your agent uses them." (~30 w) | 1 (`/plugin install superpowers@claude-plugins-official`) | none (0 images) |
| ECC | 2224/14,483 | none single; GitHub description "The agent harness performance optimization system. Skills, instincts, ..." | 1 (`npx ecc-universal@2.2.3 setup`) | none (static images, security warning first) |
| karpathy-skills | 171/865 | "A single `CLAUDE.md` file to improve Claude Code behavior, derived from Andrej Karpathy's observations on LLM coding pitfalls." (19 w) | 2 (`/plugin marketplace add ...`, `/plugin install ...`) or 1 `curl -o CLAUDE.md` | none (0 images; quote of Karpathy + 4-row table) |
| ponytail | 250/2,345 | "He says nothing. He writes one line. It works." (9 w) | 2 (`/plugin marketplace add DietrichGebert/ponytail`, `/plugin install ponytail@ponytail`) | logo + badges; before/after section; no GIF found |
| orca | 340/1,855 | "Bots inside your agent IDE." (5 w) + "Open source. Bring your own everything..." | 1 (`brew install --cask stablyai/orca/orca`) or download | screenshots (58 imgs), no GIF flagged |
| ui-ux-pro-max | 855/5,046 | "An AI skill that provides design intelligence for building professional UI/UX across multiple platforms and frameworks." (16 w) | 2 (`/plugin marketplace add`, `/plugin install`) | media link(s) present (regex hit), screenshots |
| cc-switch | 615/9,584 | "Switch API providers in one click and manage MCP, Skills, and Prompts in one place — no more hand-editing JSON / TOML / YAML config files." (25 w) | 1 (`brew install --cask cc-switch`) | screenshots (54 imgs) |
| graphify | 637/5,662 | "Shared codebase context for agents and humans." (7 w) | 3 (`uv tool install graphifyy`, `graphify install`, `/graphify .`) | "See it in action" section (media regex hit) |
| gstack | 200/2,472 | "gstack: ship agent-written code you can trust." (7 w) | 1 chained (`git clone ... ~/.claude/skills/gstack && cd ... && ./setup`) | GIF (`docs/images/hero-loop.gif`, 64-s storyboard) |
| taste-skill | 260/2,024 | n/a in top lines (sponsors first); description "Agent skills that give coding agents taste: art direction..." | 1 (`npx skills add ... --skill "design-taste-frontend"`) | 45 images, no GIF flagged |
| caveman | 411/3,868 | "Caveman make your AI agent say less and read less. Code stay exact. Brain still big." (15 w) under H1 "why many token when few do trick" | 1 (`npx @caveman-ai/cli@latest`) | banner image + stat table; GIF/video flagged by regex |

Ordered top-level (##) headings, abbreviated: 
- superpowers: Table of Contents, How it works, Commercial Services, Installation, The Basic Workflow, When Something Goes Wrong, Community, What's Inside, Philosophy, Contributing, Updating, License.
- gstack: Measured, How it works, Install, Start with four skills, The rest of the sprint, Running parallel crews, Troubleshooting, Privacy, Docs, License.
- caveman: New product banner, Install, Six rocks one install, Proof, Say less, Read less: 42.9% cheaper sessions, Auto, Blocks, Smaller rocks, Commands, Cloud, In the wild, Privacy, Acknowledgments, License.
- karpathy-skills: The Problems, The Solution, Four Principles, Install, Using with Cursor, Key Insight, How to Know It's Working, Customization, Tradeoff Note, License.
- ponytail: Already built with, Numbers, Before/after, review rebuilt, audit rebuilt, New in 5.4, How it works, The prompt, Install, Commands, FAQ, Sponsors, License, Star History.
- graphify: See it in action, What it does, When to reach for, Benchmarks (0.497 recall@10, 0 LLM credits), Documentation, Prerequisites, Install, MCP, Report, ~40 languages, Commands, Limits ("Labeling and rendering limits"), Config, Team setup.
- ECC: Install with Claude Code, Install ECC, Advanced Install, Start Using, What's New, What's Inside, Key Concepts, Guides, Why Choose ECC, Platform Support, Token Optimization, Requirements, Security, Troubleshooting, Tests, Background.
- ui-ux-pro-max: What's New, Features, Basic vs Premium comparison, Installation, Prerequisites, Usage, Examples, Architecture & Contributing, Troubleshooting, Star History.
- cc-switch: Sponsor, Why, Screenshots, Download, Quick Start, Features, FAQ, Contributing, Star History.
- orca: Features, Supported Agents, Install, Community, Developing, Signed Builds. taste-skill: Install, How 2.5 works, The tools, Moved skills, Common Questions, Support, License.

Feature presence (yes = found; heuristic + manual):
| Repo | Benchmarks/numbers | Comparison vs alternatives | Arch diagram | Demo video/GIF | FAQ | Limitations section | Translations | Docs site | Examples dir | Marketplace manifest (.claude-plugin) |
|---|---|---|---|---|---|---|---|---|---|---|
| superpowers | no | no | no | no | no | partial ("When Something Goes Wrong") | kimi/opencode files only, 0 languages | no | no | yes |
| ECC | partial (token optimization) | no | yes (regex) | no | no | yes (heading hit) | zh-CN | ecc.tools | n/a | yes |
| karpathy-skills | no | no (own principles table) | no | no | no | yes ("Tradeoff Note") | zh | no | EXAMPLES.md | yes |
| ponytail | yes ("Numbers") | before/after only | no | no | yes | no | es ja ko zh-CN | ponytail.dev | n/a | yes |
| orca | no | no | no | no | no | no | 9 (zh ja ko es fr pt ru tr uk) | docs/ + orca.dev | yes | no (.claude dir) |
| ui-ux-pro-max | yes (flag) | yes (Basic vs Premium) | yes | yes (flag) | no | no | 12 | uupm.cc | yes ("Examples") | yes |
| cc-switch | partial | no | yes | no | yes | no | 7 | ccswitch.io, user manual | no | no |
| graphify | yes (recall@10) | yes (regex) | yes | yes (flag) | no | partial ("limits" heading) | ~31 | graphify.com | no | yes |
| gstack | yes (78.9% vs 42.2% bugs; 98.1% destructive cmds), plus "we delete what loses" | yes (vs plain read arm) | yes | yes (GIF) | no | partial | no | docs/ | no | yes |
| taste-skill | no | no | yes (regex) | no | yes ("Common Questions") | no | no | tasteskill.dev | yes | yes |
| caveman | yes (21% cheaper, 42.9% cheaper sessions) | yes (vs Codex/Claude Code) | no | flagged | no | no | no | docs.caveman.so | no | yes |

## 4. Launch evidence
HN (Algolia, raw files not published; name queries are noisy, only verified matches listed):
- caveman: "Caveman: Why use many token when few token do trick", 904 pts / 366 comments, Sun 2026-04-05 08:00 UTC, 1 day after repo creation. Curve: ~38k stars by day 30. Strong match.
- ponytail: 98 pts / 17 comments, Sun 2026-06-14 15:00 UTC, 2 days after creation; 49k stars by day 14. Only 98 pts, so HN is probably not the whole driver (inference).
- gstack: 15 pts / 15 comments, Thu 2026-03-12 18:00 UTC, 1 day after creation; ~51k by day 30. HN small; founder-audience driven (inference; no source found).
- graphify: only third-party Show HNs about ports (48, 46 pts); no own HN launch found.
- orca: "Show HN: Open Source 'Conductor + Ghostty'" 21 pts, 2026-03-27; slow curve, matches small launch.
- superpowers, ECC, karpathy-skills, ui-ux-pro-max, cc-switch, taste-skill: no matching HN launch found (karpathy 2-pt posts only; cc-switch 3 pts).
Web (2 searches total, secondary sources, unverified): ECC: author won an Anthropic x Forum Ventures hackathon, posted an X thread "The Shorthand Guide to Everything Claude Code" (reported 900k views), then open-sourced the config (techtimes, medium, dev.to). A critical piece says star count came from the X thread while Discussions stayed quiet. karpathy-skills: a community file riding Karpathy's name; no evidence Karpathy endorsed it; reported on GitHub Trending.

## 5. Cross-repo table
| Repo | Stars | Days to 1k (<=) | Pitch words | Quickstart cmds | Hero media | Benchmarks | Comparison | Releases/mo | Main launch channel |
|---|---|---|---|---|---|---|---|---|---|
| superpowers | 337k | 26 | ~30 | 1 | none | no | no | 1.3 | none found (organic/author reputation; inference) |
| ECC | 322k | 20 | n/a | 1 | none | partial | no | 1.6 | X thread after hackathon (secondary) |
| karpathy-skills | 241k | 20 | 19 | 2 | none | no | no | 0 | borrowed Karpathy name; GH Trending (secondary) |
| ponytail | 211k | 12 | 9 | 2 | logo, no GIF | yes | before/after | 5.2 | HN Sun, 98 pts |
| orca | 179k | 36 | 5 | 1 | screenshots | no | no | 118 | small Show HN |
| ui-ux-pro-max | 163k | 25 | 16 | 2 | screenshots/media | yes | yes (tiers) | 3.3 | none found |
| cc-switch | 161k | 67 | 25 | 1 | screenshots | partial | no | 6.7 | none found |
| graphify | 160k | 18 | 7 | 3 | demo section | yes | yes | 33 | none found |
| gstack | 144k | 17 | 7 | 1 | GIF | yes | yes | 3.9 | founder audience; HN 15 pts |
| taste-skill | 129k | 20 | ~10 | 1 | images | no | no | 0.9 | none found |
| caveman | 126k | 16 | 15 | 1 | banner + table | yes | yes | 7.6 | HN Sun, 904 pts |

## 6. Patterns (counts out of 11)
Common to most (verified unless noted):
1. Installable in 1-2 commands: 9 of 11 (1 command: superpowers, ECC, orca, cc-switch, gstack, taste, caveman = 7; 2: karpathy, ponytail, ui-ux = 3; graphify = 3). Contradiction: graphify (3 cmds) still reached 160k.
2. A `.claude-plugin` marketplace manifest in the repo root: 9 of 11 (all but orca, cc-switch).
3. Cross-agent files (AGENTS.md, .codex-plugin, .cursor etc.): at least 7 of 11 (superpowers, ECC, ponytail, graphify, gstack, caveman, taste; karpathy has CURSOR.md). Not just Claude-only.
4. Short, memorable pitch: median about 15 words; 8 of 11 are 19 words or fewer (ponytail 9, caveman 15, orca 5, gstack 7, graphify 7). Contradicts: cc-switch 25, superpowers ~30.
5. MIT or Apache-2.0: 10 of 11 (karpathy has no license).
6. Active shipping: 8 of 11 have median release gap <= 2 days; contradicts: superpowers 13.7, ECC 15.6, karpathy 0 releases (241k stars with zero releases and last push in April).
7. Hero GIF/video: only 1 of 11 confirmed (gstack); 2-3 more flagged by regex but unverified. Most (karpathy, superpowers, ECC) have none at all, so a hero GIF is not necessary.
8. Translations: 6 of 11 have 4+ languages (orca 9, ui-ux 12, cc-switch 7, graphify ~31, ponytail 4, ECC/karpathy 1). Top 2 (superpowers, ECC) have ~0-1. Not a growth requirement; plausible effect on later (post-100k) growth, inference.
9. Own docs/marketing site: 8 of 11 (all but superpowers, karpathy, gstack-docs-in-repo).
Distinguishing the fastest growers (10k within <=20 days: ECC, ponytail, graphify, gstack, caveman; 5 of 11):
10. Quantified claims in the README: 4 of 5 spikes (ponytail "Numbers", graphify recall@10, gstack measured %, caveman 21%/42.9%); only 1 of the 6 non-spikes (ui-ux). Partial for ECC. Strongest differentiator I found.
11. Comparison against a baseline: 3 of 5 spikes (gstack, caveman, graphify) vs 1 of 6 others (ui-ux).
12. Visible launch event within 3 days of creation: caveman (HN 904 pts), ponytail (HN 98 pts), gstack (HN 15 pts, plus founder audience), ECC (X thread). Contradicts: graphify (no launch event found), and 2-pt HN posts for karpathy.
13. Very high release cadence right after launch (releases <= 2 days apart): ponytail, graphify, gstack, caveman. Contradicts: ECC (15.6 days), superpowers.
14. Slow climbers (orca 114d, cc-switch 181d, superpowers 77d to 10k) are tools with an app/workflow depth; spikes are single-idea skills with a one-line hook (caveman, ponytail), except gstack/ECC which have author reputation (inference).
15. Honest caveats: karpathy has "Tradeoff Note", ECC a limitations heading, gstack states "we delete what loses" and that results are not re-measured; only ~3 of 11. Not a visible star driver; may be a trust signal (inference).
16. Awesome-list channels (hesreallyhim 60k, Composio 82k) exist but I did not verify any of the 11 was listed; no evidence on their effect.

## 7. Not verified
- Exact days to 1k/10k and the "<7 days" question (stargazer API blocked; curve is coarse).
- Hero media presence for ui-ux, graphify, caveman, orca (regex only; no rendering).
- Pitch for ECC and taste-skill (README top is sponsors/warnings).
- Star authenticity; the origin story for 6 repos; whether any repo was listed in an awesome list at launch; X/Reddit/Product Hunt data (not searched beyond 2 searches).
- Superpowers topics/forks and its exact created-to-launch channel; spec-kit exclusion is a judgment call.
