#!/usr/bin/env python3
"""Media QA gate: checks one audio/video file with ffprobe and ffmpeg.

Checks: audio stream present, duration bounds, dead air (silencedetect),
black frames (blackdetect), integrated loudness and true peak (ebur128).
Exit codes: 0 PASS, 1 FAIL, 2 could not run (missing tool, unreadable file).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

ENV = dict(os.environ, LC_ALL="C", LANG="C")  # stable number formatting in tool output


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, env=ENV, errors="replace")


def num(text):
    """Parse a float from tool output; '-inf' and garbage become None / -inf."""
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
             "-of", "json", path])
    if r.returncode != 0:
        raise RuntimeError("ffprobe could not read the file: " + r.stderr.strip()[:200])
    try:
        data = json.loads(r.stdout or "{}")
    except ValueError:
        raise RuntimeError("ffprobe returned unparseable output")
    kinds = [s.get("codec_type") for s in data.get("streams", [])]
    dur = num((data.get("format") or {}).get("duration"))
    if not kinds or not dur or dur <= 0:
        raise RuntimeError("file has no streams or zero duration")
    return {"audio": "audio" in kinds, "video": "video" in kinds, "duration": dur}


def silences(path, db, min_s, dur, edge):
    r = run(["ffmpeg", "-nostats", "-i", path, "-vn", "-af",
             "silencedetect=n=%sdB:d=%s" % (db, min_s), "-f", "null", "-"])
    starts = [num(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", r.stderr)]
    ends = [num(x) for x in re.findall(r"silence_end:\s*(-?[\d.]+)", r.stderr)]
    found = []
    for i, s in enumerate(starts):
        if s is None:
            continue
        e = ends[i] if i < len(ends) and ends[i] is not None else dur
        if s <= edge or e >= dur - edge:   # leading/trailing silence is not "inside" the programme
            continue
        found.append((round(s, 2), round(e, 2)))
    return found


def blacks(path, min_s):
    r = run(["ffmpeg", "-nostats", "-i", path, "-an", "-vf",
             "blackdetect=d=%s:pix_th=0.10" % min_s, "-f", "null", "-"])
    return [(num(a), num(b)) for a, b in
            re.findall(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)", r.stderr)]


def loudness(path):
    r = run(["ffmpeg", "-nostats", "-i", path, "-vn", "-af", "ebur128=peak=true",
             "-f", "null", "-"])
    tail = r.stderr.rsplit("Summary:", 1)
    if len(tail) != 2:
        return None, None
    lufs = re.search(r"I:\s*(-?[\d.]+|-?inf)\s*LUFS", tail[1])
    peak = re.search(r"Peak:\s*(-?[\d.]+|-?inf)\s*dBFS", tail[1])
    f = lambda m: (num(m.group(1)) if m else None)
    return f(lufs), f(peak)


def check(name, ok, value, limit, detail=""):
    return {"name": name, "status": "pass" if ok else "fail", "value": value,
            "limit": limit, "detail": detail}


def skip(name, why):
    return {"name": name, "status": "skip", "value": None, "limit": None, "detail": why}


def evaluate(path, a):
    info = probe(path)
    res = []
    res.append(check("audio", info["audio"], info["audio"], "stream required"))
    d = info["duration"]
    ok = (a.min_duration is None or d >= a.min_duration) and (a.max_duration is None or d <= a.max_duration)
    res.append(check("duration", ok, round(d, 2), "%s..%s s" % (a.min_duration, a.max_duration)))
    if info["audio"]:
        gaps = silences(path, a.silence_db, a.silence_min, d, a.edge)
        res.append(check("dead_air", not gaps, gaps, "no gap >= %s s below %s dB" % (a.silence_min, a.silence_db)))
        lufs, peak = loudness(path)
        if lufs is None:
            raise RuntimeError("could not read loudness from ffmpeg output")
        low, high = a.lufs - a.lufs_tol, a.lufs + a.lufs_tol
        res.append(check("loudness", lufs != float("-inf") and low <= lufs <= high, lufs,
                         "%.1f..%.1f LUFS" % (low, high)))
        res.append(check("true_peak", peak is not None and peak <= a.peak, peak, "<= %s dBTP" % a.peak))
    else:
        for n in ("dead_air", "loudness", "true_peak"):
            res.append(skip(n, "no audio stream"))
    if info["video"]:
        bl = blacks(path, a.black_min)
        res.append(check("black", not bl, bl, "no black >= %s s" % a.black_min))
    else:
        res.append(skip("black", "no video stream"))
    return res


def main(argv=None):
    p = argparse.ArgumentParser(prog="leanmesh gate media", description=__doc__.split("\n")[0])
    p.add_argument("file")
    p.add_argument("--json", action="store_true")
    p.add_argument("--silence-db", type=float, default=-38.0)
    p.add_argument("--silence-min", type=float, default=1.5)
    p.add_argument("--edge", type=float, default=0.1, help="ignore silence this close to the start/end (s)")
    p.add_argument("--black-min", type=float, default=0.5)
    p.add_argument("--lufs", type=float, default=-14.0)
    p.add_argument("--lufs-tol", type=float, default=1.5)
    p.add_argument("--peak", type=float, default=-1.0)
    p.add_argument("--min-duration", type=float)
    p.add_argument("--max-duration", type=float)
    a = p.parse_args(argv)
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            print("could not run: %s not found" % tool, file=sys.stderr)
            return 2
    if not os.path.isfile(a.file) or os.path.getsize(a.file) == 0:
        print("could not run: missing or empty file: %s" % a.file, file=sys.stderr)
        return 2
    try:
        res = evaluate(a.file, a)
    except RuntimeError as e:
        print("could not run: %s" % e, file=sys.stderr)
        return 2
    failed = [c["name"] for c in res if c["status"] == "fail"]
    verdict = "FAIL" if failed else "PASS"
    if a.json:
        print(json.dumps({"file": a.file, "verdict": verdict, "failed": failed, "checks": res}, indent=2))
    else:
        for c in res:
            print("%-9s %-5s value=%s limit=%s %s" % (c["name"], c["status"].upper(), c["value"], c["limit"], c["detail"]))
        print("%s %s" % (verdict, a.file))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
