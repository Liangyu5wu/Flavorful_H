#!/usr/bin/env python3
"""Validate low-mass H+ BR against ATLAS reference CSV.

Usage:
    python compare.py type1
    python compare.py leptonspecific
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.plotting import set_style
from common.thdm import PROJECT_ROOT, OUTPUT_ROOT
from lmch.config import YUKAWA_LABELS, ATLAS_COLUMNS, ATLAS_FILES

CSV_DIR = OUTPUT_ROOT / "lmch" / "csv"
PLOT_DIR = OUTPUT_ROOT / "lmch" / "plots" / "validate"

VALIDATE_CHANNELS = [
    ("br_t_Hpb",   r"BR($t\to H^+b$)"),
    ("br_Hp_taunu", r"BR($H^+\to\tau\nu$)"),
    ("br_Hp_cs",   r"BR($H^+\to cs$)"),
    ("br_Hp_cb",   r"BR($H^+\to cb$)"),
]


def load_atlas(model):
    path = PROJECT_ROOT / "data" / "LMCH" / ATLAS_FILES[model]
    data = np.loadtxt(path, delimiter=",")
    return {col: data[:, i] for i, col in enumerate(ATLAS_COLUMNS)}


def load_ours(model):
    path = CSV_DIR / f"br_{model}.csv"
    data = np.genfromtxt(path, delimiter=",", names=True)
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=ATLAS_FILES.keys())
    args = parser.parse_args()
    model = args.model

    atlas = load_atlas(model)
    ours = load_ours(model)

    # Match by (mA, tanb)
    idx_a, idx_o = [], []
    for i in range(len(ours["mA"])):
        mask = (np.abs(atlas["mA"] - ours["mA"][i]) < 0.5) & \
               (np.abs(atlas["tanb"] - ours["tanb"][i]) < 0.05)
        j = np.where(mask)[0]
        if len(j) >= 1:
            idx_a.append(j[0])
            idx_o.append(i)
    ia, io = np.array(idx_a), np.array(idx_o)
    print(f"[{model}] Matched {len(ia)} points")

    # Heatmap
    set_style()
    mA_vals = np.unique(ours["mA"][io])
    tb_vals = np.unique(ours["tanb"][io])
    # See degenerate/compare.py: an all-zero panel must not be confusable with
    # an empty one.
    cmap = plt.cm.inferno_r.copy()
    cmap.set_bad("lightgray")
    cmap.set_under("white")

    fig, axes = plt.subplots(2, 2, figsize=(12, 9), sharex=True, sharey=True,
                             constrained_layout=True)
    fig.suptitle(f"{YUKAWA_LABELS[model]}: |ours - ATLAS| / ATLAS", fontsize=15)

    for ax, (col, label) in zip(axes.flat, VALIDATE_CHANNELS):
        Z = np.full((len(tb_vals), len(mA_vals)), np.nan)
        for k in range(len(ia)):
            ref = atlas[col][ia[k]]
            val = ours[col][io[k]]
            if ref > 1e-15:
                row = np.searchsorted(tb_vals, ours["tanb"][io[k]])
                col_idx = np.searchsorted(mA_vals, ours["mA"][io[k]])
                if row < len(tb_vals) and col_idx < len(mA_vals):
                    Z[row, col_idx] = abs(val - ref) / ref

        # LogNorm masks non-positive values, so an exact 0 (perfect agreement,
        # which is what the cross sections give) would render in the set_bad
        # colour and be indistinguishable from a point with no reference. Map it
        # to a positive sentinel below vmin so it lands in the set_under colour.
        Z_plot = np.where(Z == 0.0, 1e-30, Z)
        Z_masked = np.ma.masked_invalid(Z_plot)
        im = ax.pcolormesh(mA_vals, tb_vals, Z_masked, shading="nearest",
                           norm=LogNorm(vmin=1e-9, vmax=1e-5), cmap=cmap)
        worst = np.nanmax(Z) if np.isfinite(Z).any() else np.nan
        ax.set_title(f"{label}   (max {worst:.1e})", fontsize=13)

    for ax in axes[1]:
        ax.set_xlabel(r"$m_A$ [GeV]")
    for ax in axes[:, 0]:
        ax.set_ylabel(r"$\tan\beta$")
    fig.colorbar(im, ax=axes, label=r"|$\Delta$/ref|", shrink=0.85)

    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_DIR / f"validate_br_{model}.png", format="png", dpi=300)
    plt.close(fig)

    # Stats
    for col, label in VALIDATE_CHANNELS:
        ref = atlas[col][ia]
        val = ours[col][io]
        mask = ref > 1e-15
        if mask.sum() > 0:
            rd = np.abs(val[mask] - ref[mask]) / ref[mask]
            print(f"  {label}: max |rel diff| = {rd.max():.2e}")
    print(f"Plots → {PLOT_DIR}/")


if __name__ == "__main__":
    main()
