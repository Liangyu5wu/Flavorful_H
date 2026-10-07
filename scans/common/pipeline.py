"""The one pipeline every scan runs through.

    config.py: grid x benchmark  ->  Point  ->  compute()  ->  CSV row

A scan is pure configuration (a Scan object in scans/<name>/config.py). This
module owns the loop: build every Point on the grid, run the calculator on
each in parallel, write one CSV per (job, model). Every CSV row starts with
the full set of inputs (INPUT_COLUMNS), so a file describes its own points.
"""

import csv
import itertools
import math
import os
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .constants import LAMBDA6, LAMBDA7
from .thdm import (
    BR_COLUMNS, OUTPUT_ROOT, XSEC_COLUMNS,
    calc_point_flavorful, calc_point_full, calc_xsec,
)

INPUT_COLUMNS = ["mh", "mH", "mA", "mHp", "cba", "tanb", "m12_2"]
OUTPUT_COLUMNS = {"br": BR_COLUMNS, "xsec": XSEC_COLUMNS}
MAX_WORKERS = 32


@dataclass
class Point:
    """One 2HDM parameter point, in the physical basis.

    Exactly one of ``yukawa`` (Z2 type number, 1-4) and ``rho`` (flavourful
    texture: diag_up, diag_down, diag_lepton, off_up, off_down, off_lepton)
    is set.

    cos(beta-alpha) rather than sin(beta-alpha) is the input, because the
    2HDMC interface takes sin(beta-alpha) and reconstructs the POSITIVE root
    of cos(beta-alpha). A negative value is therefore unreachable -- asking
    for it would silently return the positive-branch answer, wrong by O(10)
    in the h/H sector -- so it is rejected here instead.
    """
    mh: float
    mH: float
    mA: float
    mHp: float
    cba: float
    tanb: float
    m12_2: float
    yukawa: int | None = None
    rho: tuple | None = None
    l6: float = LAMBDA6
    l7: float = LAMBDA7

    def __post_init__(self):
        for name in (*INPUT_COLUMNS, "l6", "l7"):
            setattr(self, name, float(getattr(self, name)))
        if not 0.0 <= self.cba <= 1.0:
            raise ValueError(f"cos(beta-alpha) = {self.cba}: only [0, 1] is "
                             "reachable through 2HDMC's sin(beta-alpha) input")
        if (self.yukawa is None) == (self.rho is None):
            raise ValueError("set exactly one of yukawa and rho")

    @property
    def sba(self) -> float:
        # In double precision from cba: a rounded sba (as stored in the ATLAS
        # ntuple) costs two orders of magnitude in agreement.
        return math.sqrt(1.0 - self.cba**2)

    def inputs(self) -> dict:
        return {c: getattr(self, c) for c in INPUT_COLUMNS}


def compute(kind: str, p: Point) -> dict | None:
    """Run one calculation on one point. Keys: INPUT_COLUMNS + OUTPUT_COLUMNS[kind].

    Returns None when 2HDMC rejects the point or the run times out.
    """
    common = (p.mh, p.mH, p.mA, p.mHp, p.sba)
    if kind == "br":
        if p.rho is None:
            res = calc_point_full(*common, p.l6, p.l7, p.m12_2, p.tanb, p.yukawa)
        else:
            res = calc_point_flavorful(*common, p.l6, p.l7, p.m12_2, p.tanb, *p.rho)
    elif kind == "xsec":
        if p.rho is not None:
            raise ValueError("SusHi knows only the Z2 Yukawa types, not a rho texture")
        res = calc_xsec(*common, p.m12_2, p.tanb, p.yukawa)
    else:
        raise ValueError(f"unknown calculation {kind!r}")
    return None if res is None else {**p.inputs(), **res}


def _compute_star(args):
    return compute(*args)


def compute_many(kind: str, points: list[Point]) -> list[dict | None]:
    """compute() over many points in parallel, results in input order."""
    workers = min(os.cpu_count() or 4, MAX_WORKERS, max(len(points), 1))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(_compute_star, [(kind, p) for p in points]))


@dataclass(frozen=True)
class Job:
    """One calculation over one grid. ``grid`` maps benchmark argument -> values."""
    kind: str                      # "br" or "xsec"
    grid: dict[str, list]


@dataclass(frozen=True)
class Scan:
    name: str                      # output/<name>/
    title: str                     # shown on plots
    models: tuple[str, ...]        # one CSV per model per job
    benchmark: Callable[..., Point]  # benchmark(model, **grid point) -> Point
    jobs: dict[str, Job]
    figures: tuple = ()            # plotting.Figure
    reference: object = None       # validate.Reference, or None
    model_labels: dict[str, str] = field(default_factory=dict)

    def label(self, model: str) -> str:
        return self.model_labels.get(model, model)

    def csv_path(self, job: str, model: str) -> Path:
        return OUTPUT_ROOT / self.name / "csv" / f"{job}_{model}.csv"

    def plot_dir(self, kind: str) -> Path:
        return OUTPUT_ROOT / self.name / "plots" / kind

    def points(self, job: str, model: str) -> list[Point]:
        grid = self.jobs[job].grid
        keys = list(grid)
        return [self.benchmark(model, **dict(zip(keys, values)))
                for values in itertools.product(*grid.values())]


def run(scan: Scan, job: str, model: str) -> Path:
    """Compute every grid point of one job for one model and write the CSV."""
    kind = scan.jobs[job].kind
    points = scan.points(job, model)
    results = compute_many(kind, points)
    rows = [r for r in results if r is not None]

    out = scan.csv_path(job, model)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=INPUT_COLUMNS + OUTPUT_COLUMNS[kind],
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"[{scan.name}/{job}/{model}] {len(rows)} pts -> {out} "
          f"({len(points) - len(rows)} rejected by 2HDMC)")
    return out


def load(scan: Scan, job: str, model: str):
    """A written CSV as a numpy structured array, or None if not run yet."""
    path = scan.csv_path(job, model)
    if not path.exists():
        return None
    return np.genfromtxt(path, delimiter=",", names=True)


def rows_to_array(rows: list[dict], columns: list[str]):
    """Result dicts as a structured array shaped like load() output."""
    return np.array([tuple(r[c] for c in columns) for r in rows],
                    dtype=[(c, float) for c in columns])
