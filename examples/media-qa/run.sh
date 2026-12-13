#!/bin/sh
# Media QA example: one clean clip must PASS, one clip with a silent gap must FAIL.
# Offline; needs ffmpeg and ffprobe (skips with exit 0 when they are missing). `--live` has no effect here.
set -u
here="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
lm="$here/../../bin/leanmesh"

if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  echo "SKIP media-qa: ffmpeg/ffprobe not found (install ffmpeg to run this example)"
  exit 0
fi

work="$(mktemp -d "${TMPDIR:-/tmp}/lm-media-qa.XXXXXX")" || exit 1
trap 'rm -rf "$work"' EXIT

mk() { # mk <out> <audio filter>
  ffmpeg -v error -y -f lavfi -i "testsrc2=d=6:s=160x120:r=10" -f lavfi -i "sine=f=1000:d=6" \
    -af "$2" -c:v mpeg4 -c:a aac "$1"
}
mk "$work/good.mp4" "volume=7dB" || { echo "could not build the good clip"; exit 1; }
mk "$work/bad.mp4" "volume='if(between(t,2,4),0,1)':eval=frame,volume=7dB" || { echo "could not build the bad clip"; exit 1; }

echo "== good clip (expect PASS)"
python3 "$lm" gate media "$work/good.mp4"; good=$?
echo "== clip with a 2 s silent gap (expect FAIL on dead_air)"
python3 "$lm" gate media "$work/bad.mp4"; bad=$?

if [ "$good" -eq 0 ] && [ "$bad" -eq 1 ]; then
  echo "OK: good clip passed, defective clip failed"
  exit 0
fi
echo "UNEXPECTED: good=$good bad=$bad"
exit 1
