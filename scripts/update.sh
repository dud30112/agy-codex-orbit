#!/bin/sh
set -eu

script_dir=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)
repo_root=$(CDPATH='' cd -P -- "$script_dir/.." && pwd)

cd "$repo_root"
echo "[Codex Orbit] Pulling latest changes from origin..."
git pull --ff-only

exec sh "$script_dir/install.sh" "$@"
