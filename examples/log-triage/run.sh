#!/bin/sh
# Log triage example: one capped role call succeeds, a deliberately oversized one is stopped by the cap (exit 3).
# Offline by default (stub claude). `--live` uses the real claude CLI; that makes real, small calls.
set -u
here="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
lm="$here/../../bin/leanmesh"
live=0
[ "${1:-}" = "--live" ] && live=1

work="$(mktemp -d "${TMPDIR:-/tmp}/lm-log-triage.XXXXXX")" || exit 1
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/.leanmesh/cards"
cd "$work" || exit 1

# a small generated log
i=0
while [ "$i" -lt 60 ]; do
  case $((i % 20)) in
    7) echo "2026-01-01T10:00:$((i % 60)) ERROR worker-$((i % 3)) timeout talking to cache" ;;
    13) echo "2026-01-01T10:00:$((i % 60)) WARN worker-1 retry 2 of 3" ;;
    *) echo "2026-01-01T10:00:$((i % 60)) INFO worker-$((i % 3)) request handled" ;;
  esac
  i=$((i + 1))
done > app.log

cat > .leanmesh/cards/summarizer.md <<'CARD'
# Role: summarizer
In: one log file. Out: a short markdown summary of errors and warnings, grouped by cause.
Fail: if the log is unreadable, write one line saying so. Write only the output file.
CARD

if [ "$live" -eq 1 ]; then
  unset LEANMESH_CLAUDE_BIN
  cap2=1
else
  LEANMESH_CLAUDE_BIN="$here/../_stub/claude"; export LEANMESH_CLAUDE_BIN
  cap2=1000
fi

write_cap() { printf '{"roles": {"summarizer": {"cap_tokens": %s}}}\n' "$1" > .leanmesh/config.json; }

echo "== call 1: capped summarizer on app.log (expect exit 0)"
write_cap 100000
LEANMESH_STUB_FIXTURE="$here/fixtures/ok.jsonl" LEANMESH_STUB_WRITE="out/summary.md" \
  LEANMESH_STUB_WRITE_TEXT="3 errors (cache timeout), 3 warnings (retry)" \
  python3 "$lm" run-role summarizer --in app.log --out out/summary.md
rc1=$?
echo "exit=$rc1"

echo "== call 2: deliberately oversized call against a $cap2-token cap (expect exit 3)"
write_cap "$cap2"
LEANMESH_STUB_FIXTURE="$here/fixtures/oversize.jsonl" LEANMESH_STUB_DELAY_MS=150 \
  python3 "$lm" run-role summarizer --in app.log --out out/summary2.md
rc2=$?
echo "exit=$rc2"

if [ "$rc1" -eq 0 ] && [ "$rc2" -eq 3 ]; then
  echo "OK: first call finished, second was stopped by the cap"
  exit 0
fi
echo "UNEXPECTED: call1=$rc1 call2=$rc2"
exit 1
