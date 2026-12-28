# Long-session benchmark

Does refreshing a long session cost less than letting Claude Code manage its own context? One interactive session
works through a fixed script: an opening prompt with standing rules, 24 modules to review and fix (each about 1,000
lines, read in full), and a memory probe after every 8th module.

| Arm | Setup |
|---|---|
| `default` | plain Claude Code; it compacts by itself when its context window fills |
| `leanmesh` | `leanmesh init --project` + `leanmesh auto on`, `session_context_cap` at its default (150,000) |

## Plan, written before the first run (2026-12-17)

- Model `claude-sonnet-5-5` in both arms, 2 runs per arm, order: default, leanmesh, leanmesh, default.
- Same flags, same prompts, same 8-second pause between turns, same recorder hooks (`hooks.py`) in both arms.
- No setting is changed after seeing a result. A failed run stays in the data.
- Reported per run: cost as the CLI reports it (all sessions of the run plus LeanMesh's helper calls), tokens by
  component from the transcripts, score, refreshes, compactions, wall time.
- Score: per module the test passes, the reply names the fixed function, the deprecated count is right and the
  CHANGES.log line is right; per probe the function and the conversation-only release code are right; tests/ and
  vendor/ untouched.
- The script was sized by budget: 24 modules take a default session to roughly 275K tokens of context. A longer or
  shorter job would give a different answer, and so would other kinds of work.

## Run it

```sh
python3 run_long.py --arm default --run 1
python3 run_long.py --arm leanmesh --run 1
python3 aggregate_long.py
```

Options of `run_long.py`: `--steps N` (modules, default 24), `--cap N` (`session_context_cap` for the leanmesh arm,
default 150,000), `--model`, `--seed` (default 606) and `--out` (default `../../raw-long`). The benchmark used the
defaults; the [quiz-diagnosis](../../quiz-diagnosis/README.md) reruns used 8 modules and `--cap 60000`.

Needs `tmux` and a signed-in `claude`. Work folders are created under `/private/tmp/leanmesh-long/`; the script answers
the folder-trust question for the folder it has just generated, and nothing else.
