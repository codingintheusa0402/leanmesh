---
name: leanmesh
description: Use when work needs a QA gate (media, files, publish), a capped one-shot role call, a long session that should be refreshed, or a token usage report. Calls the leanmesh command-line tool.
---

# LeanMesh

Use the `leanmesh` command (it is on PATH when the plugin is enabled or the installer ran). Let exit codes decide, not your own reading of the output.

## Gates: run before calling work done

- `leanmesh gate media <file> [--json]` checks a clip: audio present, dead air, black frames, loudness, true peak.
- `leanmesh gate files <spec.json>` checks declared files (exists, size, regex, JSON keys, a command exits 0).
- `leanmesh gate publish --words <file>` scans the tree for forbidden words and secret-shaped strings.
- `leanmesh gate all` runs every gate listed in the config.

Exit 0 = pass, 1 = fail, 2 = could not run. Treat 2 as a failure: fix the setup, do not skip the gate.

## Capped helper calls

`leanmesh run-role <role> ...` runs one headless call with a hard token cap, timeout and tool allow-list. Use it for routine, bounded work (summarize a log, triage, classify) instead of doing it in the main context. Exit 3 means the cap stopped it: narrow the input or split the job rather than raising the cap.

## Long sessions

When the context is large, `leanmesh refresh --latest` writes a handoff and a cheat card and prints how to start a fresh session. Use `--force` only when asked.

## Usage

`leanmesh usage --days 7 --by day|session|model` reports token use from local transcripts.

Run `leanmesh --help` for flags. Do not edit `.leanmesh/` state files by hand.
