#!/usr/bin/env bash
# Build the two external dependencies the cross-section path needs:
# LHAPDF 6 into deps/lhapdf, and SusHi 1.7.0 linked against this 2HDMC.
#
# Neither is in the repo (both are gitignored), and neither is available as a
# module on Perlmutter. Run this once; setup.sh alone is enough for the BR
# scans. Idempotent: an already-built dependency is left alone.
#
#   ./setup_deps.sh
set -euo pipefail

HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$HERE"

LHAPDF_VERSION=6.5.5
SUSHI_VERSION=1.7.0
LHAPDF_PREFIX="$HERE/deps/lhapdf"
SUSHI_DIR="$HERE/SusHi-$SUSHI_VERSION"
BUILD="$HERE/deps/build"
# PDF grids are large; cvmfs already carries them, so symlink when it is there.
CVMFS_SETS=/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current
PDF_SETS=(MMHT2014lo68cl MMHT2014nlo68cl MMHT2014nnlo68cl)

for tool in curl tar make g++ gfortran; do
    command -v "$tool" >/dev/null || { echo "missing: $tool" >&2; exit 1; }
done

mkdir -p "$BUILD"

# --- LHAPDF 6 -----------------------------------------------------------------
if [[ -f "$LHAPDF_PREFIX/lib/libLHAPDF.so" ]]; then
    echo "[deps] LHAPDF already built at $LHAPDF_PREFIX"
else
    echo "[deps] building LHAPDF $LHAPDF_VERSION"
    tarball="$BUILD/LHAPDF-$LHAPDF_VERSION.tar.gz"
    [[ -f "$tarball" ]] || curl -sfL \
        "https://lhapdf.hepforge.org/downloads/?f=LHAPDF-$LHAPDF_VERSION.tar.gz" \
        -o "$tarball"
    tar -xzf "$tarball" -C "$BUILD"
    (
        cd "$BUILD/LHAPDF-$LHAPDF_VERSION"
        # The Python bindings are not used and only add build failure modes.
        ./configure --prefix="$LHAPDF_PREFIX" --disable-python
        make -j"$(nproc)"
        make install
    )
fi

# --- PDF grids ----------------------------------------------------------------
mkdir -p "$LHAPDF_PREFIX/share/LHAPDF"
for set in "${PDF_SETS[@]}"; do
    target="$LHAPDF_PREFIX/share/LHAPDF/$set"
    [[ -e "$target" ]] && continue
    if [[ -d "$CVMFS_SETS/$set" ]]; then
        ln -sfn "$CVMFS_SETS/$set" "$target"
        echo "[deps] PDF set $set -> cvmfs"
    else
        echo "[deps] downloading PDF set $set"
        curl -sfL "http://lhapdfsets.web.cern.ch/lhapdfsets/current/$set.tar.gz" \
            | tar xz -C "$LHAPDF_PREFIX/share/LHAPDF"
    fi
done

# --- SusHi --------------------------------------------------------------------
if [[ -x "$SUSHI_DIR/bin/sushi" ]]; then
    echo "[deps] SusHi already built at $SUSHI_DIR"
else
    echo "[deps] building SusHi $SUSHI_VERSION"
    [[ -f "$HERE/lib/lib2HDMC.a" ]] || make -s -C "$HERE" lib
    tarball="$BUILD/SusHi-$SUSHI_VERSION.tar.gz"
    [[ -f "$tarball" ]] || curl -sfL \
        "https://sushi.hepforge.org/downloads/?f=SusHi-$SUSHI_VERSION.tar.gz" \
        -o "$tarball"
    [[ -d "$SUSHI_DIR" ]] || tar -xzf "$tarball" -C "$HERE"
    (
        cd "$SUSHI_DIR"
        ./configure
        # SusHi is 2019-vintage Fortran: gcc >= 10 rejects its deliberate
        # COMPLEX(8)/REAL(8) argument punning, which used to be a warning.
        sed -i 's|^F77FLAGS = .*|F77FLAGS = -fallow-argument-mismatch -std=legacy|' \
            compilerissues
        # Point it at this 2HDMC tree and our LHAPDF instead of the author's paths.
        sed -i "s|^2HDMCPATH = .*|2HDMCPATH = $HERE|" Makefile
        sed -i "s|^2HDMCVERSION = .*|2HDMCVERSION = $(sed -n 's/.*version = "\(.*\)".*/\1/p' "$HERE/src/THDM.cpp")|" Makefile
        sed -i "s|^LHAPATH = *$|LHAPATH = $LHAPDF_PREFIX/lib|" Makefile
        make predef=2HDMC
    )
fi

echo
echo "[deps] done:"
echo "       LHAPDF  $LHAPDF_PREFIX/lib/libLHAPDF.so"
echo "       SusHi   $SUSHI_DIR/bin/sushi"
echo "       Now run: source setup.sh"
