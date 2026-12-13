#!/bin/sh
# DRAFT, NOT EXECUTED. Removes the plugin and its local state.
[ "$BENCH_ALLOW_INSTALL" = "1" ] || { echo "refusing: needs BENCH_ALLOW_INSTALL=1" >&2; exit 4; }
claude plugin uninstall context-mode@context-mode --scope project || true
claude plugin marketplace remove context-mode || true
echo "also delete the plugin state folder named context-mode in the home directory if you want a clean machine" >&2
