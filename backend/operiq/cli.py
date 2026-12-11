"""Command line: ``python -m operiq generate | run``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import dataset_io, evidence, generator, pipeline, timeutil


def _generate(args) -> int:
    cfg = generator.GeneratorConfig(seed=args.seed)
    dataset, truth = generator.generate(cfg)
    dataset_io.write_dataset(dataset, args.out)
    dataset_io.write_truth(truth, args.truth_out)
    print(f"Wrote SYNTHETIC dataset {dataset['dataset_id']} to {args.out} "
          f"({len(dataset['batches'])} batches).")
    print(f"Wrote ground truth and manifest to {args.truth_out} (not read by the pipeline).")
    print(f"Monitored week: {cfg.monitored_week_start}; suggested --as-of {cfg.default_as_of}")
    return 0


def _run(args) -> int:
    try:
        raw = dataset_io.read_dataset(args.dataset)
        as_of = timeutil.parse_instant(args.as_of)
        week = timeutil.parse_date(args.week_start) if args.week_start else None
        output = pipeline.run(raw, args.branch, as_of, week)
    except (dataset_io.DatasetFormatError, pipeline.PipelineError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    name = f"{args.branch}_{output.detection.week_start.isoformat()}"
    (out / f"{name}.evidence.json").write_text(evidence.package_json(output.package),
                                               encoding="utf-8", newline="\n")
    (out / f"{name}.report.md").write_text(output.report_markdown, encoding="utf-8", newline="\n")
    print(f"{args.branch} week {output.detection.week_start}: {output.detection.status}")
    print(f"Wrote {out / (name + '.report.md')}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="operiq", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate", help="generate the synthetic development dataset")
    gen.add_argument("--out", required=True, help="dataset directory")
    gen.add_argument("--truth-out", required=True, help="separate directory for ground truth")
    gen.add_argument("--seed", type=int, default=generator.GeneratorConfig.seed)
    gen.set_defaults(func=_generate)
    run = sub.add_parser("run", help="run the pipeline on a dataset")
    run.add_argument("--dataset", required=True)
    run.add_argument("--branch", required=True)
    run.add_argument("--as-of", required=True, help="ISO 8601 instant with offset, e.g. 2026-05-25T06:00:00Z")
    run.add_argument("--week-start", help="Monday of the week (default: last complete week)")
    run.add_argument("--out", required=True)
    run.set_defaults(func=_run)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
