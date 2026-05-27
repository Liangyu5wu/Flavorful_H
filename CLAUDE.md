# 2HDM Cross Section & BR Scans

## First-time Setup

```bash
# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create environment and install dependencies
uv sync

# Build 2HDMC, link SusHi, activate environment
source setup.sh
```

Prerequisites: `g++`, `gfortran`, `make`, `gsl-config` must be available.
LHAPDF and SusHi-1.7.0 must be pre-built under `deps/` and `SusHi-1.7.0/`.

## Structure

```
scans/
  common/                thdm.py (CalcPhys/SusHi wrappers), plotting.py
  degenerate/            Heavy degenerate benchmark (mH=mA=mH+), matches data/degenerate/
  lmch/                  Low-mass charged Higgs (mH+=mA, mH=max(mA,130)), matches data/LMCH/
  degenerate_flavorful/  Flavorful 2HDM (per-generation Yukawa), reproducing PRD 94 115032

data/
  degenerate/            ATLAS ROOT ntuples (4 types, 166k pts, BR+xsec+widths)
  LMCH/                  ATLAS CSVs (type1 & leptonspecific, H+ BRs only)

output/<scan>/
  csv/                   Computed results (one CSV per type)
  plots/summary/         BR vs mA figures (2×2 four-type comparison per tanβ)
  plots/validate/        Relative-difference heatmaps vs ATLAS reference

src/                     2HDMC C++ source (CalcPhys.cpp, CalcFlavorful.cpp)
lib/                     2HDMC compiled library
deps/                    LHAPDF (compiled locally)
SusHi-1.7.0/            SusHi binary (linked to 2HDMC + LHAPDF)
```

## Usage

Each scan directory: `run.py` → `plot.py` → `compare.py`.

```bash
# Degenerate heavy Higgs (mA=100-1000 GeV)
python scans/degenerate/run.py all             # BR scan (seconds)
python scans/degenerate/run_xsec.py all        # xsec via SusHi (minutes, skips existing)
python scans/degenerate/plot.py                # summary plots (skips existing, --force to redo)
python scans/degenerate/compare.py all --xsec  # validate BR + xsec vs ATLAS ntuple

# Low-mass charged Higgs (mA=60-200 GeV)
python scans/lmch/run.py all
python scans/lmch/plot.py
python scans/lmch/compare.py type1             # validate vs ATLAS CSV

# Flavorful 2HDM (BR vs tanβ at fixed mH=500 GeV)
python scans/degenerate_flavorful/run.py
python scans/degenerate_flavorful/plot.py

# Single-type mode (no need for other types' CSVs)
python scans/degenerate/plot.py --model type2 --tb 5 50
```

## Key APIs

- `common.thdm.calc_point_full(mh, mH, mA, mHp, sba, l6, l7, m12_2, tb, yukawa_type)` → all BRs
- `common.thdm.calc_point_flavorful(..., rho_up, rho_down, rho_lepton, rho_up_off, ...)` → flavorful BRs
- `common.thdm.calc_xsec(..., sqrt_s)` → ggF + bbH cross sections [pb]
- `common.plotting.CHANNEL_COLORS` — global color dict for consistent channel styling
- `common.plotting.plot_br_lines(x, curves, ...)` — multi-curve BR vs mass
