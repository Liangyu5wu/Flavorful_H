"""Configuration for flavorful 2HDM scan (Altmannshofer et al. model)."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.thdm import (
    CHARGED_FF_CHANNELS, NEUTRAL_FF_CHANNELS, A_BOSONIC, H_BOSONIC, HP_BOSONIC,
)

V_EW = 246.0  # GeV

# MS-bar masses (approximate, at ~500 GeV scale)
M_U, M_C, M_T = 0.0012, 0.53, 173.0
M_D, M_S, M_B = 0.0027, 0.043, 2.75
M_E, M_MU, M_TAU = 0.000511, 0.1057, 1.777


def _kappa(mf):
    return math.sqrt(2) * mf / V_EW


def flavorful_rho(tb):
    """Altmannshofer et al.: full Yukawa texture including O(m2nd/m3rd) corrections.

    3rd gen: ρ = κ_3rd/tanβ - κ_2nd*tanβ (m'_33 ~ m_2nd correction)
    2nd gen: ρ = κ_2nd * tanβ
    1st gen: ρ = κ_1st * tanβ
    Off-diagonal 23: ρ_23 ~ κ_2nd * tanβ
    """
    # 3rd gen with m'_33 correction (Eq.23,30 of paper: m'_tt~O(mc), m'_bb~O(ms), m'_ττ~O(mμ))
    rho_t = _kappa(M_T) / tb - _kappa(M_C) * tb
    rho_b = _kappa(M_B) / tb - _kappa(M_S) * tb
    rho_tau = _kappa(M_TAU) / tb - _kappa(M_MU) * tb

    diag_up = (_kappa(M_U) * tb, _kappa(M_C) * tb, rho_t)
    diag_down = (_kappa(M_D) * tb, _kappa(M_S) * tb, rho_b)
    diag_lepton = (_kappa(M_E) * tb, _kappa(M_MU) * tb, rho_tau)
    # Off-diagonal: (12, 13, 23) = (uc, ut, ct) / (ds, db, sb) / (eμ, eτ, μτ)
    off_up = (0.0, 0.0, _kappa(M_C) * tb)       # ρ_ct ~ κ_c * tanβ
    off_down = (0.0, 0.0, _kappa(M_S) * tb)     # ρ_sb ~ κ_s * tanβ
    off_lepton = (0.0, 0.0, _kappa(M_MU) * tb)  # ρ_μτ ~ κ_μ * tanβ
    return diag_up, diag_down, diag_lepton, off_up, off_down, off_lepton


# Scan parameters
MH = 500.0
CBA = 0.05
SBA = math.sqrt(1 - CBA**2)

TB_GRID = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 7, 8, 9, 10,
           10.5, 11, 11.3, 11.5, 11.7, 12, 12.5, 13, 14, 15,
           17, 20, 25, 30, 35, 40, 45, 50]

def _br_columns():
    """All BR columns calc_point_flavorful() reports, in a stable order.

    Derived from the channel tables rather than listed by hand: a channel added
    to the wrapper must not silently fail to reach the CSV, which is how the
    flavour-violating modes (H -> bs, H+ -> mu nu_tau, ...) went missing.
    """
    columns = []
    for tag, bosonic in (("H", H_BOSONIC), ("A", A_BOSONIC),
                         ("C", HP_BOSONIC), ("h", H_BOSONIC)):
        fermionic = CHARGED_FF_CHANNELS if tag == "C" else NEUTRAL_FF_CHANNELS
        columns += [f"br_{tag}_{name}" for name in (*fermionic, *bosonic)]
        columns.append(f"br_{tag}_sum")
    return columns


CSV_COLUMNS = (
    ["tanb", "Gammah", "GammaH", "GammaA", "GammaCh", "GammaTop"]
    + _br_columns()
    + ["br_t_bC", "stability", "unitarity", "perturbativity"]
)
