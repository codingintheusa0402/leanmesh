"""auto refresh: hook decisions, install/undo, and the whole swap against a stand-in claude in a private tmux server."""
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import time
import unittest
from unittest import mock

from core_helpers import CoreCase
import lm_common as lm
import auto
import cheatcard

# A stand-in for an interactive claude: takes bracketed pastes, acts on them and runs the Stop hook after each turn.
FAKE = r'''#!__PY__
import io, os, re, sys, tty
sys.path[:0] = [__LIB__, __MESH__]
import json, auto
args = sys.argv[1:]
sid = args[args.index("--session-id") + 1] if "--session-id" in args else "old-session"
mode = os.environ.get("FAKE_MODE") or open(__MODEFILE__).read()
def out(s):
    sys.stdout.write(s); sys.stdout.flush()
tty.setcbreak(0)
if mode == "untrusted" and sid != "old-session":
    out("Do you trust the files in this folder?\n❯ 1. Yes\n")
    sys.stdin.read()
out("\x1b[?2004h❯ ")
buf = ""
while True:
    chunk = os.read(0, 65536).decode("utf-8", "replace")
    if not buf and not chunk.startswith("\x1b[200~") and chunk not in ("\r", "\n"):
        out(chunk)   # typed by hand: show it, like a real input box
    buf += chunk
    if not (buf.endswith("\r") or buf.endswith("\n")) or (buf.count("\x1b[200~") != buf.count("\x1b[201~")):
        continue
    text, buf = buf.replace("\x1b[200~", "").replace("\x1b[201~", "").strip(), ""
    reply = "ok"
    m = re.search(r"to this exact path:\s+(\S+HANDOFF\.md)", text)
    if m:
        with open(m.group(1), "w") as f:
            f.write("# HANDOFF\nopen task: finish the report\n")
        reply = "HANDOFF-WRITTEN"
    elif text.startswith("You will take over"):
        reply = "LOADED"
    elif text.startswith("Answer from"):
        reply = "1. a\n2. b\n3. c"
    out("\x1b[2J\x1b[H" + reply + "\n❯ ")
    sys.stdin = sys.__stdin__
    data = {"session_id": sid, "transcript_path": "/nonexistent", "last_assistant_message": reply,
            "background_tasks": [], "session_crons": []}
    auto.hook(__PROJ__, stdin=io.StringIO(json.dumps(data)), spawn=False)
'''

QUIZ = json.dumps({"questions": [{"q": "q1", "expect": "a"}, {"q": "q2", "expect": "b"}, {"q": "q3", "expect": "c"}]})


class AutoStateTest(CoreCase):
    def setUp(self):
        super().setUp()
        self.proj = os.path.join(self.tmp, "proj")
        os.makedirs(self.proj)
        for k in ("TMUX", "TMUX_PANE", "LEANMESH_AUTO_CHILD", "CLAUDE_CODE_ENTRYPOINT"):
            os.environ.pop(k, None)

    def run_hook(self, **extra):
        data = dict({"session_id": "s1", "transcript_path": "/x", "background_tasks": [], "session_crons": []}, **extra)
        buf = io.StringIO()
        with mock.patch.object(auto.subprocess, "Popen") as popen, mock.patch("sys.stdout", buf), \
                mock.patch.object(auto.lm, "session_context", return_value=999999):
            auto.hook(self.proj, stdin=io.StringIO(json.dumps(data)))
        return popen, buf.getvalue()

    def test_hook_starts_a_run_only_when_due_and_idle(self):
        os.environ["TMUX_PANE"] = "%1"
        self.assertEqual(self.run_hook()[0].call_count, 1)
        self.assertEqual(self.run_hook(background_tasks=[{"status": "running"}])[0].call_count, 0)
        self.assertEqual(self.run_hook(session_crons=[{"id": "c"}])[0].call_count, 0)
        os.environ["CLAUDE_CODE_ENTRYPOINT"] = "sdk-cli"
        self.assertEqual(self.run_hook()[0].call_count, 0)

    def test_a_fresh_session_over_the_cap_is_not_refreshed_again(self):
        os.environ["TMUX_PANE"] = "%1"
        auto.save_state(self.proj, "s1", born=True)
        popen, text = self.run_hook()
        self.assertEqual(popen.call_count, 0)
        self.assertIn("Raise the cap", text)
        self.assertEqual(self.run_hook()[0].call_count, 0)

    def test_hook_outside_tmux_says_so_once(self):
        popen, text = self.run_hook()
        self.assertIn("not inside", text)
        self.assertEqual((popen.call_count, self.run_hook()[1]), (0, ""))

    def test_failures_back_off_by_session_and_give_up(self):
        with mock.patch.object(auto, "swap", side_effect=auto.Stop("boom")), mock.patch.object(auto.relay, "_tmux"), \
                mock.patch("sys.stdout", io.StringIO()):
            auto.run(self.proj, "s1", "/x", "%1", "default", settle=0)
            st = auto.state(self.proj, "s1")
            self.assertFalse(auto.due(st, time.time()))            # waits, however much the context grew
            self.assertTrue(auto.due(st, time.time() + 31 * 60))
            for _ in range(2):
                auto.run(self.proj, "s1", "/x", "%1", "default", settle=0)
        self.assertFalse(auto.due(auto.state(self.proj, "s1"), time.time() + 10 ** 7))

    def test_busy_moment_is_not_a_failure(self):
        with mock.patch.object(auto, "swap", side_effect=auto.Stop("typing", counts=False)), \
                mock.patch("sys.stdout", io.StringIO()):
            auto.run(self.proj, "s1", "/x", "%1", "default", settle=0)
        self.assertEqual(auto.state(self.proj, "s1"), {})

    def test_on_then_off_restores_settings_exactly(self):
        path = auto.settings_path(self.proj)
        os.makedirs(os.path.dirname(path))
        mine = {"permissions": {"allow": ["Read"]}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "x"}]}]}}
        lm.save_json(path, mine)
        auto.turn_on(self.proj)
        auto.turn_on(self.proj)
        data = lm._read_json(path)
        self.assertEqual(len(data["hooks"]["Stop"]), 2)
        self.assertIn(auto.ALLOW, data["permissions"]["allow"])
        self.assertTrue(auto.turn_off(self.proj))
        self.assertEqual(lm._read_json(path), mine)

    def test_off_removes_a_file_it_created(self):
        auto.turn_on(self.proj)
        auto.turn_off(self.proj)
        self.assertFalse(os.path.exists(auto.settings_path(self.proj)))


@unittest.skipUnless(shutil.which("tmux"), "tmux not installed")
class AutoSwapTest(CoreCase):
    def setUp(self):
        super().setUp()
        self.proj = os.path.join(self.tmp, "proj")
        os.makedirs(self.proj)
        os.environ.update(LC_ALL="en_US.UTF-8", LANG="en_US.UTF-8", PYTHONIOENCODING="utf-8")
        for k in ("TMUX", "TMUX_PANE", "LEANMESH_AUTO_CHILD", "CLAUDE_CODE_ENTRYPOINT", "FAKE_MODE"):
            os.environ.pop(k, None)
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.modefile = os.path.join(self.tmp, "mode")
        self.fake = os.path.join(self.tmp, "claude")
        src = FAKE.replace("__PY__", sys.executable).replace("__PROJ__", repr(self.proj)) \
            .replace("__LIB__", repr(os.path.join(here, "lib"))).replace("__MESH__", repr(os.path.join(here, "mesh"))) \
            .replace("__MODEFILE__", repr(self.modefile))
        with open(self.fake, "w") as f:
            f.write(src)
        os.chmod(self.fake, 0o755)
        self.set_mode("ok")
        os.environ["LEANMESH_CLAUDE_BIN"] = self.fake
        os.environ["LEANMESH_AUTO_STEP_TIMEOUT"] = "20"
        self.sock = "leanmesh-test-auto-%d" % os.getpid()
        self.tmux("new-session", "-d", "-s", "a", "-x", "150", "-y", "30", "-c", self.proj, self.fake)
        self.pane = self.tmux("display-message", "-p", "-t", "a", "#{pane_id}").strip()
        os.environ["TMUX"] = self.tmux("display-message", "-p", "#{socket_path}").strip() + ",0,0"   # this server only
        end = time.time() + 10
        while not auto.idle(self.pane, "❯") and time.time() < end:
            time.sleep(0.1)

    def tearDown(self):
        for window in self.tmux("list-windows", "-a", "-F", "#{window_id}", ok=True).split():
            self.tmux("kill-window", "-t", window, ok=True)
        os.environ.pop("TMUX", None)
        os.environ.pop("LEANMESH_CLAUDE_BIN", None)
        os.environ.pop("LEANMESH_AUTO_STEP_TIMEOUT", None)
        super().tearDown()

    def tmux(self, *args, ok=False):
        return subprocess.run(["tmux", "-u", "-L", self.sock] + list(args), capture_output=True, text=True,
                              check=not ok).stdout

    def set_mode(self, mode):
        with open(self.modefile, "w") as f:
            f.write(mode)

    def windows(self):
        return self.tmux("list-windows", "-F", "#{window_name} #{window_active}").splitlines()

    def refresh(self, grades, review=None):
        card = os.path.join(self.tmp, "CHEATCARD.md")
        with open(card, "w") as f:
            f.write("rules")
        replies = [QUIZ] + [json.dumps({"results": [{"n": i + 1, "correct": g} for i, g in enumerate(marks)]})
                            for marks in (grades, review or grades) if marks is grades or not all(grades)]
        with mock.patch.object(cheatcard, "build", return_value={"file": card}), \
                mock.patch.object(cheatcard, "small_call", side_effect=replies), \
                mock.patch("sys.stdout", io.StringIO()):
            return auto.run(self.proj, "old-session", "/x", self.pane, "default", settle=0)

    def test_passing_quiz_switches_and_keeps_the_old_window(self):
        self.assertEqual(self.refresh([True, True, True]), 0)
        rows = self.windows()
        self.assertEqual(len(rows), 2)
        self.assertTrue(rows[1].startswith("lm-") and rows[1].endswith(" 1"), rows)
        self.assertIn("replaced_by", auto.state(self.proj, "old-session"))

    def test_failed_quiz_keeps_the_old_session(self):
        self.assertEqual(self.refresh([True, False, True]), 1)
        self.assertEqual(len(self.windows()), 1)
        self.assertIn("failed the quiz", self.note())
        self.assertTrue(glob.glob(os.path.join(self.proj, ".leanmesh", "handoffs", "*", "quiz.json")))

    def test_a_failed_mark_overturned_by_the_review_model_switches(self):
        self.assertEqual(self.refresh([True, False, True], review=[True, True, True]), 0)
        self.assertEqual(len(self.windows()), 2)

    def test_untrusted_folder_is_reported_not_answered(self):
        self.set_mode("untrusted")
        self.assertEqual(self.refresh([True, True, True]), 1)
        self.assertEqual(len(self.windows()), 1)
        self.assertIn("not trusted", self.note())

    def test_unsent_draft_is_left_alone(self):
        self.tmux("send-keys", "-t", self.pane, "-l", "half typed")
        time.sleep(0.5)
        self.assertEqual(self.refresh([True, True, True]), 1)
        self.assertEqual(auto.state(self.proj, "old-session"), {})
        self.assertIn("half typed", self.tmux("capture-pane", "-p", "-t", self.pane))

    def note(self):
        with open(os.path.join(auto.sdir(self.proj), "note.txt")) as f:
            return f.read()


if __name__ == "__main__":
    unittest.main()
