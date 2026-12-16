# Token-usage history: one user, 16 weeks

Aggregated Claude Code token usage from one person on one machine, 2026-08-21 to 2026-12-13 (103 days with data, Asia/Seoul calendar days). It is published so the effect size of context and token habits can be looked at honestly, not as a proof of anything. For a table, see [before_after.md](before_after.md).

## Files

| File | Content |
|---|---|
| `weekly.csv` | One row per ISO week: days of data, human prompts, session-days, the four token components, total, new, tokens per prompt, output share by model tier, sub-agent share, context per response. `thin=1` marks weeks under 200 prompts, `partial=1` the last week. |
| `daily.csv` | One row per day with the same token components, prompts and session count. |
| `make_charts.py` | Draws the charts from those two CSVs only. |
| `*_light` / `*_dark` `.svg` / `.png` | The four charts. |
| `before_after.md` | Four weeks before 2026-11-13 against the four most recent weeks. |

Definitions: **new** = input + output + cache_creation; **total** = new + cache_read. **Context per response** = input + cache_creation + cache_read of each main-session (not sub-agent) response, i.e. how much text the model was given for that reply. **session_days** = sum over days of the number of sessions active that day (a session spanning several days is counted once per day, so this is not a count of distinct sessions).

## How the data was produced

Every assistant message in the local Claude Code transcripts was read and de-duplicated globally by message id; when copies of one message differ, the copy with the larger output count is kept (streamed partial lines report less). Resumed and forked sessions copy earlier lines into new files, so naive sums overcount: here the naive sum over all lines was about 5x the de-duplicated sum (cache reads 243.8 B naive vs 45.4 B; output 506 M vs 101 M). Sub-agent usage lives in separate files and is counted as sub-agent (side-chain) tokens. The transcript reader ships in the repo as `leanmesh usage` (`token/usage.py`) and uses the same de-duplication rule. The private analysis script is not published; only the aggregates are.

Totals over the period: 46.2 B tokens (98.1% of them cache reads), 15,234 prompts.

## What each chart shows

- **context_per_turn** (from week 40): the weekly central value of main-session context per response fell from about 486 k tokens (week 40) to 252 k (week 49) and 201 k in the partial week 50; the p90 went from about 821 k to 539 k and 507 k. The weekly values are count-weighted means of per-day, per-model medians (and p90s), not true weekly percentiles, because only daily figures were available. Week 42 (300 k) is already lower than weeks 40 and 41.
- **model_mix**: share of output tokens by model tier (stacked) and sub-agent share of all tokens (line). Opus was 39% to 100% of output in weeks 40-46 (about 88% in weeks 42-45), 56% to 85% in weeks 47-50 as sonnet, fable and haiku appeared. The sub-agent share was under 3% until week 44, 11.6% in week 45 and 15% to 24% in weeks 46-49, and 47% in the partial week 50.
- **tokens_per_prompt**: weekly tokens per human prompt, log scale, two panels. New tokens per prompt were about 30 k to 68 k per prompt in weeks 40-50 (43.8 k pooled in weeks 42-45, 60.5 k in weeks 47-50); total tokens per prompt about 1.8 M to 5.8 M (2.8 M to 2.2 M pooled). Weeks 34-39 (hollow) are far higher but have only 1 to 117 prompts each.
- **tokens_per_day**: daily tokens, two panels so the small components stay visible: top is all four components on one scale (cache reads are 98% of it); bottom drops cache reads and shows cache creation, output and input (input is too small to see). The 7-day mean line is drawn on each panel for the stack shown there. The busiest day (2026-12-08) had 1.82 B total tokens (42 M new). Days without data count as zero in the mean.

## Read this before quoting anything

1. One user, one machine. Other machines, the web app and a second computer are not included.
2. Observational. Nothing was randomised, nothing was held constant. The workload grew and changed during the period (prompts per week 719 to 2,418 between the two comparison windows), more automated and parallel work started, and more sub-agents and model tiers were used. No row of any table says that a rule or a setting caused or saved anything.
3. Volume rose a lot (total tokens per week +168% between the comparison windows), so per-prompt and per-response figures are not volume-neutral.
4. The prompt count includes automated and injected prompts (scheduled jobs, SDK input, queued and slash-command lines). It is an upper bound on typed prompts, so tokens per prompt is a lower bound per typed prompt. Week 50 had 3,965 prompts; how many were automated is not known.
5. Early weeks are thin: weeks 34-39 each have fewer than 200 prompts (and 1 to 7 days of data); their per-prompt values are drawn hollow and should not be compared with later weeks.
6. Transcript clean-up may have removed older files, so early days may be biased low. The earliest weeks have few transcripts relative to later months.
7. Cache reads are 98% of "total". Total tokens measure re-reading cached context, not new work; "new" is the cheaper-to-reason-about figure. Neither is a bill.
8. The last week (2026-W50) is partial: data ends 2026-12-13 and the last day is incomplete.
9. Day boundaries are Asia/Seoul. Context per response is main-session only.

## Regenerate the charts

```
python3 -m venv venv && ./venv/bin/pip install matplotlib && ./venv/bin/python make_charts.py
```

Run it from this folder (or call the script by path); it reads `weekly.csv` and `daily.csv` next to itself and rewrites the 16 chart files.

Milestones marked on the time axes (dates in 2026): 11-07 session refresh; 11-13 context caps + token-diet rules; 11-18 role agents / model routing; 11-25 token-saving-by-design rule; 12-13 cheat cards, watchdog, hard caps. They are dates of changes, not evidence of effects.

## Real session refreshes (`refresh_events.csv`)

189 real session refreshes from the same single-user setup, 2026-11-07 to 2026-12-13. That is the private setup
LeanMesh was ported from: **these were not run with LeanMesh itself**, and the figures are context size, not cost. A refresh swaps a long session for
a fresh one that loads a handoff. One row per refresh, with no names or ids.

See the medians as bars: `python3 docs/benchmarks/history/refresh_bars.py` (standard library only; `--no-animate` prints the plain table).

| Context before the refresh | Refreshes | Median context before | Median context after | Did not get smaller | Median break-even |
|---|---:|---:|---:|---:|---:|
| under 100K tokens | 7 | 89,965 | 125,256 | 7 of 7 | never |
| 100K–200K | 79 | 154,269 | 134,561 | 35 of 79 | 42.6 turns (44 that shrank) |
| 200K–300K | 32 | 241,224 | 168,992 | 3 of 32 | 19.9 turns |
| over 300K | 71 | 401,095 | 164,802 | 1 of 71 | 8.2 turns |

- Over 300K, the median after (164,802) is 58.9% below the median before (401,095), about −59%. The median of the
  per-refresh reductions in that group is 63%; public text quotes the two medians.
- Over all 189: median context 214,713 before and 144,326 after; a refresh processed a median of 1,638,239 tokens
  (137,008 of them new: input + output + cache creation).
- `ctx_before` is the median context of the last 10 main-session responses before the swap started; `ctx_after` is
  the median of the first 10 after it finished. Context = input + cache creation + cache read of one response.
- `refresh_total` / `refresh_new` are the tokens the old and the new session processed during the swap (handoff,
  loading, verification answers). Small grading calls made outside the two sessions are not included.
- Break-even = `refresh_total` divided by the context reduction: the number of later turns after which the smaller
  context has repaid the refresh, counted in tokens processed. In money it takes longer, because cache reads are cheap.
- The 86 refreshes started by a nightly schedule went from a median 165,920 to 140,190, and 34 of them did not get
  smaller. This is why LeanMesh refreshes on a context cap and has no schedule.
- Only 2 refreshes in this data used a cheat card (182,287 to 105,943); that is too few to conclude anything.
- Same caveats as above: one user, one machine, observational.
