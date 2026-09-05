#!/usr/bin/env python3
"""Generate low-mass H+ BR plots.

Usage:
    python plot.py                # 2x2 all types (requires all CSVs)
    python plot.py --model type2  # single type only
    python plot.py --tb 2 10      # specific tanβ
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.plotting import set_style
from common.thdm import MT_POLE, OUTPUT_ROOT
from lmch.config import YUKAWA_MAP, YUKAWA_LABELS, TB_SELECT, HP_CHANNELS, TOP_CHANNEL

CSV_DIR = OUTPUT_ROOT / "lmch" / "csv"
PLOT_DIR = OUTPUT_ROOT / "lmch" / "plots" / "summary"
MT = MT_POLE  # 2HDMC's internal top pole mass sets the t -> H+ b threshold


def load_csv(model):
    path = CSV_DIR / f"br_{model}.csv"
    if not path.exists():
        return None
    return np.genfromtxt(path, delimiter=",", names=True)


def _draw_hp(ax, data, tb, model):
    sub = data[np.isclose(data["tanb"], tb)]
    if len(sub) == 0:
        return
    order = np.argsort(sub["mA"])
    x = sub["mA"][order]

    for col, label, color in HP_CHANNELS:
        y = sub[col][order]
        if y.max() < 1e-15:
            continue
        ax.plot(x, y, "-", color=color, lw=1.5, label=label)

    col, label, color = TOP_CHANNEL
    y = sub[col][order]
    if y.max() > 1e-15:
        ax.plot(x, y, "--", color=color, lw=1.5, label=label)

    ax.axvline(MT, color="gray", ls=":", lw=0.8, alpha=0.6)
    ax.set_ylim(-0.02, 1.05)
    ax.grid(alpha=0.3)


def plot_summary(tb):
    set_style()
    fig, axes = plt.subplots(2, 2, figsize=(14, 10), sharex=True, sharey=True)
    fig.suptitle(f"$H^+$ decays (low mass),  $\\tan\\beta={tb}$", fontsize=16)

    for ax, model in zip(axes.flat, YUKAWA_MAP.keys()):
        data = load_csv(model)
        if data is None:
            ax.set_title(f"{YUKAWA_LABELS[model]} (no data)", fontsize=14, color="gray")
            ax.grid(alpha=0.3)
            continue
        _draw_hp(ax, data, tb, model)
        ax.set_title(YUKAWA_LABELS[model], fontsize=14)

    for ax in axes[1]:
        ax.set_xlabel(r"$m_A$ [GeV]")
    for ax in axes[:, 0]:
        ax.set_ylabel("BR")
    axes[0, 0].legend(fontsize=9, ncol=2, loc="best")

    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_DIR / f"summary_Hp_tb{tb:02g}.png", format="png", dpi=300)
    plt.close(fig)


def plot_single_model(tb, model):
    set_style()
    data = load_csv(model)
    if data is None:
        print(f"  [skip] {CSV_DIR / f'br_{model}.csv'} not found. Run: python run.py {model}")
        return

    fig, ax = plt.subplots(figsize=(8, 6))
    _draw_hp(ax, data, tb, model)
    ax.set_xlabel(r"$m_A$ [GeV]")
    ax.set_ylabel("BR")
    ax.set_title(f"{YUKAWA_LABELS[model]},  $\\tan\\beta={tb}$")
    ax.legend(fontsize=11, ncol=2, loc="best")

    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_DIR / f"Hp_tb{tb:02g}_{model}.png", format="png", dpi=300)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=[*YUKAWA_MAP.keys()], default=None)
    parser.add_argument("--tb", type=float, nargs="*", default=None)
    args = parser.parse_args()

    tb_list = args.tb if args.tb else TB_SELECT
    for tb in tb_list:
        if args.model:
            plot_single_model(tb, args.model)
        else:
            plot_summary(tb)
    print(f"Done → {PLOT_DIR}/")


if __name__ == "__main__":
    main()
