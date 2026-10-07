"""Single entry point for every scan.

    python -m scans list                         # scans, models, jobs, grid sizes
    python -m scans run      <scan|all> [--model M] [--job J]
    python -m scans plot     <scan|all> [--model M]
    python -m scans validate <scan|all> [--model M] [--nonaligned N]
    python -m scans reproduce [<scan|all>]       # run -> plot -> validate

Each scan is one config file, scans/<scan>/config.py, defining SCAN.
"""

import argparse
import importlib
from pathlib import Path

import numpy as np

from .common import pipeline, plotting, validate

# Every scans/<name>/config.py is a scan; nothing to register.
SCAN_NAMES = tuple(sorted(p.parent.name for p in Path(__file__).parent.glob("*/config.py")))


def get_scan(name) -> pipeline.Scan:
    return importlib.import_module(f".{name}.config", __package__).SCAN


def _models(scan, model):
    if model is None:
        return scan.models
    if model not in scan.models:
        raise SystemExit(f"{scan.name}: unknown model {model!r}; choose from {scan.models}")
    return (model,)


def cmd_list(args):
    for name in SCAN_NAMES:
        scan = get_scan(name)
        print(f"{name}: {scan.title}")
        print(f"  models: {', '.join(scan.models)}")
        for job_name, job in scan.jobs.items():
            axes = " x ".join(f"{k}[{len(v)}]" for k, v in job.grid.items())
            n = int(np.prod([len(v) for v in job.grid.values()]))
            print(f"  job {job_name:5s} ({job.kind}): {axes} = {n} points/model")
        ref = scan.reference
        print(f"  reference: {', '.join(ref.files) if ref else 'none'}")


def cmd_run(args):
    for scan in args.scans:
        jobs = [args.job] if args.job else list(scan.jobs)
        for job in jobs:
            if job not in scan.jobs:
                print(f"[{scan.name}] has no job {job!r}, skipping")
                continue
            for model in _models(scan, args.model):
                pipeline.run(scan, job, model)


def cmd_plot(args):
    for scan in args.scans:
        models = _models(scan, args.model)
        data = {m: pipeline.load(scan, "br", m) for m in models}
        missing = [m for m, d in data.items() if d is None]
        if missing:
            print(f"[{scan.name}] no BR CSV for {', '.join(missing)}: "
                  f"run `python -m scans run {scan.name}` first")
        data = {m: d for m, d in data.items() if d is not None}
        if not data:
            continue
        suffix = models[0] if args.model else None
        out_dir = scan.plot_dir("summary")
        n = 0
        for fig in scan.figures:
            if fig.per is None:
                slices = [(None, {scan.label(m): d for m, d in data.items()})]
            else:
                values = np.unique(np.concatenate([d[fig.per] for d in data.values()]))
                slices = [(v, {scan.label(m): d[np.isclose(d[fig.per], v)]
                               for m, d in data.items()}) for v in values]
            for value, panels in slices:
                title = scan.title
                if value is not None:
                    title += ",  " + plotting.value_label(fig.per, value)
                plotting.draw(fig, panels, title, out_dir / fig.filename(value, suffix))
                n += 1
        print(f"[{scan.name}] {n} figures -> {out_dir}/")


def cmd_validate(args):
    for scan in args.scans:
        ref_spec = scan.reference
        for model in _models(scan, args.model):
            ref = ref_spec.get(model) if ref_spec else None
            for job in scan.jobs:
                ours = pipeline.load(scan, job, model)
                if ours is None:
                    continue
                tag = f"[{scan.name}/{job}/{model}]"
                if scan.jobs[job].kind == "br":
                    for line in validate.internal_checks(ours):
                        print(f"{tag} {line}")
                if ref is None or job not in ref_spec.panels:
                    continue
                ia, io, amb = validate.match(ref, ours)
                print(f"{tag} vs {ref_spec.source}: matched {len(ia)}/{len(ours)} points"
                      + (f" ({amb} ambiguous)" if amb else ""))
                if not len(ia):
                    continue
                for line in validate.compare_columns(ref, ours, ia, io):
                    print(f"{tag}   {line}")
                validate.heatmap(
                    ref, ours, ia, io, ref_spec.panels[job], ref_spec.heat_axes,
                    f"{scan.label(model)}: |ours - {ref_spec.source}| / {ref_spec.source}",
                    scan.plot_dir("validate") / f"validate_{job}_{model}.png")
            if ref is not None and ref_spec.recompute is not None and args.nonaligned:
                ia, ours, rejected = validate.recompute_at_reference(
                    scan, model, ref, args.nonaligned)
                tag = f"[{scan.name}/recompute/{model}]"
                print(f"{tag} {len(ia)} reference points recomputed directly"
                      + (f" ({rejected} rejected by 2HDMC)" if rejected else ""))
                for line in validate.compare_columns(ref, ours, np.asarray(ia),
                                                     np.arange(len(ours))):
                    print(f"{tag}   {line}")


def cmd_reproduce(args):
    args.job = None
    cmd_run(args)
    cmd_plot(args)
    cmd_validate(args)


def main():
    parser = argparse.ArgumentParser(prog="python -m scans", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(func=cmd_list)

    def add(name, func, scan_optional=False):
        p = sub.add_parser(name)
        p.add_argument("scan", choices=[*SCAN_NAMES, "all"],
                       nargs="?" if scan_optional else None,
                       default="all" if scan_optional else None)
        p.add_argument("--model", default=None)
        p.set_defaults(func=func)
        return p

    add("run", cmd_run).add_argument("--job", default=None, help="e.g. br or xsec")
    add("plot", cmd_plot)
    for name, func, optional in (("validate", cmd_validate, False),
                                 ("reproduce", cmd_reproduce, True)):
        add(name, func, optional).add_argument(
            "--nonaligned", type=int, default=150, metavar="N",
            help="also recompute N random cos(beta-alpha)>0 reference points "
                 "(0 to skip; default %(default)s)")

    args = parser.parse_args()
    if hasattr(args, "scan"):
        names = SCAN_NAMES if args.scan == "all" else (args.scan,)
        args.scans = [get_scan(n) for n in names]
    args.func(args)


if __name__ == "__main__":
    main()
