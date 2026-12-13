# R3 Launch channels: rules, timing, calendar (researched 2026-12-13)

Time convention: Dec 2026 = US Eastern is EST (UTC-5); KST = UTC+9, so KST = ET + 14 h. PT = UTC-8.
V = verified from a primary source fetched today. I = inference / third-party / unverified.

## 1. Hacker News Show HN

Primary sources: https://news.ycombinator.com/showhn.html and https://news.ycombinator.com/newsguidelines.html (fetched 2026-12-13)

Verbatim rules (V):
- "Show HN is for something you've made that other people can play with."
- "The project should be non-trivial. Don't post quickly-generated one-offs; anybody can do that now. Share something that is deeply personal and interesting to you. Explain how and why."
- "The project must be something you've worked on personally and which you're around to discuss."
- "Please make it easy for users to try your thing out, ideally without barriers such as signups or emails."
- "Don't post landing pages or fundraisers." Off topic: "blog posts, sign-up pages, newsletters, lists, and other reading material."
- "Please don't ask friends to upvote or comment. That's not ok on HN."
- "Don't solicit upvotes, comments, or submissions."
- "Please don't use HN primarily for promotion. It's ok to post your own stuff part of the time, but the primary use of the site should be for curiosity."
- "Please don't put generated text in HN posts. Write your text yourself... For the same reason, please don't automate posting."
- "Don't post generated text or AI-edited text. HN is for conversation between humans." (comments)
- Titles: "Please don't do things to make titles stand out, like using uppercase or exclamation points"; title must begin with "Show HN".
- "Please don't delete and repost."
- "New features and upgrades ... generally aren't substantive enough to be Show HNs."
- Title form seen in winners: "Show HN: <what it does, plain>" (see table below).

Risk for us (I): a "preset repo of rules/hooks/agents" can read as a list or "quickly-generated one-off". Lead with what you built, the measured result (token numbers), and why. Write post text and every comment by hand.
No karma/account-age gate stated on those pages (V: none listed). Brand-new accounts posting only their own project are a general HN risk (I).

### Measured timing (Algolia, last 183 days: 2026-06-14 .. 2026-12-13, n = 24,698 Show HN posts, 376 with >100 points = 1.5% overall)
Script: paginated https://hn.algolia.com/api/v1/search_by_date?tags=show_hn with numericFilters on created_at_i. Hit rate = share of ALL Show HN posts in that bucket that exceeded 100 points.

By weekday (UTC date of posting):
| Day | all posts | >100 pts | hit rate |
|---|---|---|---|
| Mon | 3556 | 67 | 1.9% |
| Tue | 4674 | 68 | 1.5% |
| Wed | 4204 | 47 | 1.1% |
| Thu | 4082 | 60 | 1.5% |
| Fri | 3221 | 44 | 1.4% |
| Sat | 2407 | 41 | 1.7% |
| Sun | 2554 | 49 | 1.9% |

By UTC hour (ET = UTC-5, KST = UTC+9), selected:
| UTC | ET | KST | all | >100 | rate |
|---|---|---|---|---|---|
| 12 | 07:00 | 21:00 | 1619 | 26 | 1.6% |
| 13 | 08:00 | 22:00 | 2053 | 31 | 1.5% |
| 14 | 09:00 | 23:00 | 2189 | 27 | 1.2% |
| 15 | 10:00 | 00:00+1 | 2085 | 40 | 1.9% |
| 16 | 11:00 | 01:00+1 | 1758 | 41 | 2.3% |
| 17 | 12:00 | 02:00+1 | 1489 | 25 | 1.7% |
| 20 | 15:00 | 05:00+1 | 1039 | 20 | 1.9% |
| 7-10 | 02-05 | 16-19 | 676-820 | 2-10 | 0.3-1.3% (worst: night in the US) |
Weekday x 3-hour block, best cells (hit/all): Sun 15-18 UTC 16/531 = 3.0%; Sat 12-15 UTC 12/420 = 2.9%; Sat 18-21 UTC 10/399 = 2.5%; Tue 21-24 UTC 10/367 = 2.7%; Mon 03-06 UTC 5/198 = 2.5%. Worst: Wed 12-15 UTC 5/1118 = 0.4%.
Reading (I): rate differences are small and cells hold 5-20 hits, so noisy. Robust signals: (a) 15-17 UTC (10:00-12:00 ET) is the best weekday window, (b) US-night hours (07-11 UTC) are worst, (c) Wednesday is the weakest day, Mon/Sun best, (d) weekend slots have similar or better hit rates with ~40% fewer competing posts.
Holiday check: Dec 1-10 2026 rate 14/1845 = 0.8% vs ~1.5% in Jun-Nov. Caveat: the newest days have not fully matured, so part of the drop is artifact; do not rely on it either way. I could not measure Dec 14-25 of prior years cheaply; the mid/late December dip is therefore unverified.

Show HN with "Claude Code" in the title, last 12 months (918 posts, 17 above 100 points = 1.9%; top 10 by points; ids at news.ycombinator.com/item?id=):
| Date (UTC) | pts | id | Title |
|---|---|---|---|
| 2026-01-10 Sat 16:56 | 524 | 46567400 | Show HN: I used Claude Code to discover connections between 100 books |
| 2025-12-31 Wed 07:47 | 397 | 46442245 | Show HN: Use Claude Code to Query 600 GB Indexes over Hacker News, ArXiv, etc. |
| 2026-03-16 Mon 16:07 | 337 | 47400868 | Show HN: Claude Code skills that build complete Godot games |
| 2025-12-29 Mon 13:22 | 284 | 46420453 | Show HN: Vibe coding a bookshelf with Claude Code |
| 2025-12-29 Mon 22:30 | 202 | 46426624 | Show HN: Stop Claude Code from forgetting everything |
| 2026-03-25 Wed 23:29 | 157 | 47524704 | Show HN: A plain-text cognitive architecture for Claude Code |
| 2026-04-14 Tue 14:48 | 148 | 47766370 | Show HN: LangAlpha – what if Claude Code was built for Wall Street? |
| 2026-03-12 Thu 13:41 | 144 | 47350416 | Show HN: Rudel – Claude Code Session Analytics |
| 2026-06-21 Sun 21:05 | 138 | 48622590 | Show HN: Recall – Local project memory for Claude Code |
| 2026-02-13 Fri 19:02 | 138 | 47006393 | Show HN: Skill that lets Claude Code/Codex spin up VMs and GPUs |
Pattern (I): titles state a concrete outcome or a concrete pain ("Stop Claude Code from forgetting everything", "build complete Godot games"), not a generic "preset/toolkit". Best results are things that do something visible. Three of the top 5 were posted late Dec (Dec 29-31) and still hit 200-400, so the holiday period is not fatal. Orchestration/preset category is crowded; this base rate is 1.9%.

## 2. Reddit

Could not fetch rules.json: https://www.reddit.com/r/ClaudeAI/about/rules.json and /r/LocalLLaMA/about/rules.json returned HTTP 403 for a generic UA (and WebFetch is blocked for reddit.com). I did not try to evade the block. All Reddit rule text below is therefore secondhand (I). The maintainer must read the live sidebar of each sub before posting.

r/ClaudeAI (I, secondhand):
- Quote reported on https://redship.io/best-subreddits/ai (via search): "Self promotion is fine, but if your posts are all self promotion (including promotion of your projects/products), you will be banned. A good ratio is one out of ten posts/comments."
- An April 2025 user-posted policy (not mod-verified) reported: disclose affiliation, no vote manipulation, no promoting the same service more than once a month.
- Flair "Built with Claude" was tied to Anthropic's Aug 15 - Sep 1 2025 contest (V: https://support.claude.com/en/articles/12003471-built-with-claude-contest-official-rules), not shown to be a standing showcase flair. Required flair: unknown, pick the project/showcase-type flair offered in the submit form.
- Karma/account-age gate: not found. Link vs text: unknown; a text post with the GitHub link inside is the safe form.
- A new account with zero history posting only its own project is the classic spam pattern (I): comment helpfully first.

r/LocalLLaMA (I, secondhand):
- Sources: https://rankhog.com/subreddits/localllama , https://agentagency.si/subreddits/r/localllama , https://ai-radar.it/article/qualita-e-controllo-le-nuove-regole-di-r-localllama-migliorano-il-dibattito?lang=en (2026-05-02: rules tightened one week earlier with karma minimums and a stricter Rule 4, self-promotion, "area of greatest violation").
- Reported: 1-in-10 self-promo guideline, disclose affiliation, link directly to source (GitHub/HF), no sensational titles; one site claims auto-removal under 5 karma (unverified). Wiki mirror says posts must concern local AI and bans low-effort / mostly LLM-written posts.
- On topic? Honest answer: no. Claude Code runs against Anthropic's hosted models, not local weights. Posting a Claude-Code-only preset there would likely be removed as off-topic and would burn the account. Skip, unless the tool is later made to work with local backends.

## 3. X (Twitter) thread: practice, not rules
(I, common practice; no source fetched)
- Post 1: a one-line hook with the concrete result ("cut my Claude Code token use by N% with 6 hooks") plus a 20-40 s demo video/GIF attached, no link.
- Posts 2-5: one idea each with a number or screenshot; last post: repo link and ask for feedback. Put the link in the reply (or last post), because X down-ranks external links in the first post (widely reported, not verified).
- No hashtags spam; tag nobody who has not agreed. Time: US weekday morning, 9-10 ET (23:00-00:00 KST), same window as HN is fine but not the same minute.

## 4. GeekNews (news.hada.io)
Primary sources (V): https://news.hada.io/guidelines and https://news.hada.io/blog/show (fetched; then my 6 rapid follow-up requests triggered a 403 rate-block, so no points data was collected).
- Submit as type "Show" (title gets "Show GN:" prefix). Rule: "본인 또는 소속 조직이 만든 서비스, 제품, 앱, 오픈소스, 도구를 소개하는 글은 뉴스로 올리지 말고 반드시 Show를 선택해 등록해 주세요. 뉴스로 등록된 Show 대상 게시물은 삭제될 수 있습니다."
- "여러 프로젝트나 저장소를 짧은 기간에 반복 등록하는 경우, GeekNews를 배포 채널처럼 사용하는 것으로 판단되어 등록이 제한될 수 있습니다." Same project cannot be re-posted within a period, even after a major version.
- "YouTube 링크는 Show GN에 등록할 수 없습니다." Blog posts, sign-up pages, newsletters, list posts, intro-only pages are not allowed.
- Poster must be the maker and able to answer questions; early-stage is fine if others can really try it.
- "스팸 방지를 위해 신규 계정은 일정 기간 글 등록이 제한됩니다." Length of the wait is shown only after login on the submit screen: create the account NOW and check.
- "AI 에이전트로 ... 게시글과 댓글을 자동으로 작성하거나 등록하는 행위를 금지합니다." The maintainer posts it by hand.
- Language: Korean title/body (news rule: original title or Korean translation); write a Korean explanation of motivation and features. Shortened URLs are deleted.
- Typical points for a Show GN dev tool: not verified (blocked). Time of day: not verified; inference: Korean weekday morning 09:00-11:00 KST.

## 5. Product Hunt
Primary source (V): https://help.producthunt.com/en/articles/17834537-4-build-your-product-page
- Name max 40 chars ("No taglines or emoji"); tagline max 60; description max 500; logo required, 240x240, JPG/PNG/GIF up to 2 MB; at least 1 gallery image, recommended 1270x760 (3+ suggested); video optional; launch tags required, up to 3; first (maker) comment up to 5,000 chars.
- "Ask for feedback, never for upvotes." ("Please upvote!" breaks the rules.)
- Launch day is visible "starting at midnight Pacific Time and runs the entire day" (00:01 PT = 03:01 ET = 17:01 KST). Can schedule up to 30 days ahead; scheduled launches are reviewed and incomplete ones can be removed. Sign in with a personal account; same link launched in last two months needs a relaunch request.
- New account: no official ban found (a PH staff reply says all accounts are equal, per search summary). Claims of a 1-week wait before posting, or votes from day-of new accounts being discounted, are unverified (I). Create the account now.
- Weekday: PH's own guide says no magic day (I from search summary); blogs say Tue-Thu has more traffic and more competition. For no audience (I): Tue-Thu, because you need to be present all day for comments. PH is the weakest-fit channel for a Claude Code preset (consumer-product crowd).

## 6. Awesome lists and directories
awesome-claude-code (hesreallyhim/awesome-claude-code, 59,953 stars, active today). Source (V): https://github.com/hesreallyhim/awesome-claude-code/blob/main/CONTRIBUTING.md and .github/ISSUE_TEMPLATE/recommend-resource.yml
- "Be at least 14 days old (14 days since first commit on default branch) AND show signs of active development ... OR Have at least 100 stars."
- "You may not recommend more than one resource at a time." "Resources that fail these criteria will be closed automatically."
- "ALL RECOMMENDATIONS MUST BE MADE USING THE WEB UI ISSUE FORM TEMPLATE, OR YOU RISK BEING RESTRICTED ... Do not open a PR." Not possible with the gh CLI. "resource recommendations must be created by human beings."
- Self-submission is allowed (form asks for Author Name/Link). Description: 1-3 sentences, 10-500 chars, "descriptive, not promotional", no emojis, don't address the reader. Checklist: "This resource is specific to Claude Code".
- Maintainer's advice: get users first, then submit. Reviews are best-effort, no guarantee.
=> Not submittable inside this week unless the repo's first commit is 14+ days old or it reaches 100 stars.

Plugin directory (V): https://code.claude.com/docs/en/plugins/publish.md
- Anthropic's directory (claude.ai/directory): submit at https://claude.ai/directory/manage, needs a paid claude.ai plan (Pro/Max/Ultra own account) and a GitHub repo; validate with `claude plugin validate ./plugin --strict`; portal has extra checks. "Anthropic's official marketplace, claude-plugins-official, doesn't take submissions through the directory portal."
- Own marketplace route: a repo with `.claude-plugin/marketplace.json`; no approval needed. Reserved names: claude-plugins-official, claude-plugins-community.
- Only plugin components (skills, agents, hooks etc.) are published; confirm which load on claude.ai/Cowork via the component support table linked from that page. A preset repo of CLAUDE.md-style rules may need repackaging as a plugin (I).

## 7. Proposed calendar, week of 2026-12-14 to 2026-12-20 (ET / KST)
Pre-work today/tomorrow: create HN, GeekNews, Product Hunt, Reddit accounts; GeekNews check wait period; have a working demo GIF/video, README with numbers, a license; hand-write all text (HN and GeekNews forbid generated posts / automated posting).

| # | Channel | Day and time | Evidence |
|---|---|---|---|
| 1 | Hacker News Show HN | Mon Dec 14, 10:00-11:00 ET (15:00-16:00 UTC) = Tue Dec 15 00:00-01:00 KST | Mon highest weekday rate 1.9%; 15-16 UTC best weekday hours 1.9-2.3%. Fallback: Tue Dec 15 same hour (1.5%). Avoid Wed (1.1%). Stay on the thread 4-6 h (KST 00:00-06:00), answer by hand. |
| 2 | GeekNews Show GN | Tue Dec 15, 09:30-10:30 KST = Mon Dec 14 19:30-20:30 ET | Inference only (Korean working morning). After HN so the Korean post can link nothing HN-specific. Korean text, Show type, no YouTube link. |
| 3 | X thread | Tue Dec 15, 09:00 ET = 23:00 KST | Practice only. Include HN link only if it is going well; never ask for upvotes. |
| 4 | r/ClaudeAI | Wed Dec 16, 09:00-10:00 ET = 23:00-00:00 KST | No measured evidence; US morning when the sub is most active (I). Text post, GitHub link, disclose "I made this", project flair, only after reading live rules. One post, no cross-posting spam. |
| 5 | Product Hunt | Thu Dec 17, 00:01 PT = 03:01 ET = 17:01 KST (schedule in advance) | Mid-week, official midnight-PT start. Optional; skip if energy is low. |
| 6 | awesome-claude-code issue form | Only once repo is 14+ days old or has 100 stars (earliest 14 days after first commit; likely after Dec 29) | CONTRIBUTING.md ground rules. |
| 7 | Plugin directory submit | Any time (not tied to the launch) | docs; needs paid plan; review at Anthropic's discretion. |
| - | r/LocalLLaMA | Do not post | Off-topic (Claude Code not local) plus karma/promo rules. |

Must NOT do per channel (rule): HN, no asking friends to upvote/comment, no deleting and reposting, no all-caps or exclamation titles, no generated post text or automated posting. GeekNews, no news-type posting of own project, no repeat project posts, no YouTube link, no shortened URLs, no automated agent posting. Product Hunt, no "please upvote". Reddit, keep self-promo under ~1 in 10 posts and disclose; no vote asking. Awesome list, one resource at a time, form only, no PR, human-written.

Holiday risk: mid-December is the start of the slow season. Measured Dec 1-10 HN hit rate 0.8% vs 1.5% baseline but partly immature data. Counter-evidence: late-Dec 2025 Claude Code Show HNs reached 200-400 points. Posting before Dec 18 avoids the deepest lull (I).

## What I could not verify
- Live r/ClaudeAI and r/LocalLLaMA rule text, required flair, karma/age gates (Reddit returned 403).
- GeekNews: typical Show GN points, best hour, account wait length (site rate-blocked me after rapid requests; I stopped).
- Product Hunt new-account restriction and best weekday (no official source).
- X link placement and timing (practice only).
- Prior-December HN holiday dip.
