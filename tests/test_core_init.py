import json
import os
import subprocess
import sys

from core_helpers import CoreCase, ROOT

import init as installer

ORIGINAL_MD = b"# My project\n\nSome rules of my own.\nNo trailing newline at the end"
ORIGINAL_SETTINGS = b'{\n    "model": "sonnet",\n    "hooks": {"PreToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "true"}]}]},\n  "statusLine": {"type": "command", "command": "echo mine"}\n}'


class InitTest(CoreCase):
    def setUp(self):
        super().setUp()
        self.md = os.path.join(self.proj, "CLAUDE.md")
        self.settings = os.path.join(self.proj, ".claude", "settings.json")
        os.makedirs(os.path.dirname(self.settings))
        with open(self.md, "wb") as f:
            f.write(ORIGINAL_MD)
        with open(self.settings, "wb") as f:
            f.write(ORIGINAL_SETTINGS)

    def run_init(self, *args):
        return installer.main(list(args) + ["--dir", self.proj])

    def read(self, p, mode="r"):
        with open(p, mode) as f:
            return f.read()

    def test_round_trip_leaves_existing_content_byte_identical(self):
        before = sorted(os.listdir(self.proj))
        self.assertEqual(self.run_init("init", "--project", "--with-tmux-guard", "--with-statusline"), 0)
        md = self.read(self.md)
        self.assertTrue(md.startswith(ORIGINAL_MD.decode()))
        self.assertIn("<!-- leanmesh:start -->", md)
        data = json.loads(self.read(self.settings))
        self.assertEqual(data["model"], "sonnet")
        pre = data["hooks"]["PreToolUse"]
        self.assertEqual(pre[0]["matcher"], "Edit")
        self.assertEqual(pre[1]["matcher"], "Bash")
        self.assertIn("tmux_kill_guard.py", pre[1]["hooks"][0]["command"])
        self.assertIn("statusline.py", data["statusLine"]["command"])
        self.assertTrue(os.path.isfile(os.path.join(self.proj, ".claude", "agents", "worker-haiku.md")))
        self.assertTrue(os.path.isfile(os.path.join(self.proj, ".leanmesh", "config.json")))
        # second run changes nothing
        snap = (self.read(self.md), self.read(self.settings))
        self.assertEqual(self.run_init("init", "--with-tmux-guard", "--with-statusline"), 0)
        self.assertEqual(snap, (self.read(self.md), self.read(self.settings)))
        self.assertEqual(self.read(self.md).count("leanmesh:start"), 1)
        self.assertEqual(self.run_init("uninstall"), 0)
        self.assertEqual(self.read(self.md, "rb"), ORIGINAL_MD)
        self.assertEqual(self.read(self.settings, "rb"), ORIGINAL_SETTINGS)
        self.assertEqual(sorted(os.listdir(self.proj)), before)
        self.assertEqual(os.listdir(os.path.join(self.proj, ".claude")), ["settings.json"])

    def test_settings_edited_after_install_keeps_user_edits(self):
        self.run_init("init", "--with-tmux-guard")
        data = json.loads(self.read(self.settings))
        data["theme"] = "dark"
        with open(self.settings, "w") as f:
            json.dump(data, f)
        self.run_init("uninstall")
        after = json.loads(self.read(self.settings))
        self.assertEqual(after["theme"], "dark")
        self.assertEqual(after, dict(json.loads(ORIGINAL_SETTINGS), theme="dark"))

    def test_existing_block_updated_in_place_and_restored(self):
        old = "intro\n<!-- leanmesh:start -->\nold rules\n<!-- leanmesh:end -->\nmore text\n"
        with open(self.md, "w") as f:
            f.write(old)
        self.run_init("init", "--no-agents")
        md = self.read(self.md)
        self.assertTrue(md.startswith("intro\n<!-- leanmesh:start -->\n## Token diet"))
        self.assertTrue(md.endswith("<!-- leanmesh:end -->\nmore text\n"))
        self.run_init("uninstall")
        self.assertEqual(self.read(self.md), old)

    def test_dry_run_writes_nothing(self):
        self.run_init("init", "--dry-run", "--with-tmux-guard")
        self.assertEqual(self.read(self.md, "rb"), ORIGINAL_MD)
        self.assertEqual(self.read(self.settings, "rb"), ORIGINAL_SETTINGS)
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".leanmesh")))

    def test_flags_and_foreign_agent_file_kept(self):
        mine = os.path.join(self.proj, ".claude", "agents", "worker-opus.md")
        os.makedirs(os.path.dirname(mine))
        with open(mine, "w") as f:
            f.write("my own agent")
        self.run_init("init", "--no-rules")
        self.assertEqual(self.read(self.md, "rb"), ORIGINAL_MD)
        self.assertEqual(self.read(mine), "my own agent")
        self.run_init("uninstall")
        self.assertEqual(self.read(mine), "my own agent")
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".claude", "agents", "worker-haiku.md")))

    def test_user_scope_in_temp_home_via_cli(self):
        lmbin = os.path.join(ROOT, "bin", "leanmesh")
        r = subprocess.run([sys.executable, lmbin, "init", "--user"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("leanmesh:start", self.read(os.path.join(self.home, ".claude", "CLAUDE.md")))
        self.assertTrue(os.path.isfile(os.path.join(self.home, ".config", "leanmesh", "config.json")))
        r = subprocess.run([sys.executable, lmbin, "uninstall", "--user"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude")))
        self.assertFalse(os.path.exists(os.path.join(self.home, ".config", "leanmesh")))

    def skill_path(self, *parts):
        return os.path.join(self.proj, ".claude", "skills", "leanmesh", *parts)

    def test_skill_installed_tracked_and_removed(self):
        self.run_init("init")
        with open(os.path.join(ROOT, "skills", "leanmesh", "SKILL.md")) as f:
            self.assertEqual(self.read(self.skill_path("SKILL.md")), f.read())
        manifest = json.loads(self.read(os.path.join(self.proj, ".leanmesh", "install-manifest.json")))
        self.assertIn(self.skill_path("SKILL.md"), [i["path"] for i in manifest["items"]])
        self.run_init("uninstall")
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".claude", "skills")))

    def test_no_skill_flag_and_dry_run_listing(self):
        self.run_init("init", "--no-skill")
        self.assertFalse(os.path.exists(self.skill_path("SKILL.md")))
        self.run_init("uninstall")
        self.output.truncate(0)
        self.output.seek(0)
        self.run_init("init", "--dry-run")
        self.assertIn("skill -> " + self.skill_path("SKILL.md"), self.output.getvalue())
        self.assertFalse(os.path.exists(self.skill_path("SKILL.md")))

    def test_edited_skill_file_is_left_on_uninstall(self):
        self.run_init("init")
        with open(self.skill_path("SKILL.md"), "a") as f:
            f.write("\nmy note\n")
        self.run_init("uninstall")
        self.assertIn("my note", self.read(self.skill_path("SKILL.md")))

    def test_user_scope_skill(self):
        lmbin = os.path.join(ROOT, "bin", "leanmesh")
        r = subprocess.run([sys.executable, lmbin, "init", "--user"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.home, ".claude", "skills", "leanmesh", "SKILL.md")))
