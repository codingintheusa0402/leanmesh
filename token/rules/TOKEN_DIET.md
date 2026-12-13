## Token diet (LeanMesh)
- Keep the main context small. Big files, logs, long command output and broad searches go to a worker sub-agent or a
  script that returns a short summary. Read only the lines you need (offset/limit, grep first).
- Deterministic steps are code, not model turns: write or reuse a script for anything you would repeat.
- Route work by tier: lookups, tagging, log scanning and formatting go to `worker-haiku`; routine multi-step work goes
  to `worker-sonnet`; keep the top model for planning, hard reasoning and reviewing other workers' output. A worker
  that answers `ESCALATE: <reason>` goes one tier up.
- Polling and monitoring run as scripts (cron, launchd, systemd timers) that wake a session only when there is real
  work. Never run a loop that mostly finds nothing.
- Handoffs are lean: state, open items, decisions, files by path. Never a transcript, never copied file contents.
- QA is a gate script whose exit code decides (`leanmesh gate media|files|publish|all`). A gate that did not run counts as a failure, never as a pass.
- Reports are short: what is done, what the user must do (numbered), what is open.
- Check your spend with `leanmesh usage --days 1`; when the session context gets long, run `leanmesh refresh`.
