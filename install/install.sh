#!/bin/sh
# LeanMesh installer for macOS and Linux.
#
#   sh install/install.sh [--user] [--no-init] [--uninstall] [--dry-run] [--yes]
#
# Environment:
#   LEANMESH_HOME      where the repository lives when cloned   (default: $HOME/.leanmesh)
#   LEANMESH_BIN_DIR   where the `leanmesh` link is created     (default: $HOME/.local/bin)
#   LEANMESH_REPO_URL  repository to clone                      (default below)
#
# When run from inside a checkout, that checkout is used and nothing is cloned.
# Unless --no-init, `leanmesh init --project` runs in the directory you started from
# (`--user` runs `init --user` instead).
set -eu

LEANMESH_REPO_URL="${LEANMESH_REPO_URL:-https://github.com/codingintheusa0402/leanmesh.git}"
home_dir="${LEANMESH_HOME:-$HOME/.leanmesh}"
bin_dir="${LEANMESH_BIN_DIR:-$HOME/.local/bin}"
start_dir="$(pwd)"

scope="--project"; do_init=1; do_uninstall=0; dry=0; yes=0
for arg in "$@"; do
  case "$arg" in
    --user) scope="--user" ;;
    --no-init) do_init=0 ;;
    --uninstall) do_uninstall=1 ;;
    --dry-run) dry=1 ;;
    --yes|-y) yes=1 ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    *) echo "install.sh: unknown option: $arg" >&2; exit 2 ;;
  esac
done

say() { printf '%s\n' "$*"; }
die() { printf 'install.sh: %s\n' "$*" >&2; exit 1; }
run() {
  if [ "$dry" -eq 1 ]; then say "would run: $*"; else "$@"; fi
}

# --- locate the source tree: the checkout this script lives in, else the managed clone
script_dir="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"
if [ -f "$script_dir/../bin/leanmesh" ]; then
  src="$(CDPATH='' cd -- "$script_dir/.." && pwd)"
  in_checkout=1
else
  src="$home_dir"
  in_checkout=0
fi
link="$bin_dir/leanmesh"

# --- uninstall
if [ "$do_uninstall" -eq 1 ]; then
  have_manifest=0
  if [ "$scope" = "--user" ] || [ -f "$start_dir/.leanmesh/install-manifest.json" ]; then have_manifest=1; fi
  if [ -f "$src/bin/leanmesh" ] && [ "$have_manifest" -eq 1 ]; then
    say "reversing init (${scope#--} scope) from the install manifest"
    if [ "$dry" -eq 1 ]; then say "would run: leanmesh uninstall $scope"; else
      ( cd "$start_dir" && python3 "$src/bin/leanmesh" uninstall "$scope" ) || say "note: uninstall reported a problem"
    fi
  else
    say "no install manifest found in $start_dir; skipping uninstall of project files"
  fi
  if [ -L "$link" ]; then
    run rm -f "$link"
    say "removed link $link"
  else
    say "no link at $link"
  fi
  if [ "$in_checkout" -eq 0 ] && [ -d "$src/.git" ]; then
    say "the clone at $src was left in place; delete it yourself if you no longer need it"
  fi
  exit 0
fi

# --- prerequisites
command -v python3 >/dev/null 2>&1 || die "python3 is required (3.9 or newer)"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' || die "python3 3.9 or newer is required"
command -v git >/dev/null 2>&1 || die "git is required"

if [ "$yes" -eq 0 ] && [ -t 0 ] && [ "$dry" -eq 0 ]; then
  printf 'Install LeanMesh (source: %s, link: %s)? [y/N] ' "$src" "$link"
  read -r reply || reply=""
  case "$reply" in y|Y|yes|YES) ;; *) say "aborted"; exit 1 ;; esac
fi

# --- get the source
if [ "$in_checkout" -eq 1 ]; then
  say "using checkout at $src"
elif [ -d "$src/.git" ]; then
  say "updating $src"
  run git -C "$src" pull --ff-only
else
  say "cloning $LEANMESH_REPO_URL into $src"
  run git clone --depth 1 "$LEANMESH_REPO_URL" "$src"
fi

# --- link the command
if [ "$dry" -eq 0 ] && [ ! -f "$src/bin/leanmesh" ]; then die "bin/leanmesh not found in $src"; fi
run mkdir -p "$bin_dir"
run chmod +x "$src/bin/leanmesh"
run ln -sf "$src/bin/leanmesh" "$link"
say "linked $link -> $src/bin/leanmesh"
case ":${PATH:-}:" in
  *":$bin_dir:"*) ;;
  *) say "warning: $bin_dir is not on your PATH; add this to your shell profile:"
     say "  export PATH=\"$bin_dir:\$PATH\"" ;;
esac

# --- init
if [ "$do_init" -eq 1 ]; then
  say "running: leanmesh init $scope (in $start_dir)"
  if [ "$dry" -eq 1 ]; then say "would run: leanmesh init $scope"; else
    ( cd "$start_dir" && python3 "$src/bin/leanmesh" init "$scope" )
  fi
else
  say "skipped init (--no-init)"
fi
say "done. Try: leanmesh --version"
