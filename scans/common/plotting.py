"""Shared plotting style and helpers."""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

# Global color palette: consistent across all plots for same physics channel
CHANNEL_COLORS = {
    "bb": "#1f77b4",        # blue
    "tautau": "#ff7f0e",    # orange
    "tt": "#d62728",        # red
    "hh": "#2ca02c",        # green
    "WW": "#9467bd",        # purple
    "ZZ": "#8c564b",        # brown
    "gammagamma": "#e377c2", # pink
    "Zh": "#2ca02c",        # green (same as hh — A has Zh where H has hh)
    "tb": "#d62728",        # red
    "taunu": "#ff7f0e",     # orange
    "Wh": "#2ca02c",        # green
    "cs": "#1f77b4",        # blue
    "cb": "#9467bd",        # purple
    "t_bC": "#7f7f7f",      # gray
}


def set_style():
    plt.rcParams.update({
        "font.size": 14,
        "axes.labelsize": 16,
        "axes.titlesize": 18,
        "legend.fontsize": 13,
        "xtick.labelsize": 13,
        "ytick.labelsize": 13,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "figure.figsize": (8, 6),
        "axes.grid": True,
        "grid.alpha": 0.3,
    })


def plot_heatmap(x, y, z, xlabel, ylabel, zlabel, title, outpath, log_z=False):
    set_style()
    fig, ax = plt.subplots()
    xu, yu = np.unique(x), np.unique(y)
    Z = np.full((len(yu), len(xu)), np.nan)
    xi = np.searchsorted(xu, x)
    yi = np.searchsorted(yu, y)
    Z[yi, xi] = z
    norm = LogNorm() if log_z else None
    im = ax.pcolormesh(xu, yu, Z, shading="nearest", norm=norm)
    fig.colorbar(im, ax=ax, label=zlabel)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    fig.savefig(outpath, format="png")
    plt.close(fig)


def plot_comparison(x_list, y_ours_list, y_atlas_list, labels,
                    xlabel, ylabel, title, outpath):
    """Overlay plot with ratio panel. Each list element = one curve."""
    set_style()
    fig, (ax_top, ax_bot) = plt.subplots(2, 1, height_ratios=[3, 1],
                                          sharex=True, figsize=(8, 7))
    fig.subplots_adjust(hspace=0.05)
    colors = plt.cm.tab10(np.linspace(0, 1, len(labels)))
    for i, (x, yo, ya, lab) in enumerate(zip(x_list, y_ours_list, y_atlas_list, labels)):
        ax_top.plot(x, yo, "o-", color=colors[i], ms=3, label=f"{lab} (ours)")
        ax_top.plot(x, ya, "x--", color=colors[i], ms=4, label=f"{lab} (ATLAS)")
        mask = np.asarray(ya) != 0
        ratio = np.where(mask, np.asarray(yo) / np.asarray(ya), 1.0)
        ax_bot.plot(np.asarray(x)[mask], ratio[mask], "o-", color=colors[i], ms=3)
    ax_top.set_ylabel(ylabel)
    ax_top.set_title(title)
    ax_top.legend(ncol=2)
    ax_bot.axhline(1, color="k", ls="--", lw=0.8)
    ax_bot.set_xlabel(xlabel)
    ax_bot.set_ylabel("Ours / ATLAS")
    ax_bot.set_ylim(0.995, 1.005)
    fig.savefig(outpath, format="png")
    plt.close(fig)


def plot_br_lines(x, curves, xlabel, ylabel, title, outpath,
                  log_y=False, vlines=None):
    """Multi-curve line plot for BR vs mass.

    Parameters
    ----------
    x : array-like
    curves : list of (y_array, label, color)
        Curves that are all-zero are shown as gray "(=0)" in legend.
    vlines : list of (x_val, label) or None
    """
    set_style()
    fig, ax = plt.subplots()
    for y, label, color in curves:
        y = np.asarray(y)
        if y.max() < 1e-15:
            ax.plot([], [], "-", color="lightgray", lw=1, label=f"{label} (=0)")
            continue
        ax.plot(x, y, "-", color=color, lw=1.8, label=label)
    if vlines:
        for xv, lab in vlines:
            ax.axvline(xv, color="gray", ls="--", lw=0.9, alpha=0.7)
            ax.text(xv + 2, ax.get_ylim()[1] * 0.8, lab,
                    fontsize=10, color="gray", va="top")
    if log_y:
        ax.set_yscale("log")
        ax.set_ylim(bottom=1e-4)
    else:
        ax.set_ylim(-0.02, 1.05)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(loc="best", fontsize=11, ncol=2)
    fig.savefig(outpath, format="png")
    plt.close(fig)
