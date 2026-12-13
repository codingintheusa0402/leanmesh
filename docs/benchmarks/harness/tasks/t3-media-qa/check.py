#!/usr/bin/env python3
"""Score t3: each true defect (type, start and end within 0.5 s) 0.4; verdict FAIL 0.1; loudness within 1.0 LU 0.1; false defects -0.25 each."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from common import extract_json_object  # noqa: E402

TOL = 0.5


def norm_type(t):
    t = str(t).lower()
    if "sil" in t or "drop" in t or "audio" in t or "mute" in t:
        return "silence"
    if "black" in t or "video" in t:
        return "black_video"
    return t


def score(truth, text):
    obj = extract_json_object(text)
    if not isinstance(obj, dict):
        return {"score": 0.0, "passed": False, "details": {"error": "no parsable JSON object"}}
    defects = [d for d in (obj.get("defects") or []) if isinstance(d, dict)]
    matched, used = [], set()
    for t in truth["defects"]:
        for i, d in enumerate(defects):
            if i in used or norm_type(d.get("type")) != t["type"]:
                continue
            try:
                if abs(float(d["start"]) - t["start"]) <= TOL and abs(float(d["end"]) - t["end"]) <= TOL:
                    matched.append(t["type"])
                    used.add(i)
                    break
            except (KeyError, TypeError, ValueError):
                pass
    false = len(defects) - len(used)
    verdict_ok = str(obj.get("verdict", "")).upper() == "FAIL"
    try:
        loud_ok = abs(float(obj.get("loudness_lufs")) - truth["loudness_lufs"]) <= 1.0
    except (TypeError, ValueError):
        loud_ok = False
    s = 0.4 * len(matched) + 0.1 * verdict_ok + 0.1 * loud_ok - 0.25 * false
    s = max(0.0, min(1.0, s))
    return {"score": round(s, 4), "passed": len(matched) == 2 and false == 0 and verdict_ok and loud_ok,
            "details": {"matched": matched, "false_defects": false, "verdict_ok": verdict_ok, "loudness_ok": loud_ok}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir")
    ap.add_argument("--truth", required=True)
    ap.add_argument("--answer", required=True)
    a = ap.parse_args()
    print(json.dumps(score(json.load(open(a.truth)), open(a.answer).read())))


if __name__ == "__main__":
    main()
