#!/usr/bin/env python3
"""Validate BR and cross sections against ATLAS ntuple.

Usage:
    python compare.py type2
    python compare.py all
    python compare.py type2 --xsec   # include xsec comparison
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import uproot

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.plotting import set_style
from common.thdm import PROJECT_ROOT, OUTPUT_ROOT
from degenerate.config import YUKAWA_MAP, YUKAWA_LABELS, ROOT_FILES, CSV_COLUMNS

CSV_DIR = OUTPUT_ROOT / "degenerate" / "csv"
PLOT_DIR = OUTPUT_ROOT / "degenerate" / "plots" / "validate"

BR_VALIDATE = [
    ("br_H_tautau", r"BR($H\to\tau\tau$)"),
    ("br_H_bb", r"BR($H\to bb$)"),
    ("br_A_tautau", r"BR($A\to\tau\tau$)"),
    ("br_A_bb", r"BR($A\to bb$)"),
]

# (reference column, our column, label). The bb entries must name the
# reference's _5FS branch explicitly: its plain xsec_*_bb is the Santander
# 4FS/5FS combination, which our pure-5FS number differs from by ~4% by
# construction, so matching on the identical column name would be wrong.
XSEC_VALIDATE = [
    ("xsec_H_gg", "xsec_H_gg", r"$\sigma(gg\to H)$"),
    ("xsec_H_bb_5FS", "xsec_H_bb", r"$\sigma(bb\to H)$ 5FS"),
    ("xsec_A_gg", "xsec_A_gg", r"$\sigma(gg\to A)$"),
    ("xsec_A_bb_5FS", "xsec_A_bb", r"$\sigma(bb\to A)$ 5FS"),
    ("xsec_h_gg", "xsec_h_gg", r"$\sigma(gg\to h)$"),
    ("xsec_h_bb_5FS", "xsec_h_bb", r"$\sigma(bb\to h)$ 5FS"),
]


def load_atlas(model):
    path = PROJECT_ROOT / "data" / "degenerate" / ROOT_FILES[model]
    tree = uproot.open(path)["thdm"]
    return {k: tree[k].array(library="np") for k in tree.keys()}


def load_br(model):
    return np.genfromtxt(CSV_DIR / f"br_{model}.csv", delimiter=",", names=True)


def load_xsec(model):
    return np.genfromtxt(CSV_DIR / f"xsec_{model}.csv", delimiter=",", names=True)


def match(atlas, ours):
    # Exact alignment only. The reference grid has cba = 0, +-0.005, +-0.01, ...,
    # so a |cba| < 0.01 cut also admits cba = +-0.005, and the j[0] below would
    # then pick whichever row comes first in the file. Our scans all set
    # sba = 1 exactly, so anything but cba = 0 is the wrong reference point --
    # it is what makes H -> hh / WW / ZZ nonzero.
    align = np.abs(atlas["cba"]) < 1e-9
    idx_a, idx_o = [], []
    for i in range(len(ours["mA"])):
        mask = align & (np.abs(atlas["mA"] - ours["mA"][i]) < 0.5) & \
               (np.abs(atlas["tanb"] - ours["tanb"][i]) < 0.05)
        j = np.where(mask)[0]
        if len(j) >= 1:
            idx_a.append(j[0])
            idx_o.append(i)
    return np.array(idx_a), np.array(idx_o)


def plot_reldiff(atlas, ours, ia, io, channels, model, suffix):
    set_style()
    mA_vals = np.unique(ours["mA"][io])
    tb_vals = np.unique(ours["tanb"][io])
    # Three outcomes must look different: agreement (white), a real difference
    # (colour scale), and no reference point at all (grey). set_bad("white")
    # collapsed the first and last into the same blank panel.
    cmap = plt.cm.inferno_r.copy()
    cmap.set_bad("lightgray")
    cmap.set_under("white")

    # Sized from the channel list: a fixed 2x2 silently dropped any channel
    # past the fourth, because zip() stops at the shorter sequence.
    ncols = 2
    nrows = -(-len(channels) // ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(12, 4.5 * nrows),
                             sharex=True, sharey=True, squeeze=False,
                             constrained_layout=True)
    fig.suptitle(f"{YUKAWA_LABELS[model]}: |ours - ATLAS| / ATLAS", fontsize=15)
    for ax in axes.flat[len(channels):]:
        ax.set_visible(False)

    for ax, ch_info in zip(axes.flat, channels):
        if len(ch_info) == 2:
            atlas_col, our_col, label = ch_info[0], ch_info[0], ch_info[1]
        else:
            atlas_col, our_col, label = ch_info

        Z = np.full((len(tb_vals), len(mA_vals)), np.nan)
        for k in range(len(ia)):
            ref = atlas[atlas_col][ia[k]]
            val = ours[our_col][io[k]]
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
                           norm=LogNorm(vmin=1e-9, vmax=1e-2), cmap=cmap)
        # State the number too, so a uniform panel is still readable.
        worst = np.nanmax(Z) if np.isfinite(Z).any() else np.nan
        ax.set_title(f"{label}   (max {worst:.1e})", fontsize=13)

    for ax in axes[-1]:
        ax.set_xlabel(r"$m_A$ [GeV]")
    for ax in axes[:, 0]:
        ax.set_ylabel(r"$\tan\beta$")
    fig.colorbar(im, ax=axes, label=r"|$\Delta / $ref|", shrink=0.85)

    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_DIR / f"validate_{suffix}_{model}.png", format="png", dpi=300)
    plt.close(fig)


def print_stats(atlas, ours, ia, io, channels, label_prefix):
    for ch_info in channels:
        if len(ch_info) == 2:
            atlas_col, our_col, label = ch_info[0], ch_info[0], ch_info[1]
        else:
            atlas_col, our_col, label = ch_info
        ref = atlas[atlas_col][ia]
        val = ours[our_col][io]
        mask = ref > 1e-15
        if mask.sum() > 0:
            rd = np.abs(val[mask] - ref[mask]) / ref[mask]
            print(f"  {label}: max |rel diff| = {rd.max():.2e}")


# Columns that carry no physics or are checked separately.
_NOT_A_CHANNEL = {"mA", "tanb", "stability", "unitarity", "perturbativity"}


def print_all_shared(atlas, ours, ia, io):
    """Report every column present in both our CSV and the reference.

    The 2x2 plots can only show four channels, but the reference also carries
    the total widths and the remaining branching ratios. Leaving them out of
    the numeric report understated how much of the output is actually checked.
    """
    shared = [c for c in ours.dtype.names if c in atlas and c not in _NOT_A_CHANNEL]
    checked, untestable, worst = [], [], 0.0
    for c in shared:
        ref = np.asarray(atlas[c][ia], dtype=float)
        val = ours[c][io]
        mask = np.abs(ref) > 1e-15
        if mask.sum() == 0:
            untestable.append(c)
            continue
        rd = (np.abs(val[mask] - ref[mask]) / np.abs(ref[mask])).max()
        checked.append((rd, c, int(mask.sum())))
        worst = max(worst, rd)
    checked.sort(reverse=True)
    print(f"  all {len(checked)} comparable shared columns: max |rel diff| = {worst:.2e}"
          f"  (worst: {checked[0][1]})" if checked else "  no comparable columns")
    if untestable:
        # In the aligned limit these vanish identically, so the benchmark
        # cannot test them; see the non-aligned check in the README.
        print(f"  {len(untestable)} zero in the reference, untestable here: "
              f"{', '.join(untestable)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=[*YUKAWA_MAP.keys(), "all"])
    parser.add_argument("--xsec", action="store_true")
    args = parser.parse_args()

    models = list(YUKAWA_MAP.keys()) if args.model == "all" else [args.model]
    for model in models:
        atlas = load_atlas(model)

        # BR validation
        ours_br = load_br(model)
        ia, io = match(atlas, ours_br)
        print(f"[{model}] BR: matched {len(ia)} points")
        print_stats(atlas, ours_br, ia, io, BR_VALIDATE, "BR")
        print_all_shared(atlas, ours_br, ia, io)
        plot_reldiff(atlas, ours_br, ia, io, BR_VALIDATE, model, "br")

        # Xsec validation
        if args.xsec:
            ours_xs = load_xsec(model)
            ia2, io2 = match(atlas, ours_xs)
            print(f"[{model}] xsec: matched {len(ia2)} points")
            print_stats(atlas, ours_xs, ia2, io2, XSEC_VALIDATE, "xsec")
            plot_reldiff(atlas, ours_xs, ia2, io2, XSEC_VALIDATE, model, "xsec")

    print(f"Plots → {PLOT_DIR}/")


if __name__ == "__main__":
    main()
