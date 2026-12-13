"""relay against a private tmux server (own -L socket, shut down at the end). Skipped when tmux is missing."""
import os
import shutil
import subprocess
import sys
import threading
import time
import unittest

from core_helpers import CoreCase
import relay

# A stand-in for a session pane: draws the input prompt, echoes each submitted line.
PANE_PROGRAM = r'''
import sys
sys.stdout.write("❯ "); sys.stdout.flush()
for line in sys.stdin:
    sys.stdout.write("GOT:" + line.strip() + "\n❯ "); sys.stdout.flush()
'''


@unittest.skipUnless(shutil.which("tmux"), "tmux not installed")
class RelayTest(CoreCase):
    def setUp(self):
        super().setUp()
        self.sock = "leanmesh-test-%d" % os.getpid()
        os.environ.update(LC_ALL="en_US.UTF-8", LANG="en_US.UTF-8", PYTHONIOENCODING="utf-8")
        os.environ.pop("TMUX", None)
        prog = os.path.join(self.tmp, "pane.py")
        with open(prog, "w") as f:
            f.write(PANE_PROGRAM)
        self.tmux("new-session", "-d", "-s", "relaytest", "-x", "120", "-y", "20", "%s -u %s" % (sys.executable, prog))
        self.pane = self.tmux("display-message", "-p", "-t", "relaytest", "#{pane_id}").strip()
        self.wait_screen(lambda s: "❯" in s)

    def tearDown(self):
        # Close only this private socket's windows; its server exits when the last one is gone.
        listed = subprocess.run(["tmux", "-L", self.sock, "list-windows", "-a", "-F", "#{window_id}"],
                                capture_output=True, text=True)
        for window in listed.stdout.split():
            subprocess.run(["tmux", "-L", self.sock, "kill-window", "-t", window], capture_output=True)
        super().tearDown()

    def tmux(self, *args):
        return subprocess.run(["tmux", "-u", "-L", self.sock] + list(args), capture_output=True, text=True,
                              check=True).stdout

    def screen(self):
        return self.tmux("capture-pane", "-p", "-t", self.pane)

    def wait_screen(self, pred, timeout=5):
        t0 = time.time()
        while time.time() - t0 < timeout:
            if pred(self.screen()):
                return True
            time.sleep(0.1)
        self.fail("screen never matched:\n" + self.screen())

    def test_sends_into_empty_box(self):
        self.assertEqual(relay.draft(self.pane, self.sock), "")
        ok, why = relay.inject(self.pane, "hello relay", self.sock)
        self.assertTrue(ok, why)
        self.wait_screen(lambda s: "GOT:hello relay" in s)

    def test_refuses_when_box_has_a_draft(self):
        self.tmux("send-keys", "-t", self.pane, "-l", "half typed")
        self.wait_screen(lambda s: "half typed" in s)
        self.assertEqual(relay.draft(self.pane, self.sock), "half typed")
        ok, why = relay.inject(self.pane, "relayed", self.sock, wait=0)
        self.assertFalse(ok)
        self.assertIn("not empty", why)
        self.assertEqual(relay.main(["-t", self.pane, "-L", self.sock, "relayed"]), 3)
        time.sleep(0.3)
        self.assertNotIn("relayed", self.screen())

    def test_waits_for_the_box_to_clear(self):
        self.tmux("send-keys", "-t", self.pane, "-l", "draft")
        self.wait_screen(lambda s: "draft" in s)
        threading.Timer(1.0, lambda: self.tmux("send-keys", "-t", self.pane, "Enter")).start()
        ok, why = relay.inject(self.pane, "after wait", self.sock, wait=6)
        self.assertTrue(ok, why)
        self.wait_screen(lambda s: "GOT:draft" in s and "GOT:after wait" in s)

    def test_dry_run_and_missing_pane(self):
        ok, why = relay.inject(self.pane, "x", self.sock, dry=True)
        self.assertTrue(ok)
        self.assertIn("dry run", why)
        self.assertNotIn("GOT:x", self.screen())
        self.assertEqual(relay.inject("%9999", "x", self.sock), (False, "pane not found"))
