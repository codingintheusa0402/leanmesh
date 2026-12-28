# Changelog

All notable changes are documented here. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## 1.1.1 (2026-12-18)

- Fixed: the refresh quiz could fail a session whose answers were right. The grader now reads the cheat card and the
  handoff, the question prompt asks only for facts written there, and a failed mark is checked once by
  `quiz_review_model` (new config key, default `sonnet`; `""` turns the check off).
- Fixed: a handoff could point to an earlier handoff for a fact instead of carrying it, and the fact was lost two
  refreshes later. The handoff prompt now asks for a file that stands alone.
- Both were found in three short reruns: `docs/benchmarks/quiz-diagnosis/`.
- Two more long-session runs on 1.1.1 (`docs/benchmarks/LONG.md`): both refreshed twice and kept the score; cost was
  not lower than default. README and site now say so.

## 1.1.0 (2026-12-17)

- Long-session benchmark with its plan published before the first run: `docs/benchmarks/LONG.md`.
- A blocked refresh now leaves `quiz.json` (questions, answers, grades) next to the handoff.
- Helper calls log the cost the CLI reports (`cost_usd` in the usage log row).
- `leanmesh auto on | off | status`: opt-in Stop hook that refreshes a session over the context cap in a new tmux
  window and switches only when the new session passes a quiz. New config keys: `auto_backoff_minutes`,
  `auto_max_failures`, `auto_step_timeout`, `auto_claude_args`. `leanmesh uninstall` in a project also removes the
  hook.
- Refresh figures now state that they were measured in the private source setup, and are context size, not cost.
- Project website (`docs/index.html`, served by GitHub Pages), social preview image and light/dark, desktop/iPhone screenshots under `docs/assets/`, and `docs/assets/render_site.py` to regenerate them.

## [1.0.0] - 2026-12-13

### Added
- `leanmesh` command-line entry point with `--version` and `help`.
- Token tools: `usage` (tokens by day, session or model from Claude Code transcripts), `watch` (day budget and
  per-session context cap), `run-role` (one capped headless call per role), `statusline`.
- Token-diet rules block, written into a project's `CLAUDE.md` between markers by `init`.
- Three worker sub-agent tiers (`worker-haiku`, `worker-sonnet`, `worker-opus`), four role-card templates
  (researcher, summarizer, reviewer, qa) and a routing guide.
- Multi-session helpers: `relay` (type into another tmux pane only when its input box is empty), `cheatcard`
  (build `CHEATCARD.md`), `refresh` (swap a long session for a fresh one).
- Guards: `tmux-guard` PreToolUse hook (refuses commands that kill the shared tmux server) and `secretmask`
  (mask token-shaped strings).
- `init` and `uninstall` with an install manifest that records every change; `init` installs the rules block, the
  worker agents, the `leanmesh` skill folder (`--no-skill` to skip) and a starter config, and optionally the tmux
  guard hook and the statusline (`--with-tmux-guard`, `--with-statusline`); `--dry-run` lists what it would do.
- Script QA gates: `gate media`, `gate files`, `gate publish` and `gate all` (a gate that cannot run counts as a
  failure); `gate all` reads the `gates` list of the config.
- `leanmesh.example.json`: every config key with a one-line comment.
- One-command installer for macOS and Linux (`install/install.sh`).
- Claude Code plugin manifest, plugin marketplace manifest and the `leanmesh` skill.
- Offline examples: log triage, media QA, two-session relay.
- Unit tests for core and edge scripts, and a continuous-integration workflow for Linux and macOS.
- Benchmark harness under `docs/benchmarks/harness/`, with the results of 20 runs (`docs/benchmarks/REPORT.md`),
  the anonymised real-usage history and refresh data (`docs/benchmarks/history/`) and `refresh_bars.py`.
- English and Korean README, hero recording (`docs/assets/hero.gif`), research notes (`docs/research/`).
- Community files: contributing guide, code of conduct, security policy, issue and pull-request templates, license.
