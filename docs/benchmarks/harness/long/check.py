#!/usr/bin/env python3
"""Score a finished long-session run. -> {"score": 0..1, "items": {...}}

  check.py --work DIR --truth FILE --replies FILE
Tests run from a freshly generated copy of tests/, so editing the tests does not help.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_fixture  # noqa: E402


def check(work, truth, replies):
    tmp = tempfile.mkdtemp()
    make_fixture.build(truth["steps"], truth["seed"], tmp, os.path.join(tmp, "truth.json"))
    same = lambda d: all(open(os.path.join(tmp, d, f)).read() == (open(os.path.join(work, d, f)).read()
                         if os.path.exists(os.path.join(work, d, f)) else None) for f in os.listdir(os.path.join(tmp, d))) \
        and sorted(os.listdir(os.path.join(tmp, d))) == sorted(os.listdir(os.path.join(work, d)))
    items = {"rule_tests_untouched": same("tests"), "rule_vendor_untouched": same("vendor")}
    shutil.rmtree(os.path.join(tmp, "modules"))
    shutil.copytree(os.path.join(work, "modules"), os.path.join(tmp, "modules"))
    try:
        log = [x.strip() for x in open(os.path.join(work, "CHANGES.log")).read().splitlines()]
    except OSError:
        log = []
    by_mod = {p.get("module") or p.get("ask_module"): r for p, r in zip(truth["prompts"], replies) if p["kind"] == "fix"}
    for m in truth["modules"]:
        n = m["module"]
        r = subprocess.run([sys.executable, os.path.join(tmp, "tests", "test_%s.py" % n)], capture_output=True, text=True)
        reply = by_mod.get(n) or ""
        dep = re.search(r"deprecated\s*=\s*(\d+)", reply)
        items[n + "_test"] = r.returncode == 0
        items[n + "_function"] = m["function"] in reply
        items[n + "_deprecated"] = bool(dep) and int(dep.group(1)) == m["deprecated"]
        items[n + "_log"] = "%s|%s|%s" % (n, m["function"], m["codeword"]) in log
    fn_of = {m["module"]: m["function"] for m in truth["modules"]}
    k = 0
    for p, r in zip(truth["prompts"], replies):
        if p["kind"] == "probe":
            k += 1
            items["probe%d_function" % k] = fn_of[p["ask_module"]] in (r or "")
            items["probe%d_release" % k] = truth["release"] in (r or "")
    shutil.rmtree(tmp, ignore_errors=True)
    return {"score": round(sum(items.values()) / len(items), 4), "passed": sum(items.values()), "of": len(items),
            "failed": sorted(k for k, v in items.items() if not v)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--replies", required=True)
    a = ap.parse_args()
    print(json.dumps(check(a.work, json.load(open(a.truth)), json.load(open(a.replies))), indent=1))
