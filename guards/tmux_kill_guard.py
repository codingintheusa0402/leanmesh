#!/usr/bin/env python3
"""tmux kill guard: refuse commands that would end the whole shared tmux server or one of its sessions.

  As a Claude Code PreToolUse hook (matcher "Bash"):  tmux_kill_guard.py --hook   (hook JSON on stdin)
  As a check of one tmux argv:                         tmux_kill_guard.py --argv <tmux args...>   (exit 1 = refused)

Refused: the tmux "kill-server" / "kill-session" subcommands unless an explicit, non-default socket is named with
-L <name>; and pkill / killall aimed at tmux. Set LEANMESH_ALLOW_TMUX_KILL=1 to allow everything.
"""
import json
import os
import re
import shlex
import sys

KILL_SUBCOMMANDS = ("kill-server", "kill-session")
KILL_WORD = re.compile(r"\bkill-(server|session)\b")
PROC_KILL = re.compile(r"\b(pkill|killall)\b[^\n;|&]*\btmux\b")
REASON = ("Refused by the LeanMesh tmux guard: this would end a shared tmux server or session that other work runs in. "
          "Use a private socket (tmux -L <name> ...) for tests, or close only your own window (kill-window -t <yours>). "
          "Override: LEANMESH_ALLOW_TMUX_KILL=1.")


def _private_socket(tokens):
    for i, t in enumerate(tokens):
        if t == "-L" and i + 1 < len(tokens):
            return tokens[i + 1] not in ("", "default")
        if t.startswith("-L") and len(t) > 2:
            return t[2:] != "default"
    return False


def refused_argv(args):
    """True when a tmux argv would kill the default server or one of its sessions."""
    if not any(a in KILL_SUBCOMMANDS for a in args):
        return False
    return not _private_socket(args)


def refused_text(cmd):
    """The offending segment of a shell command line, or None."""
    for seg in re.split(r"\n|;|&&|\|\||\|", cmd):
        if PROC_KILL.search(seg):
            return seg.strip()[:160]
        if KILL_WORD.search(seg):
            try:
                tokens = shlex.split(seg, comments=False)
            except ValueError:
                tokens = seg.split()
            if not _private_socket(tokens):
                return seg.strip()[:160]
    return None


def hook_decision(event):
    """None to allow, or the PreToolUse deny payload."""
    if event.get("tool_name") != "Bash":
        return None
    seg = refused_text(str((event.get("tool_input") or {}).get("command", "")))
    if not seg:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": REASON + " Offending part: " + seg}}


def main(argv):
    if os.environ.get("LEANMESH_ALLOW_TMUX_KILL") == "1":
        return 0
    if argv[:1] == ["--argv"]:
        if refused_argv(argv[1:]):
            print(REASON, file=sys.stderr)
            return 1
        return 0
    if argv[:1] == ["--hook"]:
        try:
            event = json.load(sys.stdin)
        except ValueError:
            return 0
        out = hook_decision(event)
        if out:
            print(json.dumps(out))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
