#!/bin/sh
# Arm "leanmesh": install the preset at project scope inside the work dir.
# usage: setup.sh <workdir>
set -e
[ -d "$1" ] || { echo "usage: setup.sh <workdir>" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../../../.." && pwd)
BIN=${LEANMESH_BIN:-$REPO/bin/leanmesh}
if [ ! -x "$BIN" ]; then
  echo "leanmesh CLI not found at $BIN (set LEANMESH_BIN to override)" >&2
  exit 3
fi
cd "$1"
"$BIN" init --project
