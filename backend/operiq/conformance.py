"""Contract conformance validation: dataset in, conformance result out.

This is the single seam of the data-contract spec for the sales-and-returns
subset implemented in Milestone 1. It is pure and deterministic: the same raw
dataset, contract version and as-of instant always give the same result.

Outcomes (Q-S11): a record is *rejected* (with a reason, never silently
dropped), *accepted*, or *accepted and flagged*. Rejections are per record,
except that a whole batch is rejected when it is out of sequence (Q-S12 rule 12),
when it tries to shrink coverage (Q-S9), or when its identifier or ingestion time
is unusable. Every record and coverage declaration of a rejected batch stays in
the result. Every accepted record carries provenance (batch, ``ingested_at``).

Coverage (Q-S9) is declared inside ingestion batches and only the batches
ingested by the as-of instant contribute to it. It is one contiguous range per
branch and data group that may only grow. A branch with no declaration has
unknown activity on every date; nothing is filled in.

NOT implemented in Milestone 1 (spec items deferred, reported as such):
corrections (``replace``/``void``), inventory movements, purchase orders,
operating schedules. A record of any unsupported type is rejected as
``unsupported record type``.

PROVISIONAL (unresolved in the spec, narrowest choice made here):
- a record missing a required field is rejected as ``missing required field``;
- an event outside declared coverage is accepted and flagged
  ``outside declared coverage``;
- differing declarations for one branch and group within a single batch are all
  rejected (no order exists to choose between them, and merging them could claim
  dates that neither declared).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from decimal import Decimal

from . import config, timeutil

UNLINKED_REASONS = ("predates_dataset", "unknown")
_AMOUNT = re.compile(r"^\d{1,12}(\.\d{1,2})?$")


class Reason:
    """Rejection reasons (stable strings used in results and reports)."""
    BATCH_OUT_OF_SEQUENCE = "batch out of sequence"
    INVALID_BATCH_TIMESTAMP = "invalid batch timestamp"
    DUPLICATE_BATCH_ID = "duplicate batch identifier"
    UNSUPPORTED_TYPE = "unsupported record type"
    MISSING_FIELD = "missing required field"
    UNKNOWN_BRANCH = "unknown branch"
    AMBIGUOUS_TIMESTAMP = "ambiguous timestamp"
    INVALID_TIMESTAMP = "invalid timestamp"
    INVALID_QUANTITY = "invalid quantity"
    INVALID_AMOUNT = "invalid amount"
    NO_LINES = "no lines"
    DUPLICATE_LINE = "duplicate line identifier"
    IDENTIFIER_CONFLICT = "identifier conflict"
    CONFLICTING_RESEND = "conflicting resend"
    UNRESOLVED_REFERENCE = "unresolved reference"
    AMBIGUOUS_RETURN_LINK = "ambiguous return link"
    MISSING_RETURN_LINK = "missing return link declaration"
    INVALID_UNLINKED = "invalid unlinked declaration"
    INVALID_COVERAGE = "invalid coverage declaration"
    COVERAGE_CONFLICT = "conflicting coverage declarations"
    COVERAGE_SHRINK = "coverage shrink"


FLAG_OUTSIDE_COVERAGE = "outside declared coverage"


@dataclass(frozen=True)
class Line:
    line_id: str
    product_id: str
    quantity: int
    unit_price: Decimal | None  # None on return lines (refund is on the header)


@dataclass(frozen=True)
class AcceptedRecord:
    record_id: str
    record_type: str  # "sale" | "return"
    branch_id: str
    event_at: datetime  # UTC
    source_recorded_at: datetime  # UTC
    business_date: date  # derived from the branch time zone
    batch_id: str
    ingested_at: datetime  # UTC
    lines: tuple
    refund_amount: Decimal | None = None
    original_sale_id: str | None = None
    unlinked_reason: str | None = None
    flags: tuple = ()

    @property
    def net_amount(self) -> Decimal:
        """Contribution to net sales: sale value, or minus the refund."""
        if self.record_type == "sale":
            return sum((ln.unit_price * ln.quantity for ln in self.lines), Decimal("0"))
        return -self.refund_amount


@dataclass(frozen=True)
class Rejection:
    record_id: str | None
    batch_id: str
    reason: str
    detail: str = ""
    position: int | None = None  # index within the batch's records or coverage list
    kind: str = "record"  # "record" | "coverage"
    ingested_at: datetime | None = None  # None only if the batch time is unusable


@dataclass(frozen=True)
class CoverageDeclaration:
    """An accepted declaration, with the batch that carried it."""
    branch_id: str
    data_group: str
    start_date: date
    complete_through: date
    batch_id: str
    position: int
    ingested_at: datetime


@dataclass
class ConformanceResult:
    dataset_id: str | None = None
    contract_version: str | None = None
    synthetic: bool | None = None
    as_of: datetime | None = None
    snapshot_id: str | None = None
    dataset_errors: list = field(default_factory=list)
    branches: dict = field(default_factory=dict)  # branch_id -> zone name
    # Effective as of ``as_of``. A branch with no declaration is absent.
    coverage: dict = field(default_factory=dict)  # branch_id -> (start, complete_through)
    complete_weeks: dict = field(default_factory=dict)  # branch_id -> consecutive complete weeks
    coverage_declarations: list = field(default_factory=list)  # accepted CoverageDeclaration
    accepted: list = field(default_factory=list)
    rejections: list = field(default_factory=list)
    batch_rejections: list = field(default_factory=list)  # (batch_id, reason)
    batch_rejection_times: list = field(default_factory=list)  # parallel to batch_rejections
    view_positions: list = field(default_factory=list)  # indexes of the batches in the as-of view
    informational: list = field(default_factory=list)  # (kind, record_id, batch_id, detail)
    included_batches: list = field(default_factory=list)  # (batch_id, ingested_at), in sequence
    batches_included: int = 0
    batches_after_as_of: int = 0

    @property
    def usable(self) -> bool:
        return not self.dataset_errors

    def summary(self) -> dict:
        reasons: dict = {}
        for r in self.rejections:
            reasons[r.reason] = reasons.get(r.reason, 0) + 1
        flags: dict = {}
        for rec in self.accepted:
            for f in rec.flags:
                flags[f] = flags.get(f, 0) + 1
        info: dict = {}
        for kind, *_ in self.informational:
            info[kind] = info.get(kind, 0) + 1
        return {
            "usable": self.usable,
            "dataset_errors": list(self.dataset_errors),
            "batches_included": self.batches_included,
            "batches_after_as_of": self.batches_after_as_of,
            "batches_rejected": sorted(f"{b}: {r}" for b, r in self.batch_rejections),
            "records_accepted": len(self.accepted),
            "records_rejected": sum(r.kind == "record" for r in self.rejections),
            "coverage_declarations_rejected": sum(r.kind == "coverage" for r in self.rejections),
            "rejections_by_reason": dict(sorted(reasons.items())),
            "flags": dict(sorted(flags.items())),
            "informational": dict(sorted(info.items())),
        }


class _Reject(Exception):
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(reason)
        self.reason, self.detail = reason, detail


def _parse_amount(value, name: str) -> Decimal:
    if not isinstance(value, str) or not _AMOUNT.match(value):
        raise _Reject(Reason.INVALID_AMOUNT, f"{name}={value!r}")
    return Decimal(value)


def _parse_quantity(value, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise _Reject(Reason.INVALID_QUANTITY, f"{name}={value!r}")
    return value


def _required(record: dict, key: str):
    value = record.get(key)
    if value is None or (isinstance(value, str) and not value.strip()):
        raise _Reject(Reason.MISSING_FIELD, key)
    return value


def _parse_time(value, name: str) -> datetime:
    try:
        return timeutil.parse_instant(value)
    except timeutil.AmbiguousTimestamp as exc:
        raise _Reject(Reason.AMBIGUOUS_TIMESTAMP, f"{name}: {exc}") from exc
    except timeutil.InvalidTimestamp as exc:
        raise _Reject(Reason.INVALID_TIMESTAMP, f"{name}: {exc}") from exc


def _validate_header(raw: dict, result: ConformanceResult) -> None:
    errors = result.dataset_errors
    result.dataset_id = raw.get("dataset_id")
    result.contract_version = raw.get("contract_version")
    result.synthetic = raw.get("synthetic")
    if not isinstance(result.dataset_id, str) or not result.dataset_id.strip():
        errors.append("dataset_id is missing")
    if result.contract_version != config.CONTRACT_VERSION:
        errors.append(f"unsupported contract_version {result.contract_version!r}; "
                      f"this pipeline implements {config.CONTRACT_VERSION!r}")
    if result.synthetic is not True:
        errors.append("dataset is not marked synthetic (every Milestone 1 dataset must be)")
    if raw.get("currency") != config.SYNTHETIC_CURRENCY:
        errors.append(f"currency must be the declared synthetic currency {config.SYNTHETIC_CURRENCY!r}")

    for entry in raw.get("branches") or []:
        branch_id = entry.get("branch_id") if isinstance(entry, dict) else None
        zone_name = entry.get("timezone") if isinstance(entry, dict) else None
        if not isinstance(branch_id, str) or not branch_id:
            errors.append("a branch has no branch_id")
        elif branch_id in result.branches:
            errors.append(f"duplicate branch {branch_id!r}")
        else:
            try:
                timeutil.zone(str(zone_name))
                result.branches[branch_id] = zone_name
            except timeutil.InvalidTimestamp:
                errors.append(f"branch {branch_id!r} has no valid IANA time zone: {zone_name!r}")
    if not result.branches:
        errors.append("dataset declares no valid branch")

    if "coverage" in raw:
        errors.append("coverage must be declared in ingestion batches, not in the dataset header")


def _parse_declaration(entry, result: ConformanceResult) -> tuple:
    """``(branch_id, data_group, start, through)`` or raise ``_Reject``."""
    if not isinstance(entry, dict):
        raise _Reject(Reason.INVALID_COVERAGE, "not an object")
    branch_id, group = entry.get("branch_id"), entry.get("data_group")
    if not isinstance(branch_id, str) or branch_id not in result.branches:
        raise _Reject(Reason.INVALID_COVERAGE, f"unknown branch {branch_id!r}")
    if group != config.SALES_AND_RETURNS:
        raise _Reject(Reason.INVALID_COVERAGE, f"unsupported data group {group!r}")
    try:
        start = timeutil.parse_date(entry.get("start_date"))
        through = timeutil.parse_date(entry.get("complete_through"))
    except timeutil.InvalidTimestamp as exc:
        raise _Reject(Reason.INVALID_COVERAGE, str(exc)) from exc
    if through < start:
        raise _Reject(Reason.INVALID_COVERAGE, f"{branch_id}: ends before it starts")
    return branch_id, group, start, through


def _read_declarations(batch: dict, result: ConformanceResult) -> tuple[list, list]:
    """``(valid, invalid)``: ``(position, parsed)`` and ``(position, _Reject)``."""
    entries = batch.get("coverage") or []
    if not isinstance(entries, list):
        entries = [entries]
    valid, invalid = [], []
    for position, entry in enumerate(entries):
        try:
            valid.append((position, _parse_declaration(entry, result)))
        except _Reject as exc:
            invalid.append((position, exc))
    return valid, invalid


def _shrinks(valid: list, coverage: dict) -> str:
    """Describe the first declaration that would shrink coverage, or ``""``."""
    for _, (branch_id, _group, start, through) in valid:
        current = coverage.get(branch_id)
        if current and (start > current[0] or through < current[1]):
            return (f"{branch_id}: {start}..{through} does not contain the declared "
                    f"{current[0]}..{current[1]}")
    return ""


def _agreed(valid: list) -> tuple[dict, list]:
    """Split a batch's declarations into ``{branch: (position, parsed)}`` and the
    positions of branches that received differing declarations."""
    by_branch: dict = {}
    for position, parsed in valid:
        by_branch.setdefault(parsed[0], []).append((position, parsed))
    agreed, conflicting = {}, []
    for branch_id, items in by_branch.items():
        if len({parsed for _, parsed in items}) == 1:
            agreed[branch_id] = items[0]
        else:
            conflicting.extend(position for position, _ in items)
    return agreed, sorted(conflicting)


def _reject_batch(result: ConformanceResult, batch, batch_id: str, ingested_at: datetime | None,
                  reason: str, detail: str, rejected_in: dict) -> None:
    """Reject a whole batch, keeping every submitted item visible."""
    result.batch_rejections.append((batch_id, reason))
    result.batch_rejection_times.append(ingested_at)
    if not isinstance(batch, dict):
        return
    for kind, key in (("record", "records"), ("coverage", "coverage")):
        items = batch.get(key) or []
        for position, item in enumerate(items if isinstance(items, list) else [items]):
            record_id = item.get("record_id") if kind == "record" and isinstance(item, dict) else None
            record_id = record_id if isinstance(record_id, str) else None
            result.rejections.append(Rejection(record_id, batch_id, reason, detail, position,
                                               kind, ingested_at))
            if record_id is not None:
                rejected_in[record_id] = batch_id


def _parse_record(raw: dict, result: ConformanceResult, batch_id: str,
                  ingested_at: datetime) -> AcceptedRecord:
    record_type = raw.get("record_type")
    if record_type not in ("sale", "return"):
        raise _Reject(Reason.UNSUPPORTED_TYPE, repr(record_type))
    record_id = _required(raw, "record_id")
    if not isinstance(record_id, str):
        raise _Reject(Reason.MISSING_FIELD, "record_id")
    branch_id = _required(raw, "branch_id")
    if branch_id not in result.branches:
        raise _Reject(Reason.UNKNOWN_BRANCH, repr(branch_id))
    event_at = _parse_time(_required(raw, "event_at"), "event_at")
    recorded_at = _parse_time(_required(raw, "source_recorded_at"), "source_recorded_at")

    raw_lines = raw.get("lines")
    if not isinstance(raw_lines, list) or not raw_lines:
        raise _Reject(Reason.NO_LINES, record_id)
    lines, seen = [], set()
    for entry in raw_lines:
        if not isinstance(entry, dict):
            raise _Reject(Reason.MISSING_FIELD, "line")
        line_id = _required(entry, "line_id")
        if line_id in seen:
            raise _Reject(Reason.DUPLICATE_LINE, str(line_id))
        seen.add(line_id)
        product_id = _required(entry, "product_id")
        quantity = _parse_quantity(entry.get("quantity"), "quantity")
        price = _parse_amount(_required(entry, "unit_price"), "unit_price") \
            if record_type == "sale" else None
        lines.append(Line(str(line_id), str(product_id), quantity, price))

    refund = original = unlinked = None
    if record_type == "return":
        refund = _parse_amount(_required(raw, "refund_amount"), "refund_amount")
        original, unlinked = raw.get("original_sale_id"), raw.get("unlinked_reason")
        if original is not None and unlinked is not None:
            raise _Reject(Reason.AMBIGUOUS_RETURN_LINK, record_id)
        if original is None and unlinked is None:
            raise _Reject(Reason.MISSING_RETURN_LINK, record_id)
        if unlinked is not None and unlinked not in UNLINKED_REASONS:
            raise _Reject(Reason.INVALID_UNLINKED, repr(unlinked))

    local_date = timeutil.business_date(event_at, result.branches[branch_id])
    return AcceptedRecord(record_id, record_type, branch_id, event_at, recorded_at, local_date,
                          batch_id, ingested_at, tuple(lines), refund, original, unlinked)


def apply_coverage(result: ConformanceResult) -> None:
    """Derive effective coverage, complete weeks and the coverage flag from the
    accepted declarations. Accepted declarations only ever grow, so the widest
    bounds are the latest ones."""
    for d in result.coverage_declarations:
        start, through = result.coverage.get(d.branch_id, (d.start_date, d.complete_through))
        result.coverage[d.branch_id] = (min(start, d.start_date), max(through, d.complete_through))
    for branch_id in result.branches:
        bounds = result.coverage.get(branch_id)
        result.complete_weeks[branch_id] = timeutil.complete_weeks(*bounds)[1] if bounds else 0
    for index, rec in enumerate(result.accepted):
        bounds = result.coverage.get(rec.branch_id)
        if not bounds or not bounds[0] <= rec.business_date <= bounds[1]:
            result.accepted[index] = replace(rec, flags=(*rec.flags, FLAG_OUTSIDE_COVERAGE))


def validate_dataset(raw: dict, as_of: datetime | None = None) -> ConformanceResult:
    """Validate a raw dataset against the contract as it stood at ``as_of``.

    ``as_of`` (UTC) selects the batches ingested by then; ``None`` uses all.
    """
    result = ConformanceResult(as_of=as_of)
    if not isinstance(raw, dict):
        result.dataset_errors.append("dataset is not an object")
        return result
    _validate_header(raw, result)
    if not result.usable:
        return result

    canonical: dict = {}  # accepted record_id -> canonical content
    sales: dict = {}  # accepted sale ids
    line_owner: dict = {}  # line_id -> record_id
    rejected_in: dict = {}  # record_id -> batch_id of its latest rejection
    seen_batches: set = set()
    running_max: datetime | None = None
    declared: dict = {}  # coverage from every accepted batch so far, for the shrink rule
    last_batch = None

    for index, batch in enumerate(raw.get("batches") or []):
        batch_id = batch.get("batch_id") if isinstance(batch, dict) else None
        try:
            ingested_at = timeutil.parse_instant(batch.get("ingested_at")) \
                if isinstance(batch, dict) else None
        except (timeutil.InvalidTimestamp, timeutil.AmbiguousTimestamp):
            ingested_at = None
        usable_id = isinstance(batch_id, str) and bool(batch_id) and batch_id not in seen_batches

        # A batch ingested after the as-of instant is not part of the view. It
        # still counts for the sequence rule, so that a batch appended after it
        # with an earlier time cannot change what an earlier run used.
        if as_of is not None and ingested_at is not None and ingested_at > as_of:
            result.batches_after_as_of += 1
            if usable_id:
                seen_batches.add(batch_id)
                valid, _ = _read_declarations(batch, result)
                if (running_max is None or ingested_at >= running_max) and not _shrinks(valid, declared):
                    running_max = ingested_at
                    for branch_id, (_, parsed) in _agreed(valid)[0].items():
                        declared[branch_id] = parsed[2:]
            continue

        result.view_positions.append(index)
        if not usable_id:
            _reject_batch(result, batch, str(batch_id), ingested_at, Reason.DUPLICATE_BATCH_ID, "",
                          rejected_in)
            continue
        seen_batches.add(batch_id)
        if ingested_at is None:
            _reject_batch(result, batch, batch_id, None, Reason.INVALID_BATCH_TIMESTAMP, "", rejected_in)
            continue
        if running_max is not None and ingested_at < running_max:
            _reject_batch(result, batch, batch_id, ingested_at, Reason.BATCH_OUT_OF_SEQUENCE, "",
                          rejected_in)
            continue
        valid, invalid = _read_declarations(batch, result)
        shrink = _shrinks(valid, declared)
        if shrink:
            _reject_batch(result, batch, batch_id, ingested_at, Reason.COVERAGE_SHRINK, shrink,
                          rejected_in)
            continue
        running_max = ingested_at
        last_batch = batch_id
        result.batches_included += 1
        result.included_batches.append((batch_id, ingested_at))

        agreed, conflicting = _agreed(valid)
        for branch_id, (position, parsed) in sorted(agreed.items()):
            declared[branch_id] = parsed[2:]
            result.coverage_declarations.append(CoverageDeclaration(
                *parsed, batch_id, position, ingested_at))
        invalid += [(p, _Reject(Reason.COVERAGE_CONFLICT)) for p in conflicting]
        for position, exc in sorted(invalid, key=lambda pair: pair[0]):
            result.rejections.append(Rejection(None, batch_id, exc.reason, exc.detail, position,
                                               "coverage", ingested_at))

        records = list(batch.get("records") or [])
        # Sales first, so a return may reference a sale in the same batch.
        indexed = [(i, r) for i, r in enumerate(records) if isinstance(r, dict)]
        ordered = sorted(indexed, key=lambda pair: pair[1].get("record_type") == "return")
        for position, entry in enumerate(records):
            if not isinstance(entry, dict):
                result.rejections.append(Rejection(None, batch_id, Reason.MISSING_FIELD,
                                                   "record is not an object", position,
                                                   "record", ingested_at))
        for position, raw_record in ordered:
            record_id = raw_record.get("record_id")
            rid = record_id if isinstance(record_id, str) else None
            try:
                content = json.dumps(raw_record, sort_keys=True)
                if rid in canonical:
                    if canonical[rid] == content:
                        result.informational.append(("duplicate resend ignored", rid, batch_id, ""))
                        continue
                    raise _Reject(Reason.CONFLICTING_RESEND, rid)
                record = _parse_record(raw_record, result, batch_id, ingested_at)
                for line in record.lines:
                    if line_owner.get(line.line_id, record.record_id) != record.record_id:
                        raise _Reject(Reason.IDENTIFIER_CONFLICT, line.line_id)
                if record.record_type == "return" and record.original_sale_id is not None \
                        and record.original_sale_id not in sales:
                    raise _Reject(Reason.UNRESOLVED_REFERENCE, str(record.original_sale_id))
            except _Reject as exc:
                result.rejections.append(Rejection(rid, batch_id, exc.reason, exc.detail, position,
                                                   "record", ingested_at))
                if rid is not None:
                    rejected_in[rid] = batch_id
                continue
            canonical[record.record_id] = content
            for line in record.lines:
                line_owner[line.line_id] = record.record_id
            if record.record_type == "sale":
                sales[record.record_id] = record
            if record.record_id in rejected_in:
                result.informational.append(("resubmission of rejected record", record.record_id,
                                             batch_id, f"earlier rejected in {rejected_in[record.record_id]}"))
            result.accepted.append(record)

    apply_coverage(result)
    result.snapshot_id = f"{result.dataset_id}@{last_batch or 'empty'}"
    return result
