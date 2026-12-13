#!/usr/bin/env python3
"""Two panes on a private tmux socket: relay a line from one to the other, then show the refusal when busy."""
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LM = os.path.join(HERE, "..", "..", "bin", "leanmesh")
SOCK = "leanmesh-demo-%d" % os.getpid()
ENV = {k: v for k, v in os.environ.items() if k != "TMUX"}
ENV["PYTHONIOENCODING"] = "utf-8"


def tmux(*args):
    return subprocess.run(["tmux", "-u", "-L", SOCK] + list(args), capture_output=True, text=True, env=ENV)


def screen(pane):
    return tmux("capture-pane", "-p", "-t", pane).stdout


def wait_for(pane, needle, secs=8):
    end = time.time() + secs
    while time.time() < end:
        if needle in screen(pane):
            return True
        time.sleep(0.2)
    return False


def relay(*args):
    return subprocess.run([sys.executable, LM, "relay", "-L", SOCK] + list(args),
                          capture_output=True, text=True, env=ENV)


def main():
    if not shutil.which("tmux"):
        print("SKIP two-session-relay: tmux not found")
        return 0
    fake = os.path.join(HERE, "fake_session.py")
    ok = True
    try:
        for name in ("alpha", "beta"):
            r = tmux("new-session", "-d", "-s", name, "-x", "100", "-y", "20", "-f", "/dev/null",
                     "%s %s %s" % (sys.executable, fake, name))
            if r.returncode != 0:
                print("could not start tmux: %s" % r.stderr.strip())
                return 1
        for name in ("alpha", "beta"):
            if not wait_for(name, "ready"):
                print("pane %s did not start" % name)
                return 1

        print("== relay a line from alpha's side into beta (box empty: allowed)")
        r = relay("-t", "beta", "hello from alpha")
        print("relay exit=%d: %s" % (r.returncode, (r.stdout + r.stderr).strip()))
        got = wait_for("beta", "got: hello from alpha")
        print("beta received it: %s" % got)
        ok = ok and r.returncode == 0 and got

        print("== someone is typing in beta (unsent text): relay must refuse")
        tmux("send-keys", "-t", "beta", "-l", "half-written draft")
        time.sleep(0.5)
        r = relay("-t", "beta", "this must not land")
        print("relay exit=%d: %s" % (r.returncode, (r.stdout + r.stderr).strip()))
        intact = "half-written draft" in screen("beta") and "this must not land" not in screen("beta")
        print("draft left untouched: %s" % intact)
        ok = ok and r.returncode == 3 and intact
    finally:
        # Close only this private socket's windows; its server exits when the last one is gone.
        path = tmux("display-message", "-p", "#{socket_path}").stdout.strip()
        for window in tmux("list-windows", "-a", "-F", "#{window_id}").stdout.split():
            tmux("kill-window", "-t", window)
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass
    print("OK" if ok else "UNEXPECTED RESULT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
