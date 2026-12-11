"""Persist a ConformanceResult to PostgreSQL and read it back.

Takes a DB-API connection supplied by the caller (``psycopg.connect(...)``);
this module never opens connections, reads environment variables, or creates
databases. Each public function runs in a single transaction: the caller's
connection is committed on success and rolled back on error.

Only ACCEPTED data is stored as records; rejections go to ``rejected_record``.
Reading back reproduces the accepted records and rejections, so the analytics
are meant to give identical numbers from a file or from the database. Known
gap: informational items (e.g. ignored duplicate resends) are not stored, so
the conformance summary of a database-sourced run omits them, and batch-level
rejections cannot be filtered by as-of time.
"""

from __future__ import annotations

from datetime import timezone
from pathlib import Path

from ..conformance import AcceptedRecord, ConformanceResult, Line, Rejection

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def apply_schema(conn) -> None:
    with conn.transaction():
        conn.execute(SCHEMA_PATH.read_text(encoding="utf-8"))


def persist_conformed(conn, result: ConformanceResult, input_sha256: str) -> None:
    if not result.usable:
        raise ValueError("cannot persist a dataset that failed header validation")
    with conn.transaction():
        if conn.execute("SELECT 1 FROM dataset WHERE dataset_id = %s",
                        (result.dataset_id,)).fetchone():
            raise ValueError(f"dataset {result.dataset_id!r} is already loaded; "
                             "records are immutable and are never overwritten")
        conn.execute("INSERT INTO dataset VALUES (%s, %s, %s, %s, %s)",
                     (result.dataset_id, result.contract_version, result.synthetic,
                      "XTS", input_sha256))
        for branch_id, zone_name in sorted(result.branches.items()):
            conn.execute("INSERT INTO branch VALUES (%s, %s, %s)",
                         (result.dataset_id, branch_id, zone_name))
            start, through = result.coverage[branch_id]
            conn.execute("INSERT INTO coverage_declaration VALUES (%s, %s, 'sales_and_returns', %s, %s)",
                         (result.dataset_id, branch_id, start, through))
        for number, (batch_id, ingested_at) in enumerate(result.included_batches, start=1):
            conn.execute("INSERT INTO ingestion_batch VALUES (%s, %s, %s, %s)",
                         (result.dataset_id, batch_id, number, ingested_at))
        # Sales first: returns reference them.
        for rec in (r for r in result.accepted if r.record_type == "sale"):
            conn.execute(
                "INSERT INTO sales_transaction VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (result.dataset_id, rec.record_id, rec.branch_id, rec.event_at,
                 rec.source_recorded_at, rec.business_date, rec.batch_id, list(rec.flags)))
            for position, line in enumerate(rec.lines):
                conn.execute("INSERT INTO sales_line VALUES (%s, %s, %s, %s, %s, %s, %s)",
                             (result.dataset_id, line.line_id, rec.record_id, position,
                              line.product_id, line.quantity, line.unit_price))
        for rec in (r for r in result.accepted if r.record_type == "return"):
            conn.execute(
                "INSERT INTO return_transaction VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (result.dataset_id, rec.record_id, rec.branch_id, rec.event_at,
                 rec.source_recorded_at, rec.business_date, rec.batch_id, rec.refund_amount,
                 rec.original_sale_id, rec.unlinked_reason, list(rec.flags)))
            for position, line in enumerate(rec.lines):
                conn.execute("INSERT INTO return_line VALUES (%s, %s, %s, %s, %s, %s)",
                             (result.dataset_id, line.line_id, rec.record_id, position,
                              line.product_id, line.quantity))
        for rej in result.rejections:
            conn.execute("INSERT INTO rejected_record (dataset_id, batch_id, record_id, reason, detail) "
                         "VALUES (%s, %s, %s, %s, %s)",
                         (result.dataset_id, rej.batch_id, rej.record_id, rej.reason, rej.detail))
        for batch_id, reason in result.batch_rejections:
            conn.execute("INSERT INTO rejected_record (dataset_id, batch_id, record_id, reason, detail) "
                         "VALUES (%s, %s, NULL, %s, '')", (result.dataset_id, batch_id, reason))


def read_conformed(conn, dataset_id: str, as_of=None) -> ConformanceResult:
    """Rebuild the accepted view of a stored dataset as of ``as_of`` (UTC; None = all)."""
    row = conn.execute("SELECT contract_version, synthetic FROM dataset WHERE dataset_id = %s",
                       (dataset_id,)).fetchone()
    if row is None:
        raise KeyError(f"dataset {dataset_id!r} is not loaded")
    result = ConformanceResult(dataset_id=dataset_id, contract_version=row[0], synthetic=row[1],
                               as_of=as_of)
    for branch_id, zone_name in conn.execute(
            "SELECT branch_id, timezone FROM branch WHERE dataset_id = %s ORDER BY branch_id",
            (dataset_id,)).fetchall():
        result.branches[branch_id] = zone_name
    for branch_id, start, through in conn.execute(
            "SELECT branch_id, start_date, complete_through FROM coverage_declaration "
            "WHERE dataset_id = %s", (dataset_id,)).fetchall():
        result.coverage[branch_id] = (start, through)
    for batch_id, ingested_at in conn.execute(
            "SELECT batch_id, ingested_at FROM ingestion_batch WHERE dataset_id = %s "
            "AND (%s::timestamptz IS NULL OR ingested_at <= %s::timestamptz) ORDER BY sequence_no",
            (dataset_id, as_of, as_of)).fetchall():
        result.included_batches.append((batch_id, ingested_at))
    result.batches_included = len(result.included_batches)
    included = {b for b, _ in result.included_batches}
    ingested = dict(result.included_batches)

    lines: dict = {}
    for table in ("sales_line", "return_line"):
        extra = ", unit_price" if table == "sales_line" else ", NULL"
        for record_id, line_id, product_id, quantity, price in conn.execute(
                f"SELECT record_id, line_id, product_id, quantity{extra} FROM {table} "
                "WHERE dataset_id = %s ORDER BY record_id, position", (dataset_id,)).fetchall():
            lines.setdefault(record_id, []).append(Line(line_id, product_id, quantity, price))

    for record_type, table, extra in (
            ("sale", "sales_transaction", ", NULL, NULL, NULL"),
            ("return", "return_transaction", ", refund_amount, original_sale_id, unlinked_reason")):
        for (record_id, branch_id, event_at, recorded_at, business_date, batch_id, flags,
             refund, original, unlinked) in conn.execute(
                f"SELECT record_id, branch_id, event_at, source_recorded_at, business_date, "
                f"batch_id, flags{extra} FROM {table} WHERE dataset_id = %s ORDER BY record_id",
                (dataset_id,)).fetchall():
            if batch_id not in included:
                continue
            result.accepted.append(AcceptedRecord(
                record_id, record_type, branch_id, event_at.astimezone(timezone.utc),
                recorded_at.astimezone(timezone.utc), business_date, batch_id, ingested[batch_id],
                tuple(lines[record_id]), refund, original, unlinked, tuple(flags)))
    for batch_id, record_id, reason, detail in conn.execute(
            "SELECT batch_id, record_id, reason, detail FROM rejected_record "
            "WHERE dataset_id = %s ORDER BY rejection_id", (dataset_id,)).fetchall():
        if record_id is None:
            result.batch_rejections.append((batch_id, reason))
        elif batch_id in included:
            result.rejections.append(Rejection(record_id, batch_id, reason, detail))
    result.batches_after_as_of = conn.execute(
        "SELECT count(*) FROM ingestion_batch WHERE dataset_id = %s AND %s::timestamptz IS NOT NULL "
        "AND ingested_at > %s::timestamptz", (dataset_id, as_of, as_of)).fetchone()[0]
    last = result.included_batches[-1][0] if result.included_batches else "empty"
    result.snapshot_id = f"{dataset_id}@{last}"
    return result
