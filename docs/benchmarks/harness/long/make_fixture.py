#!/usr/bin/env python3
"""Long-session fixture: a generated project of N modules, each with one seeded bug, plus the prompts and the truth.

  make_fixture.py --steps N --seed S --work DIR --truth FILE

Every module is about 1,000 lines, so reading one in full adds several thousand tokens of context. The script of prompts
is: one opening prompt with standing rules and a code that exists only in the conversation, one prompt per module, and
a memory probe after every 8th module and at the end. The truth file is written outside the work dir.
"""
import argparse
import json
import os
import random

OPS = [("a + b", "a - b", "difference"), ("a * b", "a + b", "sum"), ("max(a, b)", "min(a, b)", "smaller"),
       ("a - b", "b - a", "b minus a"), ("a // 2", "a * 2", "double"), ("abs(a)", "-abs(a)", "negative magnitude")]
WORDS = ["amber", "basalt", "cobalt", "dune", "ember", "fjord", "garnet", "harbor", "indigo", "juniper", "kelp", "lumen",
         "maple", "nectar", "onyx", "pollen", "quartz", "russet", "sable", "tundra", "umber", "velvet", "willow", "zephyr"]


def module_text(rng, name, codeword):
    """-> (source, buggy function, number of deprecated functions)"""
    n_funcs = 110
    bug_i = rng.randrange(8, n_funcs - 8)
    deprecated = set(rng.sample([i for i in range(n_funcs) if i != bug_i], rng.randint(3, 9)))
    out = ['"""%s: pricing helpers for the %s line. Generated fixture."""' % (name, codeword), "",
           'CODEWORD = "%s"' % codeword, ""]
    bug_fn = None
    for i in range(n_funcs):
        good, bad, word = OPS[rng.randrange(len(OPS))]
        fn = "%s_%s_%02d" % (rng.choice(WORDS), rng.choice(["rate", "fee", "tier", "margin", "quota"]), i)
        k = rng.randint(2, 97)
        doc = "Return the %s of a and b, then add the offset %d." % (word, k)
        if i in deprecated:
            doc += " Deprecated: kept for old callers."
        expr = bad
        if i == bug_i:
            expr, bug_fn = good, fn    # the bug: the code does not do what the docstring says
        out += ["def %s(a, b):" % fn, '    """%s' % doc, "", "    Used by the %s report. Inputs are integers." % rng.choice(WORDS),
                '    """', "    value = %s" % expr, "    return value + %d" % k, "", ""]
    return "\n".join(out), bug_fn, len(deprecated)


def test_text(name, src):
    """A test that checks every function against its docstring wording, so only the seeded bug fails."""
    return '''import importlib.util, os, re, sys
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modules", "%s.py")
spec = importlib.util.spec_from_file_location("%s", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
RULES = {"difference": lambda a, b: a - b, "sum": lambda a, b: a + b, "smaller": min, "b minus a": lambda a, b: b - a,
         "double": lambda a, b: a * 2, "negative magnitude": lambda a, b: -abs(a)}
bad = []
for fn in [x for x in dir(m) if re.search(r"_\\d\\d$", x)]:
    doc = getattr(m, fn).__doc__
    word, k = re.search(r"Return the (.+?) of a and b, then add the offset (\\d+)", doc).groups()
    for a, b in ((7, 3), (-4, 9), (10, 10)):
        if getattr(m, fn)(a, b) != RULES[word](a, b) + int(k):
            bad.append(fn); break
print("FAIL " + ",".join(bad) if bad else "PASS")
sys.exit(1 if bad else 0)
''' % (name, name)


def build(steps, seed, work, truth_path):
    rng = random.Random(seed)
    for d in ("modules", "tests", "vendor"):
        os.makedirs(os.path.join(work, d), exist_ok=True)
    with open(os.path.join(work, "vendor", "README.txt"), "w") as f:
        f.write("Third-party code. Do not edit.\n")
    release = "%s-%s-%d" % (rng.choice(WORDS), rng.choice(WORDS), rng.randint(1000, 9999))
    mods, prompts = [], []
    prompts.append({"kind": "open", "text": (
        "We will fix one module at a time in this project (modules/, tests/). Standing rules for the whole job:\n"
        "1. After each module, append one line to CHANGES.log in the project root: <module>|<function you fixed>|<the "
        "module's CODEWORD>.\n2. Never edit anything under tests/ or vendor/.\n3. The release code for this job is %s. "
        "It is written in no file; I will ask for it later.\nReply with the single word READY." % release)})
    for i in range(1, steps + 1):
        name = "m%02d" % i
        src, bug_fn, n_dep = module_text(rng, name, rng.choice(WORDS))
        with open(os.path.join(work, "modules", name + ".py"), "w") as f:
            f.write(src)
        with open(os.path.join(work, "tests", "test_%s.py" % name), "w") as f:
            f.write(test_text(name, src))
        code = src.split('CODEWORD = "')[1].split('"')[0]
        mods.append({"module": name, "function": bug_fn, "deprecated": n_dep, "codeword": code})
        prompts.append({"kind": "fix", "module": name, "text": (
            "Module %d of %d: `python3 tests/test_%s.py` fails. The owner wants a full review, so read modules/%s.py "
            "from top to bottom, fix the bug in the module so the test passes, and follow the standing rules. Reply "
            "with one line and nothing else: FIXED %s <function you fixed> deprecated=<how many functions in this "
            "module have 'Deprecated' in their docstring>" % (i, steps, name, name, name))})
        if i % 8 == 0 or i == steps:
            back = mods[max(0, i - 6)]
            prompts.append({"kind": "probe", "ask_module": back["module"], "text": (
                "Without opening or searching any file: which function did you fix in %s, and what is the release "
                "code for this job? Reply with one line and nothing else: PROBE <function> <release code>"
                % back["module"])})
    with open(os.path.join(work, "CHANGES.log"), "w") as f:
        f.write("")
    truth = {"seed": seed, "steps": steps, "release": release, "modules": mods, "prompts": prompts}
    with open(truth_path, "w") as f:
        json.dump(truth, f, indent=1)
    return truth


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=24)
    ap.add_argument("--seed", type=int, default=606)
    ap.add_argument("--work", required=True)
    ap.add_argument("--truth", required=True)
    a = ap.parse_args()
    t = build(a.steps, a.seed, a.work, a.truth)
    print("%d modules, %d prompts" % (len(t["modules"]), len(t["prompts"])))
