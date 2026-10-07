"""Physics settings fixed across every scan.

A scan's config.py chooses its grid and how the masses relate to each other;
everything here it does not get to choose. Change a value here and every scan
changes with it.
"""

import math

# Light CP-even Higgs, identified with the observed 125 GeV state.
MH_SM = 125.0

# Z2-violating quartics. All benchmarks are softly broken Z2 only.
LAMBDA6 = 0.0
LAMBDA7 = 0.0

# Top pole mass 2HDMC uses internally (SM.h:mt_p). Every branching ratio and
# decay threshold comes out of 2HDMC, so this -- not the SusHi SMINPUTS value,
# and not a round 173 -- is the mass those numbers correspond to. SusHi's own
# 173.3 (SUSHI_TEMPLATE in thdm.py) drives the production loops: the asymmetry
# is ATLAS's convention, and the cross sections reproduce their ntuple exactly
# with it. Do not "fix" either value.
MT_POLE = 172.5

# LHC Run 3 centre-of-mass energy for the cross sections [GeV].
SQRT_S = 13600.0

# 2HDMC's Yukawa type numbers for the Z2-symmetric models.
YUKAWA_TYPES = {"type1": 1, "type2": 2, "leptonspecific": 4, "flipped": 3}
YUKAWA_LABELS = {
    "type1": "Type I", "type2": "Type II",
    "leptonspecific": "Lepton-specific", "flipped": "Flipped",
}


def m12_2_benchmark(mH: float, tanb: float) -> float:
    """m12^2 = mH^2 sin(beta) cos(beta), i.e. M = mH: every benchmark here.

    Note mH, not mA. They coincide in the degenerate scans, but in lmch
    (mH = 130 > mA) ATLAS uses mH: with mA the h/H widths come out wrong by up
    to 1e5 (h -> AA, H -> H+H- depend on m12^2), while the H+ and A sectors --
    all the old validation looked at -- are blind to it in alignment.
    """
    beta = math.atan(tanb)
    return mH**2 * math.sin(beta) * math.cos(beta)
