#!/usr/bin/env python3
"""High-mass degenerate Higgs BR scan.

Benchmark: mH = mA = mH+, sin(β-α) = 1, m12² = mA² sinβ cosβ.

Usage:
    python run.py type2
    python run.py all
"""

import argparse
import csv
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.thdm import calc_point_full, OUTPUT_ROOT
from degenerate.config import YUKAWA_MAP, MA_GRID, TB_SELECT, CSV_COLUMNS

OUT_DIR = OUTPUT_ROOT / "degenerate" / "csv"


def benchmark_params(mA, tb, yukawa_type):
    beta = math.atan(tb)
    m12_2 = mA**2 * math.sin(beta) * math.cos(beta)
    return 125.0, float(mA), float(mA), float(mA), 1.0, 0.0, 0.0, m12_2, tb, yukawa_type


def _run_one(args):
    mA, tb, yukawa_type = args
    result = calc_point_full(*benchmark_params(mA, tb, yukawa_type))
    if result is None:
        return None
    return {"mA": mA, "tanb": tb, **result}


def run_scan(model):
    yukawa_type = YUKAWA_MAP[model]
    grid = [(mA, tb, yukawa_type) for mA in MA_GRID for tb in TB_SELECT]
    workers = min(os.cpu_count() or 4, 16)
    rows, failed = [], 0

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
    out_csv = OUT_DIR / f"br_{model}.csv"
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"[{model}] {len(rows)} pts → {out_csv} ({failed} failed)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=[*YUKAWA_MAP.keys(), "all"])
    args = parser.parse_args()

    models = list(YUKAWA_MAP.keys()) if args.model == "all" else [args.model]
    for model in models:
        run_scan(model)


if __name__ == "__main__":
    main()
