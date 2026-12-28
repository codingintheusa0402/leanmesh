# LeanMesh

Claude Code sessions that hand off to a fresh session before they get expensive, and switch only after the new one passes a quiz. Plus hard token caps, model routing and script gates.

한국어: [README.ko.md](README.ko.md) · Website: <https://codingintheusa0402.github.io/leanmesh/>

In a 24-module test job, LeanMesh sessions that refreshed themselves kept the same score as default Claude Code
(104 of 104 checks) and read 38% to 39% fewer cached tokens. They did not cost less: $2.35, $2.67 and $3.45 in three
runs, against $2.62 and $3.14 for two default runs. Six runs, no saving shown ([LONG.md](docs/benchmarks/LONG.md)).

In 189 session refreshes measured **in the private setup LeanMesh was ported from, not with LeanMesh itself**, sessions
over 300K tokens of context came back at a median 164,802 tokens, down from 401,095 (−59%). That is context size, not
cost. Counted in tokens processed, the refresh was repaid in a median 8.2 turns ([history/README.md](docs/benchmarks/history/README.md)).
On short single tasks it saves little: 7.3% fewer tokens processed and 3.7% higher cost than default Claude Code
([summary.md](docs/benchmarks/summary.md)).

![Terminal recording: medians of context before and after 189 session refreshes from the private source setup, then a capped role call stopped at its token cap](docs/assets/hero.gif)

*Left: `refresh_bars.py` drawing the median context sizes of 189 session refreshes from the published CSV (measured in the private setup LeanMesh was ported from, not with LeanMesh; context size, not cost). Right: the offline `log-triage` example (stub `claude`), where a role call is stopped at its token cap with exit code 3.*

## Refresh by itself

Opt in per project, inside tmux:

```sh
leanmesh auto on      # off again: leanmesh auto off
leanmesh auto status  # on or off here, and the cap in use
```

When a turn ends over `session_context_cap`, the old session writes a handoff, a new session starts in a new tmux
window, is quizzed on the handoff there, and your view moves to it only if it passes. The old session stays open.

- It never acts mid-turn, over unsent text, or while background tasks or scheduled wakeups exist.
- It never answers a trust or permission question for you. If a step waits on one, it gives up and tells you.
- On failure you keep the old session; it waits 30 minutes before retrying and stops after 3 failures.
- `auto on` adds a Stop hook and one permission rule (edits under `.leanmesh/handoffs/`) to
  `.claude/settings.local.json`; `auto off` and `uninstall` remove them.
- Measured in three runs that refreshed ([LONG.md](docs/benchmarks/LONG.md)): same score, 38% to 39% fewer cached
  tokens read, and no lower cost ($2.35, $2.67 and $3.45 against $2.62 and $3.14 for two default runs).
- In one earlier run the quiz blocked the refresh. That was a grading error, fixed in 1.1.1 together with a handoff
  that dropped a fact ([what went wrong](docs/benchmarks/quiz-diagnosis/README.md)). A failed mark is now rechecked
  once by `quiz_review_model`, and `quiz.json` next to the handoff shows the questions, answers and grades.
- Set the cap well above what a fresh session already holds. A new session that is already over the cap after its
  first turn is not refreshed again; it tells you to raise the cap.
- Outside tmux it does nothing; the first time a turn ends over the cap it says so, once per session. A session that was already open when you ran `auto on`
  picks the hook up after a restart.
- Config keys: `auto_backoff_minutes` (30), `auto_max_failures` (3), `auto_step_timeout` (600 seconds for each of
  the handoff, loading and quiz steps) and `auto_claude_args` (extra arguments for the new `claude`). The new session
  uses the old one's model and permission mode.

## What the data says

- **Refresh pays on big contexts, and only there.** In 189 session refreshes from the private source setup (not LeanMesh itself), sessions over 300K tokens went from
  a median 401,095 to 164,802 tokens of context (−59%, size, not cost) and repaid the refresh in a median 8.2 turns, counted in tokens processed. Between 200K and
  300K the median break-even was 19.9 turns. Under 100K, 7 of 7 refreshes made the context bigger
  ([history/README.md](docs/benchmarks/history/README.md)).
- **Long session, refreshed by LeanMesh: smaller context, same score, no lower cost.** Three refreshed runs cost
  $2.35, $2.67 and $3.45 against $2.62 and $3.14 for two default runs, with 38% to 39% fewer cached tokens read. Two
  default runs with almost the same tokens differ by 20% in cost ([LONG.md](docs/benchmarks/LONG.md)).
- **Short tasks: little to gain.** On five small benchmark tasks (same model, same prompts, 20 runs), LeanMesh
  processed 7.3% fewer tokens than default Claude Code but cost 3.7% more, and two of the five tasks were losses
  ([summary.md](docs/benchmarks/summary.md)).
- **Real history, one user: mixed and not causal.** Context per response fell 30% and total tokens per prompt fell 20%,
  but new (uncached) tokens per prompt rose 38% ([before_after.md](docs/benchmarks/history/before_after.md)). The
  workload grew a lot in the same weeks and the decline started before the first rule landed.

Install it if you run long or multi-day sessions, several sessions at once, or automation that needs hard budgets.
Skip it if you mostly run short one-off tasks: default Claude Code is already lean there.

## Install

One command (macOS or Linux). It clones the repository, links the `leanmesh` command into `~/.local/bin`, and runs
`leanmesh init --project` in the directory you start it from:

```sh
curl -fsSL https://raw.githubusercontent.com/codingintheusa0402/leanmesh/main/install/install.sh | sh
```

Installer options: `--user` (install into `~/.claude` instead of the project), `--no-init`, `--dry-run`, `--uninstall`.

As a Claude Code plugin (adds the `leanmesh` skill; the command and `init` still come from the installer):

```sh
claude plugin marketplace add https://github.com/codingintheusa0402/leanmesh
claude plugin install leanmesh@leanmesh
```

What `leanmesh init --project` writes (see it first with `leanmesh init --project --dry-run`):

- a token-diet rules block in `CLAUDE.md`, between markers
- three worker agents in `.claude/agents/` (`worker-haiku`, `worker-sonnet`, `worker-opus`)
- the `leanmesh` skill in `.claude/skills/leanmesh/`
- a starter config in `.leanmesh/config.json`
- an install manifest in `.leanmesh/install-manifest.json` that records every change

Optional: `--with-tmux-guard`, `--with-statusline`. `leanmesh uninstall` reverses exactly what the manifest recorded.

Requirements: Python 3.9+ (standard library only) and the `claude` CLI; the installer also needs `git`. Optional: `tmux` (relay, interactive refresh, `auto`),
`ffmpeg` and `ffprobe` (media gate).

## Benchmark

Five synthetic tasks, two arms (default Claude Code vs LeanMesh installed at project scope), two runs each, same model
(`claude-sonnet-5-5`), headless. Means of 2 runs; negative is fewer tokens, lower cost, less time.

| Task | Tokens processed | Cost | Time | Result |
|---|---:|---:|---:|---|
| Log triage | +3.7% | +6.5% | +3.9% | LOSS |
| Multi-file edit | +4.1% | +6.7% | -4.2% | LOSS |
| Media QA | -13.5% | -8.7% | -37.5% | WIN |
| Research summary | -29.9% | +20.8% | -37.6% | MIXED |
| Five-step long session | +2.3% | -5.5% | -14.0% | TIE |
| **Overall** | **-7.3%** | **+3.7%** | **-20.0%** | **break-even** |

Source: [summary.md](docs/benchmarks/summary.md). "Tokens processed" = input + output + cache writes + cache reads. Uncached
("new") tokens rose 13.9% overall ([summary.md](docs/benchmarks/summary.md)).

- Log triage and multi-file edit: the rules add overhead, and default Claude Code already greps instead of reading
  whole files.
- Media QA: one gate script replaces hand-written `ffmpeg` calls.
- Research summary: fewer tokens and turns, higher cost. In one of its two runs the preset handed work to a
  `worker-sonnet` sub-agent, which cost more.
- Long session: the scaled-down refresh cap never triggered, so this task measured rule overhead only.

Full write-up: [REPORT.md](docs/benchmarks/REPORT.md). Per-run data: [results.csv](docs/benchmarks/results.csv).
Raw streams: [docs/benchmarks/raw/](docs/benchmarks/raw/). To re-run (needs a signed-in `claude` CLI; makes real calls):

```sh
cd docs/benchmarks/harness && python3 run.py --tasks t1,t2,t3,t4,t5 --arms default,leanmesh --runs 2 --model claude-sonnet-5-5 && python3 aggregate.py
```

## Real history

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/benchmarks/history/context_per_turn_dark.png">
  <img alt="Weekly main-session context per response for one user, falling from week 40 to week 50" src="docs/benchmarks/history/context_per_turn_light.png">
</picture>

Context per response, one user on one machine. Observational: nothing was held constant, prompts per week went from
719 to 2,418 between the comparison windows ([before_after.md](docs/benchmarks/history/before_after.md)), and the
decline starts before the first rule landed. Read the caveats in [history/README.md](docs/benchmarks/history/README.md)
before quoting it.

Session refreshes in the private source setup (not LeanMesh), by context size before the refresh
([history/README.md](docs/benchmarks/history/README.md), data: [refresh_events.csv](docs/benchmarks/history/refresh_events.csv)):

| Context before | Refreshes | Median before | Median after | Did not get smaller | Median break-even |
|---|---:|---:|---:|---:|---:|
| under 100K | 7 | 89,965 | 125,256 | 7 of 7 | never |
| 100K–200K | 79 | 154,269 | 134,561 | 35 of 79 | 42.6 turns |
| 200K–300K | 32 | 241,224 | 168,992 | 3 of 32 | 19.9 turns |
| over 300K | 71 | 401,095 | 164,802 | 1 of 71 | 8.2 turns |

A refresh itself processed a median of 1,638,239 tokens ([history/README.md](docs/benchmarks/history/README.md)).
Refreshes started by a nightly schedule often did not shrink the context, so LeanMesh works from a context cap and
has no schedule.

## What you get

**Token tools**
- `leanmesh usage --days 7 --by day|session|model` reads token totals from Claude Code transcripts.
- `leanmesh watch budget` compares today's tokens with `day_budget_tokens` and exits 3 when over.
  `leanmesh watch session --latest` checks one session against `session_context_cap` and can write a refresh request
  or send `/compact` to a named tmux pane. `watch log` and `watch report` keep a per-role log of headless calls.
- `leanmesh run-role <role> --in <files> --out <file>` makes one headless `claude -p` call with the role's model,
  token cap, timeout, max turns and tool list. It stops the call when the cap is passed (exit 3).
- `leanmesh statusline` prints one line for Claude Code's `statusLine` setting: session context and today's tokens.

**Roles**
- Three worker sub-agents: `worker-haiku` (lookups, tagging, log scanning), `worker-sonnet` (routine multi-step work),
  `worker-opus` (planning, hard debugging, verification). A worker that cannot finish replies `ESCALATE: <reason>`
  and the task goes one tier up. See [roles/ROUTING.md](roles/ROUTING.md).
- Four role cards for `run-role` in `roles/cards/`: researcher, summarizer, reviewer, qa.
- The rules block in [token/rules/TOKEN_DIET.md](token/rules/TOKEN_DIET.md): small main context, scripts for
  deterministic steps, routing by tier, lean handoffs, gates decide QA.

**Multi-session (mesh)**
- `leanmesh relay -t <pane> "text"` types a prompt into a named tmux pane only when its input box is empty. It refuses
  if someone has an unsent draft there.
- `leanmesh cheatcard --handoff <HANDOFF.md>` builds `CHEATCARD.md` from your rule files and a handoff.
- `leanmesh refresh --latest --cap <N>` swaps a long session for a fresh one: it asks the old session for a handoff,
  builds a cheat card and a bootstrap prompt, and (headless only) quizzes the new session before you switch.
- `leanmesh auto on | off | status` does that swap by itself inside tmux when a turn ends over the cap
  ([Refresh by itself](#refresh-by-itself)).

**Gates**
- `leanmesh gate media <file>`: silence, black frames, loudness, peak and duration checks with `ffprobe`/`ffmpeg`.
- `leanmesh gate files <spec.json>`: declarative file checks.
- `leanmesh gate publish --root <dir> --words <file>`: scan a tree for forbidden words and secret-shaped strings.
- `leanmesh gate all`: run every gate in the config's `gates` list. A gate that cannot run counts as a failure.

**Guards**
- `leanmesh tmux-guard`: a `PreToolUse` hook that refuses `kill-server`, `kill-session`, `pkill tmux` and
  `killall tmux` against the shared tmux server.
- `leanmesh secretmask`: masks token-shaped strings from stdin to stdout.

Every config key is listed with a one-line comment in [leanmesh.example.json](leanmesh.example.json). Later wins:
built-in defaults, `~/.config/leanmesh/config.json`, the project's `.leanmesh/config.json`, then an environment
variable `LEANMESH_<KEY>` (for example `LEANMESH_SESSION_CONTEXT_CAP=200000`).

## How it works

```mermaid
flowchart LR
  S[Claude Code session] --> R[Rules and routing]
  R --> W[Worker sub-agents]
  R --> C[Capped role calls]
  W --> G[Script gates]
  C --> G
  S -. context over cap .-> D[Watchdog]
  D --> F[Refresh: handoff]
  F --> K[Cheat card]
  K --> N[Fresh session]
```

- The rules block tells the main session to keep its context small and to hand bulk work to a cheaper tier.
- Capped role calls run headless with a hard token cap; the process is stopped once the cap is passed.
- Gates are scripts. Their exit code decides pass or fail, not a model's opinion.
- The watchdog measures context from the transcript. Over the cap, it writes a refresh request (or sends `/compact`).
- `refresh` asks the old session for a handoff, builds a cheat card, and starts the next session from both.

## Examples

Each runs offline (the first one uses a stub `claude`):

- [examples/log-triage](examples/log-triage/README.md): one capped role call, then the cap stopping an oversized call
  (exit 3). `sh examples/log-triage/run.sh`
- [examples/media-qa](examples/media-qa/README.md): `gate media` on a clean clip (PASS) and one with a silent gap
  (FAIL). Needs `ffmpeg`; prints `SKIP` without it. `sh examples/media-qa/run.sh`
- [examples/two-session-relay](examples/two-session-relay/README.md): `relay` between two panes on a private tmux
  socket, including a refused relay over an unsent draft. `sh examples/two-session-relay/run.sh`

## FAQ

**Does it save tokens?**
Not on short tasks. Our benchmark is break-even overall and loses on two of five tasks. The case for it is long
sessions, parallel sessions and budgets for automation. See [REPORT.md](docs/benchmarks/REPORT.md).

**Why refresh on a cap and not on a schedule?**
In the real data, small contexts got bigger after a refresh, and scheduled refreshes often did not shrink anything.
A refresh only paid off clearly on large contexts.

**Does it send data anywhere?**
No. LeanMesh makes no network calls of its own and has no telemetry. It runs the `claude` CLI you already use. The
installer runs `git clone` once. `alert_cmd` in the config runs only a command you set.

**How does the cap stop a call?**
`run-role` reads token usage per message while the call streams. When processed tokens pass `cap_tokens`, it stops
the process and exits 3. The last message before the stop can take it somewhat over the cap.

**Does it work with other coding agents?**
No. Claude Code only.

**How do I uninstall?**
`leanmesh uninstall` in the project (or `leanmesh uninstall --user`). It reverses what `init` recorded. The installer's
`--uninstall` option also removes the command link; it leaves the clone in `~/.leanmesh` for you to delete.

**How does it relate to Mesh for Claude Code?**
[Mesh for Claude Code](https://github.com/codingintheusa0402/mesh-for-claude-code) is a separate, optional desktop app
for running many sessions. LeanMesh is the command-line preset and does not need it.

## Limitations

- Not measured: other token-saving tools (context-mode, ruflo) were not run through this harness.
- Not measured: tasks with very large inputs.
- The long-session result is 6 runs (2 default, 4 LeanMesh, of which 3 refreshed) on one synthetic job, and default Claude Code never compacted in it (its context window was 1,000,000 tokens). Not measured: refresh against auto-compact, longer jobs, other models.
- Not measured: more than 2 runs per cell, so small differences may not repeat.
- The real-history and refresh data come from one user's setup. They are observational.
- Only 2 real refreshes used a cheat card. That is too few to conclude anything.
- Maturity: the rules, role agents, session refresh and gate pattern were ported from a private setup in daily use for
  several weeks. The token watchdog, hard-capped role runner and cheat cards are days old. All of it was rewritten as
  standalone code for this release; it has unit tests but few users.
- The plugin works in Claude Code; claude.ai's plugin directory refuses plugins that ship a `bin/` folder (the validator says so), and LeanMesh does.
- `leanmesh refresh` runs its verify step in headless mode only. `leanmesh auto` quizzes the new session in its tmux window and needs tmux.
- macOS and Linux. Claude Code only.

## Contributing, security, license

See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) (how to
report a vulnerability) and [CHANGELOG.md](CHANGELOG.md). License: [MIT](LICENSE).

Credits: built on Claude Code's headless mode, sub-agents, hooks and plugin system. The benchmark harness, raw data and
chart script are in [docs/benchmarks/](docs/benchmarks/) so anyone can check or redo the numbers.
