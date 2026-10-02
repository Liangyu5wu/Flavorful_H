"""Configuration for high-mass degenerate Higgs scan."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.plotting import CHANNEL_COLORS as C

YUKAWA_MAP = {"type1": 1, "type2": 2, "leptonspecific": 4, "flipped": 3}
YUKAWA_LABELS = {
    "type1": "Type I", "type2": "Type II",
    "leptonspecific": "Lepton-specific", "flipped": "Flipped",
}

TB_SELECT = [1, 2, 5, 10, 20, 50]
# mA = 100 and 120 are always rejected by set_param_phys: the benchmark sets
# mH = mA, and 2HDMC requires mH >= mh = 125. The scan therefore covers
# mA = 140-1000 and reports 12 failed points.
MA_GRID = list(range(100, 400, 20)) + list(range(400, 1025, 25))

H_CHANNELS = [
    ("br_H_bb",         r"$H\to b\bar{b}$",    C["bb"]),
    ("br_H_tautau",     r"$H\to\tau\tau$",      C["tautau"]),
    ("br_H_tt",         r"$H\to t\bar{t}$",     C["tt"]),
    ("br_H_hh",         r"$H\to hh$",           C["hh"]),
    ("br_H_WW",         r"$H\to WW$",           C["WW"]),
    ("br_H_ZZ",         r"$H\to ZZ$",           C["ZZ"]),
    ("br_H_gammagamma", r"$H\to\gamma\gamma$",  C["gammagamma"]),
]

A_CHANNELS = [
    ("br_A_bb",         r"$A\to b\bar{b}$",    C["bb"]),
    ("br_A_tautau",     r"$A\to\tau\tau$",      C["tautau"]),
    ("br_A_tt",         r"$A\to t\bar{t}$",     C["tt"]),
    ("br_A_Zh",         r"$A\to Zh$",           C["Zh"]),
    ("br_A_gammagamma", r"$A\to\gamma\gamma$",  C["gammagamma"]),
]

HP_CHANNELS = [
    ("br_C_tb",     r"$H^+\to tb$",        C["tb"]),
    ("br_C_taunu",  r"$H^+\to\tau\nu$",    C["taunu"]),
    ("br_C_Wh",     r"$H^+\to Wh$",        C["Wh"]),
    ("br_C_cs",     r"$H^+\to cs$",         C["cs"]),
    ("br_C_cb",     r"$H^+\to cb$",         C["cb"]),
]

CSV_COLUMNS = [
    "mA", "tanb",
    "GammaA", "GammaH", "Gammah", "GammaCh", "GammaTop",
    "br_H_ZZ", "br_H_WW", "br_H_tautau", "br_H_gammagamma",
    "br_H_hh", "br_H_tt", "br_H_bb",
    "br_h_ZZ", "br_h_WW", "br_h_tautau", "br_h_gammagamma", "br_h_bb",
    "br_A_tautau", "br_A_tt", "br_A_Zh", "br_A_bb", "br_A_gammagamma",
    "br_C_Wh", "br_C_tb", "br_C_cs", "br_C_cb", "br_C_taunu", "br_t_bC",
    # Theory checks from the THDMCHECK block (1 = passed, -1 = not reported)
    "stability", "unitarity", "perturbativity",
]

# Central value, VEGAS integration error, and (ggF only) the muR variation
# SusHi already computes. murdn/murup are signed absolute deviations in pb.
# See calc_xsec() for what the muR variation does and does not cover.
XSEC_COLUMNS = (
    ["mA", "tanb"]
    + [f"xsec_{x}_{m}{suf}"
       for x in ("h", "H", "A")
       for m in ("gg", "bb")
       for suf in ("", "_mcerr")]
    + [f"xsec_{x}_gg{suf}" for x in ("h", "H", "A") for suf in ("_murdn", "_murup")]
)

ROOT_FILES = {
    "type1": "ntuple_2hdm_type1_v250_13p6TeV.root",
    "type2": "ntuple_2hdm_type2_v250_13p6TeV.root",
    "leptonspecific": "ntuple_2hdm_leptonspecific_v250_13p6TeV.root",
    "flipped": "ntuple_2hdm_flipped_v250_13p6TeV.root",
}
