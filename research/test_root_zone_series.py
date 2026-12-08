import unittest
import random
from datetime import date,timedelta
from crop_registry import profile
from root_zone_series import simulate

class SeriesTests(unittest.TestCase):
    def test_conservation(self):
        rng=random.Random(56)
        p=profile("cassava_first_year",[20,30,40,30],.5)
        for _ in range(1000):
            rows=[]
            for i in range(10):
                rain=rng.uniform(0,30)
                rows.append(dict(date=str(date(2026,12,1)+timedelta(days=i)),source="synthetic fixture",
                    root_depth_m=.3+i*.01,added_layer_depletion_fraction=rng.random(),
                    eto_mm=rng.uniform(0,8),rain_mm=rain,runoff_mm=rain*rng.random(),
                    capillary_mm=rng.uniform(0,2),gross_irrigation_mm=rng.uniform(0,20)))
            out=simulate(p,"2026-12-01",rows,.32,.12,.25,.8,2)
            for i,r in enumerate(out):
                self.assertAlmostEqual(r["balance_residual_mm"],0)
                self.assertGreaterEqual(r["end_storage_mm"],-1e-9)
                self.assertLessEqual(r["end_storage_mm"],r["taw_mm"]+1e-9)
                self.assertFalse(r["advisory"])
                if i:
                    self.assertAlmostEqual(r["start_storage_mm"],out[i-1]["end_storage_mm"]+r["root_layer_storage_change_mm"])
    def test_custom(self):
        with self.assertRaises(ValueError):
            profile("unknown",[10]*4,.5)
        self.assertEqual(profile("unknown",[10]*4,.5,[.3,1,.5])["source"],"custom")

if __name__=="__main__":
    unittest.main()
