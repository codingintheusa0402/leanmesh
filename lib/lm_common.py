"""Shared helpers for LeanMesh: config, state, the claude binary, transcript reading, small I/O utilities.

Standard library only; works on Python 3.9+.
"""
import glob
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta

VERSION = "1.1.1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Every config key and its built-in default. leanmesh.example.json mirrors this table (a test keeps them in sync).
DEFAULTS = {
    "claude_bin": "claude",
    "claude_projects_dir": "~/.claude/projects",
    "small_model": "haiku",
    "quiz_review_model": "sonnet",
    "day_budget_tokens": 5000000,
    "session_context_cap": 150000,
    "auto_backoff_minutes": 30,
    "auto_max_failures": 3,
    "auto_step_timeout": 600,
    "auto_claude_args": [],
    "on_over": "none",
    "compact_pane": "",
    "tmux_socket": "",
    "compact_every_hours": 6,
    "compact_keep_hint": "open items, decisions made, files by path",
    "request_file": ".leanmesh/state/refresh-requested.json",
    "alert_cmd": "",
    "rulebook": [],
    "relay_prompt_char": "❯",
    "statusline_cache_s": 60,
    "permission_mode": "acceptEdits",
    "setting_sources": "project,local",
    "extra_args": [],
    "roles": {
        "researcher": {"model": "sonnet", "cap_tokens": 400000, "timeout_s": 900, "max_turns": 30,
                       "tools": "Read,Grep,Glob,Write", "input_cap_chars": 60000},
        "summarizer": {"model": "haiku", "cap_tokens": 150000, "timeout_s": 300, "max_turns": 10,
                       "tools": "Read,Write", "input_cap_chars": 120000},
        "reviewer": {"model": "sonnet", "cap_tokens": 300000, "timeout_s": 600, "max_turns": 20,
                     "tools": "Read,Grep,Glob,Write", "input_cap_chars": 80000},
        "qa": {"model": "haiku", "cap_tokens": 150000, "timeout_s": 300, "max_turns": 15,
               "tools": "Read,Grep,Glob,Bash,Write", "input_cap_chars": 60000},
    },
    "schemas": {},
    "gates": [],
}

TYPES = {"str": str, "list": list, "dict": dict, "int": int, "num": (int, float), "float": (int, float), "bool": bool}


# ---------------------------------------------------------------- config / paths
def _merge(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def _read_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def user_config_path():
    return os.path.join(os.path.expanduser("~"), ".config", "leanmesh", "config.json")


def load_config(project_dir=None, overrides=None):
    """defaults <- user config <- project config <- env LEANMESH_<KEY> <- CLI overrides (later wins)."""
    project_dir = project_dir or os.getcwd()
    cfg = _merge(DEFAULTS, _read_json(user_config_path(), {}))
    cfg = _merge(cfg, _read_json(os.path.join(project_dir, ".leanmesh", "config.json"), {}))
    for k in DEFAULTS:
        raw = os.environ.get("LEANMESH_" + k.upper())
        if raw is None:
            continue
        try:
            val = json.loads(raw)
        except ValueError:
            val = raw
        if isinstance(DEFAULTS[k], str):
            val = raw
        cfg[k] = _merge(cfg[k], val) if isinstance(val, dict) and isinstance(cfg.get(k), dict) else val
    return _merge(cfg, {k: v for k, v in (overrides or {}).items() if v is not None})


def state_dir(project_dir=None, user=False):
    if user:
        d = os.path.join(os.path.expanduser("~"), ".local", "state", "leanmesh")
    else:
        d = os.path.join(project_dir or os.getcwd(), ".leanmesh", "state")
    os.makedirs(d, exist_ok=True)
    return d


def claude_bin(cfg=None):
    return os.environ.get("LEANMESH_CLAUDE_BIN") or os.path.expanduser((cfg or DEFAULTS).get("claude_bin") or "claude")


def projects_root(cfg=None):
    return os.path.expanduser(os.environ.get("LEANMESH_PROJECTS_DIR") or (cfg or DEFAULTS)["claude_projects_dir"])


def project_slug(path):
    """Claude Code names a project's transcript folder after its absolute path with every non-alphanumeric char as '-'."""
    return re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(path))


# ---------------------------------------------------------------- transcripts
def transcript_files(root, project=None, since=None):
    """All *.jsonl under root (or under one project's folder), optionally only files modified at/after `since`."""
    base = os.path.join(root, project_slug(project)) if project else root
    out = []
    for dp, _, fs in os.walk(base):
        for f in fs:
            if not f.endswith(".jsonl"):
                continue
            p = os.path.join(dp, f)
            try:
                if since and os.path.getmtime(p) < since.timestamp():
                    continue
            except OSError:
                continue
            out.append(p)
    return sorted(out)


def parse_ts(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone()
    except (ValueError, TypeError):
        return None


def _is_sub_file(path):
    return (os.sep + "subagents" + os.sep) in path or os.path.basename(path).startswith("agent-")


def usage_records(files, since=None, stats=None):
    """Stream assistant usage lines and dedupe them.

    One API response is written as several lines that repeat its usage; key = message.id, else requestId, else uuid.
    The copy with the largest output_tokens wins (streamed partials report less). '<synthetic>' and API-error lines
    are skipped. Returns {key: record}; record keys: ts, model, session, sidechain, input, output, cache_creation,
    cache_read, file.
    """
    recs = {}
    st = stats if stats is not None else {}
    for fp in files:
        nested = _is_sub_file(fp)
        try:
            fh = open(fp, "rb")
        except OSError:
            st["file_errors"] = st.get("file_errors", 0) + 1
            continue
        with fh:
            for raw in fh:
                if b'"assistant"' not in raw or b'"usage"' not in raw:
                    continue
                try:
                    d = json.loads(raw)
                except ValueError:
                    st["bad_json"] = st.get("bad_json", 0) + 1
                    continue
                if d.get("type") != "assistant" or d.get("isApiErrorMessage"):
                    continue
                m = d.get("message") or {}
                u = m.get("usage")
                if not isinstance(u, dict) or m.get("model") == "<synthetic>":
                    continue
                ts = parse_ts(d.get("timestamp"))
                if ts is None or (since and ts < since):
                    continue
                key = m.get("id") or d.get("requestId") or d.get("uuid") or "%s:%d" % (fp, len(recs))
                rec = {"ts": ts, "model": m.get("model") or "unknown",
                       "session": d.get("sessionId") or os.path.basename(fp)[:-6],
                       "sidechain": bool(d.get("isSidechain") or nested),
                       "input": int(u.get("input_tokens") or 0), "output": int(u.get("output_tokens") or 0),
                       "cache_creation": int(u.get("cache_creation_input_tokens") or 0),
                       "cache_read": int(u.get("cache_read_input_tokens") or 0), "file": fp}
                st["lines"] = st.get("lines", 0) + 1
                old = recs.get(key)
                if old is None or rec["output"] > old["output"]:
                    recs[key] = rec
                if old is not None:
                    st["duplicates"] = st.get("duplicates", 0) + 1
    return recs


def totals(rec):
    new = rec["input"] + rec["output"] + rec["cache_creation"]
    return new, new + rec["cache_read"]


def _count(r, *keys):
    """First of `keys` whose value is a plain number (a transcript's `cache_creation` is a dict of sub-counts)."""
    for k in keys:
        v = r.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return int(v)
    return 0


def context_of(rec_or_usage):
    r = rec_or_usage
    return _count(r, "input", "input_tokens") + _count(r, "cache_creation", "cache_creation_input_tokens") + \
        _count(r, "cache_read", "cache_read_input_tokens")


def session_context(path, tail_bytes=4000000):
    """Context size of the latest main-chain assistant message in a transcript (reads only the file's tail)."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            n = f.tell()
            f.seek(max(0, n - tail_bytes))
            lines = f.read().splitlines()
    except OSError:
        return None
    for raw in reversed(lines):
        if b'"assistant"' not in raw or b'"usage"' not in raw:
            continue
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        m = d.get("message") or {}
        if d.get("type") == "assistant" and not d.get("isSidechain") and isinstance(m.get("usage"), dict) \
                and m.get("model") != "<synthetic>":
            return context_of(m["usage"])
    return None


def find_session(cfg, session=None, project=None):
    """Transcript path of a session id, or the newest main transcript of a project (session=None)."""
    root = projects_root(cfg)
    if session:
        hits = glob.glob(os.path.join(root, "*", session + ".jsonl"))
        return max(hits, key=os.path.getmtime) if hits else None
    hits = [p for p in glob.glob(os.path.join(root, project_slug(project or os.getcwd()), "*.jsonl"))
            if not _is_sub_file(p)]
    return max(hits, key=os.path.getmtime) if hits else None


def start_of_day(days_back=0):
    d = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    return d - timedelta(days=days_back)


# ---------------------------------------------------------------- claude calls
USAGE_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


def run_claude(args, cfg, stdin_text=None, cap=None, timeout=None, cwd=None):
    """Run `claude <args>` expecting stream-json on stdout. Usage is summed per message id while streaming; the process
    is killed the moment that sum passes `cap`, or when `timeout` seconds pass.
    Returns {rc, text, usage, killed: ''|'cap'|'timeout', num_turns, is_error, stderr}."""
    cmd = [claude_bin(cfg)] + list(args)
    try:
        p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except OSError as e:
        return {"rc": 127, "text": "", "usage": dict.fromkeys(USAGE_KEYS, 0), "killed": "", "num_turns": None,
                "is_error": True, "stderr": str(e)}
    per_msg, final, err, state = {}, {}, [], {"killed": ""}
    lock = threading.Lock()

    def used():
        return sum(int(u.get(k) or 0) for u in per_msg.values() for k in USAGE_KEYS)

    def read_out():
        for line in p.stdout:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("type") == "assistant":
                m = d.get("message") or {}
                with lock:
                    per_msg[m.get("id") or len(per_msg)] = m.get("usage") or {}
                    if cap and not state["killed"] and used() > cap:
                        state["killed"] = "cap"
                        p.kill()
            elif d.get("type") == "result":
                final.update(d)

    def read_err():
        for line in p.stderr:
            err.append(line)

    threads = [threading.Thread(target=read_out, daemon=True), threading.Thread(target=read_err, daemon=True)]
    for t in threads:
        t.start()
    if stdin_text is not None:
        try:
            p.stdin.write(stdin_text)
            p.stdin.close()
        except OSError:
            pass
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        with lock:
            state["killed"] = state["killed"] or "timeout"
        p.kill()
        p.wait()
    for t in threads:
        t.join(5)
    for s in (p.stdout, p.stderr):
        s.close()
    usage ={k: int((final.get("usage") or {}).get(k) or 0) for k in USAGE_KEYS}
    if state["killed"] or not final.get("usage"):
        usage = {k: sum(int(u.get(k) or 0) for u in per_msg.values()) for k in USAGE_KEYS}
    return {"rc": p.returncode, "text": str(final.get("result") or ""), "usage": usage, "killed": state["killed"],
            "num_turns": final.get("num_turns"), "is_error": bool(final.get("is_error")) or p.returncode != 0,
            "cost_usd": final.get("total_cost_usd"), "stderr": "".join(err)[-2000:]}


def report_call(cfg, project_dir, role, model, res, **extra):
    """Print one usage JSON line on stderr and log the call through watch's log."""
    sys.path.insert(0, os.path.join(ROOT, "token"))
    import watch  # noqa: E402
    u = res["usage"]
    row = dict(role=role, model=model, input=u["input_tokens"], output=u["output_tokens"],
               cache_creation=u["cache_creation_input_tokens"], cache_read=u["cache_read_input_tokens"],
               turns=res.get("num_turns"), cost_usd=res.get("cost_usd"), **extra)
    row = watch.log_row(row, project_dir, cfg)
    print(json.dumps({"leanmesh_usage": row}), file=sys.stderr)
    return row


# ---------------------------------------------------------------- small utilities
def append_jsonl(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(row) + "\n")


def save_json(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = "%s.tmp%d" % (path, os.getpid())
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


def alert(cfg, message, project_dir=None):
    """One digest line in the state dir, then the configured alert command (message on stdin) or stderr."""
    line = "%s %s" % (datetime.now().strftime("%Y-%m-%d %H:%M"), message)
    with open(os.path.join(state_dir(project_dir), "digest.log"), "a") as f:
        f.write(line + "\n")
    cmd = cfg.get("alert_cmd")
    if cmd:
        subprocess.run(cmd, shell=True, input=message, text=True, timeout=60)
    else:
        print("leanmesh: " + message, file=sys.stderr)
    return line


def file_signature(paths):
    parts = []
    for p in paths:
        try:
            st = os.stat(p)
            parts.append("%s:%d:%d" % (p, st.st_size, int(st.st_mtime * 1000)))
        except OSError:
            parts.append(p + ":missing")
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def fmt_tokens(n):
    n = int(n or 0)
    if n >= 1000000:
        return "%.1fM" % (n / 1e6)
    if n >= 1000:
        return "%dk" % round(n / 1e3)
    return str(n)


def quote_cmd(cmd):
    return " ".join(shlex.quote(c) for c in cmd)


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def wait_for(pred, timeout, step=0.5):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pred():
            return True
        time.sleep(step)
    return pred()
