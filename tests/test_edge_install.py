"""install/install.sh into a temporary HOME, plus manifest and example checks."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest


def load(path):
    with open(path) as f:
        return json.load(f)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL = os.path.join(ROOT, "install", "install.sh")


class Installer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="lm-inst-")
        self.home = os.path.join(self.tmp, "home")
        self.proj = os.path.join(self.tmp, "proj")
        os.makedirs(self.home)
        os.makedirs(self.proj)
        self.link = os.path.join(self.home, ".local", "bin", "leanmesh")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("LEANMESH_")}
        self.env["HOME"] = self.home

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def sh(self, *args):
        return subprocess.run(["sh", INSTALL] + list(args), cwd=self.proj, env=self.env,
                              capture_output=True, text=True)

    def test_dry_run_changes_nothing(self):
        r = self.sh("--yes", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.lexists(self.link))
        self.assertEqual(os.listdir(self.proj), [])

    def test_no_init_links_only(self):
        r = self.sh("--yes", "--no-init")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.islink(self.link))
        self.assertEqual(os.path.realpath(self.link), os.path.realpath(os.path.join(ROOT, "bin", "leanmesh")))
        self.assertEqual(os.listdir(self.proj), [])
        self.assertIn("not on your PATH", r.stdout)
        v = subprocess.run([self.link, "--version"], capture_output=True, text=True, env=self.env)
        self.assertEqual(v.stdout.strip(), "1.1.1")

    def test_install_init_and_clean_uninstall(self):
        r = self.sh("--yes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(os.path.islink(self.link))
        manifest = os.path.join(self.proj, ".leanmesh", "install-manifest.json")
        self.assertTrue(os.path.isfile(manifest), r.stdout + r.stderr)
        load(manifest)
        r = self.sh("--uninstall", "--yes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(os.path.lexists(self.link))
        md = os.path.join(self.proj, "CLAUDE.md")
        if os.path.exists(md):
            self.assertNotIn("leanmesh:start", open(md).read())
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".claude", "agents", "worker-haiku.md")))

    def test_unknown_flag_rejected(self):
        self.assertEqual(self.sh("--bogus").returncode, 2)


class Manifest(unittest.TestCase):
    def test_plugin_and_marketplace_json(self):
        p = load(os.path.join(ROOT, ".claude-plugin", "plugin.json"))
        self.assertEqual(p["name"], "leanmesh")
        self.assertTrue(p["version"] and p["description"])
        m = load(os.path.join(ROOT, ".claude-plugin", "marketplace.json"))
        for k in ("name", "owner", "plugins"):
            self.assertIn(k, m)
        self.assertEqual(m["plugins"][0]["name"], p["name"])
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "skills", "leanmesh", "SKILL.md")))


class Examples(unittest.TestCase):
    def test_every_example_exits_zero_offline(self):
        base = os.path.join(ROOT, "examples")
        found = 0
        for name in sorted(os.listdir(base)):
            script = os.path.join(base, name, "run.sh")
            if not os.path.isfile(script):
                continue
            found += 1
            env = {k: v for k, v in os.environ.items() if not k.startswith("LEANMESH_")}
            r = subprocess.run(["sh", script], capture_output=True, text=True, env=env, timeout=180)
            self.assertEqual(r.returncode, 0, "%s\n%s%s" % (name, r.stdout, r.stderr))
        self.assertGreaterEqual(found, 3)


if __name__ == "__main__":
    unittest.main()
