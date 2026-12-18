"""Dry tomato benchmark, FAO Irrigation and Drainage Paper 56, Example 37.
https://www.wcc.nrcs.usda.gov/ftpref/wntsc/waterMgt/irrigation/fao56.pdf#page=194
The dual comparison is the dry-surface limit. No irrigation advice.
"""
import unittest
from fractions import Fraction
from crop_water import dated_threshold_schedule, total_available_water

class DryTomato(unittest.TestCase):
    def test_ten_days(self):
        taw=total_available_water(.32,.12,.8)
        self.assertAlmostEqual(taw,160)
        days=[dict(date=f'2000-01-{n:02d}',source='FAO-56 Example 37 synthetic calendar',
                   eto=5,kc=1.2,taw=taw,p=.4,rain=0,rain_low=0,rain_high=0,
                   runoff_low=0,capillary=0,infiltration_limit_mm=10,max_gross_mm=0,
                   kcb=1.2,kcmax=1.25,exposed_fraction=.8,irrigation_wetted_fraction=1)
              for n in range(1,11)]
        dual=dict(tew_mm=18,rew_mm=8,initial_surface_depletion_mm=18,
                  initial_wetted_fraction=1,refill_increment_mm=0,wetting_time='early')
        # A dry surface fixes Ke at zero, so these extra surface parameters
        # cannot introduce an evaporation contribution.
        printed_et=[6,6,5.8,5.4,5.1,4.8,4.5,4.2,3.9,3.7]
        printed_end=[61,67,72.8,78.3,83.4,88.2,92.6,96.9,100.8,104.5]
        printed_ks=[1,1,.97,.91,.85,.80,.75,.70,.66,.62]
        # After two unstressed days the 93 mm available storage declines
        # by a factor 1 - 6/(160 - 64) on each subsequent dry day.
        for config in (None,dual):
            rows=dated_threshold_schedule(days,55,1,1,dual=config)
            self.assertEqual(len(rows),10)
            for i,row in enumerate(rows):
                exact=61 if i==0 else 160-93*Fraction(15,16)**(i-1)
                self.assertAlmostEqual(row['depletion'],float(exact),places=10)
                self.assertEqual(round(row['depletion'],1),printed_end[i])
                self.assertEqual(round(row['actual_etc'],1),printed_et[i])
                self.assertEqual(round(row['stress_coefficient'],2),printed_ks[i])
                self.assertEqual(row['gross_irrigation_mm'],0)
                self.assertEqual(row['deep_percolation'],0)
                self.assertFalse(row['actionable'])
                if config:
                    self.assertEqual(row['ke'],0)
        print('PASS 10/10 published days on both paths and independent exact storage curve')
