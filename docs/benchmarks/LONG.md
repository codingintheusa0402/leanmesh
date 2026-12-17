# Long-session benchmark: results

Plan and method: [harness/long/README.md](harness/long/README.md). Data: [long_results.csv](long_results.csv), [raw-long/](raw-long/). Model `claude-sonnet-5-5`, 4 runs.

| Arm | Run | Score | Cost (CLI-reported) | New tokens | Cache-read tokens | Refreshes | Compactions | Peak context | Wall time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| default | 1 | 1.00 | $2.62 | 313,192 | 12,656,606 | 0 | 0 | 304,665 | 492 s |
| default | 2 | 1.00 | $3.14 | 304,698 | 13,238,216 | 0 | 0 | 315,518 | 415 s |
| leanmesh | 1 | 1.00 | $2.67 | 310,278 | 13,621,785 | 0 | 0 | 307,812 | 477 s |
| leanmesh | 2 | 1.00 | $2.35 | 331,836 | 7,998,759 | 2 | 0 | 159,452 | 716 s |

| Mean of 2 runs | default | leanmesh | difference |
|---|---:|---:|---:|
| Cost | $2.88 | $2.51 | -13% |
| Cache-read tokens | 12947411 | 10810272 | -17% |
| New tokens | 308945 | 321057 | +4% |
| Wall time (s) | 454 | 596 | +32% |

## How to read it

- **Quality was the same.** All four runs passed 104 of 104 checks, including the probes for a code that existed only
  in the conversation. The refreshed sessions kept it through two handoffs.
- **The refresh fired in one of the two LeanMesh runs.** In run 1 the new session got 1 of 4 quiz questions wrong, so
  LeanMesh kept the old session. The next try is allowed after 30 minutes and the whole job took 8, so that run behaved
  like the default arm plus a 64-second pause.
  Later reruns showed the cause was a grading error, not a bad handoff: [quiz-diagnosis](quiz-diagnosis/README.md)
  (fixed in 1.1.1; the numbers on this page are from 1.1.0 and were not rerun).
- **The run that refreshed (twice) cost $2.35**, against $2.62 and $3.14 for the two default runs: 10% and 25% less.
  It read 38% fewer cached tokens than the default mean, wrote 7% more new tokens, and took 58% longer on the clock
  (each refresh paused the work for about 95 seconds). Its second refresh came 4 prompts before the end, too late to
  pay for itself.
- **This is not a proven saving.** The two default runs processed almost the same tokens and still differ by 20% in
  reported cost; we do not know why. With 2 runs per arm, a 10% difference is inside that noise.
- **Default Claude Code never compacted.** Its context window here was 1,000,000 tokens and the job peaked near
  315,000, so this compares a refresh with no context management at all, not with auto-compact.
- One synthetic job, one model, one machine. The job length (24 modules) was set by budget; a longer job leaves more
  turns for a refresh to repay, a shorter one fewer.
- Cost is what the CLI reports for each session, plus LeanMesh's helper calls ($0.01 or less per run).
