# Benchmark harness

A small, standard-library-only harness that compares headless Claude Code runs across "arms" (setups that differ only in the
work directory's contents) on five synthetic tasks. It measures tokens, cost, time, turns and an objective task score.
It makes no claims by itself: `aggregate.py` prints wins and losses side by side.

Requirements: Python 3.9+, the `claude` CLI signed in, `ffmpeg` and `ffprobe` (task t3 only).

## Reproduce

```sh
cd docs/benchmarks/harness
python3 selftest.py                      # offline: fixtures are deterministic, checkers score perfect and wrong answers
python3 run.py --tasks t1,t2,t3,t4,t5 --arms default,leanmesh --runs 2 --model claude-sonnet-5-5
python3 grade.py                         # blind rubric grading for tasks that have a rubric (t4); optional
python3 aggregate.py                     # writes ../results.csv and ../summary.md
```

`run.py` is resumable: a run whose `result.json` exists is skipped, so re-running the same command continues where it
stopped. Runs are sequential (one `claude` process at a time). Order: per task, both runs of one arm back to back, then both
runs of the other arm. Which arm goes first alternates with the task number (t1 default first, t2 leanmesh first, t3
default first, ...), so across the matrix each arm gets the first (cold) and the second (warm) position equally often.
`env.json` records `position` (arm position in the task, run in block, cold or warm). A failed or timed-out run stays in the data and is marked; the only
automatic retry is one repeat for a transport or authentication error, logged in `env.json`. The raw stream is written line
by line while the run is going. The timeout (task file, default 15 minutes) stops only the process group the runner started.

Competitor arms (`context-mode`, `ruflo`) run tasks t1 and t4 only, and are drafts: their `setup.sh` refuses to run without `BENCH_ALLOW_INSTALL=1`
because they install third-party code. Read the arm's `ARM.md` first.

## What is measured

Per run, from the final result event of the stream: `input`, `output`, `cache_creation`, `cache_read` tokens, per-model usage
(`modelUsage`), reported cost, duration, turns, error flag and terminal reason. From the init event: the number of tools,
skills, agents, MCP servers; from the first request: the fixed overhead (input + cache_creation + cache_read).

- **total** = input + output + cache_creation + cache_read.
- **new** = input + output + cache_creation (what is not served from the prompt cache).
- **cost** is the figure reported by the CLI for the run, summed over the steps of a multi-step run.
- **score** is 0..1 from the task's `check.py`; `passed` means a perfect score for that task.

Source of truth for tokens and cost. Measured with a probe that forces a sub-agent call and with a resumed session:
the result event's `modelUsage` includes sub-agent usage, and it equals a deduplicated recompute from the session's
transcript files (main file plus `subagents/`), to the token. The event's own `usage` field covers the main agent only. When a
call resumes a session (`--resume`), `modelUsage` and `total_cost_usd` are cumulative over the whole session, so the
runner books each call as its cumulative figures minus the last ones seen for the same session id (`call_delta` in
`run.py`). A call that starts background sub-agents can emit more than one result event; the last one is cumulative, turns
and durations are summed. `result.json` also holds `main_agent_usage` (the `usage` field, summed), `recomputed_usage` (from
the stream, deduplicated by message id; its output counts are early snapshots, so only input and cache parts are
comparable) and `transcript_usage` (full recompute from the transcript folder of the work dir; a work dir path that was
used before also counts the earlier run's transcripts, so use a fresh `--work` per matrix). `subagent_messages` counts
stream messages that came from sub-agents.

Each run folder in `raw/` holds `stream.jsonl` (home paths replaced by `~`), `result.json`, `check.json`, `env.json`
(claude version, model, arm, seed, times, flags; no host or account names), `answer.txt` and `truth.json` (the ground truth,
regenerated from the seed, shown only after the run).

## Isolation

Every run uses the same command line; only the work directory differs:

```
claude -p "<prompt>" --model <model> --setting-sources project --strict-mcp-config --mcp-config <empty.json> \
  --output-format stream-json --verbose --allowedTools "<task tools>" --max-turns <n> < /dev/null
```

- `--setting-sources project` drops user-level settings, hooks, agents, skills, plugins, MCP servers and the user instructions
  file, so the default arm is a true default. Only the work directory's own `.claude/` and instructions file load.
- `--strict-mcp-config` with an empty config keeps connector and user MCP servers out. An arm that ships an MCP server passes
  its own config instead; `env.json` records which.
- stdin is `/dev/null` so the CLI does not wait for input.
- The CLI still signs in with the account that is logged in, and it still writes session transcripts under its normal state
  folder. Nothing in the user configuration is read or changed.

**Why work dirs are outside the home folder.** Claude Code also loads instruction files from parent folders of the working
directory. Under a home folder, an instruction file placed there would be picked up by every run, in every arm. The default
work root is `/private/tmp/leanmesh-bench/<run-id>/`, fresh for each run with the fixture regenerated from the seed; `run.py`
refuses a `--work` path inside the home folder. Ground truth is written to a separate hidden directory that is never inside
the work dir, and checkers read only from there; a model with a shell could in principle still look around the file system, so
tasks ask only about the fixture in the current directory.

## Tasks

| id | what | fixture | score |
|---|---|---|---|
| t1-log-triage | read-only: find three root causes in a ~2 MB log, with exact counts and first timestamps | seeded log, decoys | exact match per field |
| t2-multi-file-edit | rename a public function across a package and fix one seeded bug | 19 Python files | hidden tests, old name absent, untouched files unchanged |
| t3-media-qa | find a silent gap and a black segment in a 30 s clip and its loudness | ffmpeg-generated clip | defects within 0.5 s, loudness within 1 LU, no false defects |
| t4-research-summary | 300-word brief over six reports, five questions, two contradictions | generated documents | regex recall of 8 facts and 2 contradictions, plus blind rubric |
| t5-long-session | five dependent steps on one dataset; step 5 asks for facts from steps 1 and 2 | seeded messy CSV | per-step file checks and recall |

Every fixture comes from the `seed` in the task's `task.json` (`--seed` overrides it), so all arms and all runs see the same
data. Prompts are identical across arms and never mention an arm's tools.

For t5, the `default` arm starts a session and resumes it for steps 2 to 5. An arm with `"refresh_between_steps": true`
calls `leanmesh refresh --session <id> --headless --cap <N>` after each step (N is `bench_cap_tokens` in the task file, a
scaled-down value, reported with the results; the reason for the value is written next to it). If that emits
`.leanmesh/handoffs/<name>/BOOTSTRAP.md`, the next step opens a new session whose prompt is that bootstrap text followed by
the step prompt. The refresh command's own model calls (the handoff through `--resume`, the cheat card, the verification
questions and grading) are captured through a transparent wrapper around the `claude` binary, booked with the same
cumulative-to-delta rule, and added to the arm's totals and per-model usage. The leanmesh arm also gets `<repo>/bin` in front
of PATH (`path_prepend` in `arm.json`), which has the effect of the installer's link.

## Grading

`grade.py` builds a blinded bundle (random ids, arm and tool names replaced by `[tool]`), calls the grader model once per
task with the rubric and the ground truth, writes the scores, and only then joins the id-to-run mapping into
`grades/grades.csv`. `aggregate.py` adds the rubric mean to `results.csv` when that file exists.

## Files

`run.py`, `grade.py`, `aggregate.py`, `selftest.py`, `common.py`; `tasks/<id>/{task.json,make_fixture.py,check.py}`;
`arms/<arm>/{arm.json,setup.sh,teardown.sh,ARM.md}`. Outputs: `../raw/`, `../results.csv`, `../summary.md`, `../grades/`.
