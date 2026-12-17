import json
import os
import subprocess
import sys

from core_helpers import CoreCase, ROOT, assistant, lm, write_jsonl
import usage


class DedupeTest(CoreCase):
    def recs(self):
        return lm.usage_records(lm.transcript_files(self.projects))

    def test_streamed_partials_keep_largest_output(self):
        self.transcript("s1", [assistant("m1", out=1), assistant("m1", out=40), assistant("m1", out=7)])
        recs = self.recs()
        self.assertEqual(len(recs), 1)
        self.assertEqual(list(recs.values())[0]["output"], 40)

    def test_synthetic_and_api_errors_skipped(self):
        self.transcript("s1", [assistant("m1"), assistant("m2", model="<synthetic>"),
                               assistant("m3", isApiErrorMessage=True), {"type": "user", "message": {}}])
        self.assertEqual(sorted(self.recs()), ["m1"])

    def test_fallback_keys(self):
        self.transcript("s1", [assistant(None, request_id="r1"), assistant(None, request_id="r1", out=9),
                               assistant(None, uuid="u1")])
        recs = self.recs()
        self.assertEqual(sorted(recs), ["r1", "u1"])
        self.assertEqual(recs["r1"]["output"], 9)

    def test_sidechain_files_and_cross_file_duplicates(self):
        self.transcript("s1", [assistant("m1"), assistant("m2")])
        sub = os.path.join(self.projects, lm.project_slug(self.proj), "s1", "subagents", "agent-a.jsonl")
        write_jsonl(sub, [assistant("m3", sidechain=False), assistant("m3"), assistant("m1")])
        recs = self.recs()
        self.assertEqual(len(recs), 3)
        self.assertTrue(recs["m3"]["sidechain"])
        self.assertFalse(recs["m1"]["sidechain"])

    def test_totals_and_context(self):
        r = {"input": 1, "output": 2, "cache_creation": 3, "cache_read": 4}
        self.assertEqual(lm.totals(r), (6, 10))
        self.assertEqual(lm.context_of(r), 8)

    def test_session_context_uses_latest_main_chain_message(self):
        p = self.transcript("s1", [assistant("m1", inp=1, cc=1, cr=1),
                                   assistant("m2", inp=100, cc=0, cr=900),
                                   assistant("m3", inp=5, cc=5, cr=5, isSidechain=True)])
        self.assertEqual(lm.session_context(p), 1000)


class UsageTest(CoreCase):
    def setUp(self):
        super().setUp()
        today = lm.start_of_day().replace(hour=12).astimezone().isoformat()
        old = lm.start_of_day(10).replace(hour=12).astimezone().isoformat()
        self.transcript("s1", [assistant("a", ts=today, model="m-haiku", inp=1, out=2, cc=3, cr=4),
                               assistant("a", ts=today, model="m-haiku", inp=1, out=1, cc=3, cr=4),
                               assistant("b", ts=today, model="m-opus", inp=10, out=20, cc=30, cr=40),
                               assistant("c", ts=old, model="m-opus", inp=99, out=99, cc=99, cr=99)])
        self.transcript("s2", [assistant("d", ts=today, session="s2", model="m-haiku", inp=1, out=1, cc=1, cr=1)])

    def test_aggregate_by_model(self):
        recs, _ = usage.collect(lm.load_config(self.proj), 1)
        g = usage.aggregate(recs, "model")
        self.assertEqual(g["m-haiku"]["total"], 10 + 4)
        self.assertEqual(g["m-haiku"]["new"], 6 + 3)
        self.assertEqual(g["m-opus"]["total"], 100)
        self.assertEqual(g["m-haiku"]["messages"], 2)

    def test_days_window_and_session_grouping(self):
        recs, _ = usage.collect(lm.load_config(self.proj), 30)
        g = usage.aggregate(recs, "session")
        self.assertEqual(g["s1"]["total"], 10 + 100 + 396)
        self.assertEqual(g["s2"]["peak_context"], 3)

    def test_cli_json(self):
        out = subprocess.run([sys.executable, os.path.join(ROOT, "bin", "leanmesh"), "usage", "--days", "1",
                              "--by", "day", "--json"], capture_output=True, text=True, cwd=self.proj)
        self.assertEqual(out.returncode, 0, out.stderr)
        data = json.loads(out.stdout)
        self.assertEqual(data["totals"]["total"], 114)
        self.assertEqual(data["duplicate_lines"], 1)
        self.assertEqual(len(data["rows"]), 1)

    def test_project_filter(self):
        other = os.path.join(self.tmp, "other")
        write_jsonl(os.path.join(self.projects, lm.project_slug(other), "x.jsonl"),
                    [assistant("z", ts=lm.start_of_day().isoformat(), inp=5)])
        recs, _ = usage.collect(lm.load_config(self.proj), 1, self.proj)
        self.assertNotIn("z", recs)


class ContextTest(CoreCase):
    def test_session_context_with_cache_creation_breakdown(self):
        row = assistant("m1", inp=3, cc=40, cr=500)
        row["message"]["usage"]["cache_creation"] = {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 40}
        path = self.transcript("s9", [row])
        self.assertEqual(lm.session_context(path), 543)


class ConfigTest(CoreCase):
    def test_example_lists_every_key(self):
        with open(os.path.join(ROOT, "leanmesh.example.json")) as f:
            ex = json.load(f)
        self.assertEqual(set(k for k in ex if not k.startswith("_")), set(lm.DEFAULTS))
        self.assertEqual(set(ex["_comments"]), set(lm.DEFAULTS))

    def test_precedence(self):
        os.makedirs(os.path.join(self.home, ".config", "leanmesh"))
        with open(lm.user_config_path(), "w") as f:
            json.dump({"small_model": "user", "day_budget_tokens": 1, "on_over": "compact"}, f)
        self.project_config(small_model="project", day_budget_tokens=2,
                            roles={"qa": {"cap_tokens": 7}})
        os.environ["LEANMESH_DAY_BUDGET_TOKENS"] = "3"
        cfg = lm.load_config(self.proj, {"small_model": "flag"})
        self.assertEqual(cfg["small_model"], "flag")
        self.assertEqual(cfg["day_budget_tokens"], 3)
        self.assertEqual(cfg["on_over"], "compact")
        self.assertEqual(cfg["roles"]["qa"]["cap_tokens"], 7)
        self.assertEqual(cfg["roles"]["qa"]["model"], lm.DEFAULTS["roles"]["qa"]["model"])
        del os.environ["LEANMESH_DAY_BUDGET_TOKENS"]

    def test_version_and_missing_gate_message(self):
        lmbin = os.path.join(ROOT, "bin", "leanmesh")
        v = subprocess.run([sys.executable, lmbin, "--version"], capture_output=True, text=True)
        self.assertEqual(v.stdout.strip(), "1.1.0")
        bad = subprocess.run([sys.executable, lmbin, "gate", "nope"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
