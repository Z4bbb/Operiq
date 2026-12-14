"""Reproducible synthetic data generator (Milestone 1, one scenario).

Everything produced here is SYNTHETIC and labeled so. The generator is
deterministic: the same ``GeneratorConfig`` always yields byte-identical
output. Only integer random draws are used (no floating-point sampling) so the
result does not depend on the platform's math library.

Two outputs are kept strictly apart (ADR-0005, engineering expectations):

- the **dataset**, the only thing the pipeline ever reads; and
- the **ground truth** and manifest (seed, scenario, injected deviation),
  which are written to a separate location and never read by the pipeline.

Coverage: each nightly batch declares every branch complete through the previous
day, up to the last generated day. A few sales are deliberately late, so they can
arrive after their day was declared complete: a declaration is the source's
assertion, not a guarantee (Q-S9).

Scenario ``sales_shortfall``: the first configured branch loses a share of its
transactions on several days of the final week. The other branch is an
unaffected control. Milestone 1 injects the shortfall as reduced transaction
volume only; it carries no inventory cause, because the inventory path is
Milestone 2.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from . import config, timeutil

GENERATOR_VERSION = "0.2.0"
SCENARIO_NAME = "sales_shortfall"

# Fixed synthetic catalogue (price per unit, in the synthetic currency).
PRODUCT_PRICES = {
    "P01": "4.50", "P02": "7.90", "P03": "12.00", "P04": "15.25",
    "P05": "19.99", "P06": "24.00", "P07": "3.20", "P08": "9.75",
    "P09": "29.90", "P10": "6.40", "P11": "11.10", "P12": "34.50",
}
# Typical transactions per day, Monday to Sunday.
WEEKDAY_BASE_TRANSACTIONS = (22, 20, 21, 24, 30, 38, 26)


@dataclass(frozen=True)
class GeneratorConfig:
    seed: int = 20260101
    start: date = date(2026, 1, 5)  # must be a Monday
    weeks: int = 20  # the last week is the monitored week
    branches: tuple = (("B01", "Europe/Lisbon"), ("B02", "Europe/Berlin"))
    # Branch that suffers the shortfall in the last week; None = no scenario.
    shortfall_branch: str | None = "B01"
    shortfall_weekdays: tuple = (2, 3, 4, 5, 6)  # Wed..Sun (Monday = 0)
    shortfall_pct: int = 45  # transactions removed on affected days
    return_rate_pct: int = 4
    late_rate_pct: int = 2  # transactions that arrive 2-3 batches late
    dataset_id: str = "SYN-M1-DEV"

    def validate(self) -> None:
        if self.start.weekday() != 0:
            raise ValueError("start must be a Monday")
        if self.weeks < config.DEFAULT_CONFIG.min_history_weeks + 1:
            raise ValueError("weeks must cover the minimum history plus the monitored week")
        if not 0 <= self.shortfall_pct <= 100:
            raise ValueError("shortfall_pct must be between 0 and 100")
        names = [b for b, _ in self.branches]
        if len(set(names)) != len(names):
            raise ValueError("branch identifiers must be unique")
        if self.shortfall_branch is not None and self.shortfall_branch not in names:
            raise ValueError("shortfall_branch is not a configured branch")

    @property
    def end(self) -> date:
        return self.start + timedelta(days=7 * self.weeks - 1)

    @property
    def monitored_week_start(self) -> date:
        return self.start + timedelta(days=7 * (self.weeks - 1))

    @property
    def default_as_of(self) -> str:
        """The morning after the monitored week, after the nightly batch."""
        return timeutil.format_instant(
            datetime.combine(self.end + timedelta(days=1), time(6, 0), tzinfo=timezone.utc)
        )


def _noise(rng: random.Random) -> int:
    return rng.randint(-2, 2) + rng.randint(-2, 2) + rng.randint(-2, 2)


def _event_time(day: date, zone_name: str, rng: random.Random) -> datetime:
    local = datetime(day.year, day.month, day.day, rng.randint(9, 19), rng.randint(0, 59),
                     rng.randint(0, 59), tzinfo=timeutil.zone(zone_name))
    return local.astimezone(timezone.utc)


def generate(cfg: GeneratorConfig = GeneratorConfig()) -> tuple[dict, dict]:
    """Return ``(dataset, truth)``. ``dataset`` is the raw pipeline input."""
    cfg.validate()
    rng = random.Random(cfg.seed)
    by_ingest_day: dict[date, list] = {}
    shortfall_days: list[str] = []
    counters = {"S": 0, "R": 0}

    for branch_id, zone_name in cfg.branches:
        returnable: list[dict] = []  # prompt (non-late) sales eligible for linked returns
        for offset in range(7 * cfg.weeks):
            day = cfg.start + timedelta(days=offset)
            weekday = day.weekday()
            n_sales = max(0, WEEKDAY_BASE_TRANSACTIONS[weekday] + _noise(rng))
            if (branch_id == cfg.shortfall_branch and day >= cfg.monitored_week_start
                    and weekday in cfg.shortfall_weekdays):
                n_sales = n_sales * (100 - cfg.shortfall_pct) // 100
                shortfall_days.append(day.isoformat())

            todays_prompt_sales: list[dict] = []
            for _ in range(n_sales):
                counters["S"] += 1
                record_id = f"{branch_id}-S-{counters['S']:06d}"
                event = _event_time(day, zone_name, rng)
                lines = []
                for k in range(rng.randint(1, 3)):
                    product = rng.choice(sorted(PRODUCT_PRICES))
                    lines.append({"line_id": f"{record_id}-L{k + 1}", "product_id": product,
                                  "quantity": rng.randint(1, 3),
                                  "unit_price": PRODUCT_PRICES[product]})
                late = rng.randint(1, 100) <= cfg.late_rate_pct
                delay = rng.randint(2, 3) if late else 0
                record = {
                    "record_type": "sale", "record_id": record_id, "branch_id": branch_id,
                    "event_at": timeutil.format_instant(event),
                    "source_recorded_at": timeutil.format_instant(
                        event + timedelta(seconds=rng.randint(0, 120))),
                    "lines": lines,
                }
                by_ingest_day.setdefault(day + timedelta(days=1 + delay), []).append(record)
                if delay == 0:
                    todays_prompt_sales.append(record)

            # Returns: a few linked to an earlier prompt sale, the rest declared unlinked.
            expected_returns = n_sales * cfg.return_rate_pct
            n_returns = expected_returns // 100 + (
                1 if rng.randint(1, 100) <= expected_returns % 100 else 0)
            for _ in range(n_returns):
                counters["R"] += 1
                record_id = f"{branch_id}-R-{counters['R']:06d}"
                event = _event_time(day, zone_name, rng)
                eligible = [s for s in returnable
                            if 0 < (day - _local_day(s, zone_name)).days <= 28]
                record = {
                    "record_type": "return", "record_id": record_id, "branch_id": branch_id,
                    "event_at": timeutil.format_instant(event),
                    "source_recorded_at": timeutil.format_instant(
                        event + timedelta(seconds=rng.randint(0, 120))),
                }
                if eligible and rng.randint(1, 100) <= 80:
                    original = rng.choice(eligible)
                    line = original["lines"][0]
                    qty = rng.randint(1, line["quantity"])
                    record["original_sale_id"] = original["record_id"]
                    product, price = line["product_id"], Decimal(line["unit_price"])
                else:
                    record["unlinked_reason"] = rng.choice(["predates_dataset", "unknown"])
                    product = rng.choice(sorted(PRODUCT_PRICES))
                    qty, price = 1, Decimal(PRODUCT_PRICES[product])
                record["lines"] = [{"line_id": f"{record_id}-L1", "product_id": product,
                                    "quantity": qty}]
                record["refund_amount"] = str((price * qty).quantize(Decimal("0.01")))
                by_ingest_day.setdefault(day + timedelta(days=1), []).append(record)

            returnable.extend(todays_prompt_sales)

    nightly = {cfg.start + timedelta(days=k) for k in range(1, 7 * cfg.weeks + 1)}
    batches = []
    for ingest_day in sorted(nightly | set(by_ingest_day)):
        records = sorted(by_ingest_day.get(ingest_day, []), key=lambda r: r["record_id"])
        through = min(ingest_day - timedelta(days=1), cfg.end).isoformat()
        batches.append({
            "batch_id": f"BATCH-{ingest_day.isoformat()}",
            "ingested_at": timeutil.format_instant(
                datetime.combine(ingest_day, time(3, 0), tzinfo=timezone.utc)),
            "coverage": [{"branch_id": b, "data_group": config.SALES_AND_RETURNS,
                          "start_date": cfg.start.isoformat(), "complete_through": through}
                         for b, _ in cfg.branches],
            "records": records,
        })

    dataset = {
        "dataset_id": cfg.dataset_id,
        "contract_version": config.CONTRACT_VERSION,
        "synthetic": True,
        "currency": config.SYNTHETIC_CURRENCY,
        "branches": [{"branch_id": b, "timezone": z} for b, z in cfg.branches],
        "batch_order": [b["batch_id"] for b in batches],
        "batches": batches,
    }
    truth = {
        "synthetic": True,
        "scenario": SCENARIO_NAME,
        "note": ("Ground truth for evaluation only. The pipeline must never read this. "
                 "The shortfall is injected as reduced transaction volume with no "
                 "inventory cause (the inventory path is Milestone 2)."),
        "dataset_id": cfg.dataset_id,
        "affected_branch": cfg.shortfall_branch,
        "control_branches": [b for b, _ in cfg.branches if b != cfg.shortfall_branch],
        "monitored_week_start": cfg.monitored_week_start.isoformat(),
        "affected_days": shortfall_days,
        "transactions_removed_pct": cfg.shortfall_pct if cfg.shortfall_branch else 0,
        "expected_detection": "downward_deviation" if cfg.shortfall_branch else "within_expectation",
    }
    manifest = {
        "generator_version": GENERATOR_VERSION,
        "seed": cfg.seed,
        "weeks": cfg.weeks,
        "start": cfg.start.isoformat(),
        "branches": [list(b) for b in cfg.branches],
        "return_rate_pct": cfg.return_rate_pct,
        "late_rate_pct": cfg.late_rate_pct,
    }
    return dataset, {"ground_truth": truth, "manifest": manifest}


def _local_day(sale: dict, zone_name: str) -> date:
    return timeutil.business_date(timeutil.parse_instant(sale["event_at"]), zone_name)

