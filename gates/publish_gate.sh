#!/usr/bin/env bash
# Publish gate: scan a tree for forbidden words and secret-shaped strings before it goes public.
#
# usage: publish_gate.sh [--root DIR] [--words FILE] [--secrets-only] [--no-scanners]
#   --words FILE   extended-regex file (one pattern per line, '#' comments allowed), matched case-insensitively.
#                  Also read from $LEANMESH_PUBLISH_WORDS. Real word lists are never shipped with the project.
# Optional extra scanners (gitleaks, trufflehog) run when installed unless --no-scanners.
# Exit codes: 0 PASS, 1 FAIL, 2 could not run (no words file and not --secrets-only, bad root).
set -u

root="."; words="${LEANMESH_PUBLISH_WORDS:-}"; secrets_only=0; scanners=1
while [ $# -gt 0 ]; do
  case "$1" in
    --root) root="${2:-}"; shift 2 ;;
    --words) words="${2:-}"; shift 2 ;;
    --secrets-only) secrets_only=1; shift ;;
    --no-scanners) scanners=0; shift ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "could not run: unknown option $1" >&2; exit 2 ;;
  esac
done

[ -d "$root" ] || { echo "could not run: not a directory: $root" >&2; exit 2; }
if [ "$secrets_only" -eq 0 ]; then
  if [ -z "$words" ] || [ ! -r "$words" ]; then
    echo "could not run: no readable words file (use --words FILE, \$LEANMESH_PUBLISH_WORDS, or --secrets-only)" >&2
    exit 2
  fi
fi

tmp="$(mktemp -d "${TMPDIR:-/tmp}/lm-publish.XXXXXX")" || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$root" || exit 2

# file list: tracked + untracked-not-ignored when in a git work tree, else everything except .git
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git ls-files -co --exclude-standard -z >"$tmp/files"
else
  find . -type f -not -path './.git/*' -print0 >"$tmp/files"
fi

fail=0

if [ "$secrets_only" -eq 0 ]; then
  grep -v -E '^[[:space:]]*(#|$)' "$words" >"$tmp/words" || true
  if [ -s "$tmp/words" ]; then
    # file contents
    xargs -0 -r grep -I -i -n -E -f "$tmp/words" -- <"$tmp/files" >"$tmp/word_hits" 2>/dev/null
    # file names
    tr '\0' '\n' <"$tmp/files" | grep -i -E -f "$tmp/words" | sed 's/$/: (file name)/' >>"$tmp/word_hits"
    if [ -s "$tmp/word_hits" ]; then
      echo "FAIL forbidden words:"; sed 's/^/  /' "$tmp/word_hits" | head -50; fail=1
    fi
  fi
fi

cat >"$tmp/secrets" <<'EOF'
AKIA[0-9A-Z]{16}
gh[pousr]_[A-Za-z0-9]{30,}
xox[abprs]-[A-Za-z0-9-]{10,}
sk-ant-[A-Za-z0-9_-]{20,}
sk-[A-Za-z0-9]{32,}
AIza[0-9A-Za-z_-]{35}
-----BEGIN [A-Z ]*PRIVATE KEY-----
https://hooks\.slack\.com/services/[A-Za-z0-9/]+
https://chat\.googleapis\.com/v1/spaces/[^[:space:]]+key=
(api[_-]?key|secret|token|passwd|password)[[:space:]]*[:=][[:space:]]*["'][A-Za-z0-9/+_-]{20,}["']
EOF
xargs -0 -r grep -I -n -E -f "$tmp/secrets" -- <"$tmp/files" >"$tmp/secret_hits" 2>/dev/null
if [ -s "$tmp/secret_hits" ]; then
  echo "FAIL secret-shaped strings (values hidden):"
  cut -d: -f1,2 "$tmp/secret_hits" | sed 's/$/: matches a secret pattern/; s/^/  /' | head -50
  fail=1
fi

if [ "$scanners" -eq 1 ]; then
  if command -v gitleaks >/dev/null 2>&1; then
    gitleaks detect --no-git --source . --no-banner --redact >"$tmp/gl" 2>&1; rc=$?
    if [ "$rc" -eq 1 ]; then echo "FAIL gitleaks reported findings"; fail=1
    elif [ "$rc" -ne 0 ]; then echo "could not run: gitleaks error (exit $rc)" >&2; exit 2; fi
  fi
  if command -v trufflehog >/dev/null 2>&1; then
    trufflehog filesystem . --no-update --fail --json >"$tmp/th" 2>&1; rc=$?
    if [ "$rc" -eq 183 ]; then echo "FAIL trufflehog reported findings"; fail=1
    elif [ "$rc" -ne 0 ]; then echo "could not run: trufflehog error (exit $rc)" >&2; exit 2; fi
  fi
fi

if [ "$fail" -eq 0 ]; then echo "PASS publish gate"; exit 0; fi
echo "FAIL publish gate"; exit 1
