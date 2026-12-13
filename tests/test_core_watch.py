import json
import os

from core_helpers import CoreCase, assistant, lm
import watch


class WatchTest(CoreCase):
    def cfg(self):
        return lm.load_config(self.proj)

    def test_log_total_and_report(self):
        row = watch.log_row({"role": "qa", "input": 1, "output": 2, "cache_creation": 3, "cache_read": 4}, self.proj)
        self.assertEqual(row["total"], 10)
        rep = watch.report(self.proj)
        self.assertEqual(rep["calls"], 1)
        self.assertEqual(rep["roles"]["qa"]["tokens"], 10)

    def test_budget_exit_codes(self):
        self.project_config(day_budget_tokens=100)
        watch.log_row({"role": "qa", "input": 50}, self.proj)
        self.assertEqual(watch.main(["budget", "--project", self.proj]), 0)
        watch.log_row({"role": "qa", "input": 60}, self.proj)
        self.assertEqual(watch.main(["budget", "--project", self.proj]), 3)
        with open(os.path.join(self.proj, ".leanmesh", "state", "digest.log")) as f:
            self.assertIn("day token budget", f.read())

    def test_halving_after_two_over_cap_calls(self):
        over = {"role": "researcher", "input": 9, "cap": 5, "over_cap": True}
        watch.log_row(over, self.proj)
        self.assertEqual(watch.turns_for("researcher", 20, self.proj), 20)
        watch.log_row(over, self.proj)
        self.assertEqual(watch.turns_for("researcher", 20, self.proj), 10)
        self.assertEqual(watch.report(self.proj)["halved_roles"], ["researcher"])
        watch.log_row({"role": "researcher", "input": 1, "cap": 5, "over_cap": False}, self.proj)
        self.assertEqual(watch.turns_for("researcher", 20, self.proj), 20)

    def test_session_under_and_over_cap(self):
        self.transcript("sess-a", [assistant("m1", inp=10, cc=0, cr=990)])
        out, rc = watch.session_check(self.cfg(), self.proj, cap=5000)
        self.assertEqual((rc, out["action"]), (0, "none (under cap)"))
        out, rc = watch.session_check(self.cfg(), self.proj, cap=500, on_over="request-refresh")
        self.assertEqual(rc, 3)
        req = os.path.join(self.proj, lm.DEFAULTS["request_file"])
        with open(req) as f:
            self.assertEqual(json.load(f)["session"], "sess-a")

    def test_compact_needs_a_named_pane(self):
        self.transcript("sess-a", [assistant("m1", inp=10, cc=0, cr=990)])
        out, rc = watch.session_check(self.cfg(), self.proj, cap=500, on_over="compact")
        self.assertEqual(rc, 3)
        self.assertIn("compact_pane not configured", out["action"])
        self.project_config(compact_pane="%99")
        out, _ = watch.session_check(self.cfg(), self.proj, cap=500, on_over="compact", dry=True)
        self.assertIn("would send /compact to %99", out["action"])

    def test_alert_cmd_receives_message_on_stdin(self):
        sink = os.path.join(self.tmp, "alerts.txt")
        self.project_config(alert_cmd="cat >> '%s'" % sink, day_budget_tokens=1)
        watch.log_row({"role": "qa", "input": 5}, self.proj)
        self.assertEqual(watch.main(["budget", "--project", self.proj]), 3)
        with open(sink) as f:
            self.assertIn("day token budget spent", f.read())
