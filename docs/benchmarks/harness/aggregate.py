#!/usr/bin/env python3
"""Aggregate raw runs into results.csv and summary.md. Losses are printed as plainly as wins.

usage: python3 aggregate.py [--raw ../raw] [--out ..] [--baseline default]
"""
import argparse
import csv
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

METRICS = [  # key, label, lower_is_better
    ("input", "input", True), ("output", "output", True), ("cache_creation", "cache_creation", True), ("cache_read", "cache_read", True),
    ("total", "total", True), ("new", "new", True), ("cost_usd", "cost_usd", True), ("duration_s", "duration_s", True),
    ("turns", "turns", True), ("score", "score", False)]
COLS = ["run_id", "task", "arm", "run", "model", "seed", "input", "output", "cache_creation", "cache_read", "total", "new", "cost_usd",
        "duration_s", "wall_s", "turns", "score", "passed", "is_error", "timed_out", "terminal_reason", "first_request_overhead",
        "init_tools", "init_skills", "init_agents", "init_mcp_servers", "retries", "rubric_mean"]


def load_runs(raw):
    rows, models = [], []
    grades = {}
    gpath = os.path.join(raw, "..", "grades", "grades.csv")
    if os.path.exists(gpath):
        with open(gpath, encoding="utf-8") as fh:
            grades = {g["run_id"]: g.get("rubric_mean") for g in csv.DictReader(fh)}
    for d in sorted(os.listdir(raw)) if os.path.isdir(raw) else []:
        r = common.load_json(os.path.join(raw, d, "result.json"))
        if not r:
            continue
        chk = common.load_json(os.path.join(raw, d, "check.json"), {})
        env = common.load_json(os.path.join(raw, d, "env.json"), {})
        u, init = r["usage"], r.get("init") or {}
        rows.append({
            "run_id": r["run_id"], "task": r["task"], "arm": r["arm"], "run": r["run"], "model": r["model"], "seed": env.get("seed"),
            "input": u["input"], "output": u["output"], "cache_creation": u["cache_creation"], "cache_read": u["cache_read"],
            "total": r["total_tokens"], "new": r["new_tokens"], "cost_usd": r["cost_usd"], "duration_s": round(r["duration_ms"] / 1000.0, 1),
            "wall_s": r.get("wall_s"), "turns": r["turns"], "score": chk.get("score", 0.0), "passed": chk.get("passed", False),
            "is_error": r["is_error"], "timed_out": r.get("timed_out", False), "terminal_reason": r.get("terminal_reason"),
            "first_request_overhead": r.get("first_request_overhead"), "init_tools": init.get("tools"), "init_skills": init.get("skills"),
            "init_agents": init.get("agents"), "init_mcp_servers": init.get("mcp_servers"), "retries": len(env.get("retries") or []), "rubric_mean": grades.get(r["run_id"], "")})
        models.append((r["arm"], r["task"], r.get("model_usage") or {}))
    return rows, models


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def fmt(v, key):
    if v is None:
        return "-"
    if key == "cost_usd":
        return "%.4f" % v
    if key in ("score",):
        return "%.3f" % v
    return "%.1f" % v if key in ("duration_s", "turns") else "{:,.0f}".format(v)


def delta(v, base, lower_better):
    if v is None or base in (None, 0):
        return "-", ""
    pct = (v - base) / abs(base) * 100.0
    better = pct < 0 if lower_better else pct > 0
    tag = "same" if abs(pct) < 0.05 else ("WIN" if better else "LOSS")
    return "%+.1f%%" % pct, tag


def per_arm_means(rows, tasks):
    """mean per metric over runs, then averaged across tasks (each task counts once)."""
    out = defaultdict(dict)
    arms = sorted(set(r["arm"] for r in rows))
    for arm in arms:
        for k, _, _ in METRICS:
            vals = []
            for t in tasks:
                xs = [r[k] for r in rows if r["arm"] == arm and r["task"] == t]
                if xs:
                    vals.append(sum(xs) / len(xs))
            out[arm][k] = (sum(vals) / len(vals)) if vals else None
    return out


def table(rows, tasks, baseline, title):
    lines = ["### " + title, ""]
    means = per_arm_means(rows, tasks)
    arms = sorted(means, key=lambda a: (a != baseline, a))
    n = {a: sum(1 for r in rows if r["arm"] == a and r["task"] in tasks) for a in arms}
    hdr = "| arm | runs | " + " | ".join(l for _, l, _ in METRICS) + " |"
    lines += [hdr, "|" + "---|" * (len(METRICS) + 2)]
    for a in arms:
        lines.append("| %s | %d | " % (a, n[a]) + " | ".join(fmt(means[a][k], k) for k, _, _ in METRICS) + " |")
    if baseline in means and len(arms) > 1:
        lines += ["", "Delta vs `%s` (percent; negative is fewer tokens, lower cost; WIN and LOSS are judged per column, "
                  "for score higher is better):" % baseline, "",
                  "| arm | " + " | ".join(l for _, l, _ in METRICS) + " |", "|" + "---|" * (len(METRICS) + 1)]
        for a in arms:
            if a == baseline:
                continue
            have = lambda x: {r["task"] for r in rows if r["arm"] == x and r["task"] in tasks}  # noqa: E731
            common_tasks = sorted(have(a) & have(baseline))
            ma = per_arm_means(rows, common_tasks)[a]
            mb = per_arm_means(rows, common_tasks)[baseline]
            cells = []
            for k, _, lower in METRICS:
                d, tag = delta(ma[k], mb[k], lower)
                cells.append("%s %s" % (d, tag) if tag else d)
            lines.append("| %s (vs %s on %d shared task%s) | " % (a, baseline, len(common_tasks), "" if len(common_tasks) == 1 else "s")
                         + " | ".join(cells) + " |")
    lines.append("")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=os.path.join(common.HERE, "..", "raw"))
    ap.add_argument("--out", default=os.path.join(common.HERE, ".."))
    ap.add_argument("--baseline", default="default")
    a = ap.parse_args()
    rows, models = load_runs(a.raw)
    if not rows:
        sys.exit("no runs found in %s" % a.raw)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "results.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    md = ["# Benchmark summary", "",
          "Generated by `harness/aggregate.py` from `raw/`. `total` = input + output + cache_creation + cache_read; "
          "`new` = input + output + cache_creation. Every number is a mean over the runs present; failed and timed-out runs are "
          "included. Cost is the figure the CLI reports. Overall rows average the per-task means, so each task counts once, "
          "and only over tasks where the arm has runs.", ""]
    tasks = sorted(set(r["task"] for r in rows))
    arms = sorted(set(r["arm"] for r in rows))
    bad = [r for r in rows if r["is_error"] or r["timed_out"] or not r["passed"]]
    md += ["Runs: %d across %d task(s) and %d arm(s). Runs with an error, timeout or a checker that did not pass: %d%s" % (
        len(rows), len(tasks), len(arms), len(bad), (" (" + ", ".join(r["run_id"] for r in bad) + ")") if bad else ""), ""]
    if baseline_missing(rows, a.baseline):
        md += ["Note: no `%s` runs found, so no deltas are shown." % a.baseline, ""]
    md += table(rows, tasks, a.baseline, "Overall")
    for t in tasks:
        md += table(rows, [t], a.baseline, "Task %s" % t)
    # per-model token split
    md += ["### Per-model token split (mean per run)", "",
           "| arm | task | model | input | output | cache_creation | cache_read | cost_usd |", "|---|---|---|---|---|---|---|---|"]
    agg = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0, 0.0]))
    cnt = defaultdict(int)
    for arm, task, mu in models:
        cnt[(arm, task)] += 1
        for model, v in mu.items():
            s = agg[(arm, task)][model]
            for i, k in enumerate(("input", "output", "cache_creation", "cache_read", "cost_usd")):
                s[i] += v[k]
    for (arm, task) in sorted(agg):
        for model, s in sorted(agg[(arm, task)].items()):
            n = float(cnt[(arm, task)])
            md.append("| %s | %s | %s | %s | %s | %s | %s | %.4f |" % (arm, task, model, *("{:,.0f}".format(x / n) for x in s[:4]), s[4] / n))
    md.append("")
    with open(os.path.join(a.out, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    print("\n".join(md))
    print("wrote %s and %s" % (os.path.join(a.out, "results.csv"), os.path.join(a.out, "summary.md")))


def baseline_missing(rows, baseline):
    return not any(r["arm"] == baseline for r in rows)


if __name__ == "__main__":
    main()
