#!/usr/bin/env python3
"""Neutral recorders used in both arms. They never change what the session does.

  hooks.py stop STATE_DIR      Stop hook: count the turn and keep the last reply      -> <session>.stop.json
  hooks.py status STATE_DIR    statusLine command: keep the CLI's own cost and context -> <session>.status.json
"""
import json
import os
import re
import sys

kind, state = sys.argv[1], sys.argv[2]
try:
    data = json.load(sys.stdin)
    sid = re.sub(r"[^A-Za-z0-9-]", "", data["session_id"])
except (ValueError, KeyError, TypeError):
    sys.exit(0)
os.makedirs(state, exist_ok=True)
path = os.path.join(state, "%s.%s.json" % (sid, kind))
if kind == "stop":
    try:
        n = json.load(open(path))["n"]
    except (OSError, ValueError, KeyError):
        n = 0
    busy = len([t for t in data.get("background_tasks") or [] if t.get("status") not in ("completed", "failed", "killed")])
    data = {"n": n + 1, "text": data.get("last_assistant_message") or "", "background": busy}
tmp = path + ".tmp"
with open(tmp, "w") as f:
    json.dump(data, f)
os.replace(tmp, path)
