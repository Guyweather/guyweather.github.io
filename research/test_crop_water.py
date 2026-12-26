import unittest
import random
from crop_water import root_zone_day, total_available_water, paddy_day, litres, stage_coefficient, resize_root_zone

class WaterTests(unittest.TestCase):
    def test_conservation(self):
        rng=random.Random(56)
        for _ in range(1000):
            taw=rng.uniform(1,250)
            d=rng.uniform(0,taw)
            rain=rng.uniform(0,100)
            runoff=rng.uniform(0,rain)
            irrigation=rng.uniform(0,40)
            cap=rng.uniform(0,5)
            eff=rng.uniform(.1,1)
            r=root_zone_day(5,1.2,rain,d,taw,.5,eff,irrigation,runoff,cap)
            self.assertAlmostEqual(taw-d+rain-runoff+irrigation*eff+cap,
                taw-r["depletion"]+r["actual_etc"]+r["deep_percolation"])
            self.assertTrue(0<=r["depletion"]<=taw+1e-9)
    def test_storage(self):
        self.assertAlmostEqual(total_available_water(.32,.12,.5),100)
        self.assertEqual(root_zone_day(5,1,0,100,100,.5,1)["actual_etc"],0)
        self.assertEqual(root_zone_day(5,1,20,0,100,.5,1)["deep_percolation"],20)
    def test_stages(self):
        for day,expected in [(0,.3),(10,.3),(20,.65),(30,1),(50,1),(60,.7)]:
            self.assertAlmostEqual(stage_coefficient(day,[10,20,20,20],[.3,1,.4]),expected)
        with self.assertRaises(ValueError):
            stage_coefficient(70,[10,20,20,20],[.3,1,.4])
    def test_resize(self):
        self.assertEqual(resize_root_zone(20,100,150,.4),40)
        self.assertEqual(resize_root_zone(20,100,50),10)
        with self.assertRaises(ValueError):
            resize_root_zone(20,100,150)
    def test_paddy(self):
        r=paddy_day(5,1.2,0,20,20,2,3,.5,50)
        self.assertEqual(r["net_irrigation"],11)
        self.assertEqual(r["gross_irrigation"],22)
        self.assertEqual(litres(22,1),220000)
    def test_invalid(self):
        for rain in [-1,float("nan")]:
            with self.assertRaises(ValueError):
                root_zone_day(5,1,rain,0,100,.5,1)



class DailyInfiltrationTests(unittest.TestCase):
    def setUp(self):
        self.day = dict(date="2026-12-15", source="fixture", taw=100, eto=5,
                        kc=1, rain_low=0, rain=0, rain_high=0, p=.5,
                        max_gross_mm=30, runoff_low=0, capillary=0)

    def schedule(self, days):
        from crop_water import dated_threshold_schedule
        return dated_threshold_schedule(days, 80, .8, 1)

    def test_limit_required_on_every_day(self):
        with self.assertRaisesRegex(ValueError, "infiltration"):
            self.schedule([self.day])
        for limit in (None, False, True, -1, "5", float("nan"), float("inf")):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                self.schedule([dict(self.day, infiltration_limit_mm=limit)])
        with self.assertRaisesRegex(ValueError, "infiltration"):
            self.schedule([dict(self.day, infiltration_limit_mm=2),
                           dict(self.day, date="2026-12-16")])

    def test_net_budget_after_rain(self):
        for cap, expected in [(0, 0), (4, 0), (12, 10), (40, 30)]:
            day = dict(self.day, infiltration_limit_mm=cap, rain=5,
                       rain_low=5, rain_high=5, runoff_low=1)
            result, = self.schedule([day])
            self.assertAlmostEqual(result["gross_irrigation_mm"], expected)
            self.assertFalse(result["actionable"])


if __name__=="__main__":
    unittest.main()
