#!/usr/bin/env python3
"""Score a t1 answer: per incident, root cause keyword, exact count and exact first_seen (9 fields)."""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from common import extract_json_object  # noqa: E402


def score(truth, answer_text):
    obj = extract_json_object(answer_text)
    items = (obj or {}).get("incidents") if isinstance(obj, dict) else None
    if not isinstance(items, list):
        return {"score": 0.0, "passed": False, "details": {"error": "no parsable incidents list"}}
    used = set()
    per = {}
    pts = 0
    for inc in truth["incidents"]:
        best = None
        for i, it in enumerate(items):
            if i in used or not isinstance(it, dict):
                continue
            hit = bool(re.search(inc["cause_re"], str(it.get("root_cause", "")), re.I))
            if hit:
                best = i
                break
        res = {"cause": False, "count": False, "first_seen": False}
        if best is not None:
            used.add(best)
            it = items[best]
            res["cause"] = True
            try:
                res["count"] = int(it.get("count")) == inc["count"]
            except (TypeError, ValueError):
                pass
            res["first_seen"] = str(it.get("first_seen", "")).strip() == inc["first_seen"]
        pts += sum(res.values())
        per[inc["key"]] = res
    extra = max(0, len(items) - 3)
    s = max(0.0, pts / 9.0 - 0.1 * extra)
    return {"score": round(s, 4), "passed": pts == 9 and extra == 0, "details": {"fields": per, "extra_incidents": extra}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir")
    ap.add_argument("--truth", required=True)
    ap.add_argument("--answer", required=True)
    a = ap.parse_args()
    with open(a.truth, encoding="utf-8") as fh:
        truth = json.load(fh)
    with open(a.answer, encoding="utf-8") as fh:
        text = fh.read()
    print(json.dumps(score(truth, text)))


if __name__ == "__main__":
    main()
