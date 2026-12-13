#!/bin/sh
# Arm "context-mode": DRAFT, NOT EXECUTED. It installs third-party code, so it refuses to run without an explicit opt-in.
# usage: BENCH_ALLOW_INSTALL=1 setup.sh <workdir>
set -e
[ -d "$1" ] || { echo "usage: setup.sh <workdir>" >&2; exit 2; }
[ "$BENCH_ALLOW_INSTALL" = "1" ] || { echo "refusing: third-party install needs BENCH_ALLOW_INSTALL=1" >&2; exit 4; }
cd "$1"
# Documented steps (see ARM.md). Scope project so that --setting-sources project loads the plugin.
claude plugin marketplace add mksglu/context-mode
claude plugin install context-mode@context-mode --scope project
