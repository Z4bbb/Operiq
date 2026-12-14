"""Deterministic template report (Milestone 1: no LLM).

Reads only the evidence package. Verified facts, limitations, and what was not
investigated are kept apart, and every figure cites its evidence ID.
"""

from __future__ import annotations

from decimal import Decimal

from .detector import (DOWNWARD_DEVIATION, MONITORED_WEEK_INCOMPLETE, NO_RELIABLE_BASELINE,
                       UPWARD_DEVIATION, WITHIN_EXPECTATION)
from .evidence import evidence_by_id

_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def _signed(text: str) -> str:
    return text if text.startswith("-") else f"+{text}"


def render_report(package: dict) -> str:
    ev = evidence_by_id(package)
    ds, det, conf = ev["EV-DATASET"], ev["EV-DETECTION"], ev["EV-CONFORMANCE"]
    cur = ev.get("EV-WEEK")
    cov = ev["EV-COVERAGE"]
    cur_ccy = ds["currency"]
    status = package["status"]
    out = [
        f"# Net sales deviation report: branch {package['branch_id']}, "
        f"week of {package['week_start']}",
        "",
        "> **Synthetic data.** Every figure below comes from a labeled synthetic dataset "
        f"(`{ds['dataset_id']}`, snapshot `{ds['snapshot_id']}`). Amounts are in the "
        f"synthetic currency {cur_ccy}.",
        "",
        "## Finding",
        "",
    ]
    if status == MONITORED_WEEK_INCOMPLETE:
        out += ["**Insufficient data.** The week was not assessed, so this report says nothing "
                "about whether net sales rose or fell. Activity on these dates is unknown, not "
                f"zero: {', '.join(cov['uncovered_dates'])}. [EV-COVERAGE]"]
    elif status == NO_RELIABLE_BASELINE:
        out += [f"No reliable baseline for this week, so no deviation can be judged. "
                f"Reason: {det['reason']}. [EV-DETECTION]"]
    elif status == WITHIN_EXPECTATION:
        out += [f"Net sales were within the expected range. Actual {cur['actual']} against "
                f"expected {cur['expected']} {cur_ccy} (difference {_signed(cur['error'])}). "
                "[EV-WEEK]",
                f"Deviation score {det['score']}; deviation {_pct(det['deviation_pct'])} of expected. "
                f"Score threshold exceeded: {_yn(det['score_exceeded'])}; materiality threshold "
                f"exceeded: {_yn(det['materiality_exceeded'])}. A deviation requires both. [EV-DETECTION]"]
    else:
        direction = "below" if status == DOWNWARD_DEVIATION else "above"
        out += [f"Net sales were **{direction} expectation**. Actual {cur['actual']} against "
                f"expected {cur['expected']} {cur_ccy} (difference {_signed(cur['error'])}, "
                f"{_pct(det['deviation_pct'])}). [EV-WEEK]",
                f"Deviation score {det['score']} against a robust spread of {det['spread']}; "
                "both the score and materiality thresholds were exceeded. [EV-DETECTION]"]
        if status == UPWARD_DEVIATION:
            out += ["Upward deviations are reported but not investigated."]

    if cur is not None:
        out += ["", "## Daily breakdown (verified)", "",
                "| Day | Date | Actual | Expected | Difference | Records |", "|---|---|---:|---:|---:|---:|"]
        for d in cur["days"]:
            out.append(f"| {_WEEKDAYS[d['weekday']]} | {d['date']} | {d['actual']} | {d['expected']} "
                       f"| {_signed(d['difference'])} | {len(d['records'])} |")
        out += ["", "Source records for each day, with batch and ingestion time, are listed in "
                    "EV-WEEK. Baseline source dates are listed in EV-BASELINE; past errors in EV-ERRORS."]
        if det["bias_warning"]:
            out += ["", f"**Warning: systematic bias.** Past errors have a median of {det['bias']} "
                        f"{cur_ccy}, which is material relative to this week's expectation. The "
                        "bias is reported only; it was not applied to the baseline. [EV-DETECTION]"]

    declared = (f"{cov['start_date']} to {cov['complete_through']} "
                f"({cov['complete_weeks']} complete weeks)" if cov["start_date"] else "none declared")
    out += ["", "## Data quality", "",
            f"Sales and returns coverage as of this run: {declared}. [EV-COVERAGE]",
            f"Accepted {conf['records_accepted']} records; rejected {conf['records_rejected']}. "
            f"Batches included {conf['batches_included']}, rejected "
            f"{len(conf['batches_rejected'])}. [EV-CONFORMANCE]"]
    if conf["batches_rejected"]:
        out += ["**Rejected batches (their records are not counted):** "
                + "; ".join(conf["batches_rejected"]) + ". [EV-CONFORMANCE]"]
    if conf["rejections_by_reason"]:
        out += ["Rejections by reason: " + ", ".join(
            f"{k}: {v}" for k, v in conf["rejections_by_reason"].items()) + "."]
    if conf["flags"]:
        out += ["Flags: " + ", ".join(f"{k}: {v}" for k, v in conf["flags"].items()) + "."]

    out += ["", "## Not investigated", "",
            "This Milestone 1 report states **what** happened to net sales, not **why**. "
            "The inventory-availability and abnormal-returns investigation paths are not "
            "implemented yet, so no cause is claimed and no lost-sales estimate is made. "
            "Nothing here is a hypothesis or a recommendation.", "",
            "## Method and limits", "",
            f"Expected net sales is the median of each weekday over the previous "
            f"{det['config']['baseline_weeks']} weeks, summed; spread is the MAD of the last "
            f"{det['config']['error_weeks']} rolling-origin errors x {det['config']['mad_scale']}. "
            "The score multiple, materiality percentage and number of error weeks are "
            "provisional and untuned (config "
            f"`{det['config']['version']}`). [EV-DETECTION]"]
    return "\n".join(out) + "\n"


def _pct(fraction: str | None) -> str:
    return "n/a" if fraction is None else f"{Decimal(fraction) * 100:.1f}%"


def _yn(flag: bool) -> str:
    return "yes" if flag else "no"
