#!/usr/bin/env python3
"""Generate BR vs mA summary plots.

Usage:
    python plot.py                # 2x2 all types
    python plot.py --model type2  # single type only
    python plot.py --tb 5 50      # specific tanβ only
    python plot.py --force        # overwrite existing plots
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.plotting import set_style
from common.thdm import MT_POLE, OUTPUT_ROOT
from degenerate.config import (
    YUKAWA_MAP, YUKAWA_LABELS, TB_SELECT,
    H_CHANNELS, A_CHANNELS, HP_CHANNELS,
)

CSV_DIR = OUTPUT_ROOT / "degenerate" / "csv"
PLOT_DIR = OUTPUT_ROOT / "degenerate" / "plots" / "summary"
MT = MT_POLE  # 2HDMC's internal top pole mass sets the t -> H+ b threshold

PARTICLE_DEFS = [
    ("H", H_CHANNELS, None),
    ("A", A_CHANNELS, None),
    ("Hp", HP_CHANNELS, [(MT, r"$m_t$")]),
]

_force = False


def load_csv(model):
    path = CSV_DIR / f"br_{model}.csv"
    if not path.exists():
        return None
    return np.genfromtxt(path, delimiter=",", names=True)


def _draw_channels(ax, x, sub, channels, vlines):
    for col, label, color in channels:
        y = sub[col][np.argsort(sub["mA"])]
        if y.max() < 1e-15:
            ax.plot([], [], "-", color="lightgray", lw=1, label=f"{label} (=0)")
        else:
            ax.plot(x, y, "-", color=color, lw=1.5, label=label)
    if vlines:
        for xv, _ in vlines:
            ax.axvline(xv, color="gray", ls="--", lw=0.8, alpha=0.6)
    ax.set_ylim(-0.02, 1.05)
    ax.grid(alpha=0.3)


def plot_summary(tb, particle, channels, vlines):
    outpath = PLOT_DIR / f"summary_{particle}_tb{tb:02g}.png"
    if outpath.exists() and not _force:
        return

    set_style()
    fig, axes = plt.subplots(2, 2, figsize=(14, 10), sharex=True, sharey=True)
    fig.suptitle(f"{particle} decays,  $\\tan\\beta={tb}$", fontsize=16)

    for ax, model in zip(axes.flat, YUKAWA_MAP.keys()):
        data = load_csv(model)
        if data is None:
            ax.set_title(f"{YUKAWA_LABELS[model]} (no data)", fontsize=14, color="gray")
            ax.grid(alpha=0.3)
            continue
        sub = data[np.isclose(data["tanb"], tb)]
        if len(sub) == 0:
            continue
        order = np.argsort(sub["mA"])
        x = sub["mA"][order]
        _draw_channels(ax, x, data[np.isclose(data["tanb"], tb)], channels, vlines)
        ax.set_title(YUKAWA_LABELS[model], fontsize=14)

    for ax in axes[1]:
        ax.set_xlabel(r"$m_A$ [GeV]")
    for ax in axes[:, 0]:
        ax.set_ylabel("BR")
    axes[0, 0].legend(fontsize=9, ncol=2, loc="best")

    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(outpath, format="png", dpi=300)
    plt.close(fig)


def plot_single_model(tb, particle, channels, vlines, model):
    outpath = PLOT_DIR / f"{particle}_tb{tb:02g}_{model}.png"
    if outpath.exists() and not _force:
        return

    set_style()
    data = load_csv(model)
    if data is None:
        print(f"  [skip] {CSV_DIR / f'br_{model}.csv'} not found. Run: python run.py {model}")
        return
    sub = data[np.isclose(data["tanb"], tb)]
    if len(sub) == 0:
        return
    order = np.argsort(sub["mA"])
    x = sub["mA"][order]

    fig, ax = plt.subplots(figsize=(8, 6))
    _draw_channels(ax, x, sub, channels, vlines)
    ax.set_xlabel(r"$m_A$ [GeV]")
    ax.set_ylabel("BR")
    ax.set_title(f"{YUKAWA_LABELS[model]},  $\\tan\\beta={tb}$")
    ax.legend(fontsize=11, ncol=2, loc="best")

    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(outpath, format="png", dpi=300)
    plt.close(fig)


def main():
    global _force
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=[*YUKAWA_MAP.keys()], default=None)
    parser.add_argument("--tb", type=float, nargs="*", default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    _force = args.force

    tb_list = args.tb if args.tb else TB_SELECT
    for tb in tb_list:
        for particle, channels, vlines in PARTICLE_DEFS:
            if args.model:
                plot_single_model(tb, particle, channels, vlines, args.model)
            else:
                plot_summary(tb, particle, channels, vlines)
    print(f"Done → {PLOT_DIR}/")


if __name__ == "__main__":
    main()
