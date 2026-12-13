#!/bin/sh
# Arm "ruflo": DRAFT, NOT EXECUTED. It downloads and runs third-party code, so it refuses to run without an explicit opt-in.
# usage: BENCH_ALLOW_INSTALL=1 RUFLO_VERSION=<pinned> setup.sh <workdir>
set -e
[ -d "$1" ] || { echo "usage: setup.sh <workdir>" >&2; exit 2; }
[ "$BENCH_ALLOW_INSTALL" = "1" ] || { echo "refusing: third-party install needs BENCH_ALLOW_INSTALL=1" >&2; exit 4; }
cd "$1"
npx --yes "ruflo@${RUFLO_VERSION:-3.87.0}" init
