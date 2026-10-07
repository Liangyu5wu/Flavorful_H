"""Flavorful 2HDM (Altmannshofer et al., PRD 94 115032): BR vs tanβ at fixed mH.

No reference table: the comparison is against the paper's Fig. 3 by eye.
See NOTES.md for what the rho texture implements and its open systematics.
"""

import math

from ..common.constants import MH_SM, m12_2_benchmark
from ..common.pipeline import Job, Point, Scan
from ..common.plotting import Figure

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


MH = 500.0
CBA = 0.05


def benchmark(model, tanb):
    return Point(mh=MH_SM, mH=MH, mA=MH, mHp=MH, cba=CBA, tanb=tanb,
                 m12_2=m12_2_benchmark(MH, tanb), rho=flavorful_rho(tanb))


TB_GRID = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 7, 8, 9, 10,
           10.5, 11, 11.3, 11.5, 11.7, 12, 12.5, 13, 14, 15,
           17, 20, 25, 30, 35, 40, 45, 50]

_NEUTRAL = ("tt", "tc", "cc", "bb", "ss", "uu", "dd", "tautau", "bs", "taumu",
            "mumu", "ee")

SCAN = Scan(
    name="degenerate_flavorful",
    title=rf"Flavorful 2HDM ($m_{{H,A,H^\pm}}={MH:.0f}$ GeV, $\cos(\beta-\alpha)={CBA}$)",
    models=("flavorful",),
    benchmark=benchmark,
    jobs={"br": Job("br", {"tanb": TB_GRID})},
    figures=(
        # hh takes 10-40% of the width in this benchmark (see NOTES.md);
        # leaving it off the plot hid where the width actually goes.
        Figure("H", tuple(f"br_H_{c}" for c in (*_NEUTRAL, "WW", "ZZ", "hh", "gg")),
               x="tanb", per=None, logy=True),
        Figure("A", tuple(f"br_A_{c}" for c in (*_NEUTRAL, "Zh", "gg")),
               x="tanb", per=None, logy=True),
        # rho_s ~ kappa_s tanb lifts H+ -> t sbar to O(10%), and H+ -> mu nu
        # overtakes H+ -> tau nu: the most distinctive sector of the model.
        Figure("C", tuple(f"br_C_{c}" for c in ("tb", "ts", "td", "cs", "cb", "cd",
                                                "taunu", "munu", "enu", "Wh")),
               x="tanb", per=None, logy=True),
    ),
)
