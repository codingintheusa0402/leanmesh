"""Shared fixtures for the core tests: temp dirs, the stub claude, synthetic transcripts."""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUB = os.path.join(ROOT, "tests", "stub", "claude")
for sub in ("lib", "token", "mesh", "guards", "install"):
    sys.path.insert(0, os.path.join(ROOT, sub))

import lm_common as lm  # noqa: E402


def assistant(mid, ts="2026-01-02T10:00:00Z", model="claude-sonnet-x", inp=10, out=5, cc=100, cr=1000,
              session="s1", sidechain=False, request_id=None, **extra):
    d = {"type": "assistant", "timestamp": ts, "sessionId": session, "isSidechain": sidechain,
         "message": {"id": mid, "model": model, "usage": {"input_tokens": inp, "output_tokens": out,
                                                          "cache_creation_input_tokens": cc,
                                                          "cache_read_input_tokens": cr}}}
    if mid is None:
        del d["message"]["id"]
    if request_id:
        d["requestId"] = request_id
    d.update(extra)
    return d


def result(text="done", inp=10, out=5, cc=0, cr=0):
    return {"type": "result", "subtype": "success", "is_error": False, "result": text, "num_turns": 1,
            "usage": {"input_tokens": inp, "output_tokens": out, "cache_creation_input_tokens": cc,
                      "cache_read_input_tokens": cr}}


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return path


class CoreCase(unittest.TestCase):
    """Temp HOME, temp project, temp transcript root, stub claude on LEANMESH_CLAUDE_BIN."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="leanmesh-test-")
        self.home = os.path.join(self.tmp, "home")
        self.proj = os.path.join(self.tmp, "project")
        self.projects = os.path.join(self.tmp, "transcripts")
        for d in (self.home, self.proj, self.projects):
            os.makedirs(d)
        self.argv_log = os.path.join(self.tmp, "argv.jsonl")
        env = {"HOME": self.home, "LEANMESH_CLAUDE_BIN": STUB, "LEANMESH_PROJECTS_DIR": self.projects,
               "LEANMESH_STUB_ARGV_LOG": self.argv_log}
        self._env = mock.patch.dict(os.environ, env)
        self._env.start()
        for k in [k for k in os.environ if k.startswith("LEANMESH_STUB_") and k != "LEANMESH_STUB_ARGV_LOG"]:
            del os.environ[k]
        os.environ.pop("LEANMESH_ALLOW_TMUX_KILL", None)
        self.output = io.StringIO()          # keep the commands' own prints out of the test report
        self._out = mock.patch.multiple(sys, stdout=self.output, stderr=self.output)
        self._out.start()

    def tearDown(self):
        self._out.stop()
        self._env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def project_config(self, **cfg):
        """Merge keys into the project's .leanmesh/config.json."""
        p = os.path.join(self.proj, ".leanmesh", "config.json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        cur = lm._read_json(p, {})
        with open(p, "w") as f:
            json.dump(lm._merge(cur, cfg), f)

    def transcript(self, session, rows):
        return write_jsonl(os.path.join(self.projects, lm.project_slug(self.proj), session + ".jsonl"), rows)

    def fixture(self, name, rows):
        return write_jsonl(os.path.join(self.tmp, "fixtures", name), rows)

    def stub_calls(self):
        try:
            with open(self.argv_log) as f:
                return [json.loads(x) for x in f]
        except OSError:
            return []
