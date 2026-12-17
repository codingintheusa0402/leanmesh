#!/usr/bin/env python3
"""Long-session benchmark: one interactive Claude Code session works through a fixed script of prompts.

  run_long.py --arm default|leanmesh --run N [--steps 32] [--model claude-sonnet-5-5] [--cap N] [--out DIR]

default   plain Claude Code; it compacts by itself when its context window fills.
leanmesh  `leanmesh init --project` plus `leanmesh auto on`; over session_context_cap it refreshes into a new session.
Both arms run in a private tmux server with the same flags, the same recorder hooks (hooks.py) and the same prompts,
typed one at a time after the previous turn has ended. The operator (this script) trusts the freshly generated work
folder when Claude Code asks; nothing else is answered for the session.
Writes <out>/<arm>-r<N>/{result.json,check.json,replies.json,truth.json}.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(REPO, "lib"), os.path.join(REPO, "mesh")]
import lm_common as lm  # noqa: E402
import relay  # noqa: E402
import make_fixture  # noqa: E402
import check as checker  # noqa: E402

TRUST = re.compile(r"trust this folder|trust the files|do you trust", re.I)
DIALOG = re.compile(r"esc to cancel", re.I)
BUSY = re.compile(r"esc to interrupt", re.I)
PC = "❯"
THINK_S = 8          # pause between a finished turn and the next prompt, both arms
STEP_TIMEOUT = 1200


class Bench:
    def __init__(self, a):
        self.a = a
        rid = "%s-r%d-%d" % (a.arm, a.run, int(time.time()))
        self.sock = "lmbench-%d" % os.getpid()
        root = os.path.realpath("/private/tmp/leanmesh-long")
        self.work = os.path.join(root, rid, "work")
        self.state = os.path.join(root, rid, "state")
        self.truth_path = os.path.join(root, rid, "truth.json")
        os.makedirs(self.work)
        os.makedirs(self.state)
        self.empty_mcp = os.path.join(root, rid, "empty-mcp.json")
        with open(self.empty_mcp, "w") as f:
            f.write('{"mcpServers": {}}')
        self.flags = ["--setting-sources", "project,local", "--strict-mcp-config", "--mcp-config", self.empty_mcp]
        self.env = {k: os.environ[k] for k in ("HOME", "PATH", "USER", "SHELL", "TMPDIR") if k in os.environ}
        self.env.update(TERM="xterm-256color", LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8")
        self.events, self.sessions = [], []

    def tm(self, *args):
        r = subprocess.run(["tmux", "-u", "-L", self.sock] + list(args), capture_output=True, text=True, env=self.env)
        return r.stdout if r.returncode == 0 else None

    def screen(self, pane):
        return self.tm("capture-pane", "-p", "-t", pane) or ""

    def idle(self, pane):
        s = self.screen(pane)
        return PC in s and not BUSY.search(s) and relay.draft(pane, self.sock, PC) == ""

    def marker(self, sid):
        return lm._read_json(os.path.join(self.state, sid + ".stop.json"), {}) or {}

    def setup(self):
        a = self.a
        self.truth = make_fixture.build(a.steps, a.seed, self.work, self.truth_path)
        leanmesh = [sys.executable, os.path.join(REPO, "bin", "leanmesh")]
        if a.arm == "leanmesh":
            subprocess.run(leanmesh + ["init", "--project"], cwd=self.work, check=True, capture_output=True)
            cfg = {"auto_claude_args": self.flags}
            if a.cap:
                cfg["session_context_cap"] = a.cap
            lm.save_json(os.path.join(self.work, ".leanmesh", "config.json"), cfg)
            subprocess.run(leanmesh + ["auto", "on"], cwd=self.work, check=True, capture_output=True)
        path = os.path.join(self.work, ".claude", "settings.local.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        s = lm._read_json(path, {}) or {}
        rec = "%s %s %%s %s" % (sys.executable, os.path.join(HERE, "hooks.py"), self.state)
        s.setdefault("hooks", {}).setdefault("Stop", []).append({"hooks": [{"type": "command", "command": rec % "stop"}]})
        s["statusLine"] = {"type": "command", "command": rec % "status"}
        allow = s.setdefault("permissions", {}).setdefault("allow", [])
        allow += [t for t in ("Bash", "Read", "Edit", "Write", "Glob", "Grep") if t not in allow]
        lm.save_json(path, s)

    def start(self):
        sid = str(uuid.uuid4())
        cmd = [lm.claude_bin(), "--session-id", sid, "--model", self.a.model, "--permission-mode", "acceptEdits"] + self.flags
        self.tm("new-session", "-d", "-s", "bench", "-x", "200", "-y", "50", "-c", self.work,
                " ".join("'%s'" % c for c in cmd))
        pane = (self.tm("display-message", "-p", "-t", "bench", "#{pane_id}") or "").strip()
        end = time.time() + 120
        while time.time() < end:
            s = self.screen(pane)
            if TRUST.search(s):
                self.tm("send-keys", "-t", pane, "Down")    # the operator trusts the folder this script generated
                time.sleep(1)
                self.tm("send-keys", "-t", pane, "Enter")
                self.events.append({"event": "operator trusted the work folder"})
                time.sleep(3)
            elif self.idle(pane):
                self.sessions.append(sid)
                return sid, pane
            time.sleep(1)
        raise RuntimeError("session did not start:\n" + self.screen(pane))

    def send(self, sid, pane, text):
        if DIALOG.search(self.screen(pane)):
            self.tm("send-keys", "-t", pane, "Escape")
            time.sleep(1)
        before = self.marker(sid).get("n", 0)
        ok, why = relay.inject(pane, text, self.sock, wait=120, prompt_char=PC)
        if not ok:
            raise RuntimeError("prompt not sent: " + why)
        end = time.time() + STEP_TIMEOUT
        while time.time() < end:
            m = self.marker(sid)
            if m.get("n", 0) > before and not m.get("background"):   # a turn with background work is not over
                return m.get("text", "")
            time.sleep(1)
        raise RuntimeError("turn did not end in %ds:\n%s" % (STEP_TIMEOUT, self.screen(pane)[-1500:]))

    def follow_refresh(self, sid, pane):
        """leanmesh arm: wait for a refresh in progress and move to the new session if one took over."""
        adir = os.path.join(self.work, ".leanmesh", "state", "auto")
        t0, end = time.time(), time.time() + 2400
        while os.path.exists(os.path.join(adir, "lock")) and time.time() < end:
            time.sleep(2)
        new = (lm._read_json(os.path.join(adir, sid + ".json"), {}) or {}).get("replaced_by")
        if time.time() - t0 > 3:
            self.events.append({"event": "refresh" if new else "refresh not done", "seconds": round(time.time() - t0),
                                "note": "" if new else self.last_note(adir)})
        if not new:
            return sid, pane
        rows = (self.tm("list-panes", "-a", "-F", "#{pane_id} #{window_name}") or "").split("\n")
        new_pane = [r.split()[0] for r in rows if r.endswith("lm-" + new[:8])][0]
        while time.time() < end and not (self.marker(new).get("n", 0) >= 3 and self.idle(new_pane)):
            time.sleep(2)
        self.sessions.append(new)
        return new, new_pane

    @staticmethod
    def last_note(adir):
        try:
            return open(os.path.join(adir, "run.log")).read().strip().splitlines()[-1][-300:]
        except (OSError, IndexError):
            return ""

    def transcripts(self):
        root = lm.projects_root()
        dirs = {os.path.dirname(p) for sid in self.sessions for p in glob.glob(os.path.join(root, "*", sid + ".jsonl"))}
        return [p for d in dirs for p in glob.glob(os.path.join(d, "**", "*.jsonl"), recursive=True)]

    def context(self, sid):
        for p in glob.glob(os.path.join(lm.projects_root(), "*", sid + ".jsonl")):
            return lm.session_context(p)
        return None

    def collect(self):
        seen, compactions = {}, 0
        for p in self.transcripts():
            for line in open(p, errors="replace"):
                if '"compact_boundary"' in line:
                    compactions += 1
                if '"usage"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                m = d.get("message") or {}
                u = m.get("usage")
                if d.get("type") == "assistant" and isinstance(u, dict) and m.get("model") != "<synthetic>":
                    old = seen.get(m.get("id"))
                    if not old or (u.get("output_tokens") or 0) >= (old[1].get("output_tokens") or 0):
                        seen[m.get("id")] = (m.get("model"), u)
        usage = {}
        for model, u in seen.values():
            row = usage.setdefault(model, {"input": 0, "output": 0, "cache_creation": 0, "cache_read": 0, "messages": 0})
            row["input"] += u.get("input_tokens") or 0
            row["output"] += u.get("output_tokens") or 0
            row["cache_creation"] += u.get("cache_creation_input_tokens") or 0
            row["cache_read"] += u.get("cache_read_input_tokens") or 0
            row["messages"] += 1
        cost_sessions = {}
        for sid in self.sessions:
            st = lm._read_json(os.path.join(self.state, sid + ".status.json"), {}) or {}
            cost_sessions[sid[:8]] = (st.get("cost") or {}).get("total_cost_usd")
        small = [json.loads(x) for x in open(os.path.join(self.work, ".leanmesh", "state", "tokens.jsonl"))] \
            if os.path.exists(os.path.join(self.work, ".leanmesh", "state", "tokens.jsonl")) else []
        cost_small = sum(r.get("cost_usd") or 0 for r in small)
        return {"usage_by_model": usage, "compactions": compactions, "cost_sessions_usd": cost_sessions,
                "cost_helper_calls_usd": round(cost_small, 4), "helper_calls": len(small),
                "cost_usd": round(sum(v or 0 for v in cost_sessions.values()) + cost_small, 4)}

    def close(self):
        for w in (self.tm("list-windows", "-a", "-F", "#{window_id}") or "").split():
            self.tm("kill-window", "-t", w)   # only this run's private server

    def run(self):
        a = self.a
        out = os.path.join(a.out, "%s-r%d" % (a.arm, a.run))
        os.makedirs(out, exist_ok=True)
        self.setup()
        t0 = time.time()
        replies, steps, error = [], [], None
        try:
            sid, pane = self.start()
            for i, p in enumerate(self.truth["prompts"]):
                ts = time.time()
                reply = self.send(sid, pane, p["text"])
                replies.append(reply)
                steps.append({"i": i, "kind": p["kind"], "session": sid[:8], "seconds": round(time.time() - ts),
                              "context_after": self.context(sid)})
                print("%s step %d/%d %s ctx=%s %s" % (a.arm, i + 1, len(self.truth["prompts"]), p["kind"],
                                                       steps[-1]["context_after"], reply[:60].replace("\n", " ")), flush=True)
                time.sleep(THINK_S)
                if a.arm == "leanmesh":
                    sid, pane = self.follow_refresh(sid, pane)
        except RuntimeError as e:
            error = str(e)
            print("ERROR", error, flush=True)
        wall = round(time.time() - t0)
        time.sleep(5)
        res = {"arm": a.arm, "run": a.run, "model": a.model, "modules": a.steps, "seed": a.seed,
               "cap": a.cap or (lm.DEFAULTS["session_context_cap"] if a.arm == "leanmesh" else None),
               "claude_version": subprocess.run([lm.claude_bin(), "--version"], capture_output=True, text=True).stdout.strip(),
               "started": lm.now_iso(), "wall_seconds": wall, "error": error, "prompts_done": len(replies),
               "sessions": len(self.sessions), "refreshes": len(self.sessions) - 1, "events": self.events, "steps": steps}
        res.update(self.collect())
        self.close()
        lm.save_json(os.path.join(out, "replies.json"), replies)
        shutil.copy(self.truth_path, os.path.join(out, "truth.json"))
        chk = checker.check(self.work, self.truth, replies + [""] * (len(self.truth["prompts"]) - len(replies)))
        lm.save_json(os.path.join(out, "check.json"), chk)
        res["score"] = chk["score"]
        lm.save_json(os.path.join(out, "result.json"), res)
        print(json.dumps({k: res[k] for k in ("arm", "run", "score", "cost_usd", "refreshes", "compactions",
                                              "wall_seconds", "error")}))
        return 1 if error else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=("default", "leanmesh"))
    ap.add_argument("--run", type=int, required=True)
    ap.add_argument("--steps", type=int, default=24)
    ap.add_argument("--seed", type=int, default=606)
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--cap", type=int, help="session_context_cap for the leanmesh arm (default: the preset's default)")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "..", "raw-long"))
    sys.exit(Bench(ap.parse_args()).run())
