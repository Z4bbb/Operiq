"""Coverage and as-of behaviour (Q-S9). All data here is synthetic.

Coverage declarations are carried in ingestion batches, evaluated as of the
run's as-of instant, and may never shrink.
"""

import copy
import unittest
from datetime import date, timedelta
from decimal import Decimal

from helpers import batch, dataset, declare, ret, sale
from operiq import detector, evidence, generator, pipeline, timeutil
from operiq.conformance import FLAG_OUTSIDE_COVERAGE, Reason, validate_dataset

T = timeutil.parse_instant
START = date(2026, 1, 5)  # a Monday
MONITORED = date(2026, 5, 4)  # the 18th week: 17 complete weeks precede it


def daily_sales(first: date, last: date) -> list:
    """One sale per day; the amount varies so past errors have a non-zero spread."""
    records, day = [], first
    while day <= last:
        offset = (day - START).days
        week, weekday = divmod(offset, 7)
        price = f"{100 + (week * 7 + weekday * 3) % 13}.00"
        record_id = f"S-{day.isoformat()}"
        records.append(sale(record_id, event_at=f"{day.isoformat()}T12:00:00Z", lines=[
            {"line_id": f"{record_id}-L1", "product_id": "P01", "quantity": 1, "unit_price": price}]))
        day += timedelta(days=1)
    return records


def staged_dataset():
    """History, then the monitored week (4-10 May) delivered in two later batches."""
    return dataset(
        batch("history", "2026-05-04T03:00:00Z", *daily_sales(START, date(2026, 5, 3)),
              coverage=[declare("2026-01-05", "2026-05-03")]),
        batch("mon-wed", "2026-05-07T03:00:00Z", *daily_sales(MONITORED, date(2026, 5, 6)),
              coverage=[declare("2026-01-05", "2026-05-06")]),
        batch("thu-sun", "2026-05-11T03:00:00Z", *daily_sales(date(2026, 5, 7), date(2026, 5, 10)),
              coverage=[declare("2026-01-05", "2026-05-10")]),
    )


def run(raw, as_of, week=MONITORED, branch="B1"):
    return pipeline.run(raw, branch, T(as_of), week)


class AuditReproduction(unittest.TestCase):
    """The control branch must not show a shortfall because data had not arrived."""

    @classmethod
    def setUpClass(cls):
        cls.cfg = generator.GeneratorConfig()
        cls.raw, _ = generator.generate(cls.cfg)

    def test_control_branch_is_not_classified_before_the_week_is_covered(self):
        for as_of in ("2026-05-20T06:00:00Z", "2026-05-23T06:00:00Z", "2026-05-25T01:00:00Z"):
            with self.subTest(as_of):
                output = pipeline.run(self.raw, "B02", T(as_of), self.cfg.monitored_week_start)
                self.assertNotIn(output.detection.status,
                                 (detector.DOWNWARD_DEVIATION, detector.UPWARD_DEVIATION,
                                  detector.WITHIN_EXPECTATION))
                self.assertFalse(output.detection.investigate)
                self.assertIsNone(output.detection.current)
                self.assertIsNone(output.detection.score)


class LaterDeclarations(unittest.TestCase):
    def test_run_before_the_declaring_batch_has_insufficient_data(self):
        output = run(staged_dataset(), "2026-05-08T00:00:00Z")
        self.assertEqual(output.detection.status, detector.MONITORED_WEEK_INCOMPLETE)
        self.assertEqual(output.conformance.coverage["B1"], (START, date(2026, 5, 6)))
        self.assertIn("Insufficient data", output.report_markdown)
        self.assertNotIn("below expectation", output.report_markdown)
        self.assertNotIn("Daily breakdown", output.report_markdown)
        item = evidence.evidence_by_id(output.package)["EV-COVERAGE"]
        self.assertEqual(item["uncovered_dates"],
                         ["2026-05-07", "2026-05-08", "2026-05-09", "2026-05-10"])
        self.assertNotIn("EV-WEEK", evidence.evidence_by_id(output.package))
        self.assertIsNone(evidence.evidence_by_id(output.package)["EV-DETECTION"]["history_weeks"])

    def test_run_after_the_declaring_batch_is_assessed(self):
        output = run(staged_dataset(), "2026-05-11T03:00:00Z")  # exactly the batch's instant
        self.assertEqual(output.detection.status, detector.WITHIN_EXPECTATION)
        self.assertEqual(output.detection.history_weeks, 17)
        self.assertEqual(evidence.evidence_by_id(output.package)["EV-COVERAGE"]["uncovered_dates"], [])

    def test_records_without_a_declaration_do_not_make_a_week_complete(self):
        records = daily_sales(START, date(2026, 5, 10))
        raw = dataset(batch("data", "2026-05-11T03:00:00Z", *records, coverage=[]),
                      batch("declared", "2026-05-12T03:00:00Z",
                            coverage=[declare("2026-01-05", "2026-05-10")]))
        before = run(raw, "2026-05-11T12:00:00Z")
        self.assertEqual(before.detection.status, detector.MONITORED_WEEK_INCOMPLETE)
        self.assertNotIn("B1", before.conformance.coverage)
        # no declaration yet: every accepted record is outside coverage
        self.assertTrue(all(FLAG_OUTSIDE_COVERAGE in r.flags for r in before.conformance.accepted))
        after = run(raw, "2026-05-12T12:00:00Z")
        self.assertEqual(after.detection.status, detector.WITHIN_EXPECTATION)
        self.assertTrue(all(r.flags == () for r in after.conformance.accepted))

    def test_later_advancement_does_not_change_an_earlier_as_of_result(self):
        full = staged_dataset()
        truncated = copy.deepcopy(full)
        truncated["batches"] = truncated["batches"][:2]
        truncated["batch_order"] = truncated["batch_order"][:2]
        a, b = run(truncated, "2026-05-08T00:00:00Z"), run(full, "2026-05-08T00:00:00Z")
        self.assertEqual(evidence.package_json(a.package), evidence.package_json(b.package))
        self.assertEqual(a.report_markdown, b.report_markdown)
        self.assertEqual(a.conformance.coverage, b.conformance.coverage)

    def test_same_dataset_and_as_of_give_identical_output(self):
        a, b = (run(staged_dataset(), "2026-05-12T00:00:00Z") for _ in range(2))
        self.assertEqual(evidence.package_json(a.package), evidence.package_json(b.package))
        self.assertEqual(a.report_markdown, b.report_markdown)


class Shrinking(unittest.TestCase):
    def shrink(self, start, through, **batch_kw):
        raw = staged_dataset()
        records = batch_kw.get("records", [sale("LATE", event_at="2026-05-11T12:00:00Z")])
        raw["batches"].append(batch("shrink", "2026-05-12T03:00:00Z", *records,
                                    coverage=[declare(start, through)]))
        raw["batch_order"].append("shrink")
        return raw

    def test_shrinking_either_end_rejects_the_batch(self):
        for start, through in (("2026-01-05", "2026-05-09"), ("2026-01-12", "2026-05-10"),
                               ("2026-01-12", "2026-05-31"), ("2026-03-02", "2026-03-08")):
            with self.subTest((start, through)):
                result = validate_dataset(self.shrink(start, through))
                self.assertEqual(result.batch_rejections, [("shrink", Reason.COVERAGE_SHRINK)])
                self.assertEqual(result.coverage["B1"], (START, date(2026, 5, 10)))

    def test_rejected_batch_and_its_records_stay_visible(self):
        result = validate_dataset(self.shrink("2026-01-05", "2026-05-09"))
        self.assertNotIn("LATE", [r.record_id for r in result.accepted])
        rejected = [r for r in result.rejections if r.batch_id == "shrink"]
        self.assertEqual({(r.kind, r.record_id, r.position, r.reason) for r in rejected},
                         {("record", "LATE", 0, Reason.COVERAGE_SHRINK),
                          ("coverage", None, 0, Reason.COVERAGE_SHRINK)})
        self.assertEqual(result.summary()["records_rejected"], 1)
        self.assertEqual(result.summary()["coverage_declarations_rejected"], 1)
        self.assertEqual(result.snapshot_id, "SYN-TEST@thu-sun")

    def test_report_names_the_rejected_batch(self):
        output = run(self.shrink("2026-01-05", "2026-05-09"), "2026-05-13T00:00:00Z")
        self.assertIn("shrink: coverage shrink", output.report_markdown)

    def test_a_shrink_rejected_batch_never_moves_the_sequence_maximum(self):
        raw = self.shrink("2026-01-05", "2026-05-09")  # ingested 05-12
        raw["batches"].append(batch("next", "2026-05-11T04:00:00Z", sale("OK", event_at="2026-05-11T09:00:00Z")))
        result = validate_dataset(raw)
        self.assertIn("OK", [r.record_id for r in result.accepted])

    def test_extending_in_either_direction_is_accepted(self):
        result = validate_dataset(self.shrink("2025-12-29", "2026-05-17"))
        self.assertEqual(result.batch_rejections, [])
        self.assertEqual(result.coverage["B1"], (date(2025, 12, 29), date(2026, 5, 17)))


class DeclarationValidation(unittest.TestCase):
    def check(self, declarations, reason):
        raw = dataset(batch("b1", "2026-05-11T03:00:00Z", sale("S1"), coverage=declarations))
        result = validate_dataset(raw)
        self.assertTrue(result.usable)
        self.assertEqual({(r.kind, r.reason) for r in result.rejections}, {("coverage", reason)})
        self.assertEqual(result.coverage, {})
        self.assertEqual([r.record_id for r in result.accepted], ["S1"])  # records are unaffected

    def test_invalid_declarations_are_rejected_individually(self):
        for bad in (declare("2026-02-01", "2026-01-01"), declare("soon", "2026-01-01"),
                    declare("2026-01-05", "2026-02-01", branch="ZZ"),
                    declare("2026-01-05", "2026-02-01", group="inventory_movements"), "nonsense"):
            with self.subTest(bad):
                self.check([bad], Reason.INVALID_COVERAGE)

    def test_differing_declarations_in_one_batch_are_all_rejected_in_any_order(self):
        pair = [declare("2026-01-05", "2026-01-11"), declare("2026-03-02", "2026-03-08")]
        for order in (pair, pair[::-1]):
            self.check(order, Reason.COVERAGE_CONFLICT)

    def test_identical_redeclaration_is_harmless(self):
        d = declare("2026-01-05", "2026-02-01")
        result = validate_dataset(dataset(batch("b1", "2026-05-11T03:00:00Z", coverage=[d, dict(d)]),
                                          batch("b2", "2026-05-12T03:00:00Z", coverage=[dict(d)])))
        self.assertEqual(result.rejections, [])
        self.assertEqual(result.batch_rejections, [])

    def test_header_coverage_is_refused_not_silently_ignored(self):
        raw = staged_dataset()
        raw["coverage"] = [declare("2026-01-05", "2026-12-27")]
        result = validate_dataset(raw)
        self.assertFalse(result.usable)
        self.assertIn("ingestion batches", " ".join(result.dataset_errors))


class Boundaries(unittest.TestCase):
    def assess(self, start, through, week=MONITORED):
        raw = dataset(batch("b1", "2026-05-20T03:00:00Z", *daily_sales(START, date(2026, 5, 10)),
                            coverage=[declare(start, through)]))
        return run(raw, "2026-05-21T00:00:00Z", week)

    def test_the_week_must_be_covered_monday_through_sunday(self):
        self.assertEqual(self.assess("2026-01-05", "2026-05-10").detection.status,
                         detector.WITHIN_EXPECTATION)
        self.assertEqual(self.assess("2026-01-05", "2026-05-09").detection.status,  # Saturday
                         detector.MONITORED_WEEK_INCOMPLETE)
        self.assertEqual(self.assess("2026-05-05", "2026-05-10").detection.status,  # from Tuesday
                         detector.MONITORED_WEEK_INCOMPLETE)

    def test_history_counts_only_complete_weeks(self):
        # Coverage from a Tuesday: the first partial week does not count.
        full = self.assess("2026-01-05", "2026-05-10")
        partial = self.assess("2026-01-06", "2026-05-10")
        self.assertEqual((full.detection.history_weeks, partial.detection.history_weeks), (17, 16))
        self.assertEqual(full.conformance.complete_weeks, {"B1": 18})
        self.assertEqual(partial.conformance.complete_weeks, {"B1": 17})
        for error in partial.detection.errors:
            self.assertGreaterEqual(error.week_start, date(2026, 1, 12) + timedelta(weeks=8))

    def test_too_little_history_is_not_classified(self):
        output = self.assess("2026-01-26", "2026-05-10")  # 14 complete weeks before
        self.assertEqual(output.detection.status, detector.NO_RELIABLE_BASELINE)
        self.assertIsNone(output.detection.current)

    def test_no_activity_inside_coverage_is_zero_and_outside_is_unknown(self):
        raw = dataset(batch("b1", "2026-05-11T03:00:00Z", sale("S1", event_at="2026-03-02T12:00:00Z"),
                            coverage=[declare("2026-03-01", "2026-03-03")]))
        conformance = validate_dataset(raw)
        series = pipeline.net_sales_series(conformance, "B1")[1]
        self.assertEqual(series, {date(2026, 3, 1): 0, date(2026, 3, 2): Decimal("10.00"),
                                  date(2026, 3, 3): 0})
        self.assertNotIn(date(2026, 3, 4), series)

    def test_branch_with_no_declaration_has_no_series_at_all(self):
        raw = dataset(batch("b1", "2026-05-11T03:00:00Z", sale("S1"), coverage=[]))
        self.assertEqual(pipeline.net_sales_series(validate_dataset(raw), "B1")[1], {})


class AsOfSequence(unittest.TestCase):
    def test_a_later_appended_batch_cannot_backdate_coverage_into_an_earlier_view(self):
        raw = staged_dataset()
        # appended after "thu-sun" (05-11) but stamped earlier: out of sequence
        raw["batches"].append(batch("backdated", "2026-05-07T04:00:00Z",
                                    coverage=[declare("2026-01-05", "2026-05-10")]))
        output = run(raw, "2026-05-08T00:00:00Z")
        self.assertEqual(output.detection.status, detector.MONITORED_WEEK_INCOMPLETE)
        self.assertEqual(output.conformance.batch_rejections,
                         [("backdated", Reason.BATCH_OUT_OF_SEQUENCE)])

    def test_out_of_sequence_records_stay_visible(self):
        result = validate_dataset(dataset(batch("b1", "2026-03-04T03:00:00Z", sale("S1")),
                                          batch("b2", "2026-03-03T03:00:00Z", sale("S2"), ret("R1"))))
        self.assertEqual([(r.record_id, r.position, r.reason) for r in result.rejections],
                         [("S2", 0, Reason.BATCH_OUT_OF_SEQUENCE), ("R1", 1, Reason.BATCH_OUT_OF_SEQUENCE)])


if __name__ == "__main__":
    unittest.main()
