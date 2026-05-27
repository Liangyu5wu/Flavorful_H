"""Configuration for flavorful 2HDM scan (Altmannshofer et al. model)."""
import math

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

CSV_COLUMNS = [
    "tanb",
    "GammaH", "GammaA", "GammaCh",
    "br_H_tt", "br_H_tc", "br_H_cc", "br_H_bb", "br_H_ss",
    "br_H_uu", "br_H_dd", "br_H_ee",
    "br_H_tautau", "br_H_taumu", "br_H_mumu",
    "br_H_WW", "br_H_ZZ", "br_H_hh", "br_H_gammagamma",
    "br_A_tt", "br_A_tc", "br_A_cc", "br_A_bb", "br_A_ss",
    "br_A_uu", "br_A_dd", "br_A_ee",
    "br_A_tautau", "br_A_taumu", "br_A_mumu", "br_A_Zh", "br_A_gammagamma",
    "br_C_tb", "br_C_cs", "br_C_cb",
    "br_C_taunu", "br_C_munu", "br_C_Wh",
]
