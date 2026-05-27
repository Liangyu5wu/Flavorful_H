#!/usr/bin/env python3
"""High-mass cross-section scan using SusHi.

Usage:
    python run_xsec.py type2
    python run_xsec.py all
    python run_xsec.py all --force   # overwrite existing CSVs
"""

import argparse
import csv
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.thdm import calc_xsec, OUTPUT_ROOT
from degenerate.config import YUKAWA_MAP, XSEC_COLUMNS

MA_GRID_XSEC = [200, 300, 400, 500, 600, 800, 1000, 1500]
TB_GRID_XSEC = [0.5, 1, 2, 5, 10, 20, 50]

OUT_DIR = OUTPUT_ROOT / "degenerate" / "csv"


def _run_one(args):
    mA, tb, yukawa_type = args
    beta = math.atan(tb)
    m12_2 = mA**2 * math.sin(beta) * math.cos(beta)
    result = calc_xsec(125.0, float(mA), float(mA), float(mA),
                       1.0, m12_2, tb, yukawa_type, sqrt_s=13600.0)
    if result is None:
        return None
    return {"mA": mA, "tanb": tb,
            "xsec_h_gg": result["xsec_h_gg"], "xsec_h_bb": result["xsec_h_bb"],
            "xsec_H_gg": result["xsec_H_gg"], "xsec_H_bb": result["xsec_H_bb"],
            "xsec_A_gg": result["xsec_A_gg"], "xsec_A_bb": result["xsec_A_bb"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=[*YUKAWA_MAP.keys(), "all"])
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    models = list(YUKAWA_MAP.keys()) if args.model == "all" else [args.model]
    workers = min(os.cpu_count() or 4, 32)

    for model in models:
        out_csv = OUT_DIR / f"xsec_{model}.csv"
        if out_csv.exists() and not args.force:
            print(f"[{model}] {out_csv} exists, skipping (use --force to overwrite)")
            continue

        yukawa_type = YUKAWA_MAP[model]
        grid = [(mA, tb, yukawa_type) for mA in MA_GRID_XSEC for tb in TB_GRID_XSEC]
        rows, failed = [], 0

        print(f"[{model}] SusHi for {len(grid)} points ({workers} workers)...")
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(_run_one, pt): pt for pt in grid}
            for fut in as_completed(futures):
                row = fut.result()
                if row is None:
                    failed += 1
                else:
                    rows.append(row)

        rows.sort(key=lambda r: (r["mA"], r["tanb"]))
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        with open(out_csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=XSEC_COLUMNS)
            w.writeheader()
            w.writerows(rows)
        print(f"[{model}] {len(rows)} pts → {out_csv} ({failed} failed)")


if __name__ == "__main__":
    main()
