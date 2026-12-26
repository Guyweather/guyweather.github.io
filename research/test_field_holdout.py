import unittest
from datetime import datetime
from field_holdout import COLUMNS, GY, summarize


class FieldHoldout(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,17,tzinfo=GY)
        self.row=dict(zip(COLUMNS,["fixture","2026-12-16","2026-12-01","field_maize",
            20,30,40,30,.5,.3,.1,.5,.8,.2,.221,5,1,0,10,5,20],strict=True))

    def test_measured_application(self):
        # 4 mm rain + 8 mm applied net - 1.5 mm ET = 10.5 mm storage increase.
        out=summarize([self.row],self.now)
        self.assertAlmostEqual(out["storage_mae_mm"],0)
        self.assertAlmostEqual(out["persistence_mae_mm"],10.5)
        self.assertFalse(out["publication_allowed"] or out["independently_validated"])
        dry=summarize([dict(self.row,irrigation_gross_mm=0)],self.now)
        self.assertAlmostEqual(dry["storage_bias_mm"],-8)

    def test_reject(self):
        for patch in (dict(rain_mm=""),dict(field_capacity=30),dict(eto_mm=float("nan")),
                      dict(theta_end=20),dict(day="2026-12-17"),dict(runoff_mm=6),
                      dict(root_depth_m=0),dict(efficiency=0),dict(infiltration_limit_mm=10)):
            with self.assertRaises(ValueError):
                summarize([dict(self.row,**patch)],self.now)
        for batch in ([],[self.row,self.row]):
            with self.assertRaises(ValueError):
                summarize(batch,self.now)

    def test_preserve_extremes(self):
        out=summarize([dict(self.row,theta_end=.34)],self.now)
        self.assertEqual(out["outside_bucket"],1)
        self.assertAlmostEqual(out["storage_mae_mm"],59.5)
