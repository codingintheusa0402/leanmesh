#!/usr/bin/env python3
"""leanmesh usage: token totals from Claude Code transcripts, grouped by day, session or model.

  leanmesh usage [--days N] [--by day|session|model] [--project DIR] [--json]

Columns: input, output, cache_creation, cache_read, new (= input + output + cache_creation), total (all four),
messages, peak_context (largest single-message context), sidechain (tokens from sub-agents).
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import lm_common as lm  # noqa: E402

FIELDS = ("input", "output", "cache_creation", "cache_read")


def aggregate(recs, by):
    groups = {}
    for r in recs.values():
        if by == "day":
            key = r["ts"].strftime("%Y-%m-%d")
        elif by == "session":
            key = r["session"]
        else:
            key = r["model"]
        g = groups.setdefault(key, dict.fromkeys(FIELDS + ("new", "total", "messages", "peak_context", "sidechain"), 0))
        for f in FIELDS:
            g[f] += r[f]
        new, tot = lm.totals(r)
        g["new"] += new
        g["total"] += tot
        g["messages"] += 1
        if r["sidechain"]:
            g["sidechain"] += tot
        else:
            g["peak_context"] = max(g["peak_context"], lm.context_of(r))
    return groups


def collect(cfg, days, project=None, stats=None):
    since = lm.start_of_day(max(0, days - 1))
    files = lm.transcript_files(lm.projects_root(cfg), project, since)
    return lm.usage_records(files, since, stats), len(files)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="leanmesh usage", description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=7, help="today plus the N-1 days before it (local time)")
    ap.add_argument("--by", choices=("day", "session", "model"), default="day")
    ap.add_argument("--project", help="only this project's transcripts (its directory)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    cfg = lm.load_config()
    t0 = time.time()
    stats = {}
    recs, nfiles = collect(cfg, a.days, a.project, stats)
    groups = aggregate(recs, a.by)
    grand = dict.fromkeys(FIELDS + ("new", "total", "messages", "sidechain"), 0)
    for g in groups.values():
        for k in grand:
            grand[k] += g[k]
    out = {"by": a.by, "days": a.days, "rows": groups, "totals": grand,
           "files": nfiles, "duplicate_lines": stats.get("duplicates", 0), "seconds": round(time.time() - t0, 2)}
    if a.json:
        print(json.dumps(out, indent=1, sort_keys=True))
        return 0
    head = "%-38s %10s %10s %12s %14s %12s %14s %6s" % (a.by, "input", "output", "cache_create", "cache_read", "new",
                                                        "total", "msgs")
    print(head)
    for k in sorted(groups, key=lambda x: (-groups[x]["total"], x) if a.by != "day" else x):
        g = groups[k]
        print("%-38s %10d %10d %12d %14d %12d %14d %6d" % (str(k)[:38], g["input"], g["output"], g["cache_creation"],
                                                            g["cache_read"], g["new"], g["total"], g["messages"]))
    print("%-38s %10d %10d %12d %14d %12d %14d %6d" % ("TOTAL", grand["input"], grand["output"], grand["cache_creation"],
                                                        grand["cache_read"], grand["new"], grand["total"],
                                                        grand["messages"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
