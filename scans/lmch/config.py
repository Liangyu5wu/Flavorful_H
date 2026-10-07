"""Low-mass charged Higgs: mH+ = mA, mH = max(mA, 130), m12^2 = mH^2 sβcβ, alignment.

Reference: ATLAS CSVs (data/LMCH/, type1 and leptonspecific, H+ only).
"""

import numpy as np

from ..common.constants import MH_SM, MT_POLE, YUKAWA_LABELS, YUKAWA_TYPES, m12_2_benchmark
from ..common.pipeline import Job, Point, Scan
from ..common.plotting import Figure
from ..common.validate import Reference


def benchmark(model, mA, tanb):
    mH = max(mA, 130.0)
    return Point(mh=MH_SM, mH=mH, mA=mA, mHp=mA, cba=0.0, tanb=tanb,
                 m12_2=m12_2_benchmark(mH, tanb), yukawa=YUKAWA_TYPES[model])


TB_SELECT = [1, 2, 5, 10, 20, 50]
MA_GRID = list(range(60, 205, 5))

# The reference CSVs are headerless; this is their positional layout, in our
# column names.
_REF_COLUMNS = ["mA", "mH", "tanb", "GammaA", "GammaH", "GammaCh",
                "br_t_bC", "br_C_cs", "br_C_cb", "br_C_Wh", "br_C_taunu"]


def _load_csv(path):
    data = np.loadtxt(path, delimiter=",")
    return {col: data[:, i] for i, col in enumerate(_REF_COLUMNS)}


REFERENCE = Reference(
    files={m: f"LMCH/{m}_Charged_mAmHtbGAGHGHp_brtbc_brCcs_br_Ccb_brCWh_brCtaunu_v2.csv"
           for m in ("type1", "leptonspecific")},
    load=_load_csv,
    panels={"br": ("br_t_bC", "br_C_taunu", "br_C_cs", "br_C_cb")},
)


SCAN = Scan(
    name="lmch",
    title=r"Low-mass $H^\pm$: $m_{H^\pm}=m_A$, $m_H=\max(m_A,130)$",
    models=tuple(YUKAWA_TYPES),
    model_labels=YUKAWA_LABELS,
    benchmark=benchmark,
    jobs={"br": Job("br", {"mA": MA_GRID, "tanb": TB_SELECT})},
    figures=(
        Figure("C", ("br_C_taunu", "br_C_cs", "br_C_cb", "br_C_Wh", "br_t_bC"),
               vlines=(MT_POLE,)),
    ),
    reference=REFERENCE,
)
