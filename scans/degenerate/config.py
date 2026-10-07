"""Heavy degenerate benchmark: mH = mA = mH+, alignment, four Z2 Yukawa types.

Reference: ATLAS 2HDM ntuples (data/degenerate/, 13.6 TeV, 166k points).
"""

import numpy as np

from ..common.constants import MH_SM, MT_POLE, YUKAWA_LABELS, YUKAWA_TYPES, m12_2_benchmark
from ..common.pipeline import Job, Point, Scan
from ..common.plotting import Figure
from ..common.validate import Reference


def benchmark(model, mA, tanb, cba=0.0):
    # mH = mA, so m12^2 = mH^2 sβcβ = mA^2 sβcβ.
    return Point(mh=MH_SM, mH=mA, mA=mA, mHp=mA, cba=cba, tanb=tanb,
                 m12_2=m12_2_benchmark(mA, tanb), yukawa=YUKAWA_TYPES[model])


TB_SELECT = [1, 2, 5, 10, 20, 50]
# mA = 100 and 120 are always rejected by 2HDMC: the benchmark sets mH = mA,
# and mH >= mh = 125 is required. The scan therefore covers mA = 140-1000 and
# reports 12 rejected points per model.
MA_GRID = list(range(100, 400, 20)) + list(range(400, 1025, 25))
# SusHi is ~200x slower per point than 2HDMC, hence a coarser grid.
MA_GRID_XSEC = [200, 300, 400, 500, 600, 800, 1000, 1500]
TB_GRID_XSEC = [0.5, 1, 2, 5, 10, 20, 50]


# --- reference -----------------------------------------------------------------
# Ntuple branch -> our column. The bb cross sections must take the _5FS
# branch: the ntuple's plain xsec_*_bb is the Santander 4FS/5FS combination,
# which our pure-5FS SusHi number differs from by ~4% by construction.
_RENAME = {
    **{f"xsec_{x}_bb_5FS": f"xsec_{x}_bb" for x in ("h", "H", "A")},
    "S": "stability", "U": "unitarity", "P": "perturbativity",
}


def _load_ntuple(path):
    import uproot
    tree = uproot.open(path)["thdm"]
    raw = {k: tree[k].array(library="np") for k in tree.keys()}
    # The ntuple carries no mH/mHp/mh: they are fixed by this benchmark.
    raw["mH"] = raw["mHp"] = raw["mA"]
    raw["mh"] = np.full_like(raw["mA"], MH_SM, dtype=float)
    # Drops the ntuple's own xsec_*_bb (the 4FS/5FS combination) so that the
    # name now holds the _5FS branch.
    data = {k: v for k, v in raw.items() if k not in _RENAME.values()}
    data.update({ours: raw[theirs] for theirs, ours in _RENAME.items()})
    return data


REFERENCE = Reference(
    files={m: f"degenerate/ntuple_2hdm_{m}_v250_13p6TeV.root" for m in YUKAWA_TYPES},
    load=_load_ntuple,
    panels={
        "br": ("br_H_tautau", "br_H_bb", "br_A_tautau", "br_A_bb"),
        "xsec": ("xsec_H_gg", "xsec_H_bb", "xsec_A_gg", "xsec_A_bb",
                 "xsec_h_gg", "xsec_h_bb"),
    },
    # Away from alignment H -> hh, WW, ZZ, A -> Zh and H+ -> Wh are nonzero,
    # which the aligned grid cannot test. Only cba > 0 is reachable (Point).
    recompute=lambda ref: (ref["cba"] > 0) & (ref["cba"] <= 0.99),
)


SCAN = Scan(
    name="degenerate",
    title=r"Degenerate $m_H=m_A=m_{H^\pm}$, $\cos(\beta-\alpha)=0$",
    models=tuple(YUKAWA_TYPES),
    model_labels=YUKAWA_LABELS,
    benchmark=benchmark,
    jobs={
        "br": Job("br", {"mA": MA_GRID, "tanb": TB_SELECT}),
        "xsec": Job("xsec", {"mA": MA_GRID_XSEC, "tanb": TB_GRID_XSEC}),
    },
    figures=(
        Figure("H", ("br_H_bb", "br_H_tautau", "br_H_tt", "br_H_hh", "br_H_WW",
                     "br_H_ZZ", "br_H_gammagamma")),
        Figure("A", ("br_A_bb", "br_A_tautau", "br_A_tt", "br_A_Zh", "br_A_gammagamma")),
        Figure("C", ("br_C_tb", "br_C_taunu", "br_C_Wh", "br_C_cs", "br_C_cb"),
               vlines=(MT_POLE,)),
    ),
    reference=REFERENCE,
)
