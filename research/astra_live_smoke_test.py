"""Offline date, completeness and rejection tests. No network or site changes."""

from datetime import datetime, timedelta, timezone
import unittest
from astra_live_smoke import UNITS, validate


class SmokeTests(unittest.TestCase):
    def setUp(self):
        start = datetime(2026, 12, 30)
        self.data = dict(
            utc_offset_seconds=-14400,
            timezone="America/Guyana",
            hourly_units=UNITS.copy(),
            hourly={key: [1.0] * 264 for key in UNITS},
        )
        self.data["hourly"]["time"] = [
            (start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(264)
        ]
        self.t = datetime(2027, 1, 1, 3, 59, 59, tzinfo=timezone.utc)

    def test_guyana_midnight(self):
        self.assertEqual(validate(self.data, self.t), "2026-12-31")
        with self.assertRaisesRegex(ValueError, "local window"):
            validate(self.data, self.t + timedelta(seconds=1))

    def test_partial_window(self):
        self.data["hourly"]["time"].pop()
        with self.assertRaises(ValueError):
            validate(self.data, self.t)

    def test_bounds(self):
        for key, x in [
            ("precipitation", -1),
            ("relative_humidity_2m", 101),
            ("temperature_2m", None),
            ("wind_speed_10m", float("nan")),
        ]:
            with self.subTest(key=key):
                self.data["hourly"][key][23] = x
                with self.assertRaises(ValueError):
                    validate(self.data, self.t)
                self.data["hourly"][key][23] = 1

    def test_wrong_zone(self):
        self.data["utc_offset_seconds"] = 0
        with self.assertRaises(ValueError):
            validate(self.data, self.t)

    def test_wrong_unit(self):
        self.data["hourly_units"]["wind_speed_10m"] = "m/s"
        with self.assertRaises(ValueError):
            validate(self.data, self.t)


if __name__ == "__main__":
    unittest.main()
