import json
import os
import time

from core_helpers import CoreCase, assistant, lm, result, write_jsonl
import cheatcard
import refresh

RULES = "- never push to the main branch\n- every report names its files by path"
STATE = "- working on the parser\n- open: tests for the edge cases"


class CheatcardTest(CoreCase):
    def setUp(self):
        super().setUp()
        self.rule = os.path.join(self.proj, "CLAUDE.md")
        with open(self.rule, "w") as f:
            f.write("# Rules\n- never push to the main branch\n")
        self.hand = os.path.join(self.proj, ".leanmesh", "handoffs", "x", "HANDOFF.md")
        os.makedirs(os.path.dirname(self.hand))
        with open(self.hand, "w") as f:
            f.write("# HANDOFF: x\n## 7. Open tasks\n- tests\n")
        seq = os.path.join(self.tmp, "seq")
        for i, text in enumerate([RULES, STATE, STATE, RULES, STATE]):
            write_jsonl(os.path.join(seq, "%02d.jsonl" % i), [result(text, inp=7)])
        os.environ["LEANMESH_STUB_FIXTURE"] = seq

    def build(self):
        return cheatcard.build(lm.load_config(self.proj), self.proj, self.hand, name="x")

    def test_rules_cached_by_signature(self):
        r1 = self.build()
        self.assertTrue(r1["rules_rebuilt"])
        self.assertEqual(len(self.stub_calls()), 2)
        r2 = self.build()
        self.assertFalse(r2["rules_rebuilt"])
        self.assertEqual(len(self.stub_calls()), 3)            # only the state part was asked for again
        time.sleep(0.01)
        with open(self.rule, "a") as f:
            f.write("- a new rule\n")
        r3 = self.build()
        self.assertTrue(r3["rules_rebuilt"])
        self.assertNotEqual(r1["signature"], r3["signature"])
        with open(r3["file"]) as f:
            card = f.read()
        for part in ("## Hard rules", "never push", "## Current state", "working on the parser", self.rule):
            self.assertIn(part, card)
        self.assertLessEqual(len(card), cheatcard.CARD_MAX)
        rows = [json.loads(x) for x in open(os.path.join(self.proj, ".leanmesh", "state", "tokens.jsonl"))]
        self.assertEqual({r["role"] for r in rows}, {"cheatcard-rules", "cheatcard-state"})

    def test_failure_falls_back_to_full_rulebook(self):
        os.environ["LEANMESH_STUB_EXIT"] = "1"
        r = self.build()
        self.assertTrue(r["fallback"])
        with open(r["file"]) as f:
            text = f.read()
        self.assertIn("in full", text)
        self.assertIn(self.rule, text)


class RefreshTest(CoreCase):
    def setUp(self):
        super().setUp()
        with open(os.path.join(self.proj, "CLAUDE.md"), "w") as f:
            f.write("# Rules\n- keep it small\n")
        self.transcript("old-session-1", [assistant("m1", inp=1000, cc=0, cr=199000)])
        self.hdir = os.path.join(self.proj, ".leanmesh", "handoffs", "demo")

    def sequence(self, grade_ok=True):
        seq = os.path.join(self.tmp, "seq")
        qs = {"questions": [{"q": "q%d" % i, "expect": "e%d" % i} for i in range(1, 5)]}
        grades = {"results": [{"n": i, "correct": grade_ok or i != 2, "why": "ok"} for i in range(1, 5)]}
        steps = [
            [{"type": "stub_write", "path": os.path.join(self.hdir, "HANDOFF.md"), "text": "# HANDOFF: demo\n- open: x\n"},
             assistant("h1", inp=5, cc=0, cr=0), result("HANDOFF-WRITTEN")],
            [result(RULES)], [result(STATE)],
            [result("READY: x")],
            [result(json.dumps(qs))],
            [result("1. a\n2. b\n3. c\n4. d")],
            [result(json.dumps(grades))],
            [result(json.dumps(grades))],   # the review model's recheck, asked only after a failed mark
        ]
        for i, rows in enumerate(steps):
            write_jsonl(os.path.join(seq, "%02d.jsonl" % i), rows)
        os.environ["LEANMESH_STUB_FIXTURE"] = seq

    def test_under_cap_is_a_no_op(self):
        self.assertEqual(refresh.main(["--latest", "--project", self.proj, "--cap", "500000"]), 0)
        self.assertEqual(self.stub_calls(), [])
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".leanmesh", "handoffs")))

    def test_headless_flow_with_verify(self):
        self.sequence()
        rc = refresh.main(["--latest", "--project", self.proj, "--cap", "1000", "--headless", "--name", "demo"])
        self.assertEqual(rc, 0)
        for f in ("HANDOFF.md", "CHEATCARD.md", "BOOTSTRAP.md", "refresh.json"):
            self.assertTrue(os.path.isfile(os.path.join(self.hdir, f)), f)
        calls = self.stub_calls()
        self.assertEqual(len(calls), 7)
        self.assertEqual(calls[0][calls[0].index("--resume") + 1], "old-session-1")
        new_sid = calls[3][calls[3].index("--session-id") + 1]
        self.assertEqual(calls[5][calls[5].index("--resume") + 1], new_sid)
        for i in (0, 3, 5):                 # calls that talk to a session run on the old session's model
            self.assertEqual(calls[i][calls[i].index("--model") + 1], "claude-sonnet-x")
        with open(os.path.join(self.hdir, "refresh.json")) as f:
            out = json.load(f)
        self.assertEqual(out["continue_with"], "claude --resume " + new_sid)
        with open(os.path.join(self.hdir, "BOOTSTRAP.md")) as f:
            self.assertIn("CHEATCARD.md", f.read())
        roles = [json.loads(x)["role"] for x in open(os.path.join(self.proj, ".leanmesh", "state", "tokens.jsonl"))]
        self.assertEqual(roles[0], "refresh-handoff")
        self.assertIn("refresh-grade", roles)

    def test_failed_verify_keeps_old_session(self):
        self.sequence(grade_ok=False)
        rc = refresh.main(["--session", "old-session-1", "--project", self.proj, "--cap", "1000", "--name", "demo"])
        self.assertEqual(rc, 1)
        with open(os.path.join(self.hdir, "refresh.json")) as f:
            self.assertIn("keep using the old session old-session-1", json.load(f)["result"])

    def test_no_verify_and_missing_handoff(self):
        seq = os.path.join(self.tmp, "seq")
        write_jsonl(os.path.join(seq, "00.jsonl"), [result("I did not write it")])
        os.environ["LEANMESH_STUB_FIXTURE"] = seq
        rc = refresh.main(["--latest", "--project", self.proj, "--force", "--no-verify", "--name", "demo"])
        self.assertEqual(rc, 4)
        self.assertEqual(refresh.main(["--session", "nope", "--project", self.proj]), 2)
