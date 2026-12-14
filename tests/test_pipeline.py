"""End-to-end tests of the complete vertical slice (generator -> report)."""

import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from operiq import cli, dataset_io, detector, evidence, generator, pipeline, timeutil

CFG = generator.GeneratorConfig()
AS_OF = timeutil.parse_instant(CFG.default_as_of)


class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw, cls.truth = generator.generate(CFG)
        cls.affected = pipeline.run(cls.raw, "B01", AS_OF)
        cls.control = pipeline.run(cls.raw, "B02", AS_OF)

    def test_known_scenario_is_detected_and_control_is_not(self):
        truth = self.truth["ground_truth"]
        self.assertEqual(self.affected.detection.status, truth["expected_detection"])
        self.assertEqual(self.affected.detection.week_start, CFG.monitored_week_start)
        self.assertEqual(self.control.detection.status, detector.WITHIN_EXPECTATION)

    def test_default_week_is_the_last_complete_week(self):
        self.assertEqual(pipeline.last_complete_week(AS_OF, "Europe/Lisbon"), CFG.monitored_week_start)

    def test_the_weekdays_with_the_biggest_shortfall_are_the_injected_ones(self):
        days = evidence.evidence_by_id(self.affected.package)["EV-WEEK"]["days"]
        worst = sorted(days, key=lambda d: Decimal(d["difference"]))[:4]
        injected = set(self.truth["ground_truth"]["affected_days"])
        self.assertTrue({d["date"] for d in worst} <= injected)

    def test_evidence_is_traceable_to_source_records(self):
        ev = evidence.evidence_by_id(self.affected.package)
        accepted = {r.record_id: r for r in self.affected.conformance.accepted}
        week_total = Decimal("0")
        for day in ev["EV-WEEK"]["days"]:
            amounts = Decimal("0")
            for item in day["records"]:
                record = accepted[item["record_id"]]
                self.assertEqual(record.branch_id, "B01")
                self.assertEqual(record.batch_id, item["batch_id"])
                self.assertEqual(str(record.business_date), day["date"])
                self.assertEqual(Decimal(item["amount"]), record.net_amount)
                amounts += Decimal(item["amount"])
            self.assertEqual(amounts, Decimal(day["actual"]))  # the day total is exactly its records
            week_total += amounts
        self.assertEqual(week_total, Decimal(ev["EV-WEEK"]["actual"]))

    def test_baseline_evidence_names_eight_source_dates_per_weekday(self):
        baseline = evidence.evidence_by_id(self.affected.package)["EV-BASELINE"]
        self.assertEqual(len(baseline["weekdays"]), 7)
        for entry in baseline["weekdays"]:
            self.assertEqual(len(entry["sources"]), 8)
            self.assertTrue(all(date.fromisoformat(s["date"]) < CFG.monitored_week_start
                                for s in entry["sources"]))
        self.assertEqual(len(evidence.evidence_by_id(self.affected.package)["EV-ERRORS"]["errors"]), 8)

    def test_report_cites_only_evidence_that_exists_and_labels_synthetic(self):
        for output in (self.affected, self.control):
            ids = {item["id"] for item in output.package["evidence"]}
            cited = set(re.findall(r"EV-[A-Z]+", output.report_markdown))
            self.assertTrue(cited <= ids, cited - ids)
            self.assertIn("Synthetic data", output.report_markdown)
            self.assertIn("Not investigated", output.report_markdown)

    def test_report_figures_match_the_package(self):
        ev = evidence.evidence_by_id(self.affected.package)
        text = self.affected.report_markdown
        self.assertIn(ev["EV-WEEK"]["actual"], text)
        self.assertIn(ev["EV-WEEK"]["expected"], text)
        self.assertIn(ev["EV-DETECTION"]["score"], text)
        for day in ev["EV-WEEK"]["days"]:
            self.assertIn(day["actual"], text)

    def test_report_makes_no_causal_claim_in_milestone_1(self):
        text = self.affected.report_markdown.lower()
        self.assertIn("not **why**".lower(), text)
        for banned in ("stockout", "because", "caused by", "due to", "we recommend"):
            self.assertNotIn(banned, text)

    def test_outputs_are_deterministic(self):
        again = pipeline.run(self.raw, "B01", AS_OF)
        self.assertEqual(evidence.package_json(again.package), evidence.package_json(self.affected.package))
        self.assertEqual(again.report_markdown, self.affected.report_markdown)

    def test_package_records_provenance_without_wall_clock_time(self):
        ev = evidence.evidence_by_id(self.affected.package)["EV-DATASET"]
        view = pipeline.as_of_view(self.raw, self.affected.conformance)
        self.assertLess(len(view["batches"]), len(self.raw["batches"]))
        self.assertEqual(ev["input_sha256"], dataset_io.dataset_sha256(view))
        self.assertTrue(ev["synthetic"])
        self.assertEqual(ev["snapshot_id"], self.affected.conformance.snapshot_id)
        self.assertEqual(ev["as_of"], CFG.default_as_of)
        self.assertEqual(evidence.evidence_by_id(self.affected.package)["EV-DETECTION"]["config"]["version"],
                         "m1-provisional-1")

    def test_late_ingestion_is_visible_in_the_as_of_view(self):
        self.assertGreater(self.affected.conformance.batches_after_as_of, 0)
        later = pipeline.run(self.raw, "B01", AS_OF + timedelta(days=10), CFG.monitored_week_start)
        self.assertEqual(later.conformance.batches_after_as_of, 0)
        self.assertGreater(len(later.conformance.accepted), len(self.affected.conformance.accepted))

    def test_early_week_has_no_reliable_baseline(self):
        output = pipeline.run(self.raw, "B01", AS_OF, CFG.start + timedelta(weeks=5))
        self.assertEqual(output.detection.status, detector.NO_RELIABLE_BASELINE)
        self.assertIn("No reliable baseline", output.report_markdown)
        self.assertNotIn("Daily breakdown", output.report_markdown)

    def test_invalid_inputs_fail_loudly(self):
        with self.assertRaises(pipeline.PipelineError):
            pipeline.run(self.raw, "NOPE", AS_OF)
        broken = dict(self.raw, synthetic=False)
        with self.assertRaises(pipeline.PipelineError):
            pipeline.run(broken, "B01", AS_OF)

    def test_pipeline_does_not_need_the_ground_truth(self):
        # The dataset is the only input; there is no argument through which truth could flow.
        self.assertNotIn("ground_truth", json.dumps(self.raw))


class Cli(unittest.TestCase):
    def test_generate_then_run_writes_report_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            ds, truth, out = (Path(tmp, n) for n in ("ds", "truth", "out"))
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["generate", "--out", str(ds), "--truth-out", str(truth)]), 0)
                code = cli.main(["run", "--dataset", str(ds), "--branch", "B01",
                                 "--as-of", CFG.default_as_of, "--out", str(out)])
            self.assertEqual(code, 0)
            report = (out / "B01_2026-05-18.report.md").read_text(encoding="utf-8")
            package = json.loads((out / "B01_2026-05-18.evidence.json").read_text(encoding="utf-8"))
            self.assertIn("below expectation", report)
            self.assertEqual(package["status"], detector.DOWNWARD_DEVIATION)
            self.assertFalse((ds / "ground_truth.json").exists())

    def test_cli_reports_errors_with_exit_code_2(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stderr(io.StringIO()) as err:
            code = cli.main(["run", "--dataset", tmp, "--branch", "B01",
                             "--as-of", CFG.default_as_of, "--out", str(Path(tmp, "o"))])
        self.assertEqual(code, 2)
        self.assertIn("error:", err.getvalue())
        with tempfile.TemporaryDirectory() as tmp, redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["run", "--dataset", tmp, "--branch", "B01",
                                       "--as-of", "2026-05-25T06:00:00", "--out", tmp]), 2)  # naive as-of


if __name__ == "__main__":
    unittest.main()
