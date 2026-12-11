import unittest
from datetime import date, datetime, timezone

from operiq import timeutil


class ParseInstant(unittest.TestCase):
    def test_zulu_and_offset_normalise_to_utc(self):
        a = timeutil.parse_instant("2026-03-02T10:00:00Z")
        b = timeutil.parse_instant("2026-03-02T11:00:00+01:00")
        self.assertEqual(a, b)
        self.assertEqual(a.utcoffset().total_seconds(), 0)

    def test_naive_timestamp_is_ambiguous(self):
        with self.assertRaises(timeutil.AmbiguousTimestamp):
            timeutil.parse_instant("2026-03-02T10:00:00")

    def test_garbage_and_non_strings_are_invalid(self):
        for bad in ("yesterday", "", 12345, None):
            with self.assertRaises(timeutil.InvalidTimestamp, msg=repr(bad)):
                timeutil.parse_instant(bad)

    def test_unknown_zone_is_invalid(self):
        with self.assertRaises(timeutil.InvalidTimestamp):
            timeutil.zone("Mars/Olympus_Mons")


class BusinessDates(unittest.TestCase):
    def test_date_is_derived_from_branch_zone(self):
        # 23:30 UTC on 2 March is already 3 March in Berlin, still 2 March in Lisbon.
        instant = timeutil.parse_instant("2026-03-02T23:30:00Z")
        self.assertEqual(timeutil.business_date(instant, "Europe/Lisbon"), date(2026, 3, 2))
        self.assertEqual(timeutil.business_date(instant, "Europe/Berlin"), date(2026, 3, 3))

    def test_summer_time_changes_the_local_date_boundary(self):
        # Lisbon is UTC+1 in summer: 23:30 UTC is already the next local day.
        instant = timeutil.parse_instant("2026-07-01T23:30:00Z")
        self.assertEqual(timeutil.business_date(instant, "Europe/Lisbon"), date(2026, 7, 2))

    def test_week_runs_monday_to_sunday(self):
        self.assertEqual(timeutil.week_start(date(2026, 5, 24)), date(2026, 5, 18))  # Sunday
        self.assertEqual(timeutil.week_start(date(2026, 5, 18)), date(2026, 5, 18))  # Monday
        self.assertEqual(timeutil.week_end(date(2026, 5, 18)), date(2026, 5, 24))

    def test_dst_day_uses_real_elapsed_time(self):
        start = timeutil.local_midnight_utc(date(2026, 3, 29), "Europe/Berlin")
        end = timeutil.local_midnight_utc(date(2026, 3, 30), "Europe/Berlin")
        self.assertEqual((end - start).total_seconds(), 23 * 3600)

    def test_format_instant_is_utc_zulu(self):
        moment = datetime(2026, 3, 2, 11, 0, tzinfo=timezone.utc)
        self.assertEqual(timeutil.format_instant(moment), "2026-03-02T11:00:00Z")


if __name__ == "__main__":
    unittest.main()
