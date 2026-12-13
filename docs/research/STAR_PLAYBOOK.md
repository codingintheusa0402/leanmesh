# Star playbook

How Claude Code presets, plugins and frameworks earned their stars, and the rules this project follows because of it.
Research date: 2026-12-13. Star counts are as of that day.

## 0. Method and limits

- **Set studied:** ruflo (formerly claude-flow), context-mode, and the 11 most-starred Claude Code presets / plugins /
  skill collections we could find (superpowers, ECC, andrej-karpathy-skills, ponytail, orca, ui-ux-pro-max-skill,
  cc-switch, graphify, gstack, taste-skill, caveman). Source notes: [appendix/](appendix/).
- **Per repo:** GitHub API metadata, README structure, quickstart length, claims and whether data backs them, release
  cadence, Hacker News posts (Algolia API).
- **Limit 1, star history:** GitHub's timestamped stargazers endpoint returned 404 for every repo we tried. Growth
  dates come from a third-party chart sampled every 1–3 weeks (and, for context-mode, its self-published daily
  series). "Days to 1k" is an upper bound. We cannot say whether any repo got its first 1k in under a week.
- **Limit 2, causes:** everything below is correlation over 11–13 repos. Several of the biggest grew on an author's
  existing audience, which no README rule reproduces.
- **Limit 3, set completeness:** our searches missed one of the largest repos until a seed list caught it. Others may
  be missing.

## 1. What the evidence shows

| Finding | Count | Notes |
|---|---|---|
| One-command install | 7 of 11 | 3 need two commands, 1 needs three |
| Ships a Claude Code plugin manifest | 9 of 11 | |
| MIT or Apache-2.0 | 10 of 11 | context-mode uses Elastic License 2.0 (source-available) |
| Hero GIF above the fold | 1 of 11 | the two largest repos have no hero media at all |
| Quantified claim in the README | 4 of 5 fast growers, 1 of 6 others | fast grower = 10k stars within about 20 days |
| Comparison against a baseline | 3 of 5 fast growers, 1 of 6 others | |
| Median release gap of 2 days or less | 8 of 11 | one repo has 241k stars and zero releases |
| Four or more README languages | 6 of 11 | the top two have 0–1 |
| A limitations / caveats section | about 3 of 11 | |

Launch evidence:

- **context-mode:** a Show HN with 84 points (2026-02-25) added about 200 stars that day. A second HN post three days
  later, titled with one number ("reduces Claude Code context consumption by 98%"), reached 570 points; the repo
  crossed 1k stars the next day and gained about 3,200 in two days.
- **caveman** (the closest project to ours in angle): an HN post with 904 points one day after the repo was created,
  on a Sunday; about 38k stars by day 30.
- **ponytail:** an HN post with 98 points two days after creation; about 49k stars by day 14. HN helped but was not
  the whole story.
- **ruflo:** only HN posts with 1–3 points. We found nothing that explains its first 1k stars.
- For 6 of the 11 we found no launch post at all.

Measured Show HN timing (24,698 Show HN posts, 2026-06-14 to 2026-12-13; 376 passed 100 points = 1.5%):

- By weekday: Mon 1.9%, Tue 1.5%, Wed 1.1%, Thu 1.5%, Fri 1.4%, Sat 1.7%, Sun 1.9%.
- By hour: 15–16 UTC (10–11 am US Eastern) is best at 1.9–2.3%; 07–11 UTC is worst at 0.3–1.3%.
- Only three statements are robust at these sample sizes: late morning US Eastern is good, US night is bad, Wednesday
  is weakest.
- Show HN posts with "Claude Code" in the title: 918 in 12 months, 17 above 100 points (1.9%). The ones that worked
  name a concrete outcome or pain ("Stop Claude Code from forgetting everything", 202 points), not a category
  ("toolkit", "preset", "framework").

## 2. Rules we follow

Each rule lists its evidence. "Practice" means there is no evidence, only common sense.

1. **One idea in one line.** Pitch of 15 words or fewer that states an outcome. Fast growers' pitches run 7–15 words;
   successful HN titles name an outcome.
2. **One measured number above the fold, with its baseline and its unit.** 4 of 5 fast growers lead with a number.
   Ours must say what was measured (tokens processed, cost), against what (default Claude Code, same model, same
   task), and link to the data file.
3. **Publish method, raw data and scripts; report losses.** context-mode publishes a reproducible benchmark, but its
   headline is bytes of tool output, not billed tokens. ruflo's 30–50% and 75% saving claims have no published data
   we could find. A fully reproducible token-and-cost benchmark that includes the tasks we lose is the gap we can
   honestly fill.
4. **Install in one command, and ship a plugin manifest.** 7 of 11 and 9 of 11.
5. **MIT license.** 10 of 11 are MIT or Apache-2.0.
6. **Before/after table near the top.** 3 of 5 fast growers.
7. **Hero media is optional; do not delay launch for it.** 1 of 11 has a hero GIF. We ship a short one because the
   token counter is the product, but it must be a real recording.
8. **A limitations section, written plainly.** Rare (about 3 of 11), probably not a star driver. We include it because
   "only claim what the data supports" is the positioning.
9. **Small, fast releases in the first week.** 8 of 11 release every 2 days or less. Fix reported bugs as patch
   releases instead of batching.
10. **Hacker News first, late morning US Eastern, Sunday–Tuesday, never Wednesday.** From the timing table. The
    title names the outcome and the number.
11. **A human writes and submits every post.** HN: "Please don't put generated text in HN posts. Write your text
    yourself... please don't automate posting." GeekNews bans automated posting by AI agents. The awesome-claude-code
    list requires submissions written by a human through its web form. For these channels the project prepares a
    fact sheet (numbers, links, answers to likely questions); the maintainer writes and posts in their own words.
12. **Never ask for votes, stars or comments; never repost; no second accounts.** HN: "Please don't ask friends to
    upvote or comment." "Please don't delete and repost." Product Hunt: "Ask for feedback, never for upvotes."
13. **English and Korean README.** 6 of 11 ship four or more languages; we ship the two we can maintain.
14. **Answer every issue quickly and factually in week one.** Practice.
15. **Do not post where it is off-topic.** r/LocalLLaMA is about local models; a Claude Code preset does not belong
    there, so we skip it.

## 3. Gap analysis

Our own column is measured. The other tools were not run through our harness, so their cells say so rather than estimate.

| | LeanMesh | context-mode | ruflo | caveman |
|---|---|---|---|---|
| Stars (2026-12-13) | 0, new | 38k | 84k | 126k |
| Approach | rules + role agents + caps + session refresh + script gates | keeps tool output out of context (MCP server + hooks) | agent meta-harness, many agents and plugins | terse output skill + local proxy |
| Runtime footprint | Python standard library + shell | Node 24.15 or later, plugin + MCP server | npm package, MCP server, many generated files | skill + local proxy |
| License | MIT | Elastic 2.0 | MIT | Apache-2.0 |
| Agents supported | Claude Code only | 11 coding agents | Claude Code and Codex | several coding agents |
| Published, reproducible data for its claim | benchmark in `docs/benchmarks/` | yes, in bytes of tool output | not found for the saving claims | yes |
| Token and cost result vs default, same model (5 tasks × 2 runs, Sonnet; `docs/benchmarks/summary.md`) | tokens processed −7.3%, cost +3.7%; per task −30% to +4% tokens, −9% to +21% cost | not measured by us | not measured by us | not measured by us |
| Track record | months of private daily use for the rules, refresh, role agents and gates; days for the watchdog, hard caps and cheat cards | 10 months public, 259 releases | 18 months public | public, large user base |

Where we are behind, with no way around it at launch: users, track record, agent coverage, ecosystem, polish.
Where we are ahead: footprint, permissive license, a benchmark in billed tokens and cost that includes our losses,
hard budget caps that stop a call, deterministic QA gates, and a dataset of 189 real session refreshes.
What the benchmark does not show: a cost saving on short tasks. On five short tasks the preset is about break-even.

## 4. Channel rules and calendar

| Channel | Binding rules | Who posts | When |
|---|---|---|---|
| Hacker News (Show HN) | no generated text, no automated posting, no vote requests, no repost, plain title | maintainer, by hand | 10–11 am US Eastern, Sun–Tue |
| GeekNews (Show) | own projects go under Show; no automated posting; no repeat posts; new accounts wait before posting | maintainer, by hand, in Korean | morning KST, day after HN |
| r/ClaudeAI | self-promotion allowed in moderation (reported 1-in-10 guideline); live rules must be read before posting | to be decided after reading the live rules | one post, after HN |
| r/LocalLLaMA | off-topic for this project | nobody | skipped |
| X | no vote requests (practice: demo first, link last) | to be decided after checking the automation rules | after HN |
| Product Hunt | "Ask for feedback, never for upvotes"; logo + gallery image required; day starts at midnight Pacific | optional | later in launch week |
| awesome-claude-code | repo at least 14 days old or 100 stars; one resource; web form; written by a human | maintainer, by hand | after the wait |
| Claude Code plugin directory | must pass plugin validation | any time | not tied to launch |

Unverified at research time: the live Reddit rule text and any karma or account-age gates (the site refused our
requests and we did not work around it); the GeekNews waiting period for new accounts; Product Hunt limits for new
accounts.

## 5. Self-review checklist (publish gate 5)

- [ ] Pitch is 15 words or fewer and names an outcome.
- [ ] The headline number has a baseline, a unit and a link to its data file.
- [ ] Every number in the README and in every post traces to a file in `docs/benchmarks/`.
- [ ] Tasks we lose on are in the README table, not only in the report.
- [ ] Method, raw data and run scripts are in the repo and the run command is one line.
- [ ] Install is one command; the plugin manifest validates.
- [ ] MIT license, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, issue and PR templates, CHANGELOG, v1.0.0 notes.
- [ ] Before/after table and a limitations section are present.
- [ ] Hero GIF is a real recording, 10 seconds or less.
- [ ] English and Korean README.
- [ ] No post asks for votes, stars or comments; no channel is posted twice; off-topic channels skipped.
- [ ] Posts for channels that forbid generated or automated posting are left to the maintainer.
