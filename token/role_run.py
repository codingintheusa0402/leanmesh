#!/usr/bin/env python3
"""leanmesh run-role: one headless, capped `claude -p` call for one role.

  leanmesh run-role ROLE --out PATH [--in a,b,...] [--schema NAME|FILE] [--note TEXT] [--model M] [--project DIR]

The role (config "roles") pins the model, cap_tokens, timeout_s, max_turns, the tool allow-list and input_cap_chars.
The role card (markdown) is appended to the system prompt. The user prompt is built here: file paths only, short.
Usage is read per message while the call streams; the process is stopped as soon as processed tokens pass cap_tokens.
Exit codes: 0 ok, 2 bad input, 3 cap hit, 4 timeout, 5 output invalid, 6 claude failed. Every call is logged through
`leanmesh watch log`.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
sys.path.insert(0, HERE)
import lm_common as lm  # noqa: E402
import watch  # noqa: E402

PROMPT_MAX = 1200


def load_schema(spec, cfg, project_dir):
    """A schema is {key: type} with types str|list|dict|int|num|float|bool; by config name or from a JSON file."""
    if not spec:
        return None
    if spec in cfg.get("schemas", {}):
        return cfg["schemas"][spec]
    path = spec if os.path.isabs(spec) else os.path.join(project_dir, spec)
    data = lm._read_json(path)
    if not isinstance(data, dict):
        raise ValueError("schema %r is neither a config schema name nor a JSON file" % spec)
    return data.get("required", data)


def check_output(path, schema):
    """'' when valid, else the reason."""
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        return "output file was not written: %s" % path
    if schema is None:
        return ""
    try:
        with open(path) as f:
            d = json.load(f)
    except ValueError as e:
        return "output is not valid JSON: %s" % str(e)[:120]
    if not isinstance(d, dict):
        return "output must be a JSON object"
    bad = ["%s:%s" % (k, t) for k, t in schema.items() if not isinstance(d.get(k), lm.TYPES.get(t, object)) or
           (t in ("int", "num", "float") and isinstance(d.get(k), bool))]
    return "output misses or mistypes keys: " + ", ".join(bad) if bad else ""


def find_card(role, rc, project_dir):
    for c in (rc.get("card"), os.path.join(".leanmesh", "cards", role + ".md"),
              os.path.join(lm.ROOT, "roles", "cards", role + ".md")):
        if c:
            p = c if os.path.isabs(c) else os.path.join(project_dir, c)
            if os.path.isfile(p):
                return p
    return None


def build_prompt(role, inputs, out, schema, note):
    p = "Role: %s. Follow your role card in the system prompt exactly.\n" % role
    p += "Inputs (read only these): %s\n" % (", ".join(inputs) or "none")
    p += "Write your result to %s" % out
    if schema:
        p += " as one JSON object with keys " + ", ".join("%s:%s" % kv for kv in schema.items())
    p += ". Write nothing else.\n"
    if note:
        p += "Note: " + note
    return p[:PROMPT_MAX]


def run_role(cfg, project_dir, role, inputs, out, schema_spec=None, note="", model=None):
    """-> (exit code, result dict)."""
    rc = cfg.get("roles", {}).get(role)
    if not rc:
        return 2, {"error": "unknown role %r (config roles: %s)" % (role, ", ".join(cfg.get("roles", {})))}
    card = find_card(role, rc, project_dir)
    if not card:
        return 2, {"error": "no role card for %r" % role}
    try:
        schema = load_schema(schema_spec, cfg, project_dir)
    except ValueError as e:
        return 2, {"error": str(e)}
    absin = [i if os.path.isabs(i) else os.path.join(project_dir, i) for i in inputs]
    missing = [i for i in absin if not os.path.isfile(i)]
    if missing:
        return 2, {"error": "input files missing: " + ", ".join(missing)}
    size = sum(os.path.getsize(i) for i in absin)
    if size > int(rc["input_cap_chars"]):
        return 2, {"error": "inputs are %d bytes > input_cap_chars %d" % (size, rc["input_cap_chars"])}
    absout = out if os.path.isabs(out) else os.path.join(project_dir, out)
    os.makedirs(os.path.dirname(absout), exist_ok=True)
    if os.path.exists(absout):
        os.replace(absout, absout + ".prev")       # an old output must never pass for a new one
    model = model or rc["model"]
    turns = watch.turns_for(role, rc["max_turns"], project_dir)
    cap = int(rc["cap_tokens"])
    args = ["-p", build_prompt(role, inputs, out, schema, note), "--model", model,
            "--output-format", "stream-json", "--verbose", "--append-system-prompt-file", card,
            "--permission-mode", cfg["permission_mode"], "--tools", rc["tools"], "--max-turns", str(turns),
            "--setting-sources", cfg["setting_sources"], "--strict-mcp-config", "--no-session-persistence"]
    args += list(cfg.get("extra_args") or [])
    t0 = time.time()
    res = lm.run_claude(args, cfg, cap=cap, timeout=float(rc["timeout_s"]), cwd=project_dir)
    secs = round(time.time() - t0, 1)
    used = sum(res["usage"].values())
    over = res["killed"] == "cap" or used > cap
    if res["killed"] == "cap":
        code, err = 3, "stopped: %d tokens > cap %d" % (used, cap)
    elif res["killed"] == "timeout":
        code, err = 4, "stopped: timeout %s s" % rc["timeout_s"]
    elif res["is_error"]:
        code, err = 6, "claude failed (rc %s): %s" % (res["rc"], (res["text"] or res["stderr"]).strip()[-300:])
    else:
        err = check_output(absout, schema)
        code = 5 if err else (3 if over else 0)
        if not err and over:
            err = "finished but used %d tokens > cap %d" % (used, cap)
    row = lm.report_call(cfg, project_dir, role, model, res, cap=cap, over_cap=over, max_turns=turns, secs=secs,
                         exit=code, error=err or None)
    return code, {"ok": code == 0, "exit": code, "error": err, "total": row["total"], "secs": secs, "out": absout}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="leanmesh run-role", description="one headless capped call for a role")
    ap.add_argument("role")
    ap.add_argument("--in", dest="inputs", action="append", default=[], help="input file(s), comma-separated or repeated")
    ap.add_argument("--out", required=True)
    ap.add_argument("--schema")
    ap.add_argument("--note", default="")
    ap.add_argument("--model")
    ap.add_argument("--project")
    a = ap.parse_args(argv)
    proj = os.path.abspath(a.project or os.getcwd())
    cfg = lm.load_config(proj)
    inputs = [x for chunk in a.inputs for x in chunk.split(",") if x]
    code, res = run_role(cfg, proj, a.role, inputs, a.out, a.schema, a.note, a.model)
    print(json.dumps(res))
    return code


if __name__ == "__main__":
    sys.exit(main())
