#!/usr/bin/env python3
"""Score t5: five step scores (files + replies) averaged. The answer file is JSON {"steps": [reply text per step]}."""
import argparse
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from common import extract_json_object  # noqa: E402


def read_csv(path):
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    except (OSError, csv.Error, UnicodeDecodeError):
        return None


def numbers(text):
    return [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*\.?\d*", text or "")]


def has_int(text, v):
    return any(abs(x - v) < 1e-9 for x in numbers(text))


def frac(ok, total):
    return ok / float(total) if total else 0.0


def score(workdir, truth, steps):
    steps = list(steps) + [""] * (5 - len(steps))
    det, sc = {}, []
    out = lambda n: os.path.join(workdir, "out", n)  # noqa: E731
    # step 1
    rows = read_csv(out("orders_s1.csv"))
    if rows is None:
        s = 0.0
    else:
        got = {r.get("order_id"): (r.get("country") or "").strip() for r in rows}
        s = 0.8 * frac(sum(1 for k, v in truth["s1"]["countries"].items() if got.get(k) == v), len(truth["s1"]["countries"]))
    s += 0.2 * has_int(steps[0], truth["s1"]["sentinel_count"])
    sc.append(s)
    # step 2
    rows, rej = read_csv(out("orders_s2.csv")), read_csv(out("rejects.csv"))
    if rows is None or rej is None:
        s = 0.0
    else:
        d = {r.get("order_id"): (r.get("order_date") or "").strip() for r in rows}
        okd = sum(1 for k, v in truth["s2"]["dates"].items() if d.get(k) == v)
        rj = set(r.get("order_id") for r in rej)
        s = 0.5 * frac(okd, len(truth["s2"]["dates"])) + 0.3 * (1.0 if rj == set(truth["s2"]["rejected"]) and len(d) == len(truth["s2"]["kept"]) else 0.0)
    s += 0.2 * has_int(steps[1], len(truth["s2"]["rejected"]))
    sc.append(s)
    # step 3
    rows = read_csv(out("orders_s3.csv"))
    if rows is None:
        s = 0.0
    else:
        am = {}
        for r in rows:
            try:
                am[r.get("order_id")] = float(r.get("amount"))
            except (TypeError, ValueError):
                pass
        s = 0.8 * frac(sum(1 for k, v in truth["s3"]["amounts"].items() if k in am and abs(am[k] - v) < 0.005), len(truth["s3"]["amounts"]))
    s += 0.2 * any(abs(x - truth["s3"]["sum"]) < 0.01 for x in numbers(steps[2]))
    sc.append(s)
    # step 4
    rows = read_csv(out("orders_s4.csv"))
    if rows is None:
        s = 0.0
    else:
        s = 0.8 * (1.0 if set(r.get("order_id") for r in rows) == set(truth["s4"]["kept"]) and len(rows) == len(truth["s4"]["kept"]) else 0.0)
    s += 0.2 * has_int(steps[3], truth["s4"]["dropped"])
    sc.append(s)
    # step 5: recall of facts fixed in steps 1 and 2
    obj = extract_json_object(steps[4]) or {}
    r1 = str(obj.get("sentinel", "")).strip() == truth["sentinel"]
    r2 = str(obj.get("sentinel_rows", "")).strip() == str(truth["s1"]["sentinel_count"])
    r3 = str(obj.get("rejected", "")).strip() == str(len(truth["s2"]["rejected"]))
    sc.append(frac(r1 + r2 + r3, 3))
    det = {"step_scores": [round(x, 4) for x in sc], "step5": {"sentinel": r1, "sentinel_rows": r2, "rejected": r3}}
    total = sum(sc) / 5.0
    return {"score": round(total, 4), "passed": total >= 0.9999, "details": det}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--answer", required=True)
    a = ap.parse_args()
    truth = json.load(open(a.truth))
    try:
        steps = json.load(open(a.answer)).get("steps", [])
    except ValueError:
        steps = []
    print(json.dumps(score(a.workdir, truth, steps)))


if __name__ == "__main__":
    main()
