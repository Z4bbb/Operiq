"""Net-sales calculation from accepted records.

Net sales = sale value minus refunds, attributed to the branch and the
branch-local business date on which each record was *recorded* (Q-S5). A
return's refund is its own amount; it is never recomputed from the original
sale. Days inside declared coverage with no records count as zero (Q-S9);
dates outside coverage are never filled in.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal


@dataclass(frozen=True)
class Contribution:
    record_id: str
    record_type: str
    amount: Decimal  # signed: sales positive, refunds negative
    batch_id: str
    ingested_at: str


def contributions_by_day(accepted, branch_id: str) -> dict:
    """``{business_date: [Contribution, ...]}`` for one branch, in a stable order."""
    days: dict = {}
    for rec in accepted:
        if rec.branch_id != branch_id:
            continue
        days.setdefault(rec.business_date, []).append(Contribution(
            rec.record_id, rec.record_type, rec.net_amount, rec.batch_id,
            rec.ingested_at.strftime("%Y-%m-%dT%H:%M:%SZ")))
    for items in days.values():
        items.sort(key=lambda c: c.record_id)
    return days


def daily_series(contribs: dict, start: date, through: date) -> dict:
    """Daily net sales for every date in ``[start, through]`` (zero when none)."""
    series, day = {}, start
    while day <= through:
        series[day] = sum((c.amount for c in contribs.get(day, ())), Decimal("0"))
        day += timedelta(days=1)
    return series
