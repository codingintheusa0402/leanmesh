"""leanmesh statusline: one line from a transcript and a temporary state dir."""
import json
import os
import subprocess
import sys

from core_helpers import CoreCase, ROOT, assistant

import lm_common as lm
import statusline

BIN = os.path.join(ROOT, "bin", "leanmesh")


class StatuslineTest(CoreCase):
    def make_session(self, cc=1000, cr=2000):
        ts = lm.start_of_day().isoformat()
        return self.transcript("s1", [assistant("m1", ts=ts, inp=5, out=7, cc=cc, cr=cr, session="s1")])

    def test_line_shows_context_and_today(self):
        path = self.make_session()
        cfg = lm.load_config(self.proj)
        out = statusline.line({"transcript_path": path}, cfg)
        self.assertTrue(out.startswith("ctx "), out)
        self.assertIn(" / ", out)
        self.assertIn("today", out)
        self.assertNotIn("over cap", out)
        cache = os.path.join(self.home, ".local", "state", "leanmesh", "statusline-today.json")
        self.assertTrue(os.path.isfile(cache), "today's total is cached in the temp state dir")

    def test_over_cap_and_missing_transcript(self):
        path = self.make_session(cc=50, cr=500)
        self.project_config(session_context_cap=100)
        cfg = lm.load_config(self.proj)
        self.assertIn("(over cap)", statusline.line({"transcript_path": path}, cfg))
        self.assertTrue(statusline.line({"transcript_path": os.path.join(self.tmp, "none.jsonl")}, cfg).startswith("ctx -"))

    def test_cli_reads_json_on_stdin(self):
        path = self.make_session()
        env = dict(os.environ, HOME=self.home)
        r = subprocess.run([sys.executable, BIN, "statusline"], input=json.dumps(
            {"transcript_path": path, "cwd": self.proj}), capture_output=True, text=True, env=env, cwd=self.proj)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout.strip(), r"^ctx \S+ / \S+ · today \S+$")
