#!/usr/bin/env python3
"""Low-mass charged Higgs BR scan.

Benchmark: mH+ = mA, mH = max(mA, 130), sin(β-α) = 1,
           m12² = mA² tanβ / (1 + tan²β).

Usage:
    python run.py type1
    python run.py all
"""

import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.thdm import calc_point, OUTPUT_ROOT
from lmch.config import YUKAWA_MAP, MA_GRID, TB_SELECT, CSV_COLUMNS

OUT_DIR = OUTPUT_ROOT / "lmch" / "csv"


def benchmark_params(mA, tb, yukawa_type):
    mh = 125.0
    mH = max(float(mA), 130.0)
    mHp = float(mA)
    m12_2 = mA**2 * tb / (1 + tb**2)
    return mh, mH, float(mA), mHp, 1.0, 0.0, 0.0, m12_2, tb, yukawa_type


def _run_one(args):
    mA, tb, yukawa_type = args
    result = calc_point(*benchmark_params(mA, tb, yukawa_type))
    if result is None:
        return None
    return {"mA": mA, "mH": max(mA, 130), "tanb": tb, **result}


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
