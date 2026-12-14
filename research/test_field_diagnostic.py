import unittest
from datetime import datetime, timedelta, timezone
from crop_registry import profile
from field_diagnostic import evaluate


class FieldTests(unittest.TestCase):
    def setUp(self):
        issue = datetime(2026,12,1,tzinfo=timezone.utc)
        hours = [issue+timedelta(hours=i) for i in range(4,53)]
        self.cycle = dict(location='Lethem', issue=issue, source='test only',
                          weather=dict.fromkeys(hours,(28,70,11)), latitude=3.4, elevation=80,
                          radiation=dict.fromkeys(hours,210), raw_rain={h:0 for h in hours})
        self.cycle['raw_rain'][hours[24]]=3
        self.field = dict(location='Lethem', mode='baseline', crop_id='field_maize',
                          planting_date='2026-11-01', area_ha=2, efficiency_fraction=.8,
                          soil_depth_m=1, field_capacity=.3, wilting_point=.1,
                          current_moisture=.15, porosity=.48, organic_matter_fraction=.02,
                          bulk_density_g_cm3=1.25)
        self.crop = profile('field_maize',[20,30,40,30],.5)
        self.days = [dict(date=f'2026-12-0{i}', root_depth_m=.5, rain_low=0,
                          rain_high=5, max_gross_mm=40, runoff_low=0, capillary=0,
                          infiltration_limit_mm=35) for i in (1,2)]

    def evaluate(self):
        return evaluate(self.field,self.crop,self.cycle,self.days)

    def test_modes(self):
        a,b=self.evaluate()
        self.assertEqual([a['raw_rain_mm'],b['raw_rain_mm']],[3,0])
        self.assertGreater(a['crop_et_mm'],0)
        self.assertNotIn('diagnostic_balance',a)
        for mode in ('accurate','enhanced'):
            self.field['mode']=mode
            for r in self.evaluate():
                self.assertFalse(r['publication_allowed'])
                d=r['diagnostic_balance']
                self.assertFalse(d['actionable'])
                self.assertAlmostEqual(d['gross_total_litres'],d['gross_irrigation_mm']*20000)

    def test_incomplete_and_mixed(self):
        self.cycle['location']='Annai'
        with self.assertRaises(ValueError): self.evaluate()
        self.cycle['location']='Lethem'
        self.cycle['radiation'].popitem()
        with self.assertRaises(ValueError): self.evaluate()

    def test_enhanced_bounds(self):
        self.field.update(mode='enhanced',porosity=.15)
        with self.assertRaises(ValueError): self.evaluate()
