#!/usr/bin/env python3
"""Read ../../raw-long/*/result.json and write ../../long_results.csv and ../../LONG.md."""
import csv
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.abspath(os.path.join(HERE, "..", ".."))
rows = []
for p in sorted(glob.glob(os.path.join(BENCH, "raw-long", "*", "result.json"))):
    r = json.load(open(p))
    u = r["usage_by_model"].values()
    rows.append({"arm": r["arm"], "run": r["run"], "model": r["model"], "score": r["score"], "cost_usd": round(r["cost_usd"], 2),
                 "new_tokens": sum(x["input"] + x["output"] + x["cache_creation"] for x in u),
                 "cache_read_tokens": sum(x["cache_read"] for x in u), "refreshes": r["refreshes"],
                 "compactions": r["compactions"], "wall_seconds": r["wall_seconds"],
                 "peak_context": max(s["context_after"] or 0 for s in r["steps"]),
                 "note": "; ".join(e.get("note") or "" for e in r["events"] if e.get("note"))})
with open(os.path.join(BENCH, "long_results.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
mean = lambda arm, k: sum(r[k] for r in rows if r["arm"] == arm) / len([r for r in rows if r["arm"] == arm])
pct = lambda a, b: "%+.0f%%" % ((a / b - 1) * 100)
d, l = (lambda k: mean("default", k)), (lambda k: mean("leanmesh", k))
out = ["# Long-session benchmark: results", "",
       "Plan and method: [harness/long/README.md](harness/long/README.md). Data: [long_results.csv](long_results.csv), "
       "[raw-long/](raw-long/). Model `%s`, %d runs." % (rows[0]["model"], len(rows)), "",
       "| Arm | Run | Score | Cost (CLI-reported) | New tokens | Cache-read tokens | Refreshes | Compactions | Peak context | Wall time |",
       "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
for r in rows:
    out.append("| %s | %d | %.2f | $%.2f | %s | %s | %d | %d | %s | %d s |" % (
        r["arm"], r["run"], r["score"], r["cost_usd"], format(r["new_tokens"], ","), format(r["cache_read_tokens"], ","),
        r["refreshes"], r["compactions"], format(r["peak_context"], ","), r["wall_seconds"]))
count = lambda arm: len([r for r in rows if r["arm"] == arm])
out += ["", "| Mean | default (%d runs) | leanmesh (%d runs) | difference |" % (count("default"), count("leanmesh")),
        "|---|---:|---:|---:|"]
for k, label, fmt in (("cost_usd", "Cost", "$%.2f"), ("cache_read_tokens", "Cache-read tokens", "%.0f"),
                      ("new_tokens", "New tokens", "%.0f"), ("wall_seconds", "Wall time (s)", "%.0f")):
    out.append("| %s | %s | %s | %s |" % (label, fmt % d(k), fmt % l(k), pct(l(k), d(k))))
reading = open(os.path.join(HERE, "READING.md")).read() if os.path.exists(os.path.join(HERE, "READING.md")) else ""
open(os.path.join(BENCH, "LONG.md"), "w").write("\n".join(out) + "\n\n" + reading)
print("\n".join(out))
