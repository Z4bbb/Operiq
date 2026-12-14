import unittest
from datetime import date, timedelta
from decimal import Decimal

from helpers import varied_weeks, week_series
from operiq import detector
from operiq.config import AnalyticsConfig


def small_cfg(**kw):
    return AnalyticsConfig(baseline_weeks=2, error_weeks=2, **kw)


class Primitives(unittest.TestCase):
    def test_median_odd_even(self):
        self.assertEqual(detector.median([Decimal(3), Decimal(1), Decimal(2)]), 2)
        self.assertEqual(detector.median([Decimal(4), Decimal(1), Decimal(2), Decimal(3)]), Decimal("2.5"))

    def test_median_of_nothing_is_an_error(self):
        with self.assertRaises(ValueError):
            detector.median([])

    def test_scaled_mad_ignores_an_outlier(self):
        values = [Decimal(v) for v in (1, 2, 3, 4, 100)]
        # median 3; absolute deviations 2,1,0,1,97 -> median 1
        self.assertEqual(detector.scaled_mad(values, Decimal("1.4826")), Decimal("1.4826"))


class HandCheckedDetection(unittest.TestCase):
    """Five weeks, every day of a week holds the same value: 10, 20, 30, 50, 5."""

    def setUp(self):
        self.series, self.start, self.through = week_series([10, 20, 30, 50, 5])
        self.week = date(2026, 1, 5) + timedelta(weeks=4)

    def test_numbers_match_a_manual_calculation(self):
        result = detector.detect(self.series, self.start, self.through, self.week, small_cfg())
        # week 4 expected = 7 * median(30, 50) = 280; actual = 35; error = -245
        self.assertEqual(result.current.expected, 280)
        self.assertEqual(result.current.actual, 35)
        self.assertEqual(result.current.error, -245)
        # past errors: week 3 = 350 - 175 = 175, week 2 = 210 - 105 = 105
        self.assertEqual([e.error for e in result.errors], [175, 105])
        self.assertEqual(result.bias, 140)
        self.assertEqual(result.spread, Decimal(35) * Decimal("1.4826"))
        self.assertEqual(result.score, Decimal(-245) / (Decimal(35) * Decimal("1.4826")))
        self.assertEqual(result.deviation_pct, Decimal(-245) / 280)
        self.assertEqual(result.status, detector.DOWNWARD_DEVIATION)
        self.assertTrue(result.investigate)

    def test_bias_is_reported_with_a_warning_and_never_applied(self):
        result = detector.detect(self.series, self.start, self.through, self.week, small_cfg())
        self.assertTrue(result.bias_warning)  # 140 / 280 is far above materiality
        self.assertEqual(result.current.expected, 280)  # not shifted by the bias

    def test_both_thresholds_are_required(self):
        big_multiple = detector.detect(self.series, self.start, self.through, self.week,
                                       small_cfg(score_multiple=Decimal("50")))
        self.assertFalse(big_multiple.score_exceeded)
        self.assertTrue(big_multiple.materiality_exceeded)
        self.assertEqual(big_multiple.status, detector.WITHIN_EXPECTATION)

        strict_materiality = detector.detect(self.series, self.start, self.through, self.week,
                                             small_cfg(materiality_pct=Decimal("0.95")))
        self.assertTrue(strict_materiality.score_exceeded)
        self.assertFalse(strict_materiality.materiality_exceeded)
        self.assertEqual(strict_materiality.status, detector.WITHIN_EXPECTATION)

    def test_upward_deviation_is_reported_but_not_investigated(self):
        series, start, through = week_series([10, 20, 30, 50, 500])
        result = detector.detect(series, start, through, self.week, small_cfg())
        self.assertEqual(result.status, detector.UPWARD_DEVIATION)
        self.assertFalse(result.investigate)


class Eligibility(unittest.TestCase):
    def test_fifteen_weeks_of_history_is_not_enough_sixteen_is(self):
        cfg = AnalyticsConfig()
        series, start, through = week_series(varied_weeks(16))
        short = detector.detect(series, start, through, date(2026, 1, 5) + timedelta(weeks=15), cfg)
        self.assertEqual(short.status, detector.NO_RELIABLE_BASELINE)
        self.assertIn("insufficient history", short.reason)

        series, start, through = week_series(varied_weeks(17))
        enough = detector.detect(series, start, through, date(2026, 1, 5) + timedelta(weeks=16), cfg)
        self.assertNotEqual(enough.status, detector.NO_RELIABLE_BASELINE)
        self.assertEqual(len(enough.errors), 8)

    def test_unusable_spread_is_no_reliable_baseline_not_a_guess(self):
        series, start, through = week_series([100] * 5)  # perfectly flat: errors all zero
        result = detector.detect(series, start, through, date(2026, 1, 5) + timedelta(weeks=4), small_cfg())
        self.assertEqual(result.status, detector.NO_RELIABLE_BASELINE)
        self.assertIn("zero", result.reason)
        self.assertIsNone(result.score)

    def test_non_positive_expectation_is_no_reliable_baseline(self):
        series, start, through = week_series([5, 0, 0, 0, 0])
        result = detector.detect(series, start, through, date(2026, 1, 5) + timedelta(weeks=4), small_cfg())
        self.assertEqual(result.status, detector.NO_RELIABLE_BASELINE)

    def test_week_outside_declared_coverage(self):
        series, start, through = week_series(varied_weeks(20))
        late = detector.detect(series, start, through, date(2026, 1, 5) + timedelta(weeks=20), AnalyticsConfig())
        self.assertEqual(late.status, detector.MONITORED_WEEK_INCOMPLETE)
        self.assertIn("coverage", late.reason)

    def test_week_start_must_be_a_monday(self):
        series, start, through = week_series(varied_weeks(20))
        with self.assertRaises(ValueError):
            detector.detect(series, start, through, date(2026, 5, 20), AnalyticsConfig())

    def test_coverage_not_starting_on_a_monday_counts_only_complete_weeks(self):
        series, _, _ = week_series(varied_weeks(20))
        start = date(2026, 1, 7)  # Wednesday: the first complete week begins 12 Jan
        series = {d: v for d, v in series.items() if d >= start}
        through = max(series)
        result = detector.detect(series, start, through, date(2026, 1, 12) + timedelta(weeks=16), AnalyticsConfig())
        self.assertNotEqual(result.status, detector.NO_RELIABLE_BASELINE)
        self.assertEqual(result.history_weeks, 16)


class Determinism(unittest.TestCase):
    def test_same_input_same_result(self):
        series, start, through = week_series(varied_weeks(20))
        week = date(2026, 1, 5) + timedelta(weeks=19)
        a = detector.detect(series, start, through, week, AnalyticsConfig())
        b = detector.detect(series, start, through, week, AnalyticsConfig())
        self.assertEqual((a.status, a.score, a.spread, a.bias), (b.status, b.score, b.spread, b.bias))


if __name__ == "__main__":
    unittest.main()
