#!/usr/bin/env bash
# source setup.sh — build 2HDMC+SusHi, sync Python env, activate .venv.
set -euo pipefail

HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$HERE"

for tool in uv g++ gfortran make gsl-config; do
    command -v "$tool" >/dev/null || { echo "missing: $tool" >&2; return 1 2>/dev/null || exit 1; }
done

# uv's default cache lives in $HOME, which on some shared filesystems (NERSC
# GPFS) cannot be locked -- uv then fails with "Could not acquire lock ...
# os error 524". Keep the cache next to the code unless told otherwise.
export UV_CACHE_DIR="${UV_CACHE_DIR:-$HERE/.uv-cache}"

# Python env
uv sync --quiet

# 2HDMC: the library plus the two front-ends scans/ invokes (CalcPhys,
# CalcFlavorful). "make all" would additionally build 8 programs nothing uses.
make -s scans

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
    echo "[setup] ready — .venv, 2HDMC (CalcPhys, CalcFlavorful)$([[ -f "$SUSHI_DIR/bin/sushi" ]] && echo ', SusHi')"
fi
