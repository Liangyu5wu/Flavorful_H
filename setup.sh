#!/usr/bin/env bash
# source setup.sh — build 2HDMC+SusHi, sync Python env, activate .venv.
set -euo pipefail

HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$HERE"

for tool in uv g++ gfortran make gsl-config; do
    command -v "$tool" >/dev/null || { echo "missing: $tool" >&2; return 1 2>/dev/null || exit 1; }
done

# Python env
[[ -d .venv ]] || uv venv .venv
uv sync --quiet

# 2HDMC
make -s lib

# SusHi (only if LHAPDF is built)
LHAPDF_PREFIX="$HERE/deps/lhapdf"
SUSHI_DIR="$HERE/SusHi-1.7.0"
if [[ -f "$LHAPDF_PREFIX/lib/libLHAPDF.so" && -d "$SUSHI_DIR" ]]; then
    [[ -f "$SUSHI_DIR/bin/sushi" ]] || {
        export PATH="$LHAPDF_PREFIX/bin:$PATH"
        make -s -C "$SUSHI_DIR" predef=2HDMC
    }
fi

# Activate when sourced
if (return 0 2>/dev/null); then
    source "$HERE/.venv/bin/activate"
    export PATH="$LHAPDF_PREFIX/bin:$SUSHI_DIR/bin:$PATH"
    export LD_LIBRARY_PATH="$LHAPDF_PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    export LHAPDF_DATA_PATH="$LHAPDF_PREFIX/share/LHAPDF"
    echo "[setup] ready — .venv, 2HDMC, SusHi"
fi
