# Contributing

Thanks for helping. LeanMesh stays small on purpose, so read this before a large change.

## Ground rules

- Runtime is Python 3.9+ standard library and POSIX shell. No third-party packages, no network calls, no telemetry.
- Optional tools (tmux, ffmpeg, gitleaks) must degrade gracefully: skip with a clear message, never crash.
- Everything is configurable; no hardcoded user paths, accounts or hostnames. Examples use `~/project` or `/tmp/demo`.
- Docs describe only what is implemented and tested. No numbers or savings claims without a published benchmark.
- Never put secrets, personal data or private project names in code, tests, fixtures or commit messages.

## Setup and tests

```
git clone <your fork>
cd leanmesh
python3 -m unittest discover -s tests
for d in examples/*/; do [ -f "$d/run.sh" ] && sh "$d/run.sh"; done
```

Tests run offline and never call a real `claude`: they use a stub (`tests/stub/claude`, `examples/_stub/claude`).
Tests that touch tmux use a private socket and shut down only that socket; never run anything against a live tmux server.
Tests needing ffmpeg or tmux skip when the tool is missing.

## Pull requests

1. One focused change per pull request, with a test.
2. Update the README or docs and `CHANGELOG.md` (under "Unreleased") in the same pull request.
3. Run the whole suite and the publish gate locally before pushing.
4. Describe what changed and how you checked it.

## Reporting bugs and ideas

Use the issue templates. For security problems follow `SECURITY.md` instead.
