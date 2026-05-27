#!/usr/bin/env python3
"""Plot BR vs tanβ for flavorful 2HDM.

Usage:
    python plot.py
"""

import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.plotting import set_style
from common.thdm import OUTPUT_ROOT
from degenerate_flavorful.config import MH, CBA

CSV_DIR = OUTPUT_ROOT / "degenerate_flavorful" / "csv"
PLOT_DIR = OUTPUT_ROOT / "degenerate_flavorful" / "plots"

H_CHANNELS = [
    ("br_H_tt",     r"$H\to t\bar{t}$",     "#d62728"),
    ("br_H_tc",     r"$H\to tc$",            "#ff9896"),
    ("br_H_cc",     r"$H\to c\bar{c}$",      "#17becf"),
    ("br_H_bb",     r"$H\to b\bar{b}$",      "#1f77b4"),
    ("br_H_ss",     r"$H\to s\bar{s}$",      "#aec7e8"),
    ("br_H_uu",     r"$H\to u\bar{u}$",      "#393b79"),
    ("br_H_dd",     r"$H\to d\bar{d}$",      "#5254a3"),
    ("br_H_tautau", r"$H\to\tau\tau$",       "#ff7f0e"),
    ("br_H_taumu",  r"$H\to\tau\mu$",        "#ffbb78"),
    ("br_H_mumu",   r"$H\to\mu\mu$",         "#bcbd22"),
    ("br_H_ee",     r"$H\to e\bar{e}$",      "#dbdb8d"),
    ("br_H_WW",     r"$H\to WW$",            "#9467bd"),
    ("br_H_ZZ",     r"$H\to ZZ$",            "#8c564b"),
]

A_CHANNELS = [
    ("br_A_tt",     r"$A\to t\bar{t}$",      "#d62728"),
    ("br_A_tc",     r"$A\to tc$",             "#ff9896"),
    ("br_A_cc",     r"$A\to c\bar{c}$",      "#17becf"),
    ("br_A_bb",     r"$A\to b\bar{b}$",      "#1f77b4"),
    ("br_A_ss",     r"$A\to s\bar{s}$",      "#aec7e8"),
    ("br_A_uu",     r"$A\to u\bar{u}$",      "#393b79"),
    ("br_A_dd",     r"$A\to d\bar{d}$",      "#5254a3"),
    ("br_A_tautau", r"$A\to\tau\tau$",       "#ff7f0e"),
    ("br_A_taumu",  r"$A\to\tau\mu$",        "#ffbb78"),
    ("br_A_mumu",   r"$A\to\mu\mu$",         "#bcbd22"),
    ("br_A_ee",     r"$A\to e\bar{e}$",      "#dbdb8d"),
    ("br_A_Zh",     r"$A\to Zh$",            "#2ca02c"),
]


def load():
    path = CSV_DIR / "br_flavorful.csv"
    if not path.exists():
        return None
    return np.genfromtxt(path, delimiter=",", names=True)


def plot_particle(data, channels, particle):
    set_style()
    fig, ax = plt.subplots(figsize=(10, 7))
    tb = data["tanb"]

    for col, label, color in channels:
        y = data[col]
        if y.max() < 1e-15:
            continue
        ax.plot(tb, y, "-", color=color, lw=2, label=label)

    ax.set_xlim(1, 50)
    ax.set_yscale("log")
    ax.set_ylim(1e-4, 1.5)
    ax.set_yticks([1, 0.1, 0.01, 0.001, 1e-4])
    ax.set_yticklabels(["1", "0.100", "0.010", "0.001", r"$10^{-4}$"])
    ax.set_xlabel(r"$\tan\beta$")
    ax.set_ylabel("Branching Ratio")
    ax.set_title(f"Flavorful 2HDM: {particle} decays"
                 f"  ($m_{{{particle}}}={MH:.0f}$ GeV, "
                 rf"$\cos(\beta-\alpha)={CBA}$)")
    ax.legend(fontsize=10, ncol=2, loc="best")
    ax.grid(alpha=0.3)

    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    out = PLOT_DIR / f"br_vs_tanb_{particle}.png"
    fig.savefig(out, format="png", dpi=300)
    plt.close(fig)
    return out


def main():
    data = load()
    if data is None:
        print("No data. Run: python run.py")
        return

    for channels, particle in [(H_CHANNELS, "H"), (A_CHANNELS, "A")]:
        out = plot_particle(data, channels, particle)
        print(f"  {out}")
    print("Done.")


if __name__ == "__main__":
    main()
