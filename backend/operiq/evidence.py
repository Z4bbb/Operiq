"""Evidence package: every number the report may state, with a stable ID.

The package is the only input to the report. It is deterministic (no wall-clock
time, sorted keys) and every figure is traceable: day totals list the source
record IDs with their batch and ingestion time; baseline values name the exact
dates they came from. Money is serialized as fixed two-decimal strings.
"""

from __future__ import annotations

import json
from datetime import timedelta
from decimal import ROUND_HALF_EVEN, Decimal

from . import __version__, config, timeutil
from .detector import DetectionResult

PACKAGE_VERSION = "m1-2"
_CENT = Decimal("0.01")


def money(value: Decimal) -> str:
    return str(value.quantize(_CENT, rounding=ROUND_HALF_EVEN))


def _ratio(value: Decimal | None, places: str = "0.01") -> str | None:
    return None if value is None else str(value.quantize(Decimal(places), rounding=ROUND_HALF_EVEN))


def build_package(*, conformance, branch_id: str, detection: DetectionResult, series: dict,
                  contribs: dict, cfg: config.AnalyticsConfig, input_sha256: str) -> dict:
    bounds = conformance.coverage.get(branch_id)
    week = detection.week_start
    week_dates = [week + timedelta(days=i) for i in range(7)]
    items: list = []

    def add(evidence_id: str, kind: str, **data) -> str:
        items.append({"id": evidence_id, "kind": kind, **data})
        return evidence_id

    add("EV-DATASET", "dataset", dataset_id=conformance.dataset_id,
        snapshot_id=conformance.snapshot_id, contract_version=conformance.contract_version,
        synthetic=conformance.synthetic, currency=config.SYNTHETIC_CURRENCY,
        as_of=timeutil.format_instant(conformance.as_of) if conformance.as_of else None,
        branch_id=branch_id, branch_timezone=conformance.branches[branch_id],
        input_sha256=input_sha256)
    summary = conformance.summary()
    # Batches outside the as-of view must not influence an as-of result.
    del summary["batches_after_as_of"]
    add("EV-CONFORMANCE", "conformance", **summary)
    add("EV-COVERAGE", "coverage", data_group=config.SALES_AND_RETURNS,
        start_date=bounds[0].isoformat() if bounds else None,
        complete_through=bounds[1].isoformat() if bounds else None,
        complete_weeks=conformance.complete_weeks[branch_id],
        uncovered_dates=[d.isoformat() for d in week_dates
                         if not bounds or not bounds[0] <= d <= bounds[1]],
        declarations=[{"batch_id": d.batch_id, "start_date": d.start_date.isoformat(),
                       "complete_through": d.complete_through.isoformat(),
                       "ingested_at": timeutil.format_instant(d.ingested_at)}
                      for d in conformance.coverage_declarations if d.branch_id == branch_id])

    if detection.current is not None:
        cur = detection.current
        week_days = []
        for i in range(7):
            day = week + timedelta(days=i)
            expected = cur.per_weekday[i]["median"]
            records = contribs.get(day, [])
            week_days.append({
                "date": day.isoformat(), "weekday": i,
                "actual": money(series[day]), "expected": money(expected),
                "difference": money(series[day] - expected),
                "records": [{"record_id": c.record_id, "type": c.record_type,
                             "amount": money(c.amount), "batch_id": c.batch_id,
                             "ingested_at": c.ingested_at} for c in records],
            })
        add("EV-WEEK", "monitored_week", week_start=week.isoformat(),
            week_end=(week + timedelta(days=6)).isoformat(),
            actual=money(cur.actual), expected=money(cur.expected), error=money(cur.error),
            days=week_days)
        add("EV-BASELINE", "baseline", method="median of the same weekday over the previous "
            f"{cfg.baseline_weeks} weeks, summed",
            weekdays=[{"weekday": w["weekday"], "median": money(w["median"]),
                       "sources": [{"date": d.isoformat(), "net": money(v), "records": len(contribs.get(d, []))}
                                   for d, v in zip(w["source_dates"], w["source_values"])]}
                      for w in cur.per_weekday])
        add("EV-ERRORS", "rolling_origin_errors", errors=[
            {"week_start": e.week_start.isoformat(), "actual": money(e.actual),
             "expected": money(e.expected), "error": money(e.error)} for e in detection.errors])

    add("EV-DETECTION", "detection", status=detection.status, reason=detection.reason or None,
        history_weeks=detection.history_weeks, spread=_ratio(detection.spread),
        score=_ratio(detection.score), deviation_pct=_ratio(detection.deviation_pct, "0.0001"),
        score_exceeded=detection.score_exceeded,
        materiality_exceeded=detection.materiality_exceeded,
        bias=_ratio(detection.bias), bias_warning=detection.bias_warning,
        investigate=detection.investigate, config=cfg.as_dict())

    return {
        "package_version": PACKAGE_VERSION,
        "operiq_version": __version__,
        "synthetic": True,
        "branch_id": branch_id,
        "week_start": week.isoformat(),
        "status": detection.status,
        "evidence": items,
    }


def evidence_by_id(package: dict) -> dict:
    return {item["id"]: item for item in package["evidence"]}


def package_json(package: dict) -> str:
    return json.dumps(package, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
