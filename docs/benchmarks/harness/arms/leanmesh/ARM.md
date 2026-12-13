# Arm: leanmesh

The preset installed at project scope: `<repo>/bin/leanmesh init --project`, executed inside the fresh work dir after
the fixture is written. Everything it adds lives under the work dir (`.claude/`, the instructions file, `.leanmesh/`).
The run flags are identical to the default arm, so only the work dir contents differ.

For task t5 the runner also calls, after every step, `leanmesh refresh --session <id> --headless --cap <N>`
(N = `bench_cap_tokens` in the task file, with the reason written next to it). When that command emits a new
`.leanmesh/handoffs/<name>/BOOTSTRAP.md`, the next step starts a new session whose prompt is the bootstrap text
followed by the step prompt.

Command search path: the runner puts `<repo>/bin` in front of PATH in the child environment of this arm (`path_prepend`
in `arm.json`; `env.json` records it), so `leanmesh` is callable by name inside a run. That is the effect of the installer's
link into a bin folder on PATH; nothing else on the machine changes. The default arm has no such entry.

Version: the commit of this repository at benchmark time (recorded by the runner in `env.json` as `harness_commit` when
the folder is a git checkout).
