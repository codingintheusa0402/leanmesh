#!/usr/bin/env python3
"""Context before and after a refresh, as animated bars (standard library only, Python 3.9+).

Reads refresh_events.csv next to this file and prints, per bucket of ctx_before, the median ctx_before
counting down (or up) to the median ctx_after. `--no-animate` prints the final table at once; the same
happens when stdout is not a terminal.
"""
import csv
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKETS = [  # (label, low inclusive, high exclusive)
    ("over 300K", 300000, float("inf")),
    ("200K-300K", 200000, 300000),
    ("100K-200K", 100000, 200000),
    ("under 100K", 0, 100000),
]
WIDTH = 30
SCALE = 420000.0
DURATION = 1.2
GREEN, RED, DIM, RESET = "\033[32m", "\033[31m", "\033[2m", "\033[0m"


def load():
    with open(os.path.join(HERE, "refresh_events.csv"), newline="") as f:
        return [(int(r["ctx_before"]), int(r["ctx_after"])) for r in csv.DictReader(f)]


def summarize(rows):
    out = []
    for label, lo, hi in BUCKETS:
        sel = [r for r in rows if lo <= r[0] < hi]
        if sel:
            b = round(statistics.median(r[0] for r in sel))
            a = round(statistics.median(r[1] for r in sel))
            out.append((label, len(sel), b, a))
    return out


def bar(value):
    return "█" * max(1, round(value / SCALE * WIDTH))


def line(label, n, value, color, pct=None):
    s = "%-10s %3d  %s%-*s%s %8s" % (label, n, color, WIDTH, bar(value), RESET if color else "", format(round(value), ","))
    return s + ("  %+.0f%%" % pct if pct is not None else "")


def main(argv):
    animate = "--no-animate" not in argv and sys.stdout.isatty()
    rows = load()
    stats = summarize(rows)
    print("Context before and after a refresh: medians of %d real refreshes" % len(rows))
    print("Private source setup, not LeanMesh. Context size, not cost.")
    if not animate:
        for label, n, b, a in stats:
            print("%s  -> %s" % (line(label, n, b, ""), "%s %8s  %+.0f%%" % (bar(a).ljust(WIDTH), format(a, ","), (a / b - 1) * 100)))
        return 0
    for _ in stats:
        print()
    steps = 24
    for step in range(steps + 1):
        t = step / steps
        t = 1 - (1 - t) ** 2
        sys.stdout.write("\033[%dA" % len(stats))
        for label, n, b, a in stats:
            v = b + (a - b) * t
            color = GREEN if a <= b else RED
            pct = (a / b - 1) * 100 if step == steps else None
            sys.stdout.write("\r\033[K" + line(label, n, v, color, pct) + "\n")
        sys.stdout.flush()
        time.sleep(DURATION / steps)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
