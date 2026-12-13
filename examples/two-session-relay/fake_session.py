#!/usr/bin/env python3
"""A stand-in for an interactive session: shows a prompt, echoes what is typed, reports each submitted line."""
import sys

name = sys.argv[1] if len(sys.argv) > 1 else "session"
print("[%s] ready" % name, flush=True)
while True:
    try:
        line = input("❯ ")
    except EOFError:
        break
    print("[%s] got: %s" % (name, line), flush=True)
