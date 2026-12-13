#!/bin/sh
# Arm "default": no project configuration at all. The work dir keeps only the task fixture.
# usage: setup.sh <workdir>
[ -d "$1" ] || { echo "usage: setup.sh <workdir>" >&2; exit 2; }
exit 0
