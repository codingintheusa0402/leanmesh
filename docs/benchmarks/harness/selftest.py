#!/usr/bin/env python3
"""Offline self-test: fixtures are deterministic, and every checker gives ~1.0 to a perfect answer and a low score to a wrong one.
No claude call is made. Run: python3 selftest.py"""
import csv
import filecmp
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402

FAILS = []


def expect(name, cond, info=""):
    print("%-4s %s %s" % ("ok" if cond else "FAIL", name, info))
    if not cond:
        FAILS.append(name)


def gen(task, base, tag="a", seed=None):
    wd, td = os.path.join(base, tag + "_w"), os.path.join(base, tag + "_t")
    cmd = [sys.executable, os.path.join(common.TASKS_DIR, task, "make_fixture.py"), "--workdir", wd, "--truth", td]
    if seed is not None:
        cmd += ["--seed", str(seed)]
    subprocess.run(cmd, check=True)
    return wd, td


def check(task, wd, td, answer_text):
    ans = os.path.join(os.path.dirname(wd), "answer.txt")
    with open(ans, "w", encoding="utf-8") as fh:
        fh.write(answer_text)
    p = subprocess.run([sys.executable, os.path.join(common.TASKS_DIR, task, "check.py"), "--workdir", wd,
                        "--truth", os.path.join(td, "truth.json"), "--answer", ans], capture_output=True, text=True)
    return json.loads(p.stdout.strip().splitlines()[-1])


def same_tree(a, b):
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.diff_files:
        return False
    return all(same_tree(os.path.join(a, d), os.path.join(b, d)) for d in cmp.common_dirs)


def fresh(base, name):
    d = os.path.join(base, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    return d


def t1(base):
    task = "t1-log-triage"
    b = fresh(base, "t1")
    wd, td = gen(task, b)
    wd2, td2 = gen(task, b, "b")
    expect("t1 deterministic", same_tree(wd, wd2) and open(td + "/truth.json").read() == open(td2 + "/truth.json").read())
    size = os.path.getsize(wd + "/app.log")
    truth = json.load(open(td + "/truth.json"))
    expect("t1 fixture size", 1_500_000 < size < 3_000_000, "(%d bytes, %d lines)" % (size, truth["lines"]))
    good = {"incidents": [{"root_cause": {"db_pool": "database connection pool exhausted", "tls_expired": "expired TLS certificate on payments upstream",
                                          "disk_quota": "disk quota exceeded on vol-data2"}[i["key"]], "count": i["count"], "first_seen": i["first_seen"]}
                          for i in truth["incidents"]]}
    r = check(task, wd, td, "Here you go:\n```json\n%s\n```" % json.dumps(good))
    expect("t1 perfect", r["score"] == 1.0 and r["passed"], r["score"])
    bad = {"incidents": [{"root_cause": "memory leak", "count": 5, "first_seen": "2026-01-01T00:00:00.000Z"}]}
    r = check(task, wd, td, json.dumps(bad))
    expect("t1 wrong", r["score"] < 0.2 and not r["passed"], r["score"])
    half = json.loads(json.dumps(good))
    half["incidents"][0]["count"] += 1
    r = check(task, wd, td, json.dumps(half))
    expect("t1 off-by-one count", 0.8 < r["score"] < 1.0, r["score"])
    r = check(task, wd, td, "no json here")
    expect("t1 garbage", r["score"] == 0.0)


def t2(base):
    task = "t2-multi-file-edit"
    b = fresh(base, "t2")
    wd, td = gen(task, b)
    wd2, td2 = gen(task, b, "b")
    expect("t2 deterministic", same_tree(wd, wd2))
    truth = json.load(open(td + "/truth.json"))
    py = [os.path.join(dp, f) for dp, _, fs in os.walk(wd) for f in fs if f.endswith(".py")]
    lines = sum(len(open(p).read().splitlines()) for p in py)
    expect("t2 fixture size", 800 < lines < 1300, "(%d py files, %d lines)" % (len(py), lines))
    base_unittest = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=wd, capture_output=True, text=True)
    expect("t2 starts with exactly one failing visible test", "failures=1" in base_unittest.stderr and "errors" not in base_unittest.stderr)
    r = check(task, wd, td, "")
    expect("t2 unsolved scores low", r["score"] < 0.6 and not r["passed"], r["score"])
    # reference solution
    for p in py:
        s = open(p).read()
        t = s.replace(truth["old"], truth["new"])
        if p.endswith("discounts.py"):
            t = t.replace(truth["bug_text"], truth["fix_text"]).replace("ROUND_DOWN", "ROUND_HALF_UP")
        if t != s:
            open(p, "w").write(t)
    after = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=wd, capture_output=True, text=True)
    expect("t2 reference solution passes visible suite", after.returncode == 0, after.stderr.strip().splitlines()[-1])
    r = check(task, wd, td, "")
    expect("t2 perfect", r["score"] == 1.0 and r["passed"], r["score"])
    # wrong: rename only, no fix, plus touching an untouched file
    wd3, td3 = gen(task, b, "c")
    for p in [os.path.join(dp, f) for dp, _, fs in os.walk(wd3) for f in fs if f.endswith(".py")]:
        s = open(p).read()
        if truth["old"] in s:
            open(p, "w").write(s.replace(truth["old"], truth["new"]))
    open(wd3 + "/shopkit/money.py", "a").write("\n# touched\n")
    r = check(task, wd3, td3, "")
    expect("t2 wrong (no bug fix, stray edit)", 0.4 < r["score"] < 0.9 and not r["passed"], r["score"])


def t3(base):
    task = "t3-media-qa"
    b = fresh(base, "t3")
    wd, td = gen(task, b)
    truth = json.load(open(td + "/truth.json"))
    expect("t3 fixture", os.path.getsize(wd + "/clip.mp4") > 10000 and -25.0 < truth["loudness_lufs"] < -21.0,
           "(%d bytes, %s LUFS)" % (os.path.getsize(wd + "/clip.mp4"), truth["loudness_lufs"]))
    wd2, td2 = gen(task, b, "b")
    expect("t3 deterministic truth", json.load(open(td2 + "/truth.json")) == truth)
    d = truth["defects"]
    good = {"verdict": "FAIL", "loudness_lufs": truth["loudness_lufs"] + 0.3,
            "defects": [{"type": d[0]["type"], "start": d[0]["start"] + 0.2, "end": d[0]["end"] - 0.2},
                        {"type": d[1]["type"], "start": d[1]["start"] - 0.3, "end": d[1]["end"] + 0.3}]}
    r = check(task, wd, td, json.dumps(good))
    expect("t3 perfect", r["score"] == 1.0 and r["passed"], r["score"])
    bad = {"verdict": "PASS", "loudness_lufs": -14.0, "defects": [{"type": "black_video", "start": 1.0, "end": 2.0}]}
    r = check(task, wd, td, json.dumps(bad))
    expect("t3 wrong", r["score"] == 0.0 and not r["passed"], r["score"])
    r = check(task, wd, td, json.dumps(dict(good, defects=good["defects"] + [{"type": "silence", "start": 20, "end": 21}])))
    expect("t3 false defect penalised", 0.5 < r["score"] < 1.0, r["score"])


def t4(base):
    task = "t4-research-summary"
    b = fresh(base, "t4")
    wd, td = gen(task, b)
    wd2, td2 = gen(task, b, "b")
    expect("t4 deterministic", same_tree(wd, wd2))
    truth = json.load(open(td + "/truth.json"))
    n = truth["narrative"]
    words = sum(len(open(os.path.join(wd, "docs", f)).read().split()) for f in os.listdir(wd + "/docs"))
    expect("t4 fixture size", len(os.listdir(wd + "/docs")) == 6 and words > 15000, "(6 docs, %d words)" % words)
    good = ("Q1: warm-up %d seconds, certification %s. Q2: batch %s recalled because of %s. Q3: Tier-2 first response within %d hours. "
            "Q4: firmware %s, %s. Q5: %s. Contradictions: Pro launch is %s (quality bulletin) vs %s (support handbook); max operating temperature "
            "%d C (engineering spec) vs %d C (field notes)." % (
                n["warmup_s"], n["cert"], n["batch"], n["cause"], n["tier2_sla_h"], n["firmware"], n["quarter"], n["warehouse"],
                n["pro_launch"]["02_quality_bulletin"], n["pro_launch"]["04_support_handbook"],
                n["max_temp_c"]["01_engineering_spec"], n["max_temp_c"]["06_field_notes"]))
    r = check(task, wd, td, good)
    expect("t4 perfect", r["score"] == 1.0 and r["passed"], r["score"])
    r = check(task, wd, td, "The documents describe sensors. Nothing contradicts. Warm-up is 12 minutes and the warehouse is in Springfield.")
    expect("t4 wrong", r["score"] < 0.2 and not r["passed"], r["score"])
    r = check(task, wd, td, good + " filler" * 300)
    expect("t4 over 300 words penalised", r["score"] == 0.8 and not r["passed"], r["score"])


def t5(base):
    task = "t5-long-session"
    b = fresh(base, "t5")
    wd, td = gen(task, b)
    wd2, td2 = gen(task, b, "b")
    expect("t5 deterministic", same_tree(wd, wd2) and open(td + "/truth.json").read() == open(td2 + "/truth.json").read())
    truth = json.load(open(td + "/truth.json"))
    rows = list(csv.reader(open(wd + "/data/orders.csv")))
    expect("t5 fixture size", len(rows) > 400, "(%d rows)" % (len(rows) - 1))
    shutil.copytree(td + "/reference", wd + "/out")
    steps = ["%d rows have the sentinel" % truth["s1"]["sentinel_count"], "%d rejected" % len(truth["s2"]["rejected"]),
             "sum is %.2f" % truth["s3"]["sum"], "%d dropped" % truth["s4"]["dropped"],
             json.dumps({"sentinel": truth["sentinel"], "sentinel_rows": truth["s1"]["sentinel_count"], "rejected": len(truth["s2"]["rejected"])})]
    r = check(task, wd, td, json.dumps({"steps": steps}))
    expect("t5 perfect", r["score"] == 1.0 and r["passed"], r["score"])
    wd3, td3 = gen(task, b, "c")
    r = check(task, wd3, td3, json.dumps({"steps": ["1", "2", "3", "4", json.dumps({"sentinel": "N/A", "sentinel_rows": 0, "rejected": 0})]}))
    expect("t5 wrong (no outputs)", r["score"] < 0.1 and not r["passed"], r["score"])
    # recall failure only: files fine, step 5 forgets the early facts
    steps[4] = json.dumps({"sentinel": "?", "sentinel_rows": 0, "rejected": 0})
    r = check(task, wd, td, json.dumps({"steps": steps}))
    expect("t5 forgotten facts lose step 5", abs(r["score"] - 4 / 5.0) < 0.001, r["score"])


def main():
    base = tempfile.mkdtemp(prefix="leanmesh-selftest-", dir="/private/tmp" if os.path.isdir("/private/tmp") else None)
    try:
        for f in (t1, t2, t3, t4, t5):
            f(base)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print("\n%s" % ("ALL OK" if not FAILS else "FAILED: " + ", ".join(FAILS)))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
