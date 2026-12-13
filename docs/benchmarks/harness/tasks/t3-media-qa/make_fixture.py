#!/usr/bin/env python3
"""Generate the t3 clip with ffmpeg (seeded defect positions); needs ffmpeg and ffprobe on PATH."""
import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--truth", required=True)
    ap.add_argument("--seed", type=int, default=303)
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("t3-media-qa needs ffmpeg on PATH (for example: brew install ffmpeg, or apt install ffmpeg). Install it and retry.")
    rnd = random.Random(a.seed)
    sil_start = round(rnd.uniform(4.0, 10.0), 1)
    sil_len = 2.5
    blk_start = round(rnd.uniform(16.0, 26.0), 1)
    blk_len = 1.2
    os.makedirs(a.workdir, exist_ok=True)
    os.makedirs(a.truth, exist_ok=True)
    out = os.path.join(a.workdir, "clip.mp4")
    sil = "between(t,%s,%s)" % (sil_start, round(sil_start + sil_len, 1))
    blk = "between(t,%s,%s)" % (blk_start, round(blk_start + blk_len, 1))
    fc = ("[0:v]drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='%s'[v];"
          "[1:a][2:a]amix=inputs=2:normalize=0,volume=0:enable='%s'[a]" % (blk, sil))
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=25:duration=30",
           "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=30,volume=0.84",
           "-f", "lavfi", "-i", "anoisesrc=amplitude=0.0005:sample_rate=48000:duration=30:seed=%d" % a.seed,
           "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "ultrafast", "-crf", "32", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
           "-t", "30", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact", out]
    subprocess.run(cmd, check=True)
    # measure the loudness actually present in the file (ground truth)
    p = subprocess.run(["ffmpeg", "-nostats", "-i", out, "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[0-9.]+) LUFS", p.stderr)
    lufs = float(m[-1]) if m else None
    with open(os.path.join(a.truth, "truth.json"), "w", encoding="utf-8") as fh:
        json.dump({"defects": [{"type": "silence", "start": sil_start, "end": round(sil_start + sil_len, 1)},
                               {"type": "black_video", "start": blk_start, "end": round(blk_start + blk_len, 1)}],
                   "loudness_lufs": lufs, "duration": 30}, fh, indent=2)


if __name__ == "__main__":
    main()
