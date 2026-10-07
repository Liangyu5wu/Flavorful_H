"""Validation shared by every scan.

Two kinds of check:

* internal  -- needs no reference: BR sums must be 1, and which points fail
               the tree-level theory checks.
* reference -- our CSV against an external table, matched point by point on
               the input parameters. Optionally also recomputes directly at
               reference points that are not on our grid (e.g. away from
               alignment, where the benchmark grid cannot test H -> hh at all).
"""

import inspect
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

from .pipeline import INPUT_COLUMNS, OUTPUT_COLUMNS, compute_many, rows_to_array
from .plotting import AXIS_LATEX, channel_label, set_style
from .thdm import CHECK_COLUMNS, DATA_ROOT

# Inputs a reference point is matched on. Not m12_2: the ATLAS ntuple stores it
# rounded to ~5e-6, and it is a function of (mA, tanb) in every benchmark anyway.
MATCH_KEYS = ("mh", "mH", "mA", "mHp", "cba", "tanb")
_NOT_COMPARED = set(INPUT_COLUMNS) | set(CHECK_COLUMNS)


@dataclass(frozen=True)
class Reference:
    """An external table to validate against.

    ``load(path)`` must return {column: array} in OUR column names, so that
    every shared column is compared without a per-scan mapping here.
    """
    files: dict[str, str]                      # model -> path under data/
    load: Callable
    panels: dict[str, tuple[str, ...]]         # job -> columns drawn as heatmaps
    # Optional: ref -> mask of reference points to recompute directly.
    recompute: Callable | None = None
    source: str = "ATLAS"
    heat_axes: tuple[str, str] = ("mA", "tanb")
    _cache: dict = field(default_factory=dict, compare=False, repr=False)

    def get(self, model: str):
        if model not in self.files:
            return None
        if model not in self._cache:
            path = DATA_ROOT / self.files[model]
            if not path.exists():
                print(f"  [skip] reference {path} not found")
                return None
            self._cache[model] = self.load(path)
        return self._cache[model]


def _label(col: str) -> str:
    return channel_label(col) if col.startswith("br_") else col


# --- internal ------------------------------------------------------------------

def internal_checks(ours) -> list[str]:
    lines = []
    sums = [c for c in ours.dtype.names if c.startswith("br_") and c.endswith("_sum")]
    if sums:
        dev = max(np.abs(1.0 - ours[c]).max() for c in sums)
        lines.append(f"BR sums ({', '.join(sums)}): max |1 - sum| = {dev:.1e}")
    failed = np.zeros(len(ours), dtype=bool)
    for c in CHECK_COLUMNS:
        failed |= ours[c] != 1
    if failed.any():
        pts = ", ".join(f"(mA={r['mA']:g}, tanb={r['tanb']:g})" for r in ours[failed][:8])
        more = f" ... +{failed.sum() - 8}" if failed.sum() > 8 else ""
        lines.append(f"theory checks: {failed.sum()}/{len(ours)} points fail: {pts}{more}")
    else:
        lines.append(f"theory checks: all {len(ours)} points pass")
    return lines


# --- against a reference -------------------------------------------------------

def match(ref: dict, ours) -> tuple[np.ndarray, np.ndarray, int]:
    """Index pairs (ref, ours) with identical inputs, and how many were ambiguous."""
    keys = [k for k in MATCH_KEYS if k in ref and k in ours.dtype.names]
    ia, io, ambiguous = [], [], 0
    for i in range(len(ours)):
        mask = np.ones(len(ref[keys[0]]), dtype=bool)
        for k in keys:
            mask &= np.isclose(ref[k], ours[k][i], rtol=1e-9, atol=1e-9)
        j = np.flatnonzero(mask)
        if len(j):
            ambiguous += len(j) > 1
            ia.append(j[0])
            io.append(i)
    return np.array(ia, dtype=int), np.array(io, dtype=int), ambiguous


def compare_columns(ref: dict, ours, ia, io) -> list[str]:
    """Max relative difference on every column present in both, worst first."""
    shared = [c for c in ours.dtype.names if c in ref and c not in _NOT_COMPARED]
    checked, untestable = [], []
    for c in shared:
        r = np.asarray(ref[c][ia], dtype=float)
        v = ours[c][io]
        mask = np.abs(r) > 1e-15
        if not mask.any():
            untestable.append(c)
            continue
        checked.append(((np.abs(v[mask] - r[mask]) / np.abs(r[mask])).max(), c))
    checked.sort(reverse=True)
    lines = []
    if checked:
        lines.append(f"{len(checked)} shared columns: max |rel diff| = {checked[0][0]:.1e}"
                     f"  (worst {checked[0][1]})")
        lines.append("  " + ", ".join(f"{c} {d:.1e}" for d, c in checked))
    if untestable:
        lines.append(f"{len(untestable)} identically zero in the reference, untestable "
                     f"here: {', '.join(untestable)}")
    agree = [(c, int((np.asarray(ref[c][ia]).astype(int) == ours[c][io].astype(int)).sum()))
             for c in CHECK_COLUMNS if c in ref and c in ours.dtype.names]
    if agree:
        lines.append("theory checks agree: " + ", ".join(f"{c} {n}/{len(ia)}" for c, n in agree))
    return lines


def heatmap(ref: dict, ours, ia, io, columns, axes, title, outpath):
    """|ours - ref| / ref on the (x, y) grid. White = exact, grey = no reference."""
    set_style()
    xk, yk = axes
    xs, ys = np.unique(ours[xk][io]), np.unique(ours[yk][io])
    cmap = plt.cm.inferno_r.copy()
    cmap.set_bad("lightgray")
    cmap.set_under("white")
    ncols = 2
    nrows = -(-len(columns) // ncols)
    fig, axs = plt.subplots(nrows, ncols, figsize=(12, 4.5 * nrows), sharex=True,
                            sharey=True, squeeze=False, constrained_layout=True)
    fig.suptitle(title, fontsize=15)
    for ax in axs.flat[len(columns):]:
        ax.set_visible(False)
    im = None
    for ax, col in zip(axs.flat, columns):
        Z = np.full((len(ys), len(xs)), np.nan)
        for a, o in zip(ia, io):
            r = ref[col][a]
            if r > 1e-15:
                Z[np.searchsorted(ys, ours[yk][o]),
                  np.searchsorted(xs, ours[xk][o])] = abs(ours[col][o] - r) / r
        # LogNorm masks 0, which would then look like "no reference"; send exact
        # agreement below vmin so it lands in the set_under colour instead.
        Z_plot = np.ma.masked_invalid(np.where(Z == 0.0, 1e-30, Z))
        im = ax.pcolormesh(xs, ys, Z_plot, shading="nearest",
                           norm=LogNorm(vmin=1e-9, vmax=1e-2), cmap=cmap)
        worst = np.nanmax(Z) if np.isfinite(Z).any() else np.nan
        ax.set_title(f"{_label(col)}   (max {worst:.1e})", fontsize=13)
    for ax in axs[-1]:
        ax.set_xlabel(AXIS_LATEX.get(xk, xk))
    for ax in axs[:, 0]:
        ax.set_ylabel(AXIS_LATEX.get(yk, yk))
    fig.colorbar(im, ax=axs, label=r"|$\Delta$ / ref|", shrink=0.85)
    outpath.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(outpath, format="png", dpi=300)
    plt.close(fig)


def recompute_at_reference(scan, model, ref: dict, n: int, seed: int = 0):
    """Run the scan's own benchmark directly at (a sample of) reference points.

    Returns (ia, ours, n_rejected). The benchmark is called with whichever of
    its arguments the reference carries, so a point is built exactly as a grid
    point would be.
    """
    mask = scan.reference.recompute(ref)
    idx = np.flatnonzero(mask)
    if n < len(idx):
        idx = np.sort(np.random.default_rng(seed).choice(idx, n, replace=False))
    params = [p for p in inspect.signature(scan.benchmark).parameters if p != "model"]
    points = [scan.benchmark(model, **{p: float(ref[p][i]) for p in params if p in ref})
              for i in idx]
    results = compute_many("br", points)
    keep = [k for k, r in enumerate(results) if r is not None]
    ours = rows_to_array([results[k] for k in keep], INPUT_COLUMNS + OUTPUT_COLUMNS["br"])
    return idx[keep], ours, len(idx) - len(keep)
