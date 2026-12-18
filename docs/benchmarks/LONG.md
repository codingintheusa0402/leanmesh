# Long-session benchmark: results

Plan and method: [harness/long/README.md](harness/long/README.md). Data: [long_results.csv](long_results.csv), [raw-long/](raw-long/). Model `claude-sonnet-5-5`, 6 runs.

| Arm | Run | Score | Cost (CLI-reported) | New tokens | Cache-read tokens | Refreshes | Compactions | Peak context | Wall time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| default | 1 | 1.00 | $2.62 | 313,192 | 12,656,606 | 0 | 0 | 304,665 | 492 s |
| default | 2 | 1.00 | $3.14 | 304,698 | 13,238,216 | 0 | 0 | 315,518 | 415 s |
| leanmesh | 1 | 1.00 | $2.67 | 310,278 | 13,621,785 | 0 | 0 | 307,812 | 477 s |
| leanmesh | 2 | 1.00 | $2.35 | 331,836 | 7,998,759 | 2 | 0 | 159,452 | 716 s |
| leanmesh | 3 | 1.00 | $2.67 | 354,288 | 7,926,437 | 2 | 0 | 158,760 | 466 s |
| leanmesh | 4 | 1.00 | $3.45 | 542,953 | 7,933,130 | 2 | 0 | 161,719 | 477 s |

| Mean | default (2 runs) | leanmesh (4 runs) | difference |
|---|---:|---:|---:|
| Cost | $2.88 | $2.79 | -3% |
| Cache-read tokens | 12947411 | 9370028 | -28% |
| New tokens | 308945 | 384839 | +25% |
| Wall time (s) | 454 | 534 | +18% |

## How to read it

- **Runs 1 and 2 of each arm are the planned benchmark (LeanMesh 1.1.0, 2026-12-17).** LeanMesh runs 3 and 4 were
  added on 2026-12-18 with LeanMesh 1.1.1, same harness, same settings, after a grading bug was fixed
  ([quiz-diagnosis](quiz-diagnosis/README.md)). No default run was added that day, so runs 3 and 4 are compared with
  default runs from the day before.
- **Quality was the same.** All six runs passed 104 of 104 checks, including the probes for a code that existed only
  in the conversation. The refreshed sessions kept it through two handoffs.
- **Three of the four LeanMesh runs refreshed, twice each.** In run 1 the quiz wrongly failed the new session, so
  LeanMesh kept the old one. The next try is allowed after 30 minutes and the whole job took 8, so that run behaved
  like the default arm plus a 64-second pause.
- **A refresh cut cached reads, every time.** The three refreshed runs read 7,998,759, 7,926,437 and 7,933,130 cached
  tokens, 38% to 39% fewer than the default mean of 12,947,411.
- **It did not cut the reported cost.** The refreshed runs cost $2.35, $2.67 and $3.45; the default runs $2.62 and
  $3.14. The mean of the three is $2.82 against $2.88, a 2% difference, and the dearest run of all six is a refreshed
  one. Refreshed runs wrote more new tokens than the default mean of 308,945: 7%, 15% and 76% more. We do not know
  why run 4 wrote so many more than run 3 on the same job.
- **Wall time: one slow run, two normal ones.** The refreshed runs took 716, 466 and 477 seconds; the default runs
  492 and 415. Each refresh paused the work for 38 to 95 seconds.
- **This is not a saving.** With these six runs, LeanMesh refresh kept quality and made the context smaller, and the
  bill did not go down. Two default runs with almost the same tokens differ by 20% in reported cost, and we do not
  know why; any real effect is smaller than that noise.
- **Default Claude Code never compacted.** Its context window here was 1,000,000 tokens and the job peaked near
  315,000, so this compares a refresh with no context management at all, not with auto-compact.
- One synthetic job, one model, one machine. The job length (24 modules) was set by budget; a longer job leaves more
  turns for a refresh to repay, a shorter one fewer.
- Cost is what the CLI reports for each session, plus LeanMesh's helper calls ($0.01 or less per run).
