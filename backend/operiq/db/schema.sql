-- Operiq Milestone 1 schema: sales and returns only (PostgreSQL).
--
-- STATUS: written but NOT yet executed against a database (PostgreSQL is not
-- available in the development environment). It is applied by operiq.db only
-- after explicit approval. All data stored here is SYNTHETIC.
--
-- PostgreSQL is used for relational integrity, not performance (ADR-0006):
-- the constraints below mirror the data contract so bad data cannot be stored
-- even if the Python validator is bypassed. Records are immutable by contract;
-- this schema has no UPDATE path and the loader never issues one.
-- Not modelled yet: corrections, inventory movements, purchase orders,
-- operating schedules (later milestones).

CREATE TABLE IF NOT EXISTS dataset (
    dataset_id        TEXT PRIMARY KEY,
    contract_version  TEXT NOT NULL,
    synthetic         BOOLEAN NOT NULL CHECK (synthetic),   -- Milestone 1 data is always synthetic
    currency          TEXT NOT NULL,
    input_sha256      TEXT NOT NULL                         -- hash of the raw dataset (provenance)
);

CREATE TABLE IF NOT EXISTS branch (
    dataset_id  TEXT NOT NULL REFERENCES dataset,
    branch_id   TEXT NOT NULL,
    timezone    TEXT NOT NULL,                              -- IANA name, constant per dataset (A4)
    PRIMARY KEY (dataset_id, branch_id)
);

-- Only batches that passed the sequence rule are stored; sequence_no is the order in the dataset.
CREATE TABLE IF NOT EXISTS ingestion_batch (
    dataset_id   TEXT NOT NULL REFERENCES dataset,
    batch_id     TEXT NOT NULL,
    sequence_no  INTEGER NOT NULL,
    ingested_at  TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (dataset_id, batch_id),
    UNIQUE (dataset_id, sequence_no)
);

-- Accepted declarations only. Effective coverage is derived per as-of time from
-- the batches ingested by then (Q-S9), so it is never stored as a single range.
CREATE TABLE IF NOT EXISTS coverage_declaration (
    dataset_id        TEXT NOT NULL,
    batch_id          TEXT NOT NULL,
    position          INTEGER NOT NULL,
    branch_id         TEXT NOT NULL,
    data_group        TEXT NOT NULL CHECK (data_group = 'sales_and_returns'),
    start_date        DATE NOT NULL,
    complete_through  DATE NOT NULL,
    PRIMARY KEY (dataset_id, batch_id, branch_id, data_group),
    FOREIGN KEY (dataset_id, branch_id) REFERENCES branch,
    FOREIGN KEY (dataset_id, batch_id) REFERENCES ingestion_batch,
    CHECK (complete_through >= start_date)
);

CREATE TABLE IF NOT EXISTS sales_transaction (
    dataset_id          TEXT NOT NULL,
    record_id           TEXT NOT NULL,
    branch_id           TEXT NOT NULL,
    event_at            TIMESTAMPTZ NOT NULL,
    source_recorded_at  TIMESTAMPTZ NOT NULL,
    business_date       DATE NOT NULL,                      -- derived in the branch time zone
    batch_id            TEXT NOT NULL,
    flags               TEXT[] NOT NULL DEFAULT '{}',
    PRIMARY KEY (dataset_id, record_id),
    FOREIGN KEY (dataset_id, branch_id) REFERENCES branch,
    FOREIGN KEY (dataset_id, batch_id) REFERENCES ingestion_batch
);
CREATE INDEX IF NOT EXISTS sales_by_branch_day ON sales_transaction (dataset_id, branch_id, business_date);

CREATE TABLE IF NOT EXISTS sales_line (
    dataset_id  TEXT NOT NULL,
    line_id     TEXT NOT NULL,                              -- unique across the dataset (A3)
    record_id   TEXT NOT NULL,
    position    INTEGER NOT NULL,
    product_id  TEXT NOT NULL,
    quantity    INTEGER NOT NULL CHECK (quantity > 0),
    unit_price  NUMERIC(14,2) NOT NULL CHECK (unit_price >= 0),  -- line value = quantity x price (A2)
    PRIMARY KEY (dataset_id, line_id),
    FOREIGN KEY (dataset_id, record_id) REFERENCES sales_transaction
);

CREATE TABLE IF NOT EXISTS return_transaction (
    dataset_id          TEXT NOT NULL,
    record_id           TEXT NOT NULL,
    branch_id           TEXT NOT NULL,
    event_at            TIMESTAMPTZ NOT NULL,
    source_recorded_at  TIMESTAMPTZ NOT NULL,
    business_date       DATE NOT NULL,                      -- where and when it was RECORDED (Q-S5)
    batch_id            TEXT NOT NULL,
    refund_amount       NUMERIC(14,2) NOT NULL CHECK (refund_amount >= 0),  -- its own amount
    original_sale_id    TEXT,
    unlinked_reason     TEXT CHECK (unlinked_reason IN ('predates_dataset', 'unknown')),
    flags               TEXT[] NOT NULL DEFAULT '{}',
    PRIMARY KEY (dataset_id, record_id),
    FOREIGN KEY (dataset_id, branch_id) REFERENCES branch,
    FOREIGN KEY (dataset_id, batch_id) REFERENCES ingestion_batch,
    FOREIGN KEY (dataset_id, original_sale_id) REFERENCES sales_transaction,
    -- exactly one of: a resolved link, or a declaration that there is none
    CHECK ((original_sale_id IS NULL) <> (unlinked_reason IS NULL))
);
CREATE INDEX IF NOT EXISTS returns_by_branch_day ON return_transaction (dataset_id, branch_id, business_date);

CREATE TABLE IF NOT EXISTS return_line (
    dataset_id  TEXT NOT NULL,
    line_id     TEXT NOT NULL,
    record_id   TEXT NOT NULL,
    position    INTEGER NOT NULL,
    product_id  TEXT NOT NULL,
    quantity    INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (dataset_id, line_id),
    FOREIGN KEY (dataset_id, record_id) REFERENCES return_transaction
);

-- Every rejection stays on record and traceable (Q-S4, Q-S9).
CREATE TABLE IF NOT EXISTS rejected_batch (
    rejection_id  BIGSERIAL PRIMARY KEY,
    dataset_id    TEXT NOT NULL REFERENCES dataset,
    batch_id      TEXT NOT NULL,
    reason        TEXT NOT NULL,
    ingested_at   TIMESTAMPTZ                              -- NULL if unusable
);

-- Rejected records and coverage declarations. record_id is NULL when there is none.
CREATE TABLE IF NOT EXISTS rejected_record (
    rejection_id  BIGSERIAL PRIMARY KEY,
    dataset_id    TEXT NOT NULL REFERENCES dataset,
    batch_id      TEXT NOT NULL,
    record_id     TEXT,
    reason        TEXT NOT NULL,
    detail        TEXT NOT NULL DEFAULT '',
    position      INTEGER,
    kind          TEXT NOT NULL CHECK (kind IN ('record', 'coverage')),
    ingested_at   TIMESTAMPTZ
);
