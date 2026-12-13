#!/usr/bin/env python3
"""leanmesh statusline: one line for Claude Code's statusLine setting.

Claude Code runs the statusLine command with a JSON object on stdin (it carries transcript_path and session_id).
Output: "ctx <context of the latest message> / <cap> · today <tokens across all transcripts today>".
Today's total is cached in the user state dir for statusline_cache_s seconds, so a redraw stays cheap.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import lm_common as lm  # noqa: E402


def today_total(cfg):
    cache = os.path.join(lm.state_dir(user=True), "statusline-today.json")
    day = lm.start_of_day().strftime("%Y-%m-%d")
    c = lm._read_json(cache, {})
    if c.get("day") == day and time.time() - c.get("at", 0) < float(cfg["statusline_cache_s"]):
        return c.get("total", 0)
    since = lm.start_of_day()
    recs = lm.usage_records(lm.transcript_files(lm.projects_root(cfg), None, since), since)
    total = sum(lm.totals(r)[1] for r in recs.values())
    lm.save_json(cache, {"day": day, "at": time.time(), "total": total})
    return total


def line(event, cfg):
    path = event.get("transcript_path") or (lm.find_session(cfg, event["session_id"]) if event.get("session_id") else None)
    ctx = lm.session_context(path) if path else None
    cap = int(cfg["session_context_cap"])
    left = "ctx %s / %s" % (lm.fmt_tokens(ctx), lm.fmt_tokens(cap)) if ctx is not None else "ctx -"
    if ctx is not None and ctx > cap:
        left += " (over cap)"
    return "%s · today %s" % (left, lm.fmt_tokens(today_total(cfg)))


def main():
    try:
        event = json.loads(sys.stdin.read() or "{}") if not sys.stdin.isatty() else {}
    except ValueError:
        event = {}
    cwd = (event.get("workspace") or {}).get("current_dir") or event.get("cwd") or os.getcwd()
    print(line(event, lm.load_config(cwd)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
