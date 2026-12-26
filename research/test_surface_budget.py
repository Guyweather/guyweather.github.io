"""Regression for rainfall exceeding the daily infiltration budget."""

import random
import unittest
from datetime import date, timedelta
from crop_water import dated_threshold_schedule


def day(i, limit, rain, runoff):
    return dict(
        date=(date(2026, 12, 17) + timedelta(days=i)).isoformat(),
        source="synthetic",
        taw=100,
        eto=5,
        kc=1,
        p=0.5,
        rain=rain,
        rain_low=rain,
        rain_high=rain,
        runoff_low=runoff,
        infiltration_limit_mm=limit,
        max_gross_mm=15,
        capillary=0,
    )


class Budget(unittest.TestCase):
    def test_closed_surface(self):
        a, b = dated_threshold_schedule([day(0, 0, 8, 2), day(1, 2, 8, 2)], 40, 0.8, 1)
        self.assertEqual(a["surface_excess_mm"], 6)
        self.assertEqual(a["depletion"], 45)
        self.assertEqual(b["start_depletion_mm"], 45)
        self.assertEqual(b["surface_excess_mm"], 4)
        self.assertEqual(b["depletion"], 48)

    def test_conserve_over_sequences(self):
        rng = random.Random(912)
        for _ in range(100):
            days = []
            for i in range(10):
                rain = rng.uniform(0, 60)
                days.append(day(i, rng.uniform(0, 25), rain, rng.uniform(0, rain)))
            start = rng.uniform(0, 100)
            for d, b in zip(
                days, dated_threshold_schedule(days, start, 0.8, 2), strict=True
            ):
                net = b["gross_irrigation_mm"] * 0.8
                self.assertLessEqual(
                    net + b["rain_infiltrated_mm"], d["infiltration_limit_mm"] + 1e-9
                )
                self.assertAlmostEqual(
                    start - b["depletion"],
                    d["rain"]
                    - d["runoff_low"]
                    - b["surface_excess_mm"]
                    + net
                    - b["deep_percolation"]
                    - b["actual_etc"],
                )
                start = b["depletion"]
