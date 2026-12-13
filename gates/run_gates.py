#!/usr/bin/env python3
"""Run every gate listed in config; fail closed.

Config key "gates" (project ./.leanmesh/config.json, else ~/.config/leanmesh/config.json, or --config):
  {"gates": [ {"type": "media|files|publish", "name": "optional label", "args": ["..."]} ]}
A gate that exits 2, is missing, or has an unknown type counts as FAIL. No gates configured = exit 2.
Exit codes: 0 all passed, 1 at least one gate failed or could not run, 2 nothing to run.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = {"media": ["media_gate.py", sys.executable], "files": ["file_gate.py", sys.executable],
           "publish": ["publish_gate.sh", "bash"]}


def find_config(explicit):
    for p in ([explicit] if explicit else
              [os.path.join(".leanmesh", "config.json"),
               os.path.join(os.path.expanduser("~"), ".config", "leanmesh", "config.json")]):
        if p and os.path.isfile(p):
            return p
    return None


def run_one(g):
    kind = g.get("type")
    if kind not in SCRIPTS:
        return 2, "unknown gate type %r" % (kind,)
    script, interp = SCRIPTS[kind]
    path = os.path.join(HERE, script)
    if not os.path.isfile(path):
        return 2, "gate script missing"
    try:
        r = subprocess.run([interp, path] + [str(x) for x in g.get("args", [])],
                           capture_output=True, text=True, timeout=g.get("timeout_s", 600))
    except (OSError, subprocess.TimeoutExpired) as e:
        return 2, "could not run (%s)" % e.__class__.__name__
    return r.returncode, (r.stdout + r.stderr).strip()


def main(argv=None):
    p = argparse.ArgumentParser(prog="leanmesh gate all", description=__doc__.split("\n")[0])
    p.add_argument("--config")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    cfg = find_config(a.config)
    gates = []
    if cfg:
        try:
            gates = json.load(open(cfg, encoding="utf-8")).get("gates", [])
        except (OSError, ValueError, AttributeError):
            print("could not run: unreadable config %s" % cfg, file=sys.stderr)
            return 2
    if not gates:
        print("could not run: no gates configured", file=sys.stderr)
        return 2
    results = []
    for i, g in enumerate(gates):
        code, text = run_one(g if isinstance(g, dict) else {})
        status = "pass" if code == 0 else "fail"
        results.append({"gate": g.get("name") or g.get("type") if isinstance(g, dict) else i,
                        "status": status, "exit": code, "ran": code != 2, "output": text})
    bad = [r for r in results if r["status"] == "fail"]
    if a.json:
        print(json.dumps({"verdict": "FAIL" if bad else "PASS", "gates": results}, indent=2))
    else:
        for r in results:
            note = "" if r["ran"] else " (could not run: counted as FAIL)"
            print("%-5s %s%s" % (r["status"].upper(), r["gate"], note))
            if r["status"] == "fail":
                print("      " + r["output"].replace("\n", "\n      ")[:800])
        print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
