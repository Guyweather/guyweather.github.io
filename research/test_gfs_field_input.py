import unittest
from datetime import datetime, timezone
from crop_registry import profile
from gfs_field_input import HOUR, POINT_UNITS, diagnose, point_cycle


class PointTests(unittest.TestCase):
    def setUp(self):
        issue = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.now = issue + 3 * HOUR
        self.rows = []
        for h in range(1, 53):
            start = (h - 1) // 6 * 6
            self.rows.append(
                dict(
                    location="Lethem",
                    latitude=3.38,
                    longitude=-59.8,
                    elevation=80,
                    issued=issue,
                    available=self.now,
                    valid=issue + h * HOUR,
                    source="NOAA GFS",
                    units=POINT_UNITS,
                    temperature_2m=28,
                    relative_humidity_2m=70,
                    wind_speed_10m=11,
                    rain_start=start,
                    solar_start=start,
                    precipitation=sum(i in (4, 5, 28) for i in range(start + 1, h + 1)),
                    shortwave_radiation=(start + 1 + h) * 4,
                )
            )
        self.field = dict(
            location="Lethem",
            mode="baseline",
            crop_id="field_maize",
            planting_date="2026-11-01",
            area_ha=2,
            efficiency_fraction=0.8,
        )
        self.crop = profile("field_maize", [20, 30, 40, 30], 0.5)
        self.days = [dict(date=f"2026-12-0{i}") for i in (1, 2)]

    def test_interval_resets_and_boundaries(self):
        cycle = point_cycle(self.rows, self.now)
        self.assertEqual(
            list(cycle["radiation"].values()), [8 * h for h in range(1, 53)]
        )
        a, b = diagnose(self.field, self.crop, self.rows, self.now, self.days)
        self.assertEqual([a["raw_rain_mm"], b["raw_rain_mm"]], [2, 0])
        self.assertGreater(a["crop_et_mm"], 0)
        self.assertFalse(a["publication_allowed"])
        self.assertNotIn("diagnostic_balance", a)

    def test_reject_corrupt_inputs(self):
        for key, bad in [
            ("issued", self.rows[0]["issued"] - 6 * HOUR),
            ("source", "gfs_seamless"),
            ("available", self.now + HOUR),
            ("latitude", 3.4),
            ("solar_start", 1),
            ("rain_start", 1),
            ("shortwave_radiation", 0),
            ("precipitation", 0),
            ("relative_humidity_2m", 101),
            ("wind_speed_10m", True),
            ("temperature_2m", float("nan")),
            ("elevation", 81),
            ("units", dict(POINT_UNITS, precipitation="in")),
            ("valid", self.rows[3]["valid"]),
            ("available", self.now.replace(tzinfo=None)),
        ]:
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                point_cycle(
                    self.rows[:4] + [dict(self.rows[4], **{key: bad})] + self.rows[5:],
                    self.now,
                )

    def test_incomplete_day_or_late_decision(self):
        for i in range(len(self.rows)):
            with self.subTest(i=i), self.assertRaises(ValueError):
                diagnose(
                    self.field,
                    self.crop,
                    self.rows[:i] + self.rows[i + 1 :],
                    self.now,
                    self.days,
                )
        with self.assertRaises(ValueError):
            diagnose(self.field, self.crop, self.rows, self.now + HOUR, self.days)

    def test_balance(self):
        self.field.update(
            mode="accurate",
            soil_depth_m=1,
            field_capacity=0.3,
            wilting_point=0.1,
            current_moisture=0.15,
        )
        for day in self.days:
            day.update(
                root_depth_m=0.5,
                rain_low=0,
                rain_high=5,
                max_gross_mm=40,
                runoff_low=0,
                capillary=0,
                infiltration_limit_mm=35,
            )
        for row in diagnose(self.field, self.crop, self.rows, self.now, self.days):
            self.assertFalse(row["diagnostic_balance"]["actionable"])
            self.assertFalse(row["publication_allowed"])
