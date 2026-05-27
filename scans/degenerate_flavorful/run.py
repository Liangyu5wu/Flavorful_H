#!/usr/bin/env python3
"""Flavorful 2HDM BR scan: BR vs tanβ at fixed mH.

Usage:
    python run.py
"""

import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.thdm import calc_point_flavorful, OUTPUT_ROOT
from degenerate_flavorful.config import flavorful_rho, MH, SBA, TB_GRID, CSV_COLUMNS

OUT_DIR = OUTPUT_ROOT / "degenerate_flavorful" / "csv"


def main():
    rows, failed = [], 0
    for tb in TB_GRID:
        beta = math.atan(tb)
        m12_2 = MH**2 * math.sin(beta) * math.cos(beta)
        diag_up, diag_down, diag_lep, off_up, off_down, off_lep = flavorful_rho(tb)
        result = calc_point_flavorful(
            125.0, MH, MH, MH, SBA, 0.0, 0.0, m12_2, tb,
            diag_up, diag_down, diag_lep, off_up, off_down, off_lep,
        )
        if result is None:
            failed += 1
        else:
            rows.append({"tanb": tb, **result})

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_csv = OUT_DIR / "br_flavorful.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"[flavorful] {len(rows)} pts → {out_csv} ({failed} failed)")


if __name__ == "__main__":
    main()
