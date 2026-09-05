"""Configuration for low-mass charged Higgs scan."""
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
MA_GRID = list(range(60, 175, 5)) + list(range(175, 205, 5))

HP_CHANNELS = [
    ("br_Hp_taunu", r"$H^+\to\tau\nu$",    C["taunu"]),
    ("br_Hp_cs",    r"$H^+\to cs$",         C["cs"]),
    ("br_Hp_cb",    r"$H^+\to cb$",         C["cb"]),
    ("br_Hp_Wh",    r"$H^+\to Wh$",        C["Wh"]),
]

TOP_CHANNEL = ("br_t_Hpb", r"BR($t\to H^+b$)", C["t_bC"])

# Column layout of the ATLAS reference CSVs (headerless, positional).
ATLAS_COLUMNS = ["mA", "mH", "tanb", "width_A", "width_H", "width_Hp",
                 "br_t_Hpb", "br_Hp_cs", "br_Hp_cb", "br_Hp_Wh", "br_Hp_taunu"]

# Columns we write. Kept separate from ATLAS_COLUMNS: adding an output column
# must not shift how the reference file is read.
CSV_COLUMNS = ATLAS_COLUMNS + ["stability", "unitarity", "perturbativity"]

ATLAS_FILES = {
    "type1": "type1_Charged_mAmHtbGAGHGHp_brtbc_brCcs_br_Ccb_brCWh_brCtaunu_v2.csv",
    "leptonspecific": "leptonspecific_Charged_mAmHtbGAGHGHp_brtbc_brCcs_br_Ccb_brCWh_brCtaunu_v2.csv",
}
