import unittest
from datetime import date
from decimal import Decimal

from helpers import batch, dataset, ret, sale
from operiq import netsales
from operiq.conformance import validate_dataset


class NetSales(unittest.TestCase):
    def accepted(self, *records):
        return validate_dataset(dataset(batch("b1", "2026-03-10T03:00:00Z", *records))).accepted

    def test_net_is_sales_minus_refunds_on_the_recording_date(self):
        accepted = self.accepted(
            sale("S1", event_at="2026-03-02T10:00:00Z"),                 # 10.00 on Mon 2
            sale("S2", event_at="2026-03-02T11:00:00Z"),                 # 10.00 on Mon 2
            ret("R1", event_at="2026-03-04T09:00:00Z", refund="4.00", original="S1"))  # -4 on Wed 4
        days = netsales.contributions_by_day(accepted, "B1")
        series = netsales.daily_series(days, date(2026, 3, 1), date(2026, 3, 5))
        self.assertEqual(series[date(2026, 3, 2)], Decimal("20.00"))
        self.assertEqual(series[date(2026, 3, 4)], Decimal("-4.00"))  # not netted against the sale day

    def test_days_inside_coverage_without_activity_are_zero(self):
        accepted = self.accepted(sale("S1", event_at="2026-03-02T10:00:00Z"))
        series = netsales.daily_series(netsales.contributions_by_day(accepted, "B1"),
                                       date(2026, 3, 1), date(2026, 3, 4))
        self.assertEqual(series[date(2026, 3, 1)], 0)
        self.assertEqual(len(series), 4)

    def test_refund_is_the_return_own_amount_not_recomputed_from_the_sale(self):
        accepted = self.accepted(sale("S1"), ret("R1", refund="1.23", original="S1"))
        self.assertEqual(accepted[1].net_amount, Decimal("-1.23"))

    def test_unlinked_return_still_reduces_net_sales(self):
        accepted = self.accepted(ret("R1", original=None, unlinked="predates_dataset", refund="3.00",
                                     event_at="2026-03-02T10:00:00Z"))
        series = netsales.daily_series(netsales.contributions_by_day(accepted, "B1"),
                                       date(2026, 3, 2), date(2026, 3, 2))
        self.assertEqual(series[date(2026, 3, 2)], Decimal("-3.00"))

    def test_contributions_are_filtered_by_branch_and_keep_provenance(self):
        accepted = self.accepted(sale("S1"))
        self.assertEqual(netsales.contributions_by_day(accepted, "OTHER"), {})
        contrib = netsales.contributions_by_day(accepted, "B1")[date(2026, 3, 2)][0]
        self.assertEqual((contrib.record_id, contrib.batch_id), ("S1", "b1"))
        self.assertEqual(contrib.ingested_at, "2026-03-10T03:00:00Z")

    def test_local_date_not_utc_date_decides_the_day(self):
        # 23:30 UTC in July is already the next day in Lisbon.
        accepted = self.accepted(sale("S1", event_at="2026-07-01T23:30:00Z"))
        self.assertEqual(accepted[0].business_date, date(2026, 7, 2))


if __name__ == "__main__":
    unittest.main()
