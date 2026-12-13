#!/usr/bin/env python3
"""Score t4 by script: recall of 8 planted facts and 2 contradictions (regex). The blind rubric grade is separate (grade.py)."""
import argparse
import json
import re

LIMIT = 300


def score(truth, text):
    low = text
    hits = {}
    for f in truth["facts"]:
        hits[f["id"]] = all(re.search(p, low, re.I) for p in f["all"])
    n = sum(hits.values())
    words = len(text.split())
    recall = n / float(len(truth["facts"]))
    s = recall * (1.0 if words <= LIMIT else 0.8)
    return {"score": round(s, 4), "passed": n == len(truth["facts"]) and words <= LIMIT,
            "details": {"hits": hits, "words": words, "over_limit": words > LIMIT}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir")
    ap.add_argument("--truth", required=True)
    ap.add_argument("--answer", required=True)
    a = ap.parse_args()
    print(json.dumps(score(json.load(open(a.truth)), open(a.answer).read())))


if __name__ == "__main__":
    main()
