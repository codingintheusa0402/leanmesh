import json
import os
import subprocess
import sys

from core_helpers import CoreCase, ROOT
import tmux_kill_guard as guard
import secretmask

GUARD = os.path.join(ROOT, "guards", "tmux_kill_guard.py")


class TmuxGuardTest(CoreCase):
    def test_text_decisions(self):
        refused = ["tmux kill-server", "cd /tmp && tmux kill-session -t work", "tmux -L default kill-server",
                   "pkill -f tmux", "killall tmux", "echo ok; tmux kill-server"]
        allowed = ["tmux -L private-test kill-server", "tmux -Lprivate kill-session -t x", "tmux kill-window -t mine",
                   "tmux ls", "pkill -f myserver", "tmux -L 'sandbox' kill-server"]
        for c in refused:
            self.assertIsNotNone(guard.refused_text(c), c)
        for c in allowed:
            self.assertIsNone(guard.refused_text(c), c)

    def test_argv_mode(self):
        self.assertTrue(guard.refused_argv(["kill-server"]))
        self.assertTrue(guard.refused_argv(["-L", "default", "kill-session", "-t", "a"]))
        self.assertFalse(guard.refused_argv(["-L", "mine", "kill-server"]))
        self.assertFalse(guard.refused_argv(["list-sessions"]))

    def hook(self, command, tool="Bash", env=None):
        ev = {"tool_name": tool, "tool_input": {"command": command}, "hook_event_name": "PreToolUse"}
        return subprocess.run([sys.executable, GUARD, "--hook"], input=json.dumps(ev), capture_output=True,
                              text=True, env=dict(os.environ, **(env or {})))

    def test_hook_payload(self):
        r = self.hook("tmux kill-server")
        self.assertEqual(r.returncode, 0)
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual((out["hookEventName"], out["permissionDecision"]), ("PreToolUse", "deny"))
        self.assertEqual(self.hook("tmux ls").stdout, "")
        self.assertEqual(self.hook("tmux kill-server", tool="Read").stdout, "")
        self.assertEqual(self.hook("tmux kill-server", env={"LEANMESH_ALLOW_TMUX_KILL": "1"}).stdout, "")


class SecretMaskTest(CoreCase):
    def test_masks_token_shapes(self):
        fake = {
            "provider": "sk-" + "ant-" + "a1B2" * 8,
            "repo": "gh" + "p_" + "Z" * 36,
            "cloud": "AK" + "IA" + "ABCDEFGHIJKLMNOP",
            "bearer": "Authorization: Bearer " + "x9" * 12,
            "pair": "api_key=" + "q" * 20,
        }
        text = "\n".join(fake.values()) + "\nplain words stay"
        out = secretmask.mask(text)
        self.assertIn("plain words stay", out)
        for v in fake.values():
            self.assertNotIn(v.split()[-1].split("=")[-1], out)
        self.assertIn("********", out)

    def test_filter_cli(self):
        secret = "sk-" + "b" * 30
        r = subprocess.run([sys.executable, os.path.join(ROOT, "guards", "secretmask.py")],
                           input="key " + secret + "\n", capture_output=True, text=True)
        self.assertEqual(r.stdout, "key sk-b********\n")
