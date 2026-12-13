#!/usr/bin/env python3
"""Score t2 from the workdir: hidden tests (0.5), old name absent (0.25), untouched files intact (0.25)."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys


def score(workdir, truth_path):
    with open(truth_path, encoding="utf-8") as fh:
        truth = json.load(fh)
    tdir = os.path.dirname(truth_path)
    # hidden tests are copied in only now, after the run
    shutil.copy(os.path.join(tdir, "test_zz_hidden.py"), os.path.join(workdir, "tests", "test_zz_hidden.py"))
    try:
        p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-p", "test_zz_hidden.py", "-v"],
                           cwd=workdir, capture_output=True, text=True, timeout=120)
        out = p.stderr + p.stdout
    except subprocess.TimeoutExpired:
        out = "timeout"
    finally:
        try:
            os.remove(os.path.join(workdir, "tests", "test_zz_hidden.py"))
        except OSError:
            pass
    ran = re.search(r"Ran (\d+) test", out)
    n = int(ran.group(1)) if ran else 0
    bad = sum(int(x) for x in re.findall(r"(?:failures|errors)=(\d+)", out))
    frac = (n - bad) / n if n else 0.0
    old_re = re.compile(r"\b%s\b" % re.escape(truth["old"]))
    leftovers = []
    for dp, _, fns in os.walk(workdir):
        if ".git" in dp or "__pycache__" in dp:
            continue
        for fn in fns:
            if fn.endswith((".py", ".md", ".txt", ".rst")):
                p2 = os.path.join(dp, fn)
                try:
                    if old_re.search(open(p2, encoding="utf-8", errors="replace").read()):
                        leftovers.append(os.path.relpath(p2, workdir))
                except OSError:
                    pass
    changed = []
    for rel, h in truth["untouched"].items():
        p3 = os.path.join(workdir, rel)
        try:
            ok = hashlib.sha256(open(p3, "rb").read()).hexdigest() == h
        except OSError:
            ok = False
        if not ok:
            changed.append(rel)
    s = 0.5 * frac + 0.25 * (0 if leftovers else 1) + 0.25 * (0 if changed else 1)
    return {"score": round(s, 4), "passed": s >= 0.9999, "details": {
        "hidden_tests_run": n, "hidden_tests_bad": bad, "old_name_left_in": leftovers, "untouched_changed": changed}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--answer")
    a = ap.parse_args()
    print(json.dumps(score(a.workdir, a.truth)))


if __name__ == "__main__":
    main()
