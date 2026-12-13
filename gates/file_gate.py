#!/usr/bin/env python3
"""File gate: declarative checks from a JSON spec.

Spec: {"checks": [ {"path": "out.json", "exists": true, "min_bytes": 1, "max_bytes": 100000,
  "must_match": ["regex"], "must_not_match": ["regex"], "json_valid": true,
  "required_keys": ["a", "b"], "max_lines": 500, "command": "test -s out.json"} ]}
A check may omit "path" when it only has a "command". Paths resolve against --base (default: cwd).
Exit codes: 0 PASS, 1 FAIL, 2 could not run (unreadable spec).
"""
import argparse
import json
import os
import re
import subprocess
import sys


def one(entry, base):
    """Return a list of (check name, ok, detail) for one spec entry."""
    out = []
    path = entry.get("path")
    full = os.path.join(base, path) if path else None
    exists = bool(full) and os.path.isfile(full)
    if path and entry.get("exists", True):
        out.append(("exists", exists, path))
    elif path and entry.get("exists") is False:
        out.append(("absent", not os.path.exists(full), path))
        exists = False
    if exists:
        size = os.path.getsize(full)
        if "min_bytes" in entry:
            out.append(("min_bytes", size >= entry["min_bytes"], "%d bytes" % size))
        if "max_bytes" in entry:
            out.append(("max_bytes", size <= entry["max_bytes"], "%d bytes" % size))
        text = open(full, encoding="utf-8", errors="replace").read()
        for rx in entry.get("must_match", []):
            out.append(("must_match", re.search(rx, text, re.M) is not None, rx))
        for rx in entry.get("must_not_match", []):
            out.append(("must_not_match", re.search(rx, text, re.M) is None, rx))
        if "max_lines" in entry:
            n = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
            out.append(("max_lines", n <= entry["max_lines"], "%d lines" % n))
        if entry.get("json_valid") or "required_keys" in entry:
            try:
                data = json.loads(text)
                out.append(("json_valid", True, ""))
                if "required_keys" in entry:
                    miss = [k for k in entry["required_keys"] if not isinstance(data, dict) or k not in data]
                    out.append(("required_keys", not miss, "missing: %s" % miss if miss else ""))
            except ValueError as e:
                out.append(("json_valid", False, str(e)[:80]))
    if "command" in entry:
        try:
            r = subprocess.run(entry["command"], shell=True, cwd=base, capture_output=True,
                               text=True, timeout=entry.get("timeout_s", 60))
            out.append(("command", r.returncode == 0, "exit %d" % r.returncode))
        except subprocess.TimeoutExpired:
            out.append(("command", False, "timeout"))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="leanmesh gate files", description=__doc__.split("\n")[0])
    p.add_argument("spec")
    p.add_argument("--base", default=".")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        spec = json.load(open(a.spec, encoding="utf-8"))
        checks = spec["checks"]
        assert isinstance(checks, list) and all(isinstance(c, dict) for c in checks)
    except (OSError, ValueError, KeyError, AssertionError) as e:
        print("could not run: bad spec %s (%s)" % (a.spec, e.__class__.__name__), file=sys.stderr)
        return 2
    rows = []
    for i, entry in enumerate(checks):
        for name, ok, detail in one(entry, a.base):
            rows.append({"entry": i, "path": entry.get("path"), "check": name,
                         "status": "pass" if ok else "fail", "detail": detail})
    failed = [r for r in rows if r["status"] == "fail"]
    verdict = "FAIL" if failed else "PASS"
    if a.json:
        print(json.dumps({"verdict": verdict, "checks": rows}, indent=2))
    else:
        for r in rows:
            print("%-5s %-15s %s %s" % (r["status"].upper(), r["check"], r["path"] or "-", r["detail"]))
        print(verdict)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
