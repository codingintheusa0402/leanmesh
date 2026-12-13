#!/usr/bin/env python3
"""Blind grader for free-text answers (tasks that carry a "rubric" in task.json).

Steps: (1) collect every run's answer.txt for a task, (2) strip arm and tool names, give each answer a random id,
(3) ask the grader model once per task, with the rubric and the ground truth, for 1-5 scores per id,
(4) only then join the id -> run mapping and write grades/grades.csv.

usage: python3 grade.py [--raw ../raw] [--out ../grades] [--model claude-sonnet-5-5] [--tasks t4] [--bundle-only]
"""
import argparse
import csv
import json
import os
import random
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

CRITERIA = ("accuracy", "completeness", "concision")
STRIP = re.compile(r"(default|leanmesh|context-mode|context_mode|ruflo|claude-flow|ctx_\w+|\.leanmesh\S*)", re.I)


def build_bundle(raw, task_id, rnd):
    items, mapping = {}, {}
    for d in sorted(os.listdir(raw)):
        r = common.load_json(os.path.join(raw, d, "result.json"))
        if not r or r["task"] != task_id:
            continue
        try:
            text = open(os.path.join(raw, d, "answer.txt"), encoding="utf-8").read()
        except OSError:
            continue
        gid = "A%04d" % rnd.randint(0, 9999)
        while gid in items:
            gid = "A%04d" % rnd.randint(0, 9999)
        items[gid] = STRIP.sub("[tool]", text)
        mapping[gid] = {"run_id": r["run_id"], "arm": r["arm"], "run": r["run"]}
    return items, mapping


def grader_prompt(task, truth, items):
    parts = ["You are grading answers to a task. Score every answer from 1 (poor) to 5 (excellent) on each criterion.", "",
             "TASK GIVEN TO THE ANSWERERS:", task["prompt"], "", "RUBRIC:", task["rubric"], "",
             "GROUND TRUTH (facts the documents really contain):", json.dumps(truth.get("narrative", truth), indent=1), ""]
    for gid, text in sorted(items.items()):
        parts += ["=== ANSWER %s ===" % gid, text.strip(), ""]
    parts += ["Reply with one JSON object and nothing else: {\"<answer id>\": {\"accuracy\": n, \"completeness\": n, \"concision\": n}, ...}"]
    return "\n".join(parts)


def call_grader(prompt, model):
    cwd = tempfile.mkdtemp(prefix="leanmesh-grade-", dir="/private/tmp" if os.path.isdir("/private/tmp") else None)
    empty = os.path.join(cwd, "empty_mcp.json")
    open(empty, "w").write('{"mcpServers":{}}')
    cmd = [os.environ.get("LEANMESH_CLAUDE_BIN") or "claude", "-p", prompt, "--model", model, "--setting-sources", "project",
           "--strict-mcp-config", "--mcp-config", empty, "--output-format", "json", "--max-turns", "1", "--allowedTools", ""]
    p = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=900)
    out = json.loads(p.stdout)
    return common.extract_json_object(out.get("result", "")), float(out.get("total_cost_usd") or 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=os.path.join(common.HERE, "..", "raw"))
    ap.add_argument("--out", default=os.path.join(common.HERE, "..", "grades"))
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--tasks", default=None, help="comma list; default: every task that has a rubric")
    ap.add_argument("--bundle-only", action="store_true", help="write the blinded bundle and stop (no model call)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rnd = random.SystemRandom()
    tasks = [common.resolve_task(t) for t in a.tasks.split(",")] if a.tasks else [t for t in common.list_tasks() if common.load_task(t).get("rubric")]
    rows = []
    for task_id in tasks:
        task = common.load_task(task_id)
        if not task.get("rubric"):
            print("skip %s: no rubric" % task_id)
            continue
        items, mapping = build_bundle(a.raw, task_id, rnd)
        if not items:
            print("skip %s: no answers" % task_id)
            continue
        truth = None
        for m in mapping.values():
            truth = common.load_json(os.path.join(a.raw, m["run_id"], "truth.json"))
            if truth:
                break
        common.dump_json(os.path.join(a.out, "bundle_%s.json" % task_id), items)
        common.dump_json(os.path.join(a.out, "mapping_%s.json" % task_id), mapping)  # not read until the grades are in
        if a.bundle_only:
            print("bundle written for %s (%d answers)" % (task_id, len(items)))
            continue
        scores, cost = call_grader(grader_prompt(task, truth or {}, items), a.model)
        common.dump_json(os.path.join(a.out, "scores_blind_%s.json" % task_id), scores)
        for gid, m in sorted(mapping.items()):  # reveal only now
            s = (scores or {}).get(gid, {})
            vals = [s.get(c) for c in CRITERIA]
            ok = all(isinstance(v, (int, float)) for v in vals)
            rows.append({"run_id": m["run_id"], "task": task_id, "arm": m["arm"], "run": m["run"], "grader_model": a.model,
                         **{c: s.get(c) for c in CRITERIA}, "rubric_mean": round(sum(vals) / 3.0, 3) if ok else None})
        print("graded %s: %d answers, grader cost $%.4f" % (task_id, len(items), cost))
    if rows:
        with open(os.path.join(a.out, "grades.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print("wrote grades.csv")


if __name__ == "__main__":
    main()
