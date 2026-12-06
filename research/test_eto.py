import unittest
import math
from eto import eto

class EToTests(unittest.TestCase):
    def test_fao56_example18(self):
        # FAO56 chapter 4, Uccle, 6 July; published Rs and expected ET0.
        # https://www.fao.org/4/X0490E/x0490e08.htm
        r=eto(12.3,21.5,63,84,10,50.8,100,187,22.07)
        self.assertAlmostEqual(r["eto_mm_day"],3.88,delta=.05)
        self.assertAlmostEqual(r["rn_mj_m2_day"],13.28,delta=.15)
        self.assertEqual(r["radiation_source"],"supplied")
    def test_fallback(self):
        r=eto(23,32,50,95,10,3,100,180)
        self.assertEqual(r["radiation_source"],"temperature_estimate")
        self.assertGreater(r["eto_mm_day"],0)
    def test_invalid(self):
        for args in [(32,23,50,95,10,3,100,180),
                     (23,32,50,101,10,3,100,180),
                     (23,32,50,95,-1,3,100,180),
                     (math.nan,32,50,95,10,3,100,180),
                     (23,32,50,95,10,3,100,180,-1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                eto(*args)
    def test_invalid_elevation(self):
        for z in (-501,9001,50000):
            with self.subTest(z=z), self.assertRaises(ValueError):
                eto(23,32,50,95,10,3,z,180)
    def test_zero_radiation(self):
        self.assertGreaterEqual(eto(23,23,100,100,0,3,100,180,0)["eto_mm_day"],0)

if __name__=="__main__":
    unittest.main()
