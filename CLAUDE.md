# 2HDM Cross Section & BR Scans

## First-time Setup

```bash
# Install uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Sync .venv, build 2HDMC (lib + CalcPhys + CalcFlavorful), link SusHi, activate
source setup.sh
```

`setup.sh` is idempotent — re-run it after pulling. It runs `uv sync` itself, so
there is no separate install step. Prerequisites: `g++`, `gfortran`, `make`,
`gsl-config`.

Instead of activating, you can prefix any command with `uv run`:
`uv run python scans/degenerate/run.py all`.

**Not in the repo** (all gitignored — obtain or build separately):

| Path | How to get it | Needed for |
|---|---|---|
| `lib/`, `CalcPhys`, `CalcFlavorful` | `make scans` (or `source setup.sh`) | everything |
| `deps/lhapdf/`, `SusHi-1.7.0/` | `./setup_deps.sh` (one-off, ~1 min) | `run_xsec.py` only |
| `data/degenerate/`, `data/LMCH/` | ATLAS reference files, copy in by hand | `compare.py` only |

`make scans` builds just the two front-ends the pipeline calls; `make all`
additionally builds 8 programs nothing here uses.

`setup_deps.sh` builds LHAPDF 6 into `deps/lhapdf` and SusHi 1.7.0 against this
2HDMC. Neither is a module on Perlmutter. Two things it handles that are easy to
get wrong by hand:

- SusHi is 2019-vintage Fortran and gcc >= 10 rejects its deliberate
  `COMPLEX(8)`/`REAL(8)` argument punning, so it needs
  `F77FLAGS = -fallow-argument-mismatch -std=legacy` in `compilerissues`.
- The MMHT2014 PDF grids (75 MB) are symlinked from
  `/cvmfs/sft.cern.ch/lcg/external/lhapdfsets/current` when cvmfs is mounted,
  and downloaded otherwise.

SusHi's PDF names in `SUSHI_TEMPLATE` keep the LHAPDF5-style `.LHgrid` suffix.
That is fine: LHAPDF 6's LHAGlue layer strips it, and both spellings return
identical PDF values.

On shared filesystems where `$HOME` cannot be locked (e.g. NERSC), uv fails with
`Could not acquire lock ... os error 524`. `setup.sh` avoids this by defaulting
`UV_CACHE_DIR` to `./.uv-cache`; export your own value to override.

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

src/                     2HDMC C++ source (CalcPhys.cpp, CalcFlavorful.cpp,
                         TheoryChecks.h)
lib/                     2HDMC compiled library
deps/                    LHAPDF (compiled locally)
SusHi-1.7.0/            SusHi binary (linked to 2HDMC + LHAPDF)

setup.sh                 .venv + 2HDMC + activate (source it)
setup_deps.sh            LHAPDF + SusHi, one-off
Makefile                 2HDMC; `make scans` is the target the pipeline needs
pyproject.toml           deps; .python-version pins the interpreter for uv
README, Doxyfile         upstream 2HDMC's own files
MGME/                    upstream 2HDMC's MadGraph model, unused here
```

`scans/degenerate_flavorful/NOTES.md` carries that scan's physics status: what
the ρ texture implements, how it differs from the paper, and the open
systematics. Read it before quoting a flavorful number.

Every CSV carries `stability`, `unitarity`, `perturbativity` (1 = passed) from
the THDMCHECK block that `CalcPhys`/`CalcFlavorful` append to the LesHouches
file. Nothing filters on them — check them before drawing conclusions. In the
flavorful scan tanβ = 1, 45, 50 fail. (For the degenerate benchmark they agree
with the ntuple's own `S`/`U`/`P` branches on 138/138 matched points.)

## Validation status

`compare.py` against the ATLAS reference, max |ours − ATLAS| / ATLAS:

| | matched | agreement |
|---|---|---|
| degenerate BR + all 5 total widths (4 types, 22 columns) | 138 / 228 | ≤ 4.9e-06 |
| degenerate xsec (ggF + bbH for h, H, A) | 56 / 56 | **0.0e+00** (two panels 2.9e-09) |
| degenerate theory checks vs the ntuple's `S`/`U`/`P` | 138 / 138 | exact |
| lmch BR (type1, leptonspecific) | 78 / 174 | ≤ 4.6e-06 |
| **non-aligned** H→hh, WW, ZZ, A→Zh, H+→Wh | 150 pts, \|cba\| ≤ 0.99 | ≤ 1.1e-05 |

The unmatched points are purely grid misalignment, not disagreement: `TB_SELECT`
is fully covered, but `MA_GRID` samples mA the reference does not have —
degenerate 140/160/180 (below the reference's 200) and the 25-GeV steps between
its points; lmch our 5-GeV steps and everything above 168 GeV, where the
reference stops because t → H+ b closes. Align `MA_GRID` to the reference grid
if you want full coverage.

The last row is a separate check, not something `compare.py` runs. In exact
alignment those five channels vanish identically, so the benchmark cannot test
them — and they are exactly what the flavorful scan leans on (H → hh alone is up
to 50% of the width there). They were validated against 150 non-aligned ntuple
points instead. Reproducing such a point needs `sba` recomputed as
`sqrt(1 - cba**2)` in double precision; the ntuple's own stored `sba` is rounded
enough to cost two orders of magnitude (1.5e-03 instead of 1.1e-05).

**cos(β−α) < 0 is not reachable.** Every `calc_point*` takes `sin(β−α)` only,
and 2HDMC reconstructs the positive root, so asking for the negative branch
silently returns the positive-branch answer — wrong by O(10) in the h/H sector
(A and H+ are insensitive). All three scans use `sba = 1` or cos(β−α) = +0.05,
so none is affected. Changing that needs an interface change, not a new input.

The flavorful CSV also carries `br_H_sum`, `br_A_sum`, `br_C_sum`, `br_h_sum`:
the total of every channel recorded for that particle. These must come out at 1;
a smaller value means a decay mode is open that the wrapper does not name.

## Usage

Each scan directory: `run.py` → `plot.py` → `compare.py`. `degenerate_flavorful`
has no `compare.py` (the reference is a published figure — see its `NOTES.md`),
and only `degenerate` has `run_xsec.py`.

```bash
# Degenerate heavy Higgs (mA=140-1000 GeV; the mA<125 grid points are
# rejected because the benchmark sets mH=mA, hence the 12 "failed")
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
python scans/degenerate_flavorful/plot.py   # one figure each for H, A, H+

# Single-type mode (no need for other types' CSVs)
python scans/degenerate/plot.py --model type2 --tb 5 50
```

## Key APIs

- `common.thdm.calc_point(mh, mH, mA, mHp, sba, l6, l7, m12_2, tb, yukawa_type)` → H+ BRs only (used by `lmch`)
- `common.thdm.calc_point_full(...)` → same signature, all BRs for h, H, A, H+, top
- `common.thdm.calc_point_flavorful(..., rho_up, rho_down, rho_lepton, rho_up_off, ...)` → flavorful BRs, every fermionic final state
- `common.thdm.calc_xsec(..., sqrt_s)` → ggF + bbH cross sections [pb], each with
  its VEGAS error (`_mcerr`) and, for ggF only, the muR variation SusHi computes
  in the same run (`_murdn`/`_murup`, signed absolute pb over
  muR in [0.5, 2] x SCALES(1) x m_X). Typical size: ggF is -9%/+8% at 200 GeV
  falling to -3%/+1% at 1 TeV, larger for A than H; MC error is <0.05%
  everywhere. **This is not the LHCHWG 7-point envelope** — no muF variation,
  and nothing at all for bbH, which SusHi does not provide. Those need one
  SusHi run per scale pair.
- ggF and bbH are SusHi's entire scope. The reference ntuple's other 18
  production modes (VBF, WH, ZH, ttH, tH, tWH, bbH 4FS) need a different tool.
  Note also that `xsec_*_bb` here is **pure 5FS**: it matches the ntuple's
  `xsec_*_bb_5FS` exactly but sits 3.6% from its nominal `xsec_*_bb`, which is
  the Santander-matched 4FS/5FS combination.
- `common.thdm.MT_POLE` — the top pole mass 2HDMC uses internally (172.5); all BRs
  and decay thresholds refer to it. SusHi's own SMINPUTS value (173.3, in
  `SUSHI_TEMPLATE`) drives the production loops, so cross sections and BRs are
  **not** on a common m_t. Do not "fix" this: with these values the cross
  sections reproduce the ATLAS ntuple to 0.0e+00, i.e. the asymmetry is ATLAS's
  own convention and changing either number would break that agreement.
- `common.thdm.NEUTRAL_FF_CHANNELS` / `CHARGED_FF_CHANNELS` — channel name →
  LHA final states to sum. Add a decay mode here, not in a per-scan list.
- `common.plotting.CHANNEL_COLORS` — global color dict for consistent channel styling
- `common.plotting.set_style()` — shared rcParams

`plot_br_lines`, `plot_heatmap` and `plot_comparison` in `common.plotting` are
available but currently unused; each scan's `plot.py` draws its own axes.

All three `calc_point*` return `None` when 2HDMC rejects the point or the run
times out, and raise `TwoHDMCError` when the binary is missing.
