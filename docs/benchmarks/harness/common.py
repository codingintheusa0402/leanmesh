"""Shared helpers for the benchmark harness (standard library only)."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS_DIR = os.path.join(HERE, "tasks")
ARMS_DIR = os.path.join(HERE, "arms")
TOKEN_KEYS = ("input", "output", "cache_creation", "cache_read")


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def dump_json(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True)
        fh.write("\n")


def usage_dict(u):
    """Normalise a usage object from a stream event into the four components."""
    u = u or {}
    return {
        "input": int(u.get("input_tokens") or 0),
        "output": int(u.get("output_tokens") or 0),
        "cache_creation": int(u.get("cache_creation_input_tokens") or 0),
        "cache_read": int(u.get("cache_read_input_tokens") or 0),
    }


def total_tokens(u):
    return sum(u[k] for k in TOKEN_KEYS)


def new_tokens(u):
    return u["input"] + u["output"] + u["cache_creation"]


def list_tasks():
    return sorted(d for d in os.listdir(TASKS_DIR) if os.path.isdir(os.path.join(TASKS_DIR, d)))


def resolve_task(name):
    """Accept 't1' or the full folder name."""
    for d in list_tasks():
        if d == name or d.split("-")[0] == name:
            return d
    raise SystemExit("unknown task: %s" % name)


def load_task(task_id):
    return load_json(os.path.join(TASKS_DIR, task_id, "task.json"))


def sanitize(text):
    """Replace the machine's home path with ~ in captured text."""
    home = os.path.expanduser("~")
    if home and home != "/":
        text = text.replace(home, "~")
    return text


def extract_json_object(text):
    """Return the first top-level JSON object found in text (or None)."""
    if not text:
        return None
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    cands = [fence.group(1)] if fence else []
    start = text.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(text)):
            ch = text[i]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    cands.append(text[start:i + 1])
                    break
        start = text.find("{", start + 1)
    for c in cands:
        try:
            return json.loads(c)
        except ValueError:
            continue
    return None
