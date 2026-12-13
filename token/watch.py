#!/usr/bin/env python3
"""leanmesh watch: token budgets.

  leanmesh watch log '<json row>' | -          append one row per headless call to the state log
  leanmesh watch report [--day YYYY-MM-DD] [--json]   per role: calls, tokens, share of the day
  leanmesh watch budget [--transcripts]       today's tokens vs day_budget_tokens; exit 3 when over
  leanmesh watch session [--session ID | --latest] [--cap N] [--on-over MODE] [--dry-run]
        context of a session over session_context_cap -> digest line + on_over action; exit 3 when over

Row total = input + output + cache_creation + cache_read. A role over its cap twice in a row gets half its max_turns on
later calls until it finishes a call under cap (state file role_flags.json).
on_over: none | request-refresh (write the request file) | compact (send "/compact <hint>" to the configured pane through
relay, at most once per compact_every_hours).
"""
import argparse
import json
import os
import sys
import threading
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "mesh"))
import lm_common as lm  # noqa: E402

_LOCK = threading.RLock()
PARTS = ("input", "output", "cache_creation", "cache_read")


def _paths(project_dir):
    d = lm.state_dir(project_dir)
    return os.path.join(d, "tokens.jsonl"), os.path.join(d, "role_flags.json"), os.path.join(d, "session_watch.json")


def log_row(row, project_dir=None, cfg=None):
    cfg = cfg or lm.load_config(project_dir)
    row = dict(row)
    row.setdefault("ts", lm.now_iso())
    for k in PARTS:
        row[k] = int(row.get(k) or 0)
    row["total"] = sum(row[k] for k in PARTS)
    tok, flags, _ = _paths(project_dir)
    with _LOCK:
        lm.append_jsonl(tok, row)
        role = row.get("role")
        if role and "over_cap" in row:
            fl = lm._read_json(flags, {})
            cur = fl.get(role, {"streak": 0})
            if row.get("over_cap"):
                cur["streak"] = cur.get("streak", 0) + 1
                lm.alert(cfg, "role %s over its token cap (%d > %s)%s" % (
                    role, row["total"], row.get("cap", "?"),
                    "; max_turns halved from its next call" if cur["streak"] >= 2 else ""), project_dir)
            else:
                cur["streak"] = 0
            fl[role] = cur
            lm.save_json(flags, fl)
    return row


def turns_for(role, max_turns, project_dir=None):
    """Half of max_turns (at least 1) after two over-cap calls in a row for this role."""
    fl = lm._read_json(_paths(project_dir)[1], {})
    if fl.get(role, {}).get("streak", 0) >= 2:
        return max(1, int(max_turns) // 2)
    return int(max_turns)


def rows(project_dir=None, day=None):
    out = []
    try:
        with open(_paths(project_dir)[0]) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if day is None or str(r.get("ts", "")).startswith(day):
                    out.append(r)
    except OSError:
        pass
    return out


def report(project_dir=None, day=None, cfg=None):
    cfg = cfg or lm.load_config(project_dir)
    day = day or datetime.now().strftime("%Y-%m-%d")
    rs = rows(project_dir, day)
    tot = sum(int(r.get("total") or 0) for r in rs)
    by = {}
    for r in rs:
        b = by.setdefault(r.get("role") or "?", {"calls": 0, "tokens": 0, "over_cap": 0, "failed": 0})
        b["calls"] += 1
        b["tokens"] += int(r.get("total") or 0)
        b["over_cap"] += 1 if r.get("over_cap") else 0
        b["failed"] += 1 if r.get("error") else 0
    for b in by.values():
        b["share"] = round(b["tokens"] / tot, 3) if tot else 0
    fl = lm._read_json(_paths(project_dir)[1], {})
    return {"day": day, "total": tot, "budget": cfg["day_budget_tokens"], "calls": len(rs),
            "roles": dict(sorted(by.items(), key=lambda kv: -kv[1]["tokens"])),
            "halved_roles": sorted(k for k, v in fl.items() if v.get("streak", 0) >= 2)}


def day_total(project_dir=None, cfg=None, transcripts=False):
    if transcripts:
        since = lm.start_of_day()
        recs = lm.usage_records(lm.transcript_files(lm.projects_root(cfg), None, since), since)
        return sum(lm.totals(r)[1] for r in recs.values())
    return sum(int(r.get("total") or 0) for r in rows(project_dir, datetime.now().strftime("%Y-%m-%d")))


def session_check(cfg, project_dir=None, session=None, cap=None, on_over=None, dry=False):
    """-> (result dict, exit code). Exit 3 when the session is over its context cap."""
    cap = int(cap or cfg["session_context_cap"])
    mode = on_over or cfg["on_over"]
    path = lm.find_session(cfg, session, project_dir)
    if not path:
        return {"session": session, "action": "none (no transcript found)"}, 0
    sid = os.path.basename(path)[:-6]
    ctx = lm.session_context(path)
    out = {"session": sid, "context": ctx, "cap": cap, "on_over": mode}
    if ctx is None or ctx <= cap:
        out["action"] = "none (under cap)"
        return out, 0
    stf = _paths(project_dir)[2]
    st = lm._read_json(stf, {})
    msg = "session %s context %d over cap %d" % (sid[:8], ctx, cap)
    if mode == "request-refresh":
        req = os.path.join(project_dir or os.getcwd(), cfg["request_file"])
        out["action"] = "request file %s" % req
        if not dry:
            lm.save_json(req, {"session": sid, "context": ctx, "cap": cap, "ts": lm.now_iso()})
    elif mode == "compact":
        pane = cfg.get("compact_pane")
        last = st.get("last_compact", {}).get(sid)
        recent = last and datetime.fromisoformat(last) > datetime.now().astimezone() - timedelta(
            hours=float(cfg["compact_every_hours"]))
        if not pane:
            out["action"] = "none (compact_pane not configured)"
        elif recent:
            out["action"] = "none (compacted at %s)" % last
        elif dry:
            out["action"] = "would send /compact to %s" % pane
        else:
            import relay
            ok, why = relay.inject(pane, "/compact " + cfg["compact_keep_hint"], socket=cfg.get("tmux_socket") or None,
                                   wait=0, prompt_char=cfg["relay_prompt_char"])
            out["action"] = "compact %s%s" % ("sent" if ok else "not sent", "" if ok else " (%s)" % why)
            if ok:
                st.setdefault("last_compact", {})[sid] = lm.now_iso()
    else:
        out["action"] = "none"
    if not dry:
        lm.alert(cfg, msg + "; action: " + out["action"], project_dir)
        st["last"] = out
        lm.save_json(stf, st)
    return out, 3


def main(argv=None):
    ap = argparse.ArgumentParser(prog="leanmesh watch", description="token budgets")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("log")
    p.add_argument("row", nargs="?", default="-")
    p = sub.add_parser("report")
    p.add_argument("--day")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("budget")
    p.add_argument("--transcripts", action="store_true", help="count all Claude Code usage today, not only logged calls")
    p = sub.add_parser("session")
    p.add_argument("--session")
    p.add_argument("--latest", action="store_true")
    p.add_argument("--cap", type=int)
    p.add_argument("--on-over", choices=("none", "request-refresh", "compact"))
    p.add_argument("--dry-run", action="store_true")
    for p in sub.choices.values():
        p.add_argument("--project", help="project directory (default: current directory)")
    a = ap.parse_args(argv)
    proj = os.path.abspath(a.project or os.getcwd())
    cfg = lm.load_config(proj)
    if a.cmd == "log":
        raw = sys.stdin.read() if a.row == "-" else a.row
        try:
            row = json.loads(raw)
        except ValueError:
            print("watch log: row is not JSON", file=sys.stderr)
            return 2
        print(json.dumps(log_row(row, proj, cfg)))
        return 0
    if a.cmd == "report":
        r = report(proj, a.day, cfg)
        if a.json:
            print(json.dumps(r, indent=1))
            return 0
        print("%s: %d / %d tokens, %d calls" % (r["day"], r["total"], r["budget"], r["calls"]))
        for k, v in r["roles"].items():
            print("  %-16s %3d calls %12d  %3.0f%%%s" % (k, v["calls"], v["tokens"], 100 * v["share"],
                                                       "  OVER-CAP" if v["over_cap"] else ""))
        if r["halved_roles"]:
            print("  max_turns halved: " + ", ".join(r["halved_roles"]))
        return 0
    if a.cmd == "budget":
        tot = day_total(proj, cfg, a.transcripts)
        over = tot >= int(cfg["day_budget_tokens"])
        print("today %d / %d tokens -> %s" % (tot, cfg["day_budget_tokens"], "OVER" if over else "ok"))
        if over:
            lm.alert(cfg, "day token budget spent (%d / %d)" % (tot, cfg["day_budget_tokens"]), proj)
        return 3 if over else 0
    out, rc = session_check(cfg, proj, a.session, a.cap, a.on_over, a.dry_run)
    print(json.dumps(out))
    return rc


if __name__ == "__main__":
    sys.exit(main())
