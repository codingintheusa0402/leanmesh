#!/usr/bin/env python3
"""leanmesh init | uninstall: install the preset into a project or into ~/.claude, and take it out again.

  leanmesh init [--project | --user] [--dir DIR] [--with-tmux-guard] [--with-statusline] [--no-rules] [--no-agents]
                [--no-skill]
                [--dry-run]
  leanmesh uninstall [--project | --user] [--dir DIR] [--dry-run]

init (idempotent) writes:
  - the token-diet rules block into CLAUDE.md between leanmesh:start / leanmesh:end markers (other text untouched)
  - the worker agents into .claude/agents/ (an existing file with the same name is never overwritten)
  - the skill folder skills/leanmesh/ into .claude/skills/leanmesh/ (same no-overwrite rule)
  - with --with-tmux-guard / --with-statusline: a PreToolUse Bash hook / a statusLine, merged into .claude/settings.json
    without dropping any existing key (the original file is backed up first)
  - the LeanMesh config from the example when it is missing
and records each of these in an install manifest. uninstall reverses exactly what the manifest lists, nothing else.
"""
import argparse
import json
import os
import shlex
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "lib"))
import lm_common as lm  # noqa: E402

START, END = "<!-- leanmesh:start -->", "<!-- leanmesh:end -->"


class Target:
    def __init__(self, scope, base):
        home = os.path.expanduser("~")
        if scope == "user":
            self.base = os.path.join(home, ".claude")
            self.claude_md = os.path.join(self.base, "CLAUDE.md")
            self.claude_dir = self.base
            self.config = lm.user_config_path()
            self.meta = os.path.join(home, ".local", "state", "leanmesh")
        else:
            self.base = os.path.abspath(base or os.getcwd())
            self.claude_md = os.path.join(self.base, "CLAUDE.md")
            self.claude_dir = os.path.join(self.base, ".claude")
            self.config = os.path.join(self.base, ".leanmesh", "config.json")
            self.meta = os.path.join(self.base, ".leanmesh")
        self.manifest = os.path.join(self.meta, "install-manifest.json")
        self.backup = os.path.join(self.meta, "backup")


class Installer:
    def __init__(self, target, dry):
        self.t, self.dry, self.log = target, dry, []
        self.m = lm._read_json(target.manifest, None) or {"version": lm.VERSION, "items": [], "created_dirs": []}

    def item(self, kind, path):
        return next((i for i in self.m["items"] if i["kind"] == kind and i["path"] == path), None)

    def mkdirs(self, d):
        missing = []
        while d and not os.path.isdir(d):
            missing.append(d)
            d = os.path.dirname(d)
        for x in reversed(missing):
            if x not in self.m["created_dirs"]:
                self.m["created_dirs"].append(x)
            if not self.dry:
                os.mkdir(x)

    def write(self, path, data):
        self.mkdirs(os.path.dirname(path))
        if not self.dry:
            with open(path, "w" if isinstance(data, str) else "wb") as f:
                f.write(data)

    # -- rules block
    def rules(self):
        with open(os.path.join(ROOT, "token", "rules", "TOKEN_DIET.md")) as f:
            block = START + "\n" + f.read().strip() + "\n" + END
        p = self.t.claude_md
        old = open(p).read() if os.path.isfile(p) else None
        it = self.item("rules", p)
        if old is None:
            new = block + "\n"
            it = it or {"kind": "rules", "path": p, "created": True, "sep": "", "previous": None}
        elif START in old and END in old:
            i, j = old.index(START), old.index(END) + len(END)
            if it is None:
                it = {"kind": "rules", "path": p, "created": False, "sep": None, "previous": old[i:j]}
            new = old[:i] + block + old[j:]
        else:
            sep = "" if old == "" else ("\n" if old.endswith("\n") else "\n\n")
            new = old + sep + block + "\n"
            it = it or {"kind": "rules", "path": p, "created": False, "sep": sep, "previous": None}
        if it not in self.m["items"]:
            self.m["items"].append(it)
        if new != old:
            self.write(p, new)
            self.log.append("rules block -> " + p)

    # -- agents
    def agents(self):
        src = os.path.join(ROOT, "roles", "agents")
        for name in sorted(os.listdir(src)):
            if not name.endswith(".md"):
                continue
            with open(os.path.join(src, name)) as f:
                text = f.read()
            dst = os.path.join(self.t.claude_dir, "agents", name)
            it = self.item("file", dst)
            if os.path.exists(dst) and not it:
                self.log.append("skipped %s (a file of that name exists and is not ours)" % dst)
                continue
            self.write(dst, text)
            if it:
                it["text_sha"] = _sha(text)
            else:
                self.m["items"].append({"kind": "file", "path": dst, "text_sha": _sha(text)})
            self.log.append("agent -> " + dst)

    # -- skill folder
    def skill(self):
        src = os.path.join(ROOT, "skills", "leanmesh")
        for d, _, files in sorted(os.walk(src)):
            for name in sorted(files):
                full = os.path.join(d, name)
                with open(full) as f:
                    text = f.read()
                dst = os.path.join(self.t.claude_dir, "skills", "leanmesh", os.path.relpath(full, src))
                it = self.item("file", dst)
                if os.path.exists(dst) and not it:
                    self.log.append("skipped %s (a file of that name exists and is not ours)" % dst)
                    continue
                self.write(dst, text)
                if it:
                    it["text_sha"] = _sha(text)
                else:
                    self.m["items"].append({"kind": "file", "path": dst, "text_sha": _sha(text)})
                self.log.append("skill -> " + dst)

    # -- settings.json
    def settings(self, guard, statusline):
        p = os.path.join(self.t.claude_dir, "settings.json")
        it = self.item("settings", p)
        exists = os.path.isfile(p)
        if exists:
            try:
                with open(p) as f:
                    data = json.load(f)
            except ValueError:
                self.log.append("skipped settings: %s is not valid JSON" % p)
                return
        else:
            data = {}
        if it is None:
            it = {"kind": "settings", "path": p, "created": not exists, "backup": None, "hook": None,
                  "statusline": None, "previous_statusline": None}
            if exists:
                it["backup"] = os.path.join(self.t.backup, "settings.json")
                self.mkdirs(self.t.backup)
                if not self.dry:
                    shutil.copy2(p, it["backup"])
            self.m["items"].append(it)
        py = shlex.quote(sys.executable or "python3")
        if guard:
            entry = {"matcher": "Bash", "hooks": [{"type": "command", "command": "%s %s --hook" % (
                py, shlex.quote(os.path.join(ROOT, "guards", "tmux_kill_guard.py")))}]}
            lst = data.setdefault("hooks", {}).setdefault("PreToolUse", [])
            if entry not in lst:
                lst.append(entry)
            it["hook"] = entry
        if statusline:
            value = {"type": "command", "command": "%s %s" % (py, shlex.quote(os.path.join(ROOT, "token", "statusline.py")))}
            if it["statusline"] is None and "statusLine" in data and data["statusLine"] != value:
                it["previous_statusline"] = data["statusLine"]
                self.log.append("note: replaced the existing statusLine (restored on uninstall)")
            data["statusLine"] = value
            it["statusline"] = value
        text = json.dumps(data, indent=2) + "\n"
        self.write(p, text)
        it["written_sha"] = _sha(text)
        self.log.append("settings -> " + p)

    def config(self):
        p = self.t.config
        if os.path.exists(p):
            return
        with open(os.path.join(ROOT, "leanmesh.example.json")) as f:
            text = f.read()
        self.write(p, text)
        self.m["items"].append({"kind": "file", "path": p, "text_sha": _sha(text)})
        self.log.append("config -> " + p)

    def save(self):
        self.mkdirs(self.t.meta)
        if not self.dry:
            lm.save_json(self.t.manifest, self.m)


def _sha(text):
    import hashlib
    return hashlib.sha256(text.encode()).hexdigest()


def _read(p):
    with open(p) as f:
        return f.read()


def uninstall(t, dry):
    m = lm._read_json(t.manifest, None)
    if not m:
        print("nothing to uninstall: no manifest at " + t.manifest)
        return 0
    log = []
    for it in reversed(m["items"]):
        p = it["path"]
        if not os.path.exists(p):
            continue
        if it["kind"] == "rules":
            text = _read(p)
            if START not in text or END not in text:
                log.append("left %s: rules markers not found" % p)
                continue
            i, j = text.index(START), text.index(END) + len(END)
            if it.get("previous") is not None:
                new = text[:i] + it["previous"] + text[j:]
            else:
                if text[j:j + 1] == "\n":
                    j += 1
                sep = it.get("sep") or ""
                if sep and text[i - len(sep):i] == sep:
                    i -= len(sep)
                new = text[:i] + text[j:]
            if it.get("created") and not new.strip():
                log.append("delete " + p)
                if not dry:
                    os.remove(p)
            else:
                log.append("rules block removed from " + p)
                if not dry:
                    with open(p, "w") as f:
                        f.write(new)
        elif it["kind"] == "file":
            if _sha(_read(p)) == it["text_sha"]:
                log.append("delete " + p)
                if not dry:
                    os.remove(p)
            else:
                log.append("left %s: changed since install" % p)
        elif it["kind"] == "settings":
            text = _read(p)
            if _sha(text) == it.get("written_sha"):
                if it["created"]:
                    log.append("delete " + p)
                    if not dry:
                        os.remove(p)
                else:
                    log.append("restore " + p)
                    if not dry:
                        shutil.copy2(it["backup"], p)
                continue
            data = json.loads(text)        # edited since install: take out only our entries
            lst = (data.get("hooks") or {}).get("PreToolUse")
            if it.get("hook") and isinstance(lst, list) and it["hook"] in lst:
                lst.remove(it["hook"])
                if not lst:
                    del data["hooks"]["PreToolUse"]
                if not data["hooks"]:
                    del data["hooks"]
            if it.get("statusline") and data.get("statusLine") == it["statusline"]:
                if it.get("previous_statusline") is not None:
                    data["statusLine"] = it["previous_statusline"]
                else:
                    del data["statusLine"]
            log.append("removed LeanMesh entries from %s (file was edited since install)" % p)
            if not dry:
                with open(p, "w") as f:
                    f.write(json.dumps(data, indent=2) + "\n")
    if not dry:
        for it in m["items"]:
            if it.get("backup") and os.path.exists(it["backup"]):
                os.remove(it["backup"])
        os.remove(t.manifest)
        for d in sorted(m.get("created_dirs", []), key=len, reverse=True):
            try:
                os.rmdir(d)
            except OSError:
                pass
    print("\n".join(("(dry run) " if dry else "") + x for x in log) or "nothing changed")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="leanmesh init", description="install / uninstall the LeanMesh preset")
    ap.add_argument("action", choices=("init", "uninstall"))
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--project", action="store_true", help="install into the current directory (default)")
    g.add_argument("--user", action="store_true", help="install into ~/.claude")
    ap.add_argument("--dir", help="project directory (default: current directory)")
    ap.add_argument("--with-tmux-guard", action="store_true")
    ap.add_argument("--with-statusline", action="store_true")
    ap.add_argument("--no-rules", action="store_true")
    ap.add_argument("--no-agents", action="store_true")
    ap.add_argument("--no-skill", action="store_true", help="do not install the leanmesh skill folder")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    t = Target("user" if a.user else "project", a.dir)
    if a.action == "uninstall":
        if not a.user and not a.dry_run:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mesh"))
            import auto
            if auto.turn_off(os.path.abspath(a.dir or os.getcwd())):
                print("auto refresh hook removed")
        return uninstall(t, a.dry_run)
    ins = Installer(t, a.dry_run)
    if not a.no_rules:
        ins.rules()
    if not a.no_agents:
        ins.agents()
    if not a.no_skill:
        ins.skill()
    if a.with_tmux_guard or a.with_statusline:
        ins.settings(a.with_tmux_guard, a.with_statusline)
    ins.config()
    ins.save()
    print("\n".join(("(dry run) " if a.dry_run else "") + x for x in ins.log) or "already installed")
    print(("(dry run) " if a.dry_run else "") + "manifest: " + t.manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
