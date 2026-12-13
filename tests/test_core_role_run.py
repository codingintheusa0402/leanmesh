import json
import os
import time

from core_helpers import CoreCase, assistant, lm, result
import role_run


class RoleRunTest(CoreCase):
    def setUp(self):
        super().setUp()
        self.inp = os.path.join(self.proj, "in.txt")
        with open(self.inp, "w") as f:
            f.write("hello")
        self.out = os.path.join(self.proj, "work", "out.json")
        self.project_config(schemas={"verdict": {"verdict": "str", "items": "list"}},
                            roles={"qa": {"cap_tokens": 1000, "timeout_s": 30, "max_turns": 8}})

    def run_role(self, fixture_rows, schema="verdict", **env):
        os.environ["LEANMESH_STUB_FIXTURE"] = self.fixture("f.jsonl", fixture_rows)
        os.environ.update(env)
        return role_run.run_role(lm.load_config(self.proj), self.proj, "qa", ["in.txt"], self.out, schema)

    def write_out(self, obj):
        return {"type": "stub_write", "path": self.out, "text": json.dumps(obj)}

    def test_ok_call_flags_and_log(self):
        code, res = self.run_role([assistant("m1", inp=10, cc=0, cr=0), self.write_out({"verdict": "pass", "items": []}),
                                   result()])
        self.assertEqual(code, 0, res)
        argv = self.stub_calls()[0]
        for flag in ("-p", "--model", "--output-format", "--verbose", "--append-system-prompt-file", "--tools",
                     "--max-turns", "--strict-mcp-config", "--no-session-persistence"):
            self.assertIn(flag, argv)
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "project,local")
        self.assertEqual(argv[argv.index("--max-turns") + 1], "8")
        self.assertTrue(argv[argv.index("--append-system-prompt-file") + 1].endswith(os.path.join("cards", "qa.md")))
        self.assertLessEqual(len(argv[argv.index("-p") + 1]), role_run.PROMPT_MAX)
        with open(os.path.join(self.proj, ".leanmesh", "state", "tokens.jsonl")) as f:
            row = json.loads(f.readline())
        self.assertEqual((row["role"], row["exit"], row["total"]), ("qa", 0, 15))

    def test_cap_stops_the_process_mid_stream(self):
        rows = [assistant("m%d" % i, inp=400, out=1, cc=0, cr=0) for i in range(10)]
        marker = os.path.join(self.tmp, "reached-end")
        rows.append({"type": "stub_write", "path": marker, "text": "x"})
        t0 = time.time()
        code, res = self.run_role(rows, LEANMESH_STUB_DELAY_MS="300")
        self.assertEqual(code, 3, res)
        self.assertFalse(os.path.exists(marker))
        self.assertLess(time.time() - t0, 2.7)      # the full replay takes 3 s or more

    def test_timeout(self):
        self.project_config(roles={"qa": {"timeout_s": 0.5}})
        code, res = self.run_role([assistant("m1", inp=1, cc=0, cr=0), result()], LEANMESH_STUB_DELAY_MS="1500")
        self.assertEqual(code, 4, res)

    def test_schema_failure(self):
        code, res = self.run_role([self.write_out({"verdict": "pass"}), result()])
        self.assertEqual(code, 5)
        self.assertIn("items:list", res["error"])

    def test_missing_output(self):
        code, _ = self.run_role([result()])
        self.assertEqual(code, 5)

    def test_claude_failure(self):
        code, _ = self.run_role([result()], LEANMESH_STUB_EXIT="1")
        self.assertEqual(code, 6)

    def test_bad_input(self):
        with open(self.inp, "w") as f:
            f.write("x" * 70000)
        self.assertEqual(self.run_role([result()])[0], 2)
        cfg = lm.load_config(self.proj)
        self.assertEqual(role_run.run_role(cfg, self.proj, "nope", [], self.out)[0], 2)
        self.assertEqual(role_run.run_role(cfg, self.proj, "qa", ["missing.txt"], self.out)[0], 2)
        self.assertEqual(self.stub_calls(), [])

    def test_halved_turns_reach_the_command(self):
        import watch
        for _ in range(2):
            watch.log_row({"role": "qa", "input": 1, "over_cap": True, "cap": 1}, self.proj)
        self.run_role([self.write_out({"verdict": "pass", "items": []}), result()])
        argv = self.stub_calls()[0]
        self.assertEqual(argv[argv.index("--max-turns") + 1], "4")
