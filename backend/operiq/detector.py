"""Deviation detector (ADR-0004). Pure functions over a daily net-sales series.

Method:
- Expected net sales for a week = for each weekday, the median of that weekday
  over the previous 8 weeks, summed.
- Rolling-origin errors: the same expectation made for each of the preceding
  weeks, error = actual - expected, using only data before that week.
- Spread = MAD of those errors x 1.4826. Score = error / spread.
- Systematic bias = median error. It is reported (with a warning when material)
  and never applied to the baseline.
- A deviation needs BOTH the score multiple AND the materiality percentage.
- Fewer than 16 complete weeks of history, or fewer than 8 eligible errors, or
  an unusable spread: "no reliable baseline" (never a guess).
- Upward deviations are reported but not investigated.

Two layers are kept apart. Data readiness: a week that is not entirely inside
declared coverage is ``monitored_week_incomplete`` and nothing is computed.
Statistical eligibility: a covered week without enough history or a usable
spread is ``no_reliable_baseline``.

PROVISIONAL (not specified by the ADR): ``error_weeks`` and the zero-spread
rule (spread of exactly zero makes the score undefined, so no reliable
baseline). Thresholds are placeholders until tuned on the development world.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from . import timeutil
from .config import AnalyticsConfig

MONITORED_WEEK_INCOMPLETE = "monitored_week_incomplete"  # data readiness
NO_RELIABLE_BASELINE = "no_reliable_baseline"  # statistical eligibility
WITHIN_EXPECTATION = "within_expectation"
DOWNWARD_DEVIATION = "downward_deviation"
UPWARD_DEVIATION = "upward_deviation"
# Only a downward deviation is investigated (ADR scope); investigation itself
# is not part of Milestone 1.
INVESTIGATED_STATUSES = (DOWNWARD_DEVIATION,)


def median(values) -> Decimal:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("median of no values")
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def scaled_mad(values, scale: Decimal) -> Decimal:
    centre = median(values)
    return median([abs(v - centre) for v in values]) * scale


@dataclass
class WeekExpectation:
    week_start: date
    actual: Decimal
    expected: Decimal
    per_weekday: list  # [{weekday, source_dates, source_values, median}]

    @property
    def error(self) -> Decimal:
        return self.actual - self.expected


@dataclass
class DetectionResult:
    status: str
    week_start: date
    reason: str = ""
    history_weeks: int | None = 0  # None when the week was not assessed
    current: WeekExpectation | None = None
    errors: list = field(default_factory=list)  # WeekExpectation, most recent first
    spread: Decimal | None = None
    score: Decimal | None = None
    deviation_pct: Decimal | None = None  # error / expected
    score_exceeded: bool = False
    materiality_exceeded: bool = False
    bias: Decimal | None = None
    bias_warning: bool = False

    @property
    def investigate(self) -> bool:
        return self.status in INVESTIGATED_STATUSES


def expectation_for_week(series: dict, week_start: date, cfg: AnalyticsConfig) -> WeekExpectation:
    """Expected vs actual for one week, using only the ``baseline_weeks`` before it."""
    per_weekday, expected, actual = [], Decimal("0"), Decimal("0")
    for weekday in range(7):
        day = week_start + timedelta(days=weekday)
        sources = [day - timedelta(days=7 * k) for k in range(1, cfg.baseline_weeks + 1)]
        values = [series[d] for d in sources]
        mid = median(values)
        expected += mid
        actual += series[day]
        per_weekday.append({"weekday": weekday, "source_dates": sources,
                            "source_values": values, "median": mid})
    return WeekExpectation(week_start, actual, expected, per_weekday)


def detect(series: dict, coverage_start: date | None, coverage_through: date | None,
           week_start: date, cfg: AnalyticsConfig) -> DetectionResult:
    """Classify the Monday-to-Sunday week starting ``week_start``.

    ``series`` must hold a value for every date in the effective coverage. Both
    bounds are ``None`` when nothing has been declared.
    """
    if week_start.weekday() != 0:
        raise ValueError("week_start must be a Monday")

    def no_baseline(reason: str, history: int = 0) -> DetectionResult:
        return DetectionResult(NO_RELIABLE_BASELINE, week_start, reason, history_weeks=history)

    if coverage_start is None:
        return DetectionResult(MONITORED_WEEK_INCOMPLETE, week_start,
                               "no coverage has been declared for this branch",
                               history_weeks=None)
    if week_start < coverage_start or week_start + timedelta(days=6) > coverage_through:
        return DetectionResult(MONITORED_WEEK_INCOMPLETE, week_start,
                               "monitored week is not fully inside declared coverage "
                               f"({coverage_start} to {coverage_through})",
                               history_weeks=None)
    first_monday = timeutil.complete_weeks(coverage_start, coverage_through)[0]

    history = (week_start - first_monday).days // 7  # complete weeks before the week
    if history < cfg.min_history_weeks:
        return no_baseline(f"insufficient history: {history} complete weeks, "
                           f"{cfg.min_history_weeks} required", history)

    errors, origin = [], week_start - timedelta(days=7)
    while len(errors) < cfg.error_weeks and origin - timedelta(days=7 * cfg.baseline_weeks) >= first_monday:
        errors.append(expectation_for_week(series, origin, cfg))
        origin -= timedelta(days=7)
    if len(errors) < cfg.error_weeks:
        return no_baseline(f"only {len(errors)} eligible rolling-origin errors, "
                           f"{cfg.error_weeks} required", history)

    current = expectation_for_week(series, week_start, cfg)
    error_values = [e.error for e in errors]
    spread = scaled_mad(error_values, cfg.mad_scale)
    result = DetectionResult(WITHIN_EXPECTATION, week_start, history_weeks=history,
                             current=current, errors=errors, spread=spread,
                             bias=median(error_values))
    if current.expected <= 0:
        result.status, result.reason = NO_RELIABLE_BASELINE, "expected net sales is not positive"
        return result
    if spread == 0:
        result.status, result.reason = NO_RELIABLE_BASELINE, "spread of past errors is zero; score undefined"
        return result

    result.score = current.error / spread
    result.deviation_pct = current.error / current.expected
    result.score_exceeded = abs(result.score) >= cfg.score_multiple
    result.materiality_exceeded = abs(result.deviation_pct) >= cfg.materiality_pct
    result.bias_warning = abs(result.bias) / current.expected >= cfg.materiality_pct
    if result.score_exceeded and result.materiality_exceeded:
        result.status = DOWNWARD_DEVIATION if current.error < 0 else UPWARD_DEVIATION
    return result
