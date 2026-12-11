"""Shared builders for tests. All data here is synthetic."""

from __future__ import annotations

import copy
from datetime import date, timedelta
from decimal import Decimal

from operiq import config


def sale(record_id="S1", branch="B1", event_at="2026-03-02T10:00:00Z", lines=None, **extra):
    record = {
        "record_type": "sale", "record_id": record_id, "branch_id": branch,
        "event_at": event_at, "source_recorded_at": event_at,
        "lines": lines if lines is not None else [{"line_id": f"{record_id}-L1", "product_id": "P01",
                                                 "quantity": 2, "unit_price": "5.00"}],
    }
    record.update(extra)
    return record


def ret(record_id="R1", branch="B1", event_at="2026-03-03T10:00:00Z", refund="5.00",
        original="S1", unlinked=None, lines=None, **extra):
    record = {
        "record_type": "return", "record_id": record_id, "branch_id": branch,
        "event_at": event_at, "source_recorded_at": event_at, "refund_amount": refund,
        "lines": lines if lines is not None else [{"line_id": f"{record_id}-L1", "product_id": "P01", "quantity": 1}],
    }
    if original is not None:
        record["original_sale_id"] = original
    if unlinked is not None:
        record["unlinked_reason"] = unlinked
    record.update(extra)
    return record


def batch(batch_id, ingested_at, *records):
    return {"batch_id": batch_id, "ingested_at": ingested_at, "records": list(records)}


def dataset(*batches, branches=None, coverage=None, **header):
    base = {
        "dataset_id": "SYN-TEST", "contract_version": config.CONTRACT_VERSION,
        "synthetic": True, "currency": config.SYNTHETIC_CURRENCY,
        "branches": branches if branches is not None else [{"branch_id": "B1", "timezone": "Europe/Lisbon"}],
        "coverage": coverage if coverage is not None else [{
            "branch_id": "B1", "data_group": config.SALES_AND_RETURNS,
            "start_date": "2026-01-05", "complete_through": "2026-12-27"}],
        "batch_order": [b["batch_id"] for b in batches],
        "batches": list(batches),
    }
    base.update(header)
    return copy.deepcopy(base)


def week_series(values, start=date(2026, 1, 5)):
    """Daily series from per-week values: each int is that week's value on every day,
    each list/tuple holds seven daily values. Returns (series, coverage_start, through)."""
    series, day = {}, start
    for week_value in values:
        days = week_value if isinstance(week_value, (list, tuple)) else [week_value] * 7
        for value in days:
            series[day] = Decimal(value)
            day += timedelta(days=1)
    return series, start, day - timedelta(days=1)


def varied_weeks(count):
    """Deterministic non-constant series so the spread of errors is non-zero."""
    return [[100 + (w * 7 + d * 3) % 13 for d in range(7)] for w in range(count)]
