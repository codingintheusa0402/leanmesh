#!/usr/bin/env python3
"""Scrub machine-specific strings from captured run streams before they are published.

Replaces the local account name and home path in tool output and drops opaque thinking signatures.
Usage: python3 sanitize_raw.py [raw_dir]   (default: ../raw next to this script). Idempotent.
"""
import getpass, json, os, re, sys


def scrub_text(s, user, home):
    s = s.replace(home, "~")
    return re.sub(r"\b%s\b" % re.escape(user), "user", s)


def walk(o, user, home):
    if isinstance(o, dict):
        return {k: ("" if k == "signature" and isinstance(v, str) else walk(v, user, home)) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(v, user, home) for v in o]
    if isinstance(o, str):
        return scrub_text(o, user, home)
    return o


def main():
    raw = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "raw")
    user, home = getpass.getuser(), os.path.expanduser("~")
    changed = 0
    for root, _, files in os.walk(raw):
        for name in files:
            if not name.endswith((".jsonl", ".json", ".txt")):
                continue
            path = os.path.join(root, name)
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            if name.endswith(".jsonl"):
                out = []
                for line in text.splitlines():
                    try:
                        out.append(json.dumps(walk(json.loads(line), user, home), ensure_ascii=False, separators=(",", ":")))
                    except ValueError:
                        out.append(scrub_text(line, user, home))
                new = "\n".join(out) + ("\n" if out else "")
            else:
                new = scrub_text(text, user, home)
            if new != text:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(new)
                changed += 1
    print("sanitized files:", changed)


if __name__ == "__main__":
    main()
