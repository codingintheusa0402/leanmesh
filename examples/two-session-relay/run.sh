#!/bin/sh
# Two-session relay example on a private tmux socket. Offline; skips with exit 0 when tmux is missing.
# `--live` has no effect here: the panes run a small stand-in, never a real session.
here="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
if ! command -v tmux >/dev/null 2>&1; then
  echo "SKIP two-session-relay: tmux not found"
  exit 0
fi
exec python3 "$here/demo.py"
