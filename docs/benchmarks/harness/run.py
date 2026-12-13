#!/usr/bin/env python3
"""Benchmark runner: headless Claude Code runs across arms, one at a time, resumable.

Example:
  python3 run.py --tasks t1,t2 --arms default,leanmesh --runs 2 --model <model-id> \
      --work /private/tmp/leanmesh-bench --out ../raw

Each run gets a fresh work dir outside any home folder, a fixture regenerated from the task seed, and its ground truth in a
separate directory that is never inside the work dir. Results land in <out>/<task>__<arm>__r<N>/.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

TRANSPORT_RE = re.compile(r"(auth|log ?in|401|403|ECONN|ETIMEDOUT|ENOTFOUND|network|overloaded|529|503|socket|fetch failed)", re.I)
TAP = r'''#!/usr/bin/env python3
# Transparent wrapper around the real claude binary: forwards everything, appends stdout to $BENCH_TAP_FILE,
# and adds the isolation flags when the caller did not pass them.
import os, subprocess, sys
args = sys.argv[1:]
extra = []
if "--setting-sources" not in args:
    extra += ["--setting-sources", "project"]
if "--strict-mcp-config" not in args:
    extra += ["--strict-mcp-config", "--mcp-config", os.environ["BENCH_EMPTY_MCP"]]
p = subprocess.Popen([os.environ["BENCH_REAL_CLAUDE"]] + args + extra, stdout=subprocess.PIPE)
tap = open(os.environ["BENCH_TAP_FILE"], "ab")
tap.write(b'{"type": "tap_call_start"}\n'); tap.flush()
for chunk in iter(lambda: p.stdout.read1(65536), b""):
    sys.stdout.buffer.write(chunk); sys.stdout.buffer.flush(); tap.write(chunk); tap.flush()
sys.exit(p.wait())
'''


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def claude_bin():
    return os.environ.get("LEANMESH_CLAUDE_BIN") or "claude"


def claude_version():
    try:
        return subprocess.run([claude_bin(), "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def git_commit(path):
    try:
        r = subprocess.run(["git", "-C", path, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=10)
        return r.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def zero_usage():
    return {k: 0 for k in common.TOKEN_KEYS}


def add_usage(a, b):
    for k in common.TOKEN_KEYS:
        a[k] += b[k]


def kill_group(proc):
    """Stop only the process group this runner started."""
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return
    for _ in range(50):
        if proc.poll() is not None:
            return
        time.sleep(0.1)
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def run_claude(prompt, workdir, cfg, stream_fh, remaining_s, resume=None, step=0):
    """One claude invocation. Returns a stats dict. Raw stdout is written to stream_fh as it arrives."""
    cmd = [claude_bin(), "-p", prompt, "--model", cfg["model"], "--setting-sources", "project", "--strict-mcp-config",
           "--mcp-config", cfg["mcp_config"], "--output-format", "stream-json", "--verbose",
           "--allowedTools", cfg["allowed_tools"], "--max-turns", str(cfg["max_turns"])]
    if resume:
        cmd += ["--resume", resume]
    stream_fh.write(json.dumps({"type": "harness_step", "step": step, "resume": bool(resume), "at": now()}) + "\n")
    err = tempfile.TemporaryFile()
    proc = subprocess.Popen(cmd, cwd=workdir, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err,
                            start_new_session=True, env=cfg["env"])
    state = {"timed_out": False}

    def on_timeout():
        state["timed_out"] = True
        kill_group(proc)

    timer = threading.Timer(max(1.0, remaining_s), on_timeout)
    timer.start()
    st = {"result": None, "results": [], "init": None, "first_overhead": None, "msgs": {}, "events": 0}
    try:
        for raw in proc.stdout:
            line = raw.decode("utf-8", "replace")
            stream_fh.write(common.sanitize(line))
            stream_fh.flush()
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            st["events"] += 1
            t = ev.get("type")
            if t == "system" and ev.get("subtype") == "init":
                st["init"] = {"tools": len(ev.get("tools") or []), "mcp_servers": len(ev.get("mcp_servers") or []),
                              "skills": len(ev.get("skills") or []), "agents": len(ev.get("agents") or []),
                              "slash_commands": len(ev.get("slash_commands") or []), "plugins": len(ev.get("plugins") or [])}
            elif t == "assistant":
                m = ev.get("message") or {}
                u = common.usage_dict(m.get("usage"))
                if st["first_overhead"] is None:
                    st["first_overhead"] = u["input"] + u["cache_creation"] + u["cache_read"]
                st["msgs"][m.get("id") or "n%d" % len(st["msgs"])] = (u, bool(ev.get("parent_tool_use_id")))
            elif t == "result":
                st["result"] = ev
                st["results"].append(ev)
        proc.wait()
    finally:
        timer.cancel()
        if proc.poll() is None:
            kill_group(proc)
    err.seek(0)
    st["stderr"] = common.sanitize(err.read().decode("utf-8", "replace"))[-4000:]
    err.close()
    st["exit_code"] = proc.returncode
    st["timed_out"] = state["timed_out"]
    return st


def model_usage_of(ev):
    """Per-model usage of one result event, normalised to the four components plus cost."""
    mu = {}
    for model, v in ((ev or {}).get("modelUsage") or {}).items():
        mu[model] = {"input": int(v.get("inputTokens") or 0), "output": int(v.get("outputTokens") or 0),
                     "cache_creation": int(v.get("cacheCreationInputTokens") or 0),
                     "cache_read": int(v.get("cacheReadInputTokens") or 0), "cost_usd": float(v.get("costUSD") or 0)}
    return mu


def call_delta(ev, state):
    """What ONE claude call spent, sub-agents included -> (usage, per-model usage, cost_usd).

    A result event's `modelUsage` and `total_cost_usd` are cumulative over the whole session when a call resumes it
    (`--resume`), and they include sub-agent usage; the event's own `usage` field is per call but covers the main agent
    only. So the cost of a call is its cumulative figures minus the last ones seen for the same session id (`state`,
    updated here). A call on a new session starts from zero."""
    ev = ev or {}
    cum = model_usage_of(ev)
    sid = ev.get("session_id")
    base = state.get(sid) or {"models": {}, "cost": 0.0}
    models = {}
    for m, v in cum.items():
        b = base["models"].get(m) or {}
        models[m] = {k: v[k] - (b.get(k) or 0) for k in v}
    cost = float(ev.get("total_cost_usd") or 0) - base["cost"]
    if sid and cum:
        state[sid] = {"models": cum, "cost": float(ev.get("total_cost_usd") or 0)}
    if not cum:
        return common.usage_dict(ev.get("usage")), {}, float(ev.get("total_cost_usd") or 0)
    usage = zero_usage()
    for v in models.values():
        add_usage(usage, v)
    return usage, models, cost


def step_summary(st, state):
    ev = st["result"] or {}      # the last result event of the call
    usage, mu, cost = call_delta(ev, state)
    main_only = zero_usage()
    for r in st["results"]:
        add_usage(main_only, common.usage_dict(r.get("usage")))
    rec = zero_usage()
    sub = 0
    for u, is_sub in st["msgs"].values():
        add_usage(rec, u)
        sub += is_sub
    # A call that starts background sub-agents can emit more than one result event (one per wake-up): turns and
    # durations add up, cost and modelUsage are already cumulative in the last event.
    return {"usage": usage, "main_agent_usage": main_only, "recomputed_usage": rec, "subagent_messages": sub,
            "model_usage": mu, "cost_usd": cost,
            "duration_ms": sum(int(r.get("duration_ms") or 0) for r in st["results"]),
            "turns": sum(int(r.get("num_turns") or 0) for r in st["results"]), "result_events": len(st["results"]), "is_error": bool(ev.get("is_error")) or st["result"] is None,
            "terminal_reason": ev.get("terminal_reason") or ev.get("subtype"), "stop_reason": ev.get("stop_reason"),
            "session_id": ev.get("session_id"), "text": ev.get("result") if isinstance(ev.get("result"), str) else "",
            "timed_out": st["timed_out"], "exit_code": st["exit_code"], "events": st["events"]}


def is_transport_error(st, summ):
    if st["timed_out"]:
        return False
    if st["result"] is None and not st["msgs"]:
        return True
    return summ["is_error"] and not st["msgs"] and bool(TRANSPORT_RE.search(summ["text"] + st["stderr"]))


def refresh_step(workdir, session_id, cap, tap_dir, empty_mcp, base_env, cum_state):
    """t5 driver for the session-refresh arm, written against the documented interface:
    `leanmesh refresh --session <id> --headless --cap N` emits .leanmesh/handoffs/<name>/BOOTSTRAP.md.
    Returns (bootstrap_text_or_None, usage, cost_usd, note)."""
    refresh_step.last_models = {}
    here = os.path.dirname(os.path.abspath(__file__))
    binary = os.environ.get("LEANMESH_BIN") or os.path.abspath(os.path.join(here, "..", "..", "..", "bin", "leanmesh"))
    if not os.path.exists(binary):
        return None, zero_usage(), 0.0, "leanmesh CLI not found at the expected path; refresh skipped"
    tap_script = os.path.join(tap_dir, "claude_tap.py")
    with open(tap_script, "w", encoding="utf-8") as fh:
        fh.write(TAP)
    os.chmod(tap_script, 0o755)
    tap_file = os.path.join(tap_dir, "tap.out")
    open(tap_file, "wb").close()
    env = dict(base_env)
    env.update({"LEANMESH_CLAUDE_BIN": tap_script, "BENCH_REAL_CLAUDE": shutil.which(claude_bin()) or claude_bin(),
                "BENCH_TAP_FILE": tap_file, "BENCH_EMPTY_MCP": empty_mcp})
    t0 = time.time()
    try:
        p = subprocess.run([binary, "refresh", "--session", session_id, "--headless", "--cap", str(cap)], cwd=workdir,
                           env=env, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
        note = "exit=%s" % p.returncode
        if p.returncode not in (0,):
            note += " stderr=" + common.sanitize((p.stderr or "")[-300:]).replace("\n", " ")
    except subprocess.TimeoutExpired:
        return None, zero_usage(), 0.0, "refresh timed out"
    usage, cost, models = zero_usage(), 0.0, {}
    with open(tap_file, encoding="utf-8", errors="replace") as fh:
        raw = fh.read()
    calls = []
    for line in raw.splitlines():
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if not isinstance(o, dict):
            continue
        if o.get("type") == "tap_call_start":
            calls.append(None)
        elif o.get("type") == "result" and calls:
            calls[-1] = o          # last result event of a call: its modelUsage and cost are cumulative
    for o in calls:
        if o:
            u, mods, c = call_delta(o, cum_state)
            add_usage(usage, u)
            cost += c
            for m, v in mods.items():
                d = models.setdefault(m, {"input": 0, "output": 0, "cache_creation": 0, "cache_read": 0, "cost_usd": 0.0})
                for k2 in d:
                    d[k2] += v[k2]
    note += "; %d claude calls seen, %d with a result" % (len(calls), sum(1 for o in calls if o))
    if not calls:
        note += "; no refresh needed" if "no refresh needed" in (p.stdout or "") else "; refresh made no claude call that the tap could see (usage 0)"
    refresh_step.last_models = models
    boot = None
    newest = 0
    hand = os.path.join(workdir, ".leanmesh", "handoffs")
    if os.path.isdir(hand):
        for d in os.listdir(hand):
            f = os.path.join(hand, d, "BOOTSTRAP.md")
            if os.path.isfile(f) and os.path.getmtime(f) >= t0 - 1 and os.path.getmtime(f) >= newest:
                newest = os.path.getmtime(f)
                with open(f, encoding="utf-8", errors="replace") as fh:
                    boot = fh.read()
    return boot, usage, cost, note


def arm_env(arm):
    """Child environment of an arm: the parent's, with the arm's `path_prepend` folders put in front of PATH
    ("{repo}" stands for the repository root; the installer's link has the same effect for a real install)."""
    env = dict(os.environ)
    repo = os.path.abspath(os.path.join(common.HERE, "..", "..", ".."))
    pre = [p.replace("{repo}", repo) for p in arm.get("path_prepend") or []]
    if pre:
        env["PATH"] = os.pathsep.join(pre + [env.get("PATH", "")])
    return env


def task_number(task_id):
    m = re.match(r"t(\d+)", task_id)
    return int(m.group(1)) if m else 1


def arm_order(task_id, arm_names):
    """Arm sequence for a task: the first arm rotates with the task number (t1 default first, t2 leanmesh first, ...)."""
    k = (task_number(task_id) - 1) % len(arm_names)
    return arm_names[k:] + arm_names[:k]


def transcript_usage(workdir):
    """Cross-check: usage summed from the transcript files of every session started in `workdir` (main files and their
    `subagents/` folders), one count per message id. Returns None when the folder is not found."""
    root = os.path.join(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude"), "projects",
                        re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(workdir)))
    if not os.path.isdir(root):
        return None
    seen = {}
    for dp, _, fns in os.walk(root):
        for fn in fns:
            if not fn.endswith(".jsonl"):
                continue
            with open(os.path.join(dp, fn), encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    m = e.get("message") if isinstance(e, dict) else None
                    if isinstance(m, dict) and e.get("type") == "assistant" and isinstance(m.get("usage"), dict) \
                            and m.get("model") != "<synthetic>":
                        seen[m.get("id") or e.get("uuid")] = common.usage_dict(m["usage"])
    out = zero_usage()
    for u in seen.values():
        add_usage(out, u)
    out["messages"] = len(seen)
    return out


def run_one(task_id, arm, run_no, args, work_root, out_root, empty_mcp, position=None):
    run_id = "%s__%s__r%d" % (task_id, arm["name"], run_no)
    out_dir = os.path.join(out_root, run_id)
    if os.path.exists(os.path.join(out_dir, "result.json")):
        print("skip (done): %s" % run_id)
        return None
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir)
    task = common.load_task(task_id)
    task_dir = os.path.join(common.TASKS_DIR, task_id)
    seed = args.seed if args.seed is not None else task["seed"]
    workdir = os.path.join(work_root, run_id)
    shutil.rmtree(workdir, ignore_errors=True)
    os.makedirs(workdir)
    truth_dir = tempfile.mkdtemp(prefix=".truth-", dir=work_root)
    warnings, retries = [], []
    try:
        subprocess.run([sys.executable, os.path.join(task_dir, "make_fixture.py"), "--workdir", workdir, "--truth", truth_dir,
                        "--seed", str(seed)], check=True)
        vars_ = common.load_json(os.path.join(truth_dir, "vars.json"), {})
        arm_dir = os.path.join(common.ARMS_DIR, arm["name"])
        subprocess.run(["sh", os.path.join(arm_dir, "setup.sh"), workdir], check=True)
        mcp = empty_mcp
        if arm.get("mcp_config"):
            mcp = os.path.join(arm_dir, arm["mcp_config"])
        prompts = task.get("prompts") or [task["prompt"]]
        for k, v in vars_.items():
            prompts = [p.replace("{%s}" % k, str(v)) for p in prompts]
        cfg = {"model": args.model, "mcp_config": mcp, "allowed_tools": task["allowedTools"], "max_turns": task["max_turns"],
               "env": arm_env(arm)}
        timeout_s = args.timeout or task["timeout_s"]
        started = now()
        t_start = time.time()
        totals = {"usage": zero_usage(), "recomputed_usage": zero_usage(), "main_agent_usage": zero_usage(), "cost_usd": 0.0, "duration_ms": 0, "turns": 0}
        model_usage, steps, texts, sessions = {}, [], [], []
        init, first_overhead, timed_out, is_error, terminal = None, None, False, False, None
        sid, pending_boot = None, None
        cum_state = {}
        do_refresh = bool(arm.get("refresh_between_steps")) and len(prompts) > 1
        cap = task.get("bench_cap_tokens", 45000)
        with open(os.path.join(out_dir, "stream.jsonl"), "w", encoding="utf-8") as sfh:
            for i, prompt in enumerate(prompts):
                p, resume = prompt, sid
                if pending_boot:
                    p, resume = pending_boot.rstrip() + "\n\n" + prompt, None
                    pending_boot = None
                remaining = timeout_s - (time.time() - t_start)
                if remaining <= 1:
                    timed_out, is_error = True, True
                    break
                st = run_claude(p, workdir, cfg, sfh, remaining, resume, i + 1)
                summ = step_summary(st, cum_state)
                if is_transport_error(st, summ):
                    retries.append({"step": i + 1, "reason": (summ["text"] + st["stderr"])[:200]})
                    st = run_claude(p, workdir, cfg, sfh, timeout_s - (time.time() - t_start), resume, i + 1)
                    summ = step_summary(st, cum_state)
                if init is None:
                    init, first_overhead = st["init"], st["first_overhead"]
                add_usage(totals["usage"], summ["usage"])
                add_usage(totals["recomputed_usage"], summ["recomputed_usage"])
                add_usage(totals["main_agent_usage"], summ["main_agent_usage"])
                for key in ("cost_usd", "duration_ms", "turns"):
                    totals[key] += summ[key]
                for model, v in summ["model_usage"].items():
                    d = model_usage.setdefault(model, {"input": 0, "output": 0, "cache_creation": 0, "cache_read": 0, "cost_usd": 0.0})
                    for k2 in d:
                        d[k2] += v[k2]
                texts.append(summ["text"])
                sessions.append(summ["session_id"])
                steps.append({k: summ[k] for k in ("usage", "cost_usd", "duration_ms", "turns", "is_error", "terminal_reason",
                                                    "session_id", "timed_out", "exit_code", "subagent_messages", "result_events",
                                                    "main_agent_usage")})
                steps[-1]["resumed"] = bool(resume)
                terminal = summ["terminal_reason"]
                if summ["timed_out"]:
                    timed_out = True
                if summ["is_error"]:
                    is_error = True
                    break
                sid = summ["session_id"]
                if do_refresh and i < len(prompts) - 1 and sid:
                    boot, ru, rc, note = refresh_step(workdir, sid, cap, tempfile.mkdtemp(prefix=".tap-", dir=work_root), empty_mcp, cfg["env"], cum_state)
                    add_usage(totals["usage"], ru)
                    totals["cost_usd"] += rc
                    for m, v in getattr(refresh_step, "last_models", {}).items():
                        d = model_usage.setdefault(m, {"input": 0, "output": 0, "cache_creation": 0, "cache_read": 0, "cost_usd": 0.0})
                        for k2 in d:
                            d[k2] += v[k2]
                    steps[-1]["refresh"] = {"usage": ru, "cost_usd": rc, "emitted_bootstrap": bool(boot), "note": note}
                    if boot:
                        pending_boot = boot
                    elif "no refresh needed" not in note:
                        warnings.append("step %d: %s" % (i + 1, note))
        ended = now()
        u = totals["usage"]
        result = {
            "run_id": run_id, "task": task_id, "arm": arm["name"], "run": run_no, "model": args.model, "steps": steps,
            "usage": u, "total_tokens": common.total_tokens(u), "new_tokens": common.new_tokens(u),
            "recomputed_usage": totals["recomputed_usage"], "main_agent_usage": totals["main_agent_usage"],
            "transcript_usage": transcript_usage(workdir), "model_usage": model_usage,
            "cost_usd": round(totals["cost_usd"], 6), "duration_ms": totals["duration_ms"],
            "wall_s": round(time.time() - t_start, 1), "turns": totals["turns"],
            "is_error": is_error, "timed_out": timed_out, "terminal_reason": terminal, "session_ids": sessions,
            "init": init, "first_request_overhead": first_overhead,
            "usage_source": "modelUsage of each call's last result event (sub-agents included)",
        }
        answer = texts[-1] if len(texts) == 1 else json.dumps({"steps": texts})
        answer = common.sanitize(answer or "")
        with open(os.path.join(out_dir, "answer.txt"), "w", encoding="utf-8") as fh:
            fh.write(answer)
        shutil.copy(os.path.join(truth_dir, "truth.json"), os.path.join(out_dir, "truth.json"))
        chk = subprocess.run([sys.executable, os.path.join(task_dir, "check.py"), "--workdir", workdir,
                              "--truth", os.path.join(truth_dir, "truth.json"), "--answer", os.path.join(out_dir, "answer.txt")],
                             capture_output=True, text=True, timeout=300)
        try:
            check = json.loads(chk.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            check = {"score": 0.0, "passed": False, "details": {"checker_error": common.sanitize(chk.stderr[-500:])}}
        common.dump_json(os.path.join(out_dir, "check.json"), check)
        common.dump_json(os.path.join(out_dir, "env.json"), {
            "claude_version": claude_version(), "model": args.model, "arm": arm["name"], "task": task_id, "run": run_no,
            "seed": seed, "started": started, "ended": ended, "platform": sys.platform,
            "mcp_config": "arm-provided:" + arm["mcp_config"] if arm.get("mcp_config") else "empty",
            "allowed_tools": task["allowedTools"], "max_turns": task["max_turns"], "timeout_s": timeout_s,
            "isolation": "--setting-sources project --strict-mcp-config", "retries": retries, "warnings": warnings,
            "harness_commit": git_commit(common.HERE), "position": position,
            "path_prepend": arm.get("path_prepend") or []})
        common.dump_json(os.path.join(out_dir, "result.json"), result)
        print("done: %s total=%d new=%d cost=$%.4f turns=%d score=%s%s" % (
            run_id, result["total_tokens"], result["new_tokens"], result["cost_usd"], result["turns"], check["score"],
            " ERROR" if is_error else ""))
        return result
    finally:
        shutil.rmtree(truth_dir, ignore_errors=True)
        if not args.keep_work:
            shutil.rmtree(workdir, ignore_errors=True)
        td = os.path.join(common.ARMS_DIR, arm["name"], "teardown.sh")
        if os.path.exists(td):
            subprocess.run(["sh", td, workdir], capture_output=True)


def arm_new_tokens(out_root, arm_name):
    total = 0
    if os.path.isdir(out_root):
        for d in os.listdir(out_root):
            r = common.load_json(os.path.join(out_root, d, "result.json"))
            if r and r.get("arm") == arm_name:
                total += r.get("new_tokens", 0)
    return total


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", default="t1,t2,t3,t4,t5")
    ap.add_argument("--arms", default="default,leanmesh")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--work", default="/private/tmp/leanmesh-bench")
    ap.add_argument("--out", default=os.path.join(common.HERE, "..", "raw"))
    ap.add_argument("--seed", type=int, default=None, help="override the seed in task.json")
    ap.add_argument("--timeout", type=int, default=None, help="override timeout_s from task.json")
    ap.add_argument("--keep-work", action="store_true", help="keep each work dir after the run")
    args = ap.parse_args()

    work_root = os.path.abspath(args.work)
    if os.path.expanduser("~") != "/" and (work_root + "/").startswith(os.path.expanduser("~") + "/"):
        sys.exit("refusing: --work must be outside the home folder (parent-folder instruction files would leak into runs)")
    out_root = os.path.abspath(args.out)
    os.makedirs(work_root, exist_ok=True)
    os.makedirs(out_root, exist_ok=True)
    empty_mcp = os.path.join(work_root, "_empty_mcp.json")
    with open(empty_mcp, "w", encoding="utf-8") as fh:
        fh.write('{"mcpServers":{}}\n')
    tasks = [common.resolve_task(t) for t in args.tasks.split(",") if t]
    arm_names = [a for a in args.arms.split(",") if a]
    arms = {n: common.load_json(os.path.join(common.ARMS_DIR, n, "arm.json")) for n in arm_names}
    for n, a in arms.items():
        if a is None:
            sys.exit("unknown arm: %s" % n)

    for task_id in tasks:
        sequence = 0
        for arm_pos, n in enumerate(arm_order(task_id, arm_names), 1):
            arm = arms[n]
            if arm.get("tasks") and task_id not in arm["tasks"]:
                continue
            for r in range(1, args.runs + 1):    # both runs of one arm back to back
                if arm.get("runs") and r > arm["runs"]:
                    continue
                if arm.get("stop_new_tokens") and arm_new_tokens(out_root, n) >= arm["stop_new_tokens"]:
                    print("stop: arm %s reached its %d new-token budget" % (n, arm["stop_new_tokens"]))
                    continue
                sequence += 1
                position = {"arm_position_in_task": arm_pos, "run_in_block": r, "sequence_in_task": sequence,
                            "cache_position": "cold" if r == 1 else "warm"}
                run_one(task_id, arm, r, args, work_root, out_root, empty_mcp, position)


if __name__ == "__main__":
    main()
