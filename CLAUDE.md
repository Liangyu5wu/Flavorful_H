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
`uv run python -m scans reproduce`.

**Not in the repo** (all gitignored — obtain or build separately):

| Path | How to get it | Needed for |
|---|---|---|
| `lib/`, `CalcPhys`, `CalcFlavorful` | `make scans` (or `source setup.sh`) | everything |
| `deps/lhapdf/`, `SusHi-1.7.0/` | `./setup_deps.sh` (one-off, ~1 min) | the `xsec` job only |
| `data/degenerate/`, `data/LMCH/` | ATLAS reference files, copy in by hand | `validate` only |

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

## The pipeline

Every scan runs through the same code; a scan is only a config file.

```
scans/<scan>/config.py          grid  x  benchmark(model, **grid point) -> Point
        |
common/pipeline.py  compute(kind, Point)      kind = "br" (2HDMC) or "xsec" (SusHi)
        |              -> common/thdm.py -> CalcPhys | CalcFlavorful | SusHi
        v
output/<scan>/csv/<job>_<model>.csv           INPUT_COLUMNS + BR_COLUMNS | XSEC_COLUMNS
        |
        +-> plot      output/<scan>/plots/summary/br_<particle>_vs_<x>[_<per><v>].png
        +-> validate  internal checks; vs reference; plots/validate/validate_<job>_<model>.png
```

```bash
python -m scans list                          # scans, models, jobs, grid sizes
python -m scans run degenerate [--model type2] [--job br|xsec]
python -m scans plot degenerate [--model type2]
python -m scans validate degenerate [--nonaligned 150]
python -m scans reproduce                     # run -> plot -> validate, every scan (~2.5 min)
```

`all` works wherever a scan name does. `run` always recomputes and overwrites.
Costs: 2HDMC 0.06 s/point, SusHi 11 s/point (3 runs: h, H, A), 32 workers; the
xsec job is ~90 s of the ~2.5 min `reproduce`.

**To add a calculation**: write `scans/<new>/config.py` defining `SCAN = Scan(...)`
(name, models, `benchmark`, `jobs`, `figures`, optional `reference`), plus an
empty `__init__.py`. The CLI discovers it; nothing else changes.

### What is fixed, and where

| Where | What |
|---|---|
| `common/constants.py` | `MH_SM = 125`, `LAMBDA6 = LAMBDA7 = 0`, `MT_POLE = 172.5`, `SQRT_S = 13600`, Yukawa type numbers, `m12_2_benchmark(mH, tanb) = mH² sβcβ` |
| `common/thdm.py: SUSHI_TEMPLATE` | SusHi: NNLO ggH/bbH, m_t = 173.3, MMHT2014, scales, VEGAS |
| `common/thdm.py` channel tables | which decay modes get a column (`NEUTRAL_FF_CHANNELS`, `CHARGED_FF_CHANNELS`, `*_BOSONIC`) |
| `scans/<scan>/config.py` | grid, mass relations, cos(β−α), Yukawa type or ρ texture, figures, reference |

### Scans

| scan | benchmark | jobs | reference |
|---|---|---|---|
| `degenerate` | mH = mA = mH+, cβα = 0, 4 Z2 types | `br` mA[40]×tanβ[6], `xsec` mA[8]×tanβ[7] | ATLAS ntuple |
| `lmch` | mH+ = mA, mH = max(mA, 130), cβα = 0, 4 Z2 types | `br` mA[29]×tanβ[6] | ATLAS CSV (type1, LS) |
| `degenerate_flavorful` | mH = mA = mH+ = 500, cβα = 0.05, ρ texture | `br` tanβ[33] | none (paper figure) |

`degenerate` rejects mA = 100, 120 (12 points per model): mH = mA < mh is not
allowed.

## Structure

```
scans/
  __main__.py            CLI: list / run / plot / validate / reproduce
  common/
    constants.py         physics fixed across every scan
    thdm.py              CalcPhys / CalcFlavorful / SusHi wrappers, channel tables, columns
    pipeline.py          Point, compute(), Scan/Job, run(), load()
    plotting.py          Figure + draw(): BR vs a scan variable, 1 or 2x2 panels
    validate.py          Reference, match(), compare_columns(), heatmap(), recompute
  degenerate/config.py
  lmch/config.py
  degenerate_flavorful/config.py, NOTES.md

data/
  degenerate/            ATLAS ROOT ntuples (4 types, 166k pts, BR+xsec+widths)
  LMCH/                  ATLAS CSVs (type1 & leptonspecific, H+ BRs + widths)

output/<scan>/csv, plots/summary, plots/validate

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

## CSV layout

Every BR CSV, Z2 or flavourful, has the same columns: the inputs
(`mh, mH, mA, mHp, cba, tanb, m12_2`), the five total widths, every channel for
H, A, H+ (`C`) and h, a `br_<X>_sum` per particle, `br_t_bC`, and the theory
checks. Flavour-violating channels are simply 0 in a Z2 model.

`br_<X>_sum` must come out at 1; `validate` reports the worst deviation (all
scans: ≤ 2e-9). A smaller value means a decay mode is open that the channel
tables do not name — this is how the decays into lighter scalars (H → AA,
H+H−, ZA, W∓H±; A → ZH; H+ → WH, WA) were found missing: in lmch,
h → AA, H+H− carry 98% of the h width at mA = 60.

`stability`, `unitarity`, `perturbativity` (1 = passed) come from the THDMCHECK
block `CalcPhys`/`CalcFlavorful` append. Nothing filters on them; `validate`
lists the failing points and the plots shade them. Flavorful: tanβ = 1, 45, 50
fail; degenerate and lmch: none.

## Validation status

`python -m scans validate all`, max |ours − ATLAS| / ATLAS:

| | matched | agreement |
|---|---|---|
| degenerate BR + all 5 total widths (22 columns, 4 types) | 138 / 228 | ≤ 4.9e-06 |
| degenerate xsec (ggF + bbH for h, H, A) | 56 / 56 | **0.0e+00** (two panels 2.9e-09) |
| degenerate theory checks vs the ntuple's `S`/`U`/`P` | 138 / 138 | exact |
| degenerate **non-aligned**, recomputed at ntuple points (27 columns incl. H→hh, WW, ZZ, A→Zh, H+→Wh) | 150 / type, 0 < cβα ≤ 0.99 | ≤ 4.9e-06, checks 150/150 |
| lmch H+ BRs + GammaA, GammaH, GammaCh (type1, LS) | 78 / 174 | ≤ 4.6e-06 |

Unmatched points are grid misalignment, not disagreement: `MA_GRID` samples mA
the reference does not have (degenerate 140/160/180 and 25-GeV steps; lmch
5-GeV steps and everything above 168 GeV). Align the grid to get full coverage.

The non-aligned row matters because in exact alignment H → hh, WW, ZZ, A → Zh,
H+ → Wh vanish identically, so the grid cannot test them — and they are what
the flavorful scan leans on (H → hh alone is up to 50% of the width there).
`validate --nonaligned N` runs the scan's own `benchmark()` at N random
reference points with cβα > 0 (seed 0); `sba` is recomputed from `cba` in
double precision, since the ntuple's stored `sba` is rounded enough to cost two
orders of magnitude.

**lmch uses m12² = mH² sβcβ, not mA².** ATLAS's benchmark sets M = mH; with mA
(as this repo did before) GammaH was off by up to 1.8e5 for mA < 130, because
H → AA, H+H− and h → AA depend on m12². The H+ and A sectors are blind to m12²
in alignment, which is why the old H+-only comparison never saw it.

**cos(β−α) < 0 is not reachable.** 2HDMC takes sin(β−α) and reconstructs the
positive root, so the negative branch silently returns the positive-branch
answer — wrong by O(10) in the h/H sector. `Point` takes `cba` and raises on a
negative value. Reaching it needs an interface change in the C++ front-ends.

## Key APIs

- `common.pipeline.Point(mh, mH, mA, mHp, cba, tanb, m12_2, yukawa=None | rho=None)` — one
  parameter point; exactly one of `yukawa` (1–4) and `rho` (6-tuple texture).
- `common.pipeline.compute(kind, point)` — `"br"` or `"xsec"`; returns inputs +
  outputs, or `None` if 2HDMC rejects the point / the run times out.
- `common.thdm.calc_point_full(...)`, `calc_point_flavorful(...)` — the raw
  2HDMC calls behind `compute("br")`; both return exactly `BR_COLUMNS`.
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
  the Santander-matched 4FS/5FS combination. SusHi knows only Z2 types, so
  there is no xsec for a ρ texture.
- `common.constants.MT_POLE` — the top pole mass 2HDMC uses internally (172.5); all BRs
  and decay thresholds refer to it. SusHi's own SMINPUTS value (173.3, in
  `SUSHI_TEMPLATE`) drives the production loops, so cross sections and BRs are
  **not** on a common m_t. Do not "fix" this: with these values the cross
  sections reproduce the ATLAS ntuple to 0.0e+00, i.e. the asymmetry is ATLAS's
  own convention and changing either number would break that agreement.
- `common.thdm.NEUTRAL_FF_CHANNELS` / `CHARGED_FF_CHANNELS` / `*_BOSONIC` —
  channel name → LHA final states to sum. Add a decay mode here; it reaches
  every CSV automatically.
- `common.plotting.Figure(particle, channels, x="mA", per="tanb", logy=False)` —
  colours and labels are derived from the column names (`CHANNEL_COLORS`).
- `common.validate.Reference(files, load, panels, recompute=None)` — `load`
  must return the reference in our column names.
