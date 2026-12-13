# Benchmark report

## Question

Does installing LeanMesh in a project change the tokens, cost, time and quality of Claude Code runs on the same tasks,
with the same model and the same prompts? Short answer: on these five small tasks it is break-even. It loses on two,
wins on one, is mixed on one and ties on one.

## Setup

- **Model:** `claude-sonnet-5-5` for every run, headless (`claude -p`), stream-JSON output ([results.csv](results.csv)).
- **Arms:** `default` (a work dir with only the task fixture) and `leanmesh` (the same work dir after
  `leanmesh init --project`). Prompts are identical and never mention an arm's tools ([harness/README.md](harness/README.md)).
- **What the preset arm installs:** the token-diet rules block in `CLAUDE.md`, three worker agents (`worker-haiku`,
  `worker-sonnet`, `worker-opus`), the `leanmesh` skill, a config and an install manifest, all inside the work dir. The
  runner also puts the repository's `bin/` first on PATH for that arm, which is what the installer's link does
  ([arms/leanmesh/ARM.md](harness/arms/leanmesh/ARM.md)).
- **Isolation flags:** `--setting-sources project` (no user settings, hooks, agents, skills, plugins or user
  instructions file), `--strict-mcp-config` with an empty MCP config, stdin from `/dev/null`, a per-task tool allow-list
  and `--max-turns` ([harness/README.md](harness/README.md)).
- **Why work dirs sit outside the home folder:** Claude Code also loads instruction files from parent folders of the
  working directory. Under a home folder, such a file would load into every run of every arm. Work dirs are created
  fresh per run under `/private/tmp/leanmesh-bench/`, and `run.py` refuses a work path inside the home folder.
- **Runs:** 5 tasks x 2 arms x 2 runs = 20 runs, sequential ([summary.md](summary.md)). Per task, both runs of one arm
  run back to back, then both runs of the other. The arm that goes first alternates by task, so each arm gets the
  first (cold cache) and second (warm cache) position equally often. `env.json` in each run folder records the position.
- **Fixed overhead:** the first request of t1 run 1 carried 20,504 tokens in the default arm and 21,504 in the preset
  arm ([results.csv](results.csv)). The difference comes from the preset's files.

## Tasks

Titles and seeds are in each `harness/tasks/<id>/task.json`; scoring is in its `check.py`.

- **t1 Log triage (read-only):** find three root causes in a seeded log; exact match per field.
- **t2 Rename a public function and fix a seeded bug:** hidden tests pass, old name absent, other files unchanged.
- **t3 Media QA of a generated clip:** find a silent gap and a black segment within 0.5 s, loudness within 1 LU, no
  false defects.
- **t4 Research brief across six documents:** regex recall of 8 facts and 2 contradictions, plus a blind rubric grade.
- **t5 Five-step data-cleaning session:** per-step file checks and recall of facts from steps 1 and 2 in step 5. The
  preset arm runs `leanmesh refresh --headless --cap 37000` after each step; 37,000 is a scaled-down cap derived from
  dry runs ([task.json](harness/tasks/t5-long-session/task.json)).

## Results

`total` = input + output + cache_creation + cache_read. `new` = input + output + cache_creation (not served from the
prompt cache). Cost is the figure the CLI reports. All values are means of 2 runs. Source: [summary.md](summary.md).

Overall (each task counts once):

| arm | total | new | cost_usd | duration_s | turns | score |
|---|---:|---:|---:|---:|---:|---:|
| default | 140,035 | 12,474 | 0.0729 | 15.2 | 6.1 | 0.990 |
| leanmesh | 129,835 | 14,205 | 0.0756 | 12.2 | 5.5 | 1.000 |
| change | -7.3% | +13.9% | +3.7% | -20.0% | -9.8% | +1.0% |

Per task ([summary.md](summary.md)):

| task | arm | input | output | cache_creation | cache_read | total | new | cost_usd | duration_s | turns | score |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| t1 | default | 6 | 663 | 9,270 | 55,771 | 65,710 | 9,938 | 0.0493 | 6.4 | 3.0 | 1.000 |
| t1 | leanmesh | 6 | 742 | 9,832 | 57,562 | 68,142 | 10,580 | 0.0525 | 6.7 | 3.0 | 1.000 |
| t2 | default | 8 | 456 | 8,826 | 77,311 | 86,601 | 9,290 | 0.0476 | 5.9 | 4.5 | 1.000 |
| t2 | leanmesh | 8 | 445 | 9,586 | 80,082 | 90,120 | 10,038 | 0.0508 | 5.7 | 4.5 | 1.000 |
| t3 | default | 7 | 648 | 9,281 | 67,263 | 77,198 | 9,936 | 0.0503 | 7.6 | 3.5 | 1.000 |
| t3 | leanmesh | 8 | 265 | 9,391 | 57,076 | 66,740 | 9,664 | 0.0459 | 4.8 | 4.0 | 1.000 |
| t4 | default | 15 | 2,053 | 12,941 | 163,028 | 178,038 | 15,009 | 0.0886 | 19.1 | 7.5 | 0.950 |
| t4 | leanmesh | 14 | 2,452 | 20,814 | 101,464 | 124,744 | 23,280 | 0.1070 | 11.9 | 4.0 | 1.000 |
| t5 | default | 32 | 4,748 | 13,416 | 274,431 | 292,628 | 18,196 | 0.1287 | 36.8 | 12.0 | 1.000 |
| t5 | leanmesh | 32 | 3,938 | 13,494 | 281,964 | 299,428 | 17,463 | 0.1216 | 31.7 | 12.0 | 1.000 |

Change, leanmesh vs default ([summary.md](summary.md)):

| task | total | new | cost_usd | duration_s | turns | verdict |
|---|---:|---:|---:|---:|---:|---|
| t1 Log triage | +3.7% | +6.5% | +6.5% | +3.9% | +0.0% | LOSS |
| t2 Multi-file edit | +4.1% | +8.1% | +6.7% | -4.2% | +0.0% | LOSS |
| t3 Media QA | -13.5% | -2.7% | -8.7% | -37.5% | +14.3% | WIN |
| t4 Research summary | -29.9% | +55.1% | +20.8% | -37.6% | -46.7% | MIXED |
| t5 Long session | +2.3% | -4.0% | -5.5% | -14.0% | +0.0% | TIE |

## Reading each task

- **t1 Log triage (loss).** Same number of turns, slightly more of every token component. The rules block adds
  overhead, and default Claude Code already searched the log instead of reading it whole, so there was nothing to save.
- **t2 Multi-file edit (loss).** Same pattern: more cache writes and reads from the larger instructions, equal turns,
  higher cost. A small, well-specified edit leaves no room for routing or gates to help.
- **t3 Media QA (win).** Output fell 59.1% and time 37.5% ([summary.md](summary.md)). The preset arm used the media gate
  script instead of writing its own `ffmpeg` calls. It took slightly more turns.
- **t4 Research summary (mixed).** Fewer turns and 29.9% fewer tokens processed, but 55.1% more new tokens and 20.8%
  higher cost ([summary.md](summary.md)). In run 2 the preset handed the work to a `worker-sonnet` sub-agent
  ([stream](raw/t4-research-summary__leanmesh__r2/stream.jsonl)); that run cost 0.120283 against 0.093802 for run 1
  ([results.csv](results.csv)), with more cache writes for the sub-agent's own context.
- **t5 Long session (tie).** Small changes in both directions. The refresh step reported "no refresh needed" after every
  step, because the context stayed under the 37,000-token test cap
  ([result.json](raw/t5-long-session__leanmesh__r1/result.json)). This task measured rule overhead only, not the refresh.

## Quality

- **Checker scores:** 1.0 in 19 of 20 runs. The exception is t4 default run 1 with 0.9 ([results.csv](results.csv)).
- **Blind rubric (t4 only):** a grader model saw the four answers under random ids, with arm and tool names hidden, and
  scored accuracy, completeness and concision from 1 to 5 ([harness/README.md](harness/README.md)). Means: leanmesh
  run 1 5.0, leanmesh run 2 4.667, default run 1 3.667, default run 2 5.0 ([grades/grades.csv](grades/grades.csv)).
  The grader was the same model as the runs.

## Not measured

- Other token-saving tools (context-mode, ruflo): not measured. Their arms exist as drafts in `harness/arms/` and were
  not run.
- Tasks with very large inputs.
- Sessions long enough to hit the refresh cap.
- More than 2 runs per cell.

## Threats to validity

- **2 runs per cell.** Small differences may not repeat.
- **Small synthetic tasks.** Mean turns per task range from 3.0 to 12.0 ([summary.md](summary.md)). Real work is longer
  and messier.
- **One model.** Results with other models may differ.
- **Prompt cache.** Cache reads dominate `total`. Run order was balanced for cold and warm positions, but cache state
  outside the harness's control can still shift single runs.
- **The refresh never ran.** The scaled-down cap in t5 was not reached, so this benchmark says nothing about refresh.
  Real refresh data is in [history/README.md](history/README.md), and it is observational.
- **Ground truth on disk.** Ground truth is written outside the work dir and shown only after the run, but a model with
  a shell could in principle search the disk for it. Tasks ask only about the fixture in the current directory.

## Reproduce

Needs Python 3.9+, a signed-in `claude` CLI, and `ffmpeg`/`ffprobe` for t3. The run command makes real, billed calls.

```sh
cd docs/benchmarks/harness
python3 selftest.py      # offline: fixtures are deterministic, checkers score right and wrong answers
python3 run.py --tasks t1,t2,t3,t4,t5 --arms default,leanmesh --runs 2 --model claude-sonnet-5-5
python3 grade.py         # optional: blind rubric grading for t4
python3 aggregate.py     # writes ../results.csv and ../summary.md
```

`run.py` is resumable: a run whose `result.json` exists is skipped.

## Raw data

- [raw/](raw/): one folder per run with `stream.jsonl` (home paths replaced by `~`), `result.json`, `check.json`,
  `env.json`, `answer.txt` and `truth.json`.
- [results.csv](results.csv): one row per run. [summary.md](summary.md): per-task and overall means.
- [grades/](grades/): the blinded bundle, the blind scores, the id mapping and `grades.csv`.
- [harness/](harness/): runner, checkers, arms and task definitions.
