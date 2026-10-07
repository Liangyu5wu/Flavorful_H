# Flavorful 2HDM Scan — Summary

Reference: Altmannshofer et al., PRD 94 115032 (2016), Fig.3 (right).

## What we built

- `src/CalcFlavorful.cpp`: C++ wrapper calling 2HDMC's per-generation Yukawa API
  (`set_yukawas_up/down/lepton`) with 9 diagonal + 9 off-diagonal ρ parameters.
- `scans/common/thdm.py`: added `calc_point_flavorful()` Python wrapper. Reports
  every fermionic final state (including the flavour-violating ones) plus a
  `br_*_sum` column per particle, which must come out at 1 — if it does not, a
  channel is open that the wrapper does not name yet.
- `src/TheoryChecks.h`: appends a THDMCHECK block (stability / unitarity /
  perturbativity) to the LesHouches file, so a scan can tell valid points from
  inconsistent ones.
- `scans/degenerate_flavorful/config.py`: the ρ texture, grid and figures. It
  runs through the shared pipeline (`python -m scans reproduce
  degenerate_flavorful`); CSV columns are the same `BR_COLUMNS` every scan uses.

## Key physics implemented

Flavorful coupling pattern (diagonal):
- 3rd gen: `ρ_f = κ_f/tanβ − κ_2nd × tanβ` (Type-I-like, with O(m2nd/m3rd) correction)
- 1st/2nd gen: `ρ_f = κ_f × tanβ` (enhanced)

Off-diagonal (flavor-violating):
- `ρ_ct = κ_c × tanβ`, `ρ_sb = κ_s × tanβ`, `ρ_μτ = κ_μ × tanβ`

Where `κ_f = √2 × m_f / v` (2HDMC convention).

## Critical fix: ρ normalization

Initial attempt used `ρ = tanβ` (dimensionless modifier). Correct value is `ρ = κ_f × tanβ`
(2HDMC stores ρ in the same units as κ). Without this, total width was 25 TeV instead of ~1 GeV.

## Results achieved

At mH = 500 GeV, cos(β−α) = 0.05:
- H→tt dip at tanβ ≈ 11.7 (paper: ~11) ✓
- H→tc dominant for tanβ > 15, reaching 59% at tanβ=50 ✓
- BR(H→μμ) / BR(H→ττ) ~ O(1) (vs ~1/300 in standard 2HDM) ✓
- Qualitative agreement with paper Fig.3 ✓

Charged Higgs (now included; previously computed but never reported):
- H+→ts̄ peaks at 38% around tanβ ≈ 30 and overtakes H+→tb̄ for 17 ≲ tanβ ≲ 28,
  driven by ρ_s = κ_s tanβ. This is arguably the sharpest signature of the model
  and it was missing from the output entirely.
- BR(H+→μν) > BR(H+→τν) for tanβ ≳ 5, reaching 1.6%.
- H→bs̄ reaches 5·10⁻³ (A→bs̄ 5.8·10⁻³) from ρ_sb.

## Column meaning changed: br_C_taunu, br_C_munu

These now sum over neutrino generations. The neutrino flavour is not
observable, and a flavourful ρ_L splits H+ -> tau nu into three LesHouches
lines (`-lPDG[i], nPDG[j]`); the old columns kept only the generation-diagonal
one. Both roughly double — at tanβ=30, BR(H+->mu nu) goes from 7.9e-3 to
1.6e-2. The Z2 scans (`degenerate`, `lmch`) are unaffected: their ρ_L is
diagonal, so the extra terms are identically zero and those CSVs come out
bit-identical.

## Theory consistency

The THDMCHECK block written by CalcFlavorful gives, over TB_GRID:
- tanβ = 1, 45, 50 fail tree-level vacuum stability
- tanβ = 50 also fails perturbativity of the λ_i

So the large-tanβ end of the scan — including the tanβ=50 endpoint quoted above
— is not a theoretically consistent parameter point. The plots shade these
regions. Conclusions should be drawn from 1.5 ≲ tanβ ≲ 40.

## Remaining discrepancies with paper

| Source | Effect | How to fix |
|--------|--------|------------|
| H→hh not suppressed | 11% at tanβ=2, 41% at tanβ=5, 40% at tanβ=11.7, 2% at tanβ=25; paper assumes Hhh coupling = 0 | Set λ₇ or adjust scalar potential to kill Hhh vertex |
| WW/ZZ slightly too large | Related to hh: if hh is removed, WW/ZZ fraction changes | Same as above |
| Exact m' texture | Paper uses constrained Eqs.56-59; we use leading-order diagonal | Implement full texture with CKM-consistent off-diagonal entries |
| QCD corrections | Paper uses LO partial widths; 2HDMC may include NLO | Minor effect, not worth fixing |
| Running masses | Paper uses MS-bar at μ=500 GeV; 2HDMC internal scale unclear | Check 2HDMC documentation |
| bb dip position | Similar to tt: depends on exact m'_bb = O(ms) value | Tune ms input or m'_bb parameter |

## Next steps

0. Decide what to do about the tanβ ≥ 45 points that fail the theory checks
   (drop them from TB_GRID, or keep and always shade).
1. Suppress H→hh by tuning λ₇ or using a scalar potential that gives small Hhh coupling.
2. Implement full Yukawa texture (Eq.27,34) for down sector with CKM-consistent entries.
3. Add production cross sections (gg→H via modified top/charm loops in SusHi).
4. Discuss with theorists: confirm 2HDMC ρ convention matches paper's m' matrices exactly.
