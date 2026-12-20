"""Synthetic multiday stress checks, no field validation or recommendations."""
from datetime import date, timedelta
import random
import unittest
from crop_water import dated_threshold_schedule
from test_dual_schedule import CONFIG


class WaterSequences(unittest.TestCase):
    def test_sequences(self):
        rng = random.Random(1220)
        limited = stressed = rewetted = 0
        for _ in range(200):
            days = []
            for i in range(60):
                rain = rng.uniform(0,65) if i%15 >= 10 else 0.
                days.append(dict(date=(date(2026,1,1)+timedelta(days=i)).isoformat(),
                    source='synthetic', taw=100+i*.25, added_layer_depletion_fraction=rng.random(),
                    p=.5, capillary=0, eto=rng.uniform(1,14), kcb=.55, kcmax=1.25,
                    exposed_fraction=rng.uniform(.15,.9), irrigation_wetted_fraction=1. if rain else .65,
                    significant_rain=True, rain=rain, rain_low=rain, rain_high=rain,
                    runoff_low=rain*rng.random(), infiltration_limit_mm=rng.uniform(1,45),
                    max_gross_mm=0 if i%15 < 7 else 25))
            eff = rng.uniform(.45,.95)
            prior = rng.uniform(0,50)
            stored = 100-prior
            de, fw = 18., .8
            rows = dated_threshold_schedule(days,prior,eff,1.5,dual=CONFIG)
            for i,(d,r) in enumerate(zip(days,rows,strict=True)):
                gain = .25*(1-d['added_layer_depletion_fraction']) if i else 0
                self.assertAlmostEqual(gain,r['root_storage_change_mm'])
                rain = min(d['rain']-d['runoff_low'],d['infiltration_limit_mm'])
                net = eff*r['gross_irrigation_mm']
                self.assertLessEqual(rain+net,d['infiltration_limit_mm']+1e-10)
                self.assertAlmostEqual(rain,r['rain_infiltrated_mm'])
                self.assertAlmostEqual(net,r['net_irrigation_mm'])
                if rain:
                    fw = 1.
                elif net:
                    fw = d['irrigation_wetted_fraction']
                self.assertEqual(fw,r['wetted_fraction'])
                few = min(fw,d['exposed_fraction'])
                wet = rain+net/fw
                rewetted += int(de==18 and wet>0)
                self.assertAlmostEqual(max(0,wet-de),r['surface_drainage_mm'])
                previous = max(0,de-wet)
                de = r['surface_depletion_mm']
                self.assertTrue(0 <= de <= 18)
                evap = (de-previous)*few
                self.assertAlmostEqual(evap,r['soil_evaporation_mm'])
                ks = min(1,(stored+gain+rain+net)/(.5*d['taw']))
                self.assertAlmostEqual(ks,r['stress_coefficient'])
                et = evap+ks*d['kcb']*d['eto']
                self.assertAlmostEqual(et,r['actual_etc'])
                stored += gain+rain+net-et-r['deep_percolation']
                self.assertAlmostEqual(stored,d['taw']-r['depletion'])
                self.assertFalse(r['actionable'] or r['publication_allowed'])
                stressed += int(ks<1)
                limited += int(r['evaporation_limited'])
        self.assertGreater(min(limited,stressed,rewetted),100)
        print('12000 synthetic days. Limited, stressed, rewetted',limited,stressed,rewetted)
