import copy
import unittest
from datetime import datetime, timezone
from decimal import Decimal

from helpers import batch, dataset, ret, sale
from operiq import conformance, config, timeutil
from operiq.conformance import Reason, validate_dataset

B1 = "2026-03-03T03:00:00Z"
B2 = "2026-03-04T03:00:00Z"
B3 = "2026-03-05T03:00:00Z"


def reasons(result):
    return [r.reason for r in result.rejections]


class Header(unittest.TestCase):
    def test_valid_header_is_usable(self):
        result = validate_dataset(dataset(batch("b1", B1, sale())))
        self.assertTrue(result.usable)
        self.assertEqual(result.snapshot_id, "SYN-TEST@b1")

    def test_each_header_defect_makes_the_dataset_unusable(self):
        cases = {
            "wrong contract version": {"contract_version": "9.9.9"},
            "not marked synthetic": {"synthetic": False},
            "missing synthetic marker": {"synthetic": None},
            "wrong currency": {"currency": "EUR"},
            "missing dataset id": {"dataset_id": ""},
            "invalid zone": {"branches": [{"branch_id": "B1", "timezone": "Nowhere/Land"}]},
            "no branches": {"branches": []},
            "duplicate branch": {"branches": [{"branch_id": "B1", "timezone": "Europe/Lisbon"}] * 2},
            "no coverage": {"coverage": []},
            "coverage ends before start": {"coverage": [{
                "branch_id": "B1", "data_group": "sales_and_returns",
                "start_date": "2026-02-01", "complete_through": "2026-01-01"}]},
            "unsupported coverage group": {"coverage": [{
                "branch_id": "B1", "data_group": "inventory_movements",
                "start_date": "2026-01-01", "complete_through": "2026-02-01"}]},
        }
        for name, change in cases.items():
            with self.subTest(name):
                result = validate_dataset(dataset(batch("b1", B1, sale()), **change))
                self.assertFalse(result.usable, name)
                self.assertEqual(result.accepted, [])

    def test_not_an_object(self):
        self.assertFalse(validate_dataset([]).usable)


class RecordRejections(unittest.TestCase):
    def check(self, record, expected_reason):
        result = validate_dataset(dataset(batch("b1", B1, record)))
        self.assertEqual(reasons(result), [expected_reason])
        self.assertEqual(result.accepted, [])

    def test_timestamp_without_offset_is_rejected_as_ambiguous(self):
        self.check(sale(event_at="2026-03-02T10:00:00"), Reason.AMBIGUOUS_TIMESTAMP)

    def test_unparseable_timestamp(self):
        self.check(sale(event_at="soon"), Reason.INVALID_TIMESTAMP)

    def test_missing_required_fields(self):
        for field in ("record_id", "branch_id", "event_at", "source_recorded_at"):
            with self.subTest(field):
                record = sale()
                del record[field]
                self.check(record, Reason.MISSING_FIELD)

    def test_unknown_branch(self):
        self.check(sale(branch="ZZ"), Reason.UNKNOWN_BRANCH)

    def test_corrections_are_not_supported_in_milestone_1(self):
        self.check({"record_type": "void", "record_id": "V1", "target_id": "S1"}, Reason.UNSUPPORTED_TYPE)
        self.check({"record_type": "inventory_movement", "record_id": "M1"}, Reason.UNSUPPORTED_TYPE)

    def test_invalid_quantities(self):
        for bad in (0, -1, 1.5, "2", True, None):
            with self.subTest(bad):
                line = {"line_id": "L", "product_id": "P01", "quantity": bad, "unit_price": "1.00"}
                result = validate_dataset(dataset(batch("b1", B1, sale(lines=[line]))))
                self.assertEqual(len(result.rejections), 1)
                self.assertIn(result.rejections[0].reason, (Reason.INVALID_QUANTITY, Reason.MISSING_FIELD))

    def test_invalid_amounts(self):
        for bad in ("-1.00", "1.234", "abc", 5.0, "", "1e3"):
            with self.subTest(bad):
                line = {"line_id": "L", "product_id": "P01", "quantity": 1, "unit_price": bad}
                result = validate_dataset(dataset(batch("b1", B1, sale(lines=[line]))))
                self.assertEqual(len(result.rejections), 1)

    def test_no_lines_and_duplicate_line_ids(self):
        self.check(sale(lines=[]), Reason.NO_LINES)
        line = {"line_id": "L", "product_id": "P01", "quantity": 1, "unit_price": "1.00"}
        self.check(sale(lines=[line, dict(line)]), Reason.DUPLICATE_LINE)

    def test_line_identifier_reused_by_another_record(self):
        a = sale("S1")
        b = sale("S2", lines=[{"line_id": "S1-L1", "product_id": "P01", "quantity": 1, "unit_price": "1.00"}])
        result = validate_dataset(dataset(batch("b1", B1, a, b)))
        self.assertEqual(reasons(result), [Reason.IDENTIFIER_CONFLICT])
        self.assertEqual([r.record_id for r in result.accepted], ["S1"])

    def test_one_bad_record_does_not_reject_its_neighbours(self):
        result = validate_dataset(dataset(batch("b1", B1, sale("S1"), sale("S2", branch="ZZ"), sale("S3"))))
        self.assertEqual([r.record_id for r in result.accepted], ["S1", "S3"])
        self.assertEqual(result.rejections[0].record_id, "S2")


class Resends(unittest.TestCase):
    def test_identical_resend_is_harmless(self):
        result = validate_dataset(dataset(batch("b1", B1, sale()), batch("b2", B2, sale())))
        self.assertEqual(len(result.accepted), 1)
        self.assertEqual(result.rejections, [])
        self.assertEqual(result.informational[0][0], "duplicate resend ignored")

    def test_resend_with_different_content_is_a_conflict(self):
        changed = sale(event_at="2026-03-02T11:00:00Z")
        result = validate_dataset(dataset(batch("b1", B1, sale()), batch("b2", B2, changed)))
        self.assertEqual(reasons(result), [Reason.CONFLICTING_RESEND])
        self.assertEqual(len(result.accepted), 1)

    def test_resubmission_of_a_rejected_record_is_traceable(self):
        bad = sale("S1", branch="ZZ")
        fixed = sale("S1")
        result = validate_dataset(dataset(batch("b1", B1, bad), batch("b2", B2, fixed)))
        self.assertEqual(reasons(result), [Reason.UNKNOWN_BRANCH])
        self.assertEqual([r.record_id for r in result.accepted], ["S1"])
        kinds = [i[0] for i in result.informational]
        self.assertIn("resubmission of rejected record", kinds)


class Returns(unittest.TestCase):
    def test_linked_return_resolves_and_is_attributed_where_recorded(self):
        result = validate_dataset(dataset(batch("b1", B1, sale("S1", event_at="2026-03-02T10:00:00Z")),
                                          batch("b2", B2, ret("R1", event_at="2026-03-04T09:00:00Z"))))
        self.assertEqual(result.rejections, [])
        returned = result.accepted[1]
        self.assertEqual(str(returned.business_date), "2026-03-04")  # its own date, not the sale's
        self.assertEqual(returned.net_amount, Decimal("-5.00"))

    def test_return_may_reference_a_sale_in_the_same_batch_even_listed_first(self):
        result = validate_dataset(dataset(batch("b1", B1, ret("R1"), sale("S1"))))
        self.assertEqual(result.rejections, [])
        self.assertEqual(len(result.accepted), 2)

    def test_return_referencing_an_unknown_or_not_yet_ingested_sale_is_rejected(self):
        result = validate_dataset(dataset(batch("b1", B1, ret("R1", original="NOPE"))))
        self.assertEqual(reasons(result), [Reason.UNRESOLVED_REFERENCE])
        later = validate_dataset(dataset(batch("b1", B1, ret("R1")), batch("b2", B2, sale("S1"))))
        self.assertEqual(reasons(later), [Reason.UNRESOLVED_REFERENCE])

    def test_return_cannot_reference_another_return(self):
        result = validate_dataset(dataset(batch("b1", B1, sale("S1"), ret("R1")),
                                          batch("b2", B2, ret("R2", original="R1"))))
        self.assertEqual(reasons(result), [Reason.UNRESOLVED_REFERENCE])

    def test_unlinked_return_must_declare_why(self):
        ok = validate_dataset(dataset(batch("b1", B1, ret("R1", original=None, unlinked="predates_dataset"),
                                            ret("R2", original=None, unlinked="unknown"))))
        self.assertEqual(ok.rejections, [])
        self.assertEqual({r.unlinked_reason for r in ok.accepted}, {"predates_dataset", "unknown"})
        for record, reason in ((ret("R3", original=None), Reason.MISSING_RETURN_LINK),
                               (ret("R4", original="S1", unlinked="unknown"), Reason.AMBIGUOUS_RETURN_LINK),
                               (ret("R5", original=None, unlinked="because"), Reason.INVALID_UNLINKED)):
            with self.subTest(reason):
                result = validate_dataset(dataset(batch("b1", B1, sale("S1"), record)))
                self.assertEqual(reasons(result), [reason])

    def test_return_needs_its_own_valid_refund_amount(self):
        record = ret("R1", original=None, unlinked="unknown")
        del record["refund_amount"]
        result = validate_dataset(dataset(batch("b1", B1, record)))
        self.assertEqual(reasons(result), [Reason.MISSING_FIELD])
        result = validate_dataset(dataset(batch("b1", B1, ret("R1", original=None, unlinked="unknown", refund="-2.00"))))
        self.assertEqual(reasons(result), [Reason.INVALID_AMOUNT])

    def test_cross_branch_return_is_attributed_to_the_recording_branch(self):
        branches = [{"branch_id": "B1", "timezone": "Europe/Lisbon"}, {"branch_id": "B2", "timezone": "Europe/Lisbon"}]
        coverage = [{"branch_id": b, "data_group": "sales_and_returns",
                     "start_date": "2026-01-05", "complete_through": "2026-12-27"} for b in ("B1", "B2")]
        result = validate_dataset(dataset(batch("b1", B1, sale("S1", branch="B1"), ret("R1", branch="B2")),
                                          branches=branches, coverage=coverage))
        self.assertEqual(result.rejections, [])
        self.assertEqual(result.accepted[1].branch_id, "B2")


class BatchSequenceAndAsOf(unittest.TestCase):
    def test_batch_older_than_the_running_maximum_is_rejected_in_full(self):
        result = validate_dataset(dataset(
            batch("b1", B2, sale("S1")),
            batch("b2", B1, sale("S2"), sale("S3")),  # older than b1
            batch("b3", B3, sale("S4"))))
        self.assertEqual(result.batch_rejections, [("b2", Reason.BATCH_OUT_OF_SEQUENCE)])
        self.assertEqual([r.record_id for r in result.accepted], ["S1", "S4"])

    def test_a_rejected_batch_never_moves_the_maximum(self):
        result = validate_dataset(dataset(
            batch("b1", B1, sale("S1")),
            batch("b2", B3, sale("S2")),
            batch("b3", B2, sale("S3")),   # out of sequence vs b2
            batch("b4", B3, sale("S4"))))  # equal to the maximum: allowed
        self.assertEqual(result.batch_rejections, [("b3", Reason.BATCH_OUT_OF_SEQUENCE)])
        self.assertEqual([r.record_id for r in result.accepted], ["S1", "S2", "S4"])

    def test_equal_ingested_at_is_allowed(self):
        result = validate_dataset(dataset(batch("b1", B1, sale("S1")), batch("b2", B1, sale("S2"))))
        self.assertEqual(result.batch_rejections, [])

    def test_invalid_and_duplicate_batches(self):
        result = validate_dataset(dataset(batch("b1", "2026-03-03T03:00:00", sale("S1")),
                                          batch("b2", B1, sale("S2")), batch("b2", B2, sale("S3"))))
        self.assertEqual(result.batch_rejections, [("b1", Reason.INVALID_BATCH_TIMESTAMP),
                                                   ("b2", Reason.DUPLICATE_BATCH_ID)])
        self.assertEqual([r.record_id for r in result.accepted], ["S2"])

    def test_as_of_includes_only_batches_ingested_by_then(self):
        raw = dataset(batch("b1", B1, sale("S1")), batch("b2", B2, sale("S2")))
        early = validate_dataset(raw, timeutil.parse_instant("2026-03-03T12:00:00Z"))
        self.assertEqual([r.record_id for r in early.accepted], ["S1"])
        self.assertEqual(early.batches_after_as_of, 1)
        self.assertEqual(early.snapshot_id, "SYN-TEST@b1")
        late = validate_dataset(raw, timeutil.parse_instant("2026-03-09T00:00:00Z"))
        self.assertEqual(len(late.accepted), 2)
        self.assertEqual(late.snapshot_id, "SYN-TEST@b2")

    def test_as_of_result_is_unchanged_by_later_data(self):
        raw = dataset(batch("b1", B1, sale("S1")))
        as_of = timeutil.parse_instant("2026-03-03T12:00:00Z")
        def view(result):  # everything inside the as-of view
            return (result.snapshot_id, result.accepted, result.rejections,
                    result.batch_rejections, result.informational)

        before = validate_dataset(raw, as_of)
        grown = copy.deepcopy(raw)
        grown["batches"].append(batch("b2", B2, sale("S2", branch="ZZ")))
        after = validate_dataset(grown, as_of)
        self.assertEqual(view(after), view(before))
        self.assertEqual(after.batches_after_as_of, 1)  # only the out-of-view counter differs

    def test_empty_dataset_has_an_empty_snapshot(self):
        self.assertEqual(validate_dataset(dataset()).snapshot_id, "SYN-TEST@empty")


class FlagsAndProvenance(unittest.TestCase):
    def test_event_outside_declared_coverage_is_accepted_and_flagged(self):
        result = validate_dataset(dataset(batch("b1", B1, sale(event_at="2025-12-01T10:00:00Z"))))
        self.assertEqual(result.rejections, [])
        self.assertEqual(result.accepted[0].flags, (conformance.FLAG_OUTSIDE_COVERAGE,))
        self.assertEqual(result.summary()["flags"], {conformance.FLAG_OUTSIDE_COVERAGE: 1})

    def test_accepted_records_carry_batch_provenance(self):
        record = validate_dataset(dataset(batch("b1", B1, sale()))).accepted[0]
        self.assertEqual(record.batch_id, "b1")
        self.assertEqual(record.ingested_at, datetime(2026, 3, 3, 3, 0, tzinfo=timezone.utc))
        self.assertEqual(record.net_amount, Decimal("10.00"))

    def test_validation_is_deterministic(self):
        raw = dataset(batch("b1", B1, sale("S1"), sale("S2", branch="ZZ"), ret("R1")))
        self.assertEqual(validate_dataset(raw).summary(), validate_dataset(raw).summary())

    def test_validation_does_not_mutate_its_input(self):
        raw = dataset(batch("b1", B1, sale("S1"), ret("R1")))
        snapshot = copy.deepcopy(raw)
        validate_dataset(raw)
        self.assertEqual(raw, snapshot)


if __name__ == "__main__":
    unittest.main()
