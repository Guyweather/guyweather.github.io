"""Independent CW-001 edge regressions; run from research with unittest."""
import unittest
from crop_water import dated_threshold_schedule, infiltration_limited_gross

class CW001IndependentTests(unittest.TestCase):
    def day(self, date, cap=10, rain=0, runoff=0):
        return dict(date=date, source="synthetic test only", taw=100, eto=5,
                    kc=1, rain_low=rain, rain=rain, rain_high=rain, p=.5,
                    max_gross_mm=30, runoff_low=runoff, capillary=0,
                    infiltration_limit_mm=cap)

    def test_missing_second_day_cap_fails_closed(self):
        first = self.day("2026-12-15", cap=10)
        second = self.day("2026-12-16")
        del second["infiltration_limit_mm"]
        with self.assertRaisesRegex(ValueError, "infiltration"):
            dated_threshold_schedule([first, second], 80, .8, 1)

    def test_zero_cap_with_rain_is_zero_net_capacity(self):
        self.assertEqual(infiltration_limited_gross(30, 0, 0, 0, .8), 0)
        self.assertEqual(infiltration_limited_gross(30, 0, 8, 2, .8), 0)

    def test_rainfall_consumes_infiltration_budget(self):
        # 10 mm infiltration budget less 6 mm effective rain leaves 4 mm net.
        self.assertAlmostEqual(infiltration_limited_gross(30, 10, 8, 2, 1), 4)
        # With 50% application efficiency, gross application doubles.
        self.assertAlmostEqual(infiltration_limited_gross(30, 10, 8, 2, .5), 8)

if __name__ == "__main__":
    unittest.main()
