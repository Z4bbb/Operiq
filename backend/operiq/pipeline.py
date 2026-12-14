"""End-to-end run: raw dataset -> conformance -> net sales -> detection -> evidence -> report."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from . import config, dataset_io, detector, evidence, netsales, report, timeutil
from .conformance import ConformanceResult, validate_dataset


class PipelineError(RuntimeError):
    """The run cannot proceed (unusable dataset, unknown branch)."""


@dataclass
class RunOutput:
    conformance: ConformanceResult
    detection: detector.DetectionResult
    package: dict
    report_markdown: str


def last_complete_week(as_of: datetime, zone_name: str) -> date:
    """Monday of the most recent Monday-Sunday week that ended before ``as_of`` (local)."""
    local_today = timeutil.business_date(as_of, zone_name)
    return timeutil.week_start(local_today) - timedelta(days=7)


def run(raw_dataset: dict, branch_id: str, as_of: datetime, week_start: date | None = None,
        cfg: config.AnalyticsConfig = config.DEFAULT_CONFIG) -> RunOutput:
    conformance = validate_dataset(raw_dataset, as_of)
    if not conformance.usable:
        raise PipelineError("dataset failed contract validation: " + "; ".join(conformance.dataset_errors))
    return run_conformed(conformance, branch_id, as_of, week_start, cfg,
                         dataset_io.dataset_sha256(as_of_view(raw_dataset, conformance)))


def as_of_view(raw_dataset: dict, conformance: ConformanceResult) -> dict:
    """The part of the raw dataset the run could see, so that provenance does not
    change when later batches are appended."""
    view = {k: v for k, v in raw_dataset.items() if k not in ("batches", "batch_order")}
    batches = raw_dataset.get("batches") or []
    view["batches"] = [batches[i] for i in conformance.view_positions]
    return view


def net_sales_series(conformance: ConformanceResult, branch_id: str) -> tuple[dict, dict]:
    """``(contributions_by_day, daily_series)``. The series holds only dates inside
    effective coverage: a date outside it is absent (unknown), never zero."""
    contribs = netsales.contributions_by_day(conformance.accepted, branch_id)
    bounds = conformance.coverage.get(branch_id)
    return contribs, netsales.daily_series(contribs, *bounds) if bounds else {}


def run_conformed(conformance: ConformanceResult, branch_id: str, as_of: datetime,
                  week_start: date | None, cfg: config.AnalyticsConfig,
                  input_sha256: str) -> RunOutput:
    """Run analytics on an already-validated dataset (file or database source)."""
    if conformance.as_of != as_of:
        raise PipelineError("the conformance result was computed for a different as-of time")
    if branch_id not in conformance.branches:
        raise PipelineError(f"unknown branch {branch_id!r}")
    if week_start is None:
        week_start = last_complete_week(as_of, conformance.branches[branch_id])

    cov_start, cov_through = conformance.coverage.get(branch_id, (None, None))
    contribs, series = net_sales_series(conformance, branch_id)
    detection = detector.detect(series, cov_start, cov_through, week_start, cfg)
    package = evidence.build_package(
        conformance=conformance, branch_id=branch_id, detection=detection, series=series,
        contribs=contribs, cfg=cfg, input_sha256=input_sha256)
    return RunOutput(conformance, detection, package, report.render_report(package))
