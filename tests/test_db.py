"""Database tests.

``SchemaConsistency`` always runs (static). ``LivePostgres`` runs only when
``OPERIQ_TEST_DATABASE_URL`` is set and ``psycopg`` is installed; otherwise it
is SKIPPED, never reported as passed. It works inside a throwaway schema that
it creates and drops, so point it at a scratch database.
"""

import os
import re
import unittest
from pathlib import Path

from operiq import generator, pipeline, timeutil
from operiq.conformance import validate_dataset
from operiq.db import SCHEMA_PATH

try:
    import psycopg
except ImportError:  # optional dependency
    psycopg = None

URL = os.environ.get("OPERIQ_TEST_DATABASE_URL")
STORE = Path(SCHEMA_PATH).with_name("store.py")


class SchemaConsistency(unittest.TestCase):
    def test_every_table_the_loader_writes_exists_in_the_schema(self):
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        created = set(re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", schema))
        written = set(re.findall(r"INSERT INTO (\w+)", STORE.read_text(encoding="utf-8")))
        self.assertTrue(written <= created, written - created)

    def test_schema_encodes_the_contract_constraints(self):
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        for fragment in ("CHECK (synthetic)", "quantity    INTEGER NOT NULL CHECK (quantity > 0)",
                         "(original_sale_id IS NULL) <> (unlinked_reason IS NULL)",
                         "refund_amount       NUMERIC(14,2) NOT NULL CHECK (refund_amount >= 0)",
                         "UNIQUE (dataset_id, sequence_no)"):
            self.assertIn(fragment, schema)


@unittest.skipUnless(URL and psycopg, "set OPERIQ_TEST_DATABASE_URL and install psycopg to run")
class LivePostgres(unittest.TestCase):
    def setUp(self):
        from operiq import db
        self.db = db
        self.conn = psycopg.connect(URL, autocommit=True)
        self.schema = f"operiq_test_{os.getpid()}"
        self.conn.execute(f"CREATE SCHEMA {self.schema}")
        self.conn.execute(f"SET search_path TO {self.schema}")
        db.apply_schema(self.conn)

    def tearDown(self):
        self.conn.execute(f"DROP SCHEMA {self.schema} CASCADE")
        self.conn.close()

    def test_round_trip_gives_the_same_detection_as_the_file_path(self):
        cfg = generator.GeneratorConfig()
        raw, _ = generator.generate(cfg)
        as_of = timeutil.parse_instant(cfg.default_as_of)
        conformed = validate_dataset(raw, None)
        self.db.persist_conformed(self.conn, conformed, "hash")
        stored = self.db.read_conformed(self.conn, raw["dataset_id"], as_of)
        from_file = pipeline.run(raw, "B01", as_of)
        from_db = pipeline.run_conformed(stored, "B01", as_of, None,
                                         pipeline.config.DEFAULT_CONFIG, "hash")
        self.assertEqual(from_db.detection.status, from_file.detection.status)
        self.assertEqual(from_db.detection.score, from_file.detection.score)

    def test_database_rejects_bad_rows_and_double_loads(self):
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.conn.execute("INSERT INTO dataset VALUES ('X', '1', false, 'XTS', 'h')")
        raw, _ = generator.generate(generator.GeneratorConfig())
        conformed = validate_dataset(raw, None)
        self.db.persist_conformed(self.conn, conformed, "hash")
        with self.assertRaises(ValueError):
            self.db.persist_conformed(self.conn, conformed, "hash")


if __name__ == "__main__":
    unittest.main()
