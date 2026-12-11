import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from operiq import dataset_io, generator
from operiq.conformance import validate_dataset


class Generator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = generator.GeneratorConfig()
        cls.dataset, cls.truth = generator.generate(cls.cfg)

    def test_same_seed_is_byte_identical(self):
        again, _ = generator.generate(generator.GeneratorConfig())
        self.assertEqual(dataset_io.dataset_sha256(self.dataset), dataset_io.dataset_sha256(again))

    def test_different_seed_differs(self):
        other, _ = generator.generate(generator.GeneratorConfig(seed=7))
        self.assertNotEqual(dataset_io.dataset_sha256(self.dataset), dataset_io.dataset_sha256(other))

    def test_generated_dataset_fully_conforms_to_the_contract(self):
        result = validate_dataset(self.dataset)
        self.assertTrue(result.usable)
        self.assertEqual(result.rejections, [])
        self.assertEqual(result.batch_rejections, [])
        self.assertEqual(result.informational, [])
        self.assertGreater(len(result.accepted), 5000)

    def test_dataset_is_labeled_synthetic_and_has_no_ground_truth(self):
        self.assertIs(self.dataset["synthetic"], True)
        text = json.dumps(self.dataset)
        for leak in ("ground_truth", "shortfall", "scenario", "seed", "affected"):
            self.assertNotIn(leak, text)
        self.assertTrue(self.truth["ground_truth"]["synthetic"])

    def test_batches_are_ordered_and_include_late_arrivals(self):
        times = [b["ingested_at"] for b in self.dataset["batches"]]
        self.assertEqual(times, sorted(times))
        self.assertEqual(self.dataset["batch_order"], [b["batch_id"] for b in self.dataset["batches"]])
        late = [r for b in self.dataset["batches"] for r in b["records"]
                if r["event_at"][:10] < b["ingested_at"][:10]
                and (date.fromisoformat(b["ingested_at"][:10]) - date.fromisoformat(r["event_at"][:10])).days >= 2]
        self.assertGreater(len(late), 0)

    def test_scenario_only_removes_volume_in_the_affected_branch_and_days(self):
        week = self.cfg.monitored_week_start

        def transactions(branch, day):
            return sum(1 for b in self.dataset["batches"] for r in b["records"]
                       if r["record_type"] == "sale" and r["branch_id"] == branch
                       and r["event_at"][:10] == day.isoformat())

        affected = [week + timedelta(days=d) for d in self.cfg.shortfall_weekdays]
        self.assertEqual(sorted(self.truth["ground_truth"]["affected_days"]),
                         [d.isoformat() for d in affected])
        history = [transactions("B01", week - timedelta(days=7 * k) + timedelta(days=2)) for k in range(1, 9)]
        self.assertLess(transactions("B01", affected[0]), min(history))

    def test_config_validation(self):
        for bad in (generator.GeneratorConfig(start=date(2026, 1, 6)),
                    generator.GeneratorConfig(weeks=10),
                    generator.GeneratorConfig(shortfall_pct=120),
                    generator.GeneratorConfig(shortfall_branch="ZZ")):
            with self.assertRaises(ValueError):
                bad.validate()

    def test_control_run_without_scenario_has_no_affected_days(self):
        _, truth = generator.generate(generator.GeneratorConfig(shortfall_branch=None))
        self.assertEqual(truth["ground_truth"]["affected_days"], [])
        self.assertEqual(truth["ground_truth"]["expected_detection"], "within_expectation")


class DatasetIO(unittest.TestCase):
    def test_round_trip_is_lossless_and_deterministic(self):
        raw, truth = generator.generate(generator.GeneratorConfig())
        with tempfile.TemporaryDirectory() as tmp:
            a, b, t = Path(tmp, "a"), Path(tmp, "b"), Path(tmp, "truth")
            dataset_io.write_dataset(raw, a)
            dataset_io.write_dataset(raw, b)
            dataset_io.write_truth(truth, t)
            self.assertEqual(dataset_io.read_dataset(a), raw)
            self.assertEqual((a / "header.json").read_bytes(), (b / "header.json").read_bytes())
            self.assertFalse((a / "ground_truth.json").exists())
            self.assertTrue((t / "ground_truth.json").exists() and (t / "manifest.json").exists())

    def test_missing_header_or_batch_is_a_format_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(dataset_io.DatasetFormatError):
                dataset_io.read_dataset(tmp)
            Path(tmp, "header.json").write_text('{"batch_order": ["gone"]}', encoding="utf-8")
            with self.assertRaises(dataset_io.DatasetFormatError):
                dataset_io.read_dataset(tmp)


if __name__ == "__main__":
    unittest.main()
