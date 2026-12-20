"""Regression and independent local and root-zone water balances."""
import random
import unittest
from dual_schedule import EarlyWetting


def bucket(initial=17):
    return EarlyWetting(dict(tew_mm=18,rew_mm=8,initial_surface_depletion_mm=initial,
                            initial_wetted_fraction=.8,refill_increment_mm=0,wetting_time='early'))


def forcing(eto=20,**kw):
    return dict(eto=eto,taw=100,p=.6,capillary=0,kcb=.4,kcmax=1.2,
                exposed_fraction=.8,irrigation_wetted_fraction=.8,**kw)


class SurfaceBudget(unittest.TestCase):
    def test_review_example(self):
        a=bucket()
        r=a.advance(forcing(),10,0,0,1)
        self.assertTrue(r['evaporation_limited'])
        self.assertAlmostEqual(r['ke'],.04)
        self.assertAlmostEqual(r['soil_evaporation_mm'],.8)
        self.assertAlmostEqual(r['actual_etc'],8.8)
        self.assertAlmostEqual(r['depletion'],18.8)
        self.assertEqual(a.de,18)
        self.assertFalse(r['publication_allowed'])
        self.assertEqual(a.advance(forcing(),18.8,0,0,1)['soil_evaporation_mm'],0)

    def test_zero_and_rewetting(self):
        a=bucket(18)
        r=a.advance(forcing(0,significant_rain=True),10,5,0,1)
        self.assertEqual((a.de,r['actual_etc']),(13,0))
        r=a.advance(forcing(2),5,0,0,1)
        self.assertFalse(r['evaporation_limited'])
        self.assertAlmostEqual(r['ke'],.4)
        self.assertAlmostEqual(a.de,14)

    def test_conservation(self):
        rng=random.Random(1219)
        n=0
        for _ in range(5000):
            initial=rng.random()*18
            a=bucket(initial)
            d=rng.uniform(0,45)
            rain=rng.uniform(0,35) if rng.random()<.3 else 0
            net=0 if rain else rng.choice([0,0,rng.random()*20])
            row=forcing(rng.uniform(0,28),significant_rain=True,observed_net_mm=net)
            row.update(exposed_fraction=rng.uniform(.01,1),irrigation_wetted_fraction=rng.uniform(.05,1))
            r=a.advance(row,d,rain,50,.8)
            n+=r['evaporation_limited']
            fw=1 if rain else row['irrigation_wetted_fraction'] if net else .8
            few=min(row['exposed_fraction'],fw)
            wet=rain+net/fw
            evap=r['actual_etc']-row['kcb']*row['eto']
            self.assertAlmostEqual(evap,r['soil_evaporation_mm'])
            self.assertAlmostEqual(evap,few*(a.de-initial+wet-r['surface_drainage_mm']))
            self.assertAlmostEqual(d+r['actual_etc']+r['deep_percolation'],r['depletion']+rain+net)
            self.assertLessEqual(a.de,18.)
            self.assertGreaterEqual(a.de,0.)
        self.assertGreater(n,100)
        print('Surface budget cases limited',n,'of 5000')
