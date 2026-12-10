#!/bin/sh
set -eu

script_dir=$(CDPATH='' cd -P -- "$(dirname -- "$0")" && pwd)

is_py311_plus() {
    "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1
}

py_bin=""
if [ -n "${PYTHON_BIN:-}" ] && is_py311_plus "$PYTHON_BIN"; then
    py_bin="$PYTHON_BIN"
fi

if [ -z "$py_bin" ]; then
    for candidate in python3.14 python3.13 python3.12 python3.11 python3; do
        if command -v "$candidate" >/dev/null 2>&1; then
            resolved=$(command -v "$candidate")
            if is_py311_plus "$resolved"; then
                py_bin="$resolved"
                break
            fi
        fi
    done
fi

if [ -z "$py_bin" ] && command -v uv >/dev/null 2>&1; then
    uv_py=$(uv python find ">=3.11" 2>/dev/null || true)
    if [ -n "$uv_py" ] && is_py311_plus "$uv_py"; then
        py_bin="$uv_py"
    fi
fi

if [ -z "$py_bin" ]; then
    echo "[Codex Orbit] Python 3.11+ not found. Install Python 3.11+, run 'uv python install 3.12', or set PYTHON_BIN." >&2
    exit 1
fi

echo "[Codex Orbit] Using Python: $py_bin"
exec "$py_bin" "$script_dir/setup_plugin.py" "$@"
