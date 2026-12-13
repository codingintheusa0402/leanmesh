#!/usr/bin/env python3
"""leanmesh relay: type a prompt into another Claude Code session's tmux pane, but only when its input box is empty.

  leanmesh relay -t PANE [-L SOCKET] [--wait SECONDS] [--dry-run] [--no-enter] [TEXT | < text]
  leanmesh relay -t PANE [-L SOCKET] --check        print the unsent text in the box

The pane must be named explicitly with -t; nothing is ever guessed. If someone has typed text that is not sent yet, the
relay waits up to --wait seconds for the box to clear and otherwise refuses, so their draft is never mixed with or
replaced by the relayed text. The text goes in as one bracketed paste, then Enter.
Exit codes: 0 sent (or empty box with --check), 2 pane not found / bad input, 3 refused because the box is not empty.
"""
import argparse
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import lm_common as lm  # noqa: E402

ANSI = re.compile(r"\x1b\[[\d;]*m")
DIM_START = re.compile(r"^(\x1b\[[\d;]*m)*\x1b\[(2|3)m")   # placeholder hints are drawn dim or italic: not a draft
LIST_ROW = re.compile(r"\s[◯●○◉]")     # a selection list row (marker + circle) is not the input box


def _tmux(socket, *args, inp=None):
    cmd = ["tmux"] + (["-L", socket] if socket else []) + list(args)
    try:
        r = subprocess.run(cmd, input=inp, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def draft(pane, socket=None, prompt_char="❯"):
    """Unsent text in the pane's input box: '' when empty, None when the pane does not exist."""
    out = _tmux(socket, "capture-pane", "-p", "-e", "-t", pane)
    if out is None:
        return None
    lines = out.split("\n")[::-1]
    line = None
    for raw in lines:
        plain = ANSI.sub("", raw)
        if prompt_char in plain and not LIST_ROW.search(plain[plain.index(prompt_char) + 1:][:3]):
            line = raw
            break
    if line is None:
        return ""
    after = line[line.index(prompt_char) + len(prompt_char):]
    after = re.sub(r"^[  ]", "", after)
    if DIM_START.match(after):
        return ""
    return ANSI.sub("", after).strip()


def inject(pane, text, socket=None, wait=0, enter=True, prompt_char="❯", dry=False):
    """-> (ok, why). Sends only when the input box is empty, waiting up to `wait` seconds for it to clear."""
    t0 = time.time()
    while True:
        d = draft(pane, socket, prompt_char)
        if d is None:
            return False, "pane not found"
        if not d:
            break
        if time.time() - t0 >= wait:
            return False, "input box is not empty (unsent text): refusing to mix into it"
        time.sleep(0.5)
    if dry:
        return True, "dry run: box empty, would send %d chars" % len(text)
    buf = "leanmesh-relay-%d" % os.getpid()
    if _tmux(socket, "load-buffer", "-b", buf, "-", inp=text) is None:
        return False, "tmux load-buffer failed"
    _tmux(socket, "paste-buffer", "-p", "-d", "-r", "-b", buf, "-t", pane)
    if enter:
        time.sleep(0.5)
        _tmux(socket, "send-keys", "-t", pane, "Enter")
    return True, "sent"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="leanmesh relay", description="relay a prompt into a named tmux pane")
    ap.add_argument("-t", "--target", required=True, help="tmux pane (e.g. %%3 or session:window.pane)")
    ap.add_argument("-L", "--socket", help="tmux socket name (default: the default server)")
    ap.add_argument("--wait", type=float, default=0, help="seconds to wait for a non-empty input box to clear")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-enter", action="store_true")
    ap.add_argument("--check", action="store_true", help="only print the unsent text in the box")
    ap.add_argument("text", nargs="*")
    a = ap.parse_args(argv)
    cfg = lm.load_config()
    pc = cfg["relay_prompt_char"]
    socket = a.socket or cfg.get("tmux_socket") or None
    if a.check:
        d = draft(a.target, socket, pc)
        print(d or "")
        return 2 if d is None else 3 if d else 0
    text = " ".join(a.text) if a.text else sys.stdin.read().rstrip("\n")
    if not text:
        print("relay: no text", file=sys.stderr)
        return 2
    ok, why = inject(a.target, text, socket, a.wait, not a.no_enter, pc, a.dry_run)
    print(why, file=sys.stdout if ok else sys.stderr)
    return 0 if ok else 2 if why == "pane not found" else 3


if __name__ == "__main__":
    sys.exit(main())
