# Flavorful 2HDM Scan — Summary

Reference: Altmannshofer et al., PRD 94 115032 (2016), Fig.3 (right).

## What we built

- `src/CalcFlavorful.cpp`: C++ wrapper calling 2HDMC's per-generation Yukawa API
  (`set_yukawas_up/down/lepton`) with 9 diagonal + 9 off-diagonal ρ parameters.
- `scans/common/thdm.py`: added `calc_point_flavorful()` Python wrapper.
- `scans/degenerate_flavorful/`: config, run, plot scripts.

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
- H→tc dominant for tanβ > 15, reaching ~74% at tanβ=50 ✓
- BR(H→μμ) / BR(H→ττ) ~ O(1) (vs ~1/300 in standard 2HDM) ✓
- Qualitative agreement with paper Fig.3 ✓

## Remaining discrepancies with paper

| Source | Effect | How to fix |
|--------|--------|------------|
| H→hh not suppressed | Eats ~10-40% of total width; paper assumes Hhh coupling = 0 | Set λ₇ or adjust scalar potential to kill Hhh vertex |
| WW/ZZ slightly too large | Related to hh: if hh is removed, WW/ZZ fraction changes | Same as above |
| Exact m' texture | Paper uses constrained Eqs.56-59; we use leading-order diagonal | Implement full texture with CKM-consistent off-diagonal entries |
| QCD corrections | Paper uses LO partial widths; 2HDMC may include NLO | Minor effect, not worth fixing |
| Running masses | Paper uses MS-bar at μ=500 GeV; 2HDMC internal scale unclear | Check 2HDMC documentation |
| bb dip position | Similar to tt: depends on exact m'_bb = O(ms) value | Tune ms input or m'_bb parameter |

## Next steps

1. Suppress H→hh by tuning λ₇ or using a scalar potential that gives small Hhh coupling.
2. Implement full Yukawa texture (Eq.27,34) for down sector with CKM-consistent entries.
3. Add production cross sections (gg→H via modified top/charm loops in SusHi).
4. Discuss with theorists: confirm 2HDMC ρ convention matches paper's m' matrices exactly.
