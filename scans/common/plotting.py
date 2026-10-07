"""Shared plotting: one figure type (BR vs a scan variable) for every scan."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# One colour per final state, whichever particle decays into it.
CHANNEL_COLORS = {
    "tt": "#d62728", "tc": "#ff9896", "cc": "#17becf",
    "bb": "#1f77b4", "bs": "#c5b0d5", "ss": "#aec7e8",
    "uu": "#393b79", "dd": "#5254a3",
    "tautau": "#ff7f0e", "taumu": "#ffbb78", "mumu": "#bcbd22", "ee": "#dbdb8d",
    "WW": "#9467bd", "ZZ": "#8c564b", "gammagamma": "#e377c2", "gg": "#7f7f7f",
    "hh": "#2ca02c", "Zh": "#2ca02c",   # A has Zh where H has hh
    "tb": "#d62728", "ts": "#ff9896", "td": "#c49c94",
    "cs": "#1f77b4", "cb": "#9467bd", "cd": "#aec7e8",
    "taunu": "#ff7f0e", "munu": "#bcbd22", "enu": "#dbdb8d",
    "Wh": "#2ca02c", "t_bC": "#7f7f7f",
    "AA": "#e7969c", "HpHm": "#843c39", "ZA": "#ad494a", "ZH": "#ad494a",
    "WHpm": "#d6616b", "WH": "#ad494a", "WA": "#e7969c",
}

PARTICLE_LATEX = {"h": "h", "H": "H", "A": "A", "C": r"H^\pm"}
# Particle tag as written in file names.
PARTICLE_FILE = {"h": "h", "H": "H", "A": "A", "C": "Hpm"}

_STATE_LATEX = {
    "tt": r"t\bar{t}", "cc": r"c\bar{c}", "uu": r"u\bar{u}",
    "bb": r"b\bar{b}", "ss": r"s\bar{s}", "dd": r"d\bar{d}",
    "bs": r"b\bar{s}", "tautau": r"\tau\tau", "taumu": r"\tau\mu",
    "mumu": r"\mu\mu", "ee": r"ee", "gammagamma": r"\gamma\gamma",
    "Zgamma": r"Z\gamma", "tb": r"t\bar{b}", "ts": r"t\bar{s}", "td": r"t\bar{d}",
    "cs": r"c\bar{s}", "cb": r"c\bar{b}", "cd": r"c\bar{d}",
    "taunu": r"\tau\nu", "munu": r"\mu\nu", "enu": r"e\nu",
    "HpHm": r"H^+H^-", "WHpm": r"W^\mp H^\pm",
}

AXIS_LATEX = {"mA": r"$m_A$ [GeV]", "tanb": r"$\tan\beta$", "cba": r"$\cos(\beta-\alpha)$"}


def value_label(axis: str, value: float) -> str:
    """('tanb', 10) -> '$\\tan\\beta=10$'."""
    label = AXIS_LATEX.get(axis, axis)
    if label.startswith("$") and label.endswith("$"):
        return f"{label[:-1]}={value:g}$"
    return f"{axis}={value:g}"


def channel_label(column: str) -> str:
    """'br_H_bb' -> '$H\\to b\\bar{b}$'."""
    if column == "br_t_bC":
        return r"BR($t\to H^+b$)"
    _, tag, state = column.split("_", 2)
    return rf"${PARTICLE_LATEX[tag]}\to {_STATE_LATEX.get(state, state)}$"


def channel_color(column: str) -> str:
    key = "t_bC" if column == "br_t_bC" else column.split("_", 2)[2]
    return CHANNEL_COLORS.get(key, "black")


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


@dataclass(frozen=True)
class Figure:
    """BR of one particle vs ``x``; one figure per value of ``per`` (or one in all).

    With several models the figure gets one panel per model.
    """
    particle: str                  # column tag: h, H, A, C
    channels: tuple[str, ...]      # CSV columns to draw
    x: str = "mA"
    per: str | None = "tanb"
    logy: bool = False
    vlines: tuple[float, ...] = ()  # dotted vertical lines, e.g. m_t

    def filename(self, per_value=None, model=None) -> str:
        name = f"br_{PARTICLE_FILE[self.particle]}_vs_{self.x}"
        if self.per is not None:
            name += f"_{self.per}{per_value:g}"
        if model is not None:
            name += f"_{model}"
        return name + ".png"


_THEORY_CHECKS = ("stability", "unitarity", "perturbativity")


def _shade_failed_checks(ax, x, data):
    """Shade x where the point fails a tree-level theory check.

    The calculators happily return branching ratios for points that are not
    theoretically consistent; without this they look like the rest of the curve.
    """
    failed = np.zeros(len(data), dtype=bool)
    for check in _THEORY_CHECKS:
        failed |= data[check] == 0
    labelled = False
    for i in np.where(failed)[0]:
        lo = x[i - 1] if i > 0 else x[i]
        hi = x[i + 1] if i + 1 < len(x) else x[i]
        ax.axvspan(0.5 * (lo + x[i]), 0.5 * (x[i] + hi), color="firebrick",
                   alpha=0.12, lw=0, label=None if labelled else "fails theory check")
        labelled = True


def _draw_panel(ax, fig_spec: Figure, data):
    order = np.argsort(data[fig_spec.x])
    data = data[order]
    x = data[fig_spec.x]
    for col in fig_spec.channels:
        y = data[col]
        label = channel_label(col)
        if y.max() < 1e-15:
            ax.plot([], [], "-", color="lightgray", lw=1, label=f"{label} (=0)")
            continue
        ls = "--" if col == "br_t_bC" else "-"
        ax.plot(x, y, ls, color=channel_color(col), lw=1.8, label=label)
    _shade_failed_checks(ax, x, data)
    for xv in fig_spec.vlines:
        ax.axvline(xv, color="gray", ls=":", lw=0.9, alpha=0.7)
    if fig_spec.logy:
        ax.set_yscale("log")
        ax.set_ylim(1e-4, 1.5)
    else:
        ax.set_ylim(-0.02, 1.05)
    ax.set_xlim(x.min(), x.max())
    ax.grid(alpha=0.3)


def draw(fig_spec: Figure, panels: dict, title: str, outpath: Path):
    """Draw one figure. ``panels`` maps panel title -> structured array (already
    restricted to the ``per`` value); a single panel gets no panel title."""
    set_style()
    n = len(panels)
    ncols = 1 if n == 1 else 2
    nrows = -(-n // ncols)
    size = (10, 7) if n == 1 else (14, 5 * nrows)
    fig, axes = plt.subplots(nrows, ncols, figsize=size, sharex=True, sharey=True,
                             squeeze=False)
    for ax in axes.flat[n:]:
        ax.set_visible(False)
    for ax, (panel_title, data) in zip(axes.flat, panels.items()):
        _draw_panel(ax, fig_spec, data)
        if n > 1:
            ax.set_title(panel_title, fontsize=14)
    for ax in axes[-1]:
        ax.set_xlabel(AXIS_LATEX.get(fig_spec.x, fig_spec.x))
    for ax in axes[:, 0]:
        ax.set_ylabel("BR")
    axes[0, 0].legend(fontsize=9 if n > 1 else 10, ncol=2, loc="best")
    fig.suptitle(title, fontsize=15)
    outpath.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(outpath, format="png", dpi=300)
    plt.close(fig)
