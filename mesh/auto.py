#!/usr/bin/env python3
"""leanmesh auto: refresh a session by itself once it passes the context cap (opt-in, needs tmux).

  leanmesh auto on  [--project DIR]     add a Stop hook to DIR/.claude/settings.local.json
  leanmesh auto off [--project DIR]     remove exactly what `on` added
  leanmesh auto status [--project DIR]

When a turn ends and the context is over session_context_cap: the old session writes a handoff, a cheat card is built,
a new session starts in a new tmux window, it is quizzed there, and your view moves to it only if it passes. The old
session is never closed. On any failure the old session stays, you are told why, and the next try waits
auto_backoff_minutes; after auto_max_failures failures that session is left alone.
It does nothing while the input box holds unsent text or while background tasks or scheduled wakeups exist.
It never answers a trust or permission question for you.
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
sys.path.insert(0, HERE)
import lm_common as lm  # noqa: E402
import cheatcard  # noqa: E402
import refresh  # noqa: E402
import relay  # noqa: E402

ALLOW = "Edit(/.leanmesh/handoffs/**)"   # lets the old session write its handoff without stopping to ask
TRUST = re.compile(r"trust this folder|trust the files|do you trust", re.I)
BUSY = re.compile(r"esc to interrupt", re.I)
LOAD = """You will take over from an earlier session.
1. Read {card} (hard rules and current state). If it says the card could not be built, read every rulebook file it lists.
2. Read {handoff}.
Only load them: do not run or change anything yet. Reply with the single line LOADED."""
GO = ("Verified. You are now the live session. Continue work the handoff lists as running; "
      "otherwise wait for the user.")


class Stop(Exception):
    """A refresh that did not happen. counts=False means: not a failure, just not a good moment."""

    def __init__(self, why, counts=True):
        super().__init__(why)
        self.counts = counts


def sdir(proj):
    d = os.path.join(lm.state_dir(proj), "auto")
    os.makedirs(d, exist_ok=True)
    return d


def marker(proj, sid):
    return lm._read_json(os.path.join(sdir(proj), sid + ".stop"), {}) or {}


def state(proj, sid):
    return lm._read_json(os.path.join(sdir(proj), sid + ".json"), {}) or {}


def save_state(proj, sid, **kw):
    s = state(proj, sid)
    s.update(kw)
    lm.save_json(os.path.join(sdir(proj), sid + ".json"), s)
    return s


def blocked_by_work(data):
    """Why the session is not idle, from the Stop hook input ('' when it is)."""
    if "background_tasks" not in data or "session_crons" not in data:
        return "this Claude Code version does not report background work: update it"
    running = [t for t in data["background_tasks"] or [] if t.get("status") not in ("completed", "failed", "killed")]
    if running:
        return "%d background task(s) running" % len(running)
    if data["session_crons"]:
        return "a scheduled wakeup or loop is set"
    return ""


def due(st, now):
    """Is a refresh allowed for this session? The retry key is the session alone, never its context size."""
    if st.get("replaced_by"):
        return False
    return not st.get("gave_up") and now >= st.get("next_at", 0)


def take_lock(path, stale_s):
    try:
        if time.time() - os.path.getmtime(path) > stale_s:
            os.remove(path)
    except OSError:
        pass
    try:
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return True
    except FileExistsError:
        return False


# ---------------------------------------------------------------- hook
def hook(proj, stdin=None, spawn=True):
    """Stop hook: note the turn end, and start a refresh in the background when one is due. Never blocks the session."""
    if os.environ.get("LEANMESH_AUTO_CHILD") or os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk"):
        return 0
    try:
        data = json.loads((stdin or sys.stdin).read())
        sid = re.sub(r"[^A-Za-z0-9-]", "", data["session_id"])
        path = data["transcript_path"]
    except (ValueError, KeyError, TypeError):
        return 0
    n = marker(proj, sid).get("n", 0) + 1
    lm.save_json(os.path.join(sdir(proj), sid + ".stop"), {
        "n": n, "at": time.time(), "text": data.get("last_assistant_message") or "", "busy": blocked_by_work(data)})
    note = os.path.join(sdir(proj), "note.txt")
    if os.path.isfile(note):
        with open(note) as f:
            print(json.dumps({"systemMessage": f.read()}))
        os.remove(note)
    cfg = lm.load_config(proj)
    for _ in range(10):   # at Stop time the transcript may not hold the first reply yet
        ctx = lm.session_context(os.path.expanduser(path))
        if ctx is not None or not os.path.exists(os.path.expanduser(path)):
            break
        time.sleep(0.5)
    ctx = ctx or 0
    st = state(proj, sid)
    if st.get("born") and not st.get("checked"):   # first turn of a session this tool started
        st = save_state(proj, sid, checked=True)
        if ctx > int(cfg["session_context_cap"]):
            save_state(proj, sid, gave_up=True)
            print(json.dumps({"systemMessage": "LeanMesh: a fresh session already holds %d tokens, more than "
                              "session_context_cap (%d). Raise the cap; this session will not be refreshed."
                              % (ctx, int(cfg["session_context_cap"]))}))
            return 0
    if ctx <= int(cfg["session_context_cap"]) or not due(st, time.time()) or blocked_by_work(data):
        return 0
    if os.path.exists(os.path.join(sdir(proj), "lock")) and not spawn:
        return 0
    pane = os.environ.get("TMUX_PANE")
    if not pane:
        if not st.get("told_no_tmux"):
            save_state(proj, sid, told_no_tmux=True)
            print(json.dumps({"systemMessage": "LeanMesh: context is over the cap but this session is not inside "
                                               "tmux, so it will not be refreshed."}))
        return 0
    if spawn:
        log = open(os.path.join(sdir(proj), "run.log"), "a")
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "run", "--project", proj, "--session", sid,
                          "--transcript", path, "--pane", pane, "--mode", data.get("permission_mode") or "default"],
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
                         env=dict(os.environ, LEANMESH_AUTO_CHILD="1"))
    return 0


# ---------------------------------------------------------------- run
def screen(pane):
    return relay._tmux(None, "capture-pane", "-p", "-t", pane)


def idle(pane, pc):
    """The pane shows an empty input box and no turn in progress."""
    s = screen(pane)
    return bool(s) and pc in s and not BUSY.search(s) and relay.draft(pane, None, pc) == ""


def turn(proj, sid, pane, text, cfg, what, check=None):
    """Type `text` into the pane and wait for that turn to end. -> the reply."""
    before = marker(proj, sid).get("n", 0)
    ok, why = relay.inject(pane, text, wait=30, prompt_char=cfg["relay_prompt_char"])
    if not ok:
        raise Stop("%s not sent: %s" % (what, why))
    end = time.time() + cfg["auto_step_timeout"]
    while time.time() < end:
        m = marker(proj, sid)
        if m.get("n", 0) > before and (check is None or check()):
            return m.get("text", "")
        if screen(pane) is None:
            raise Stop("%s: the pane closed" % what)
        time.sleep(1)
    raise Stop("%s did not finish in %ds (a permission question may be waiting in that window)"
               % (what, cfg["auto_step_timeout"]))


def start_window(proj, cfg, sid, pane, model, mode):
    sess = (relay._tmux(None, "display-message", "-p", "-t", pane, "#{session_id}") or "").strip()
    cmd = [lm.claude_bin(cfg), "--session-id", sid]
    if model:
        cmd += ["--model", model]
    if mode != "default":
        cmd += ["--permission-mode", mode]   # the mode you chose for the old session, never a wider one
    cmd += list(cfg["auto_claude_args"])
    out = relay._tmux(None, "new-window", "-d", "-P", "-F", "#{pane_id}", "-t", sess + ":", "-n",
                      "lm-" + sid[:8], "-c", proj, shlex.join(cmd))
    if not out:
        raise Stop("could not open a new tmux window")
    return out.strip()


def wait_ready(pane, pc, timeout):
    end = time.time() + timeout
    while time.time() < end:
        s = screen(pane)
        if s is None:
            raise Stop("the new session exited while starting")
        if TRUST.search(s):
            raise Stop("this folder is not trusted yet, so a new session stops at the trust question. Start `claude` "
                       "here once and answer it yourself; LeanMesh will not answer it for you")
        if idle(pane, pc):
            return
        time.sleep(1)
    raise Stop("the new session showed no input box within %ds" % timeout)


def quiz(proj, cfg, new_sid, new_pane, card_file, handoff):
    with open(card_file) as f:
        card = f.read()
    with open(handoff) as f:
        hand = f.read(60000)
    q = refresh.parse_json(cheatcard.small_call(cfg, proj, "refresh-questions",
                                                refresh.QUESTIONS_PROMPT.format(card=card, handoff=hand)))
    qs = (q or {}).get("questions") if isinstance(q, dict) else None
    if not isinstance(qs, list) or len(qs) < 3:
        raise Stop("could not write the quiz")
    ask = "Answer from what you have read, without doing any work; numbered answers, 1-3 lines each.\n" + "\n".join(
        "%d. %s" % (i + 1, x.get("q", "")) for i, x in enumerate(qs[:5]))
    answers = turn(proj, new_sid, new_pane, ask, cfg, "the quiz")
    g = refresh.parse_json(cheatcard.small_call(cfg, proj, "refresh-grade", refresh.GRADE_PROMPT.format(
        qs=json.dumps(qs[:5], indent=1), answers=answers[:20000])))
    results = (g or {}).get("results") if isinstance(g, dict) else None
    if not isinstance(results, list) or not results:
        raise Stop("could not grade the quiz")
    wrong = [r for r in results if not r.get("correct")]
    detail = os.path.join(os.path.dirname(handoff), "quiz.json")
    lm.save_json(detail, {"questions": qs[:5], "answers": answers, "results": results})
    if wrong:
        raise Stop("the new session failed the quiz (%d of %d wrong; details in %s)" % (len(wrong), len(results), detail))


def swap(proj, cfg, sid, transcript, pane, mode):
    pc = cfg["relay_prompt_char"]
    if not idle(pane, pc):
        raise Stop("the input box is in use", counts=False)
    hdir = os.path.join(proj, ".leanmesh", "handoffs", sid[:8])
    os.makedirs(hdir, exist_ok=True)
    handoff = os.path.join(hdir, "HANDOFF.md")
    t0 = time.time() - 1
    turn(proj, sid, pane, refresh.HANDOFF_PROMPT.format(path=handoff, name=sid[:8]), cfg, "the handoff request")
    old = marker(proj, sid)
    if not (os.path.isfile(handoff) and os.path.getmtime(handoff) >= t0 and os.path.getsize(handoff)):
        raise Stop("HANDOFF.md was not written")
    card = cheatcard.build(cfg, proj, handoff, hdir, name=sid[:8])
    new_sid = str(uuid.uuid4())
    new_pane = start_window(proj, cfg, new_sid, pane, refresh.session_model(os.path.expanduser(transcript)), mode)
    save_state(proj, new_sid, born=True)
    try:
        wait_ready(new_pane, pc, 90)
        turn(proj, new_sid, new_pane, LOAD.format(card=card["file"], handoff=handoff), cfg, "loading")
        quiz(proj, cfg, new_sid, new_pane, card["file"], handoff)
        now = marker(proj, sid)
        if now.get("n") != old.get("n") or now.get("busy") or not idle(pane, pc):
            raise Stop("you went on using the old session, so its handoff is out of date", counts=False)
    except Stop:
        relay._tmux(None, "kill-pane", "-t", new_pane)   # only the window this run opened
        raise
    save_state(proj, sid, replaced_by=new_sid)
    viewing = (relay._tmux(None, "display-message", "-p", "-t", pane, "#{window_active}") or "").strip() == "1"
    if viewing:
        relay._tmux(None, "select-window", "-t", new_pane)
    relay.inject(new_pane, GO, wait=30, prompt_char=pc)
    return new_sid, new_pane


def run(proj, sid, transcript, pane, mode, settle=2.0):
    cfg = lm.load_config(proj)
    lock = os.path.join(sdir(proj), "lock")
    if not take_lock(lock, cfg["auto_step_timeout"] * 5):
        return 0
    try:
        time.sleep(settle)   # let the finished turn leave the screen
        new_sid, new_pane = swap(proj, cfg, sid, transcript, pane, mode)
        msg = "LeanMesh: refreshed into window lm-%s. The old session is still open." % new_sid[:8]
        relay._tmux(None, "display-message", "-t", new_pane, msg)
        print(lm.now_iso(), msg)
        return 0
    except Stop as e:
        msg = "LeanMesh: not refreshed, keeping this session: %s." % e
        if e.counts:
            fails = state(proj, sid).get("fails", 0) + 1
            gave_up = fails >= cfg["auto_max_failures"]
            save_state(proj, sid, fails=fails, gave_up=gave_up,
                       next_at=time.time() + cfg["auto_backoff_minutes"] * 60)
            msg += (" Gave up on this session after %d tries." % fails if gave_up
                    else " Next try in %d minutes at the earliest." % cfg["auto_backoff_minutes"])
            with open(os.path.join(sdir(proj), "note.txt"), "w") as f:
                f.write(msg)
            relay._tmux(None, "display-message", "-d", "8000", "-t", pane, msg)
        print(lm.now_iso(), msg)
        return 1
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


# ---------------------------------------------------------------- on / off
def settings_path(proj):
    return os.path.join(proj, ".claude", "settings.local.json")


def hook_command(proj):
    return "%s %s hook --project %s" % (shlex.quote(sys.executable), shlex.quote(os.path.abspath(__file__)),
                                        shlex.quote(proj))


def is_ours(h):
    return "auto.py" in h.get("command", "") and " hook --project " in h.get("command", "")


def _load_settings(path):
    if not os.path.exists(path):
        return {}
    data = lm._read_json(path, None)
    if not isinstance(data, dict):
        raise SystemExit("auto: %s is not valid JSON; fix it first, nothing was changed" % path)
    return data


def turn_off(proj):
    path = settings_path(proj)
    rec = os.path.join(proj, ".leanmesh", "state", "auto", "installed.json")
    made = lm._read_json(rec, {}) or {}
    data = _load_settings(path)
    removed = False
    stops = data.get("hooks", {}).get("Stop", [])
    for g in list(stops):
        keep = [h for h in g.get("hooks", []) if not is_ours(h)]
        if len(keep) != len(g.get("hooks", [])):
            removed = True
            g["hooks"] = keep
            if not keep:
                stops.remove(g)
    if not removed:
        return False
    if not stops:
        del data["hooks"]["Stop"]
        if not data["hooks"]:
            del data["hooks"]
    allow = data.get("permissions", {}).get("allow", [])
    if made.get("added_allow") and ALLOW in allow:
        allow.remove(ALLOW)
        if not allow:
            del data["permissions"]["allow"]
            if not data["permissions"]:
                del data["permissions"]
    if not data and made.get("created"):
        os.remove(path)
    else:
        lm.save_json(path, data)
    if os.path.exists(rec):
        os.remove(rec)
    return True


def turn_on(proj):
    turn_off(proj)
    path = settings_path(proj)
    created = not os.path.exists(path)
    data = _load_settings(path)
    data.setdefault("hooks", {}).setdefault("Stop", []).append(
        {"hooks": [{"type": "command", "command": hook_command(proj), "timeout": 20}]})
    allow = data.setdefault("permissions", {}).setdefault("allow", [])
    added = ALLOW not in allow
    if added:
        allow.append(ALLOW)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lm.save_json(path, data)
    lm.save_json(os.path.join(sdir(proj), "installed.json"), {"created": created, "added_allow": added})
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(prog="leanmesh auto", description="refresh a session once it passes the context cap")
    ap.add_argument("action", choices=("on", "off", "status", "hook", "run"))
    ap.add_argument("--project")
    ap.add_argument("--session", help=argparse.SUPPRESS)
    ap.add_argument("--transcript", help=argparse.SUPPRESS)
    ap.add_argument("--pane", help=argparse.SUPPRESS)
    ap.add_argument("--mode", default="default", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    proj = os.path.abspath(a.project or os.getcwd())
    if a.action == "hook":
        return hook(proj)
    if a.action == "run":
        return run(proj, a.session, a.transcript, a.pane, a.mode)
    cfg = lm.load_config(proj)
    if a.action == "on":
        path = turn_on(proj)
        print("auto refresh on: a Stop hook and the permission rule %s were added to %s" % (ALLOW, path))
        print("It acts when a turn ends with more than %d tokens of context, inside tmux only. Sessions already "
              "open pick the hook up after a restart. Undo: leanmesh auto off" % cfg["session_context_cap"])
    elif a.action == "off":
        print("auto refresh off" if turn_off(proj) else "auto refresh was not on here")
    else:
        stops = _load_settings(settings_path(proj)).get("hooks", {}).get("Stop", [])
        on = any(is_ours(h) for g in stops for h in g.get("hooks", []))
        print("auto refresh: %s (cap %d tokens)" % ("on" if on else "off", cfg["session_context_cap"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
