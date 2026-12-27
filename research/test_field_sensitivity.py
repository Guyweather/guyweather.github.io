from field_sensitivity import benchmark,sensitivity
import unittest

class Field(unittest.TestCase):
    def setUp(self):
        self.days=[dict(date=f'2027-01-0{i}',eto_mm_day=5,kc=1,crop_et_mm=5,raw_rain_mm=0) for i in range(1,8)]

    def test_benchmark(self):
        self.assertLessEqual(benchmark(),.05)

    def test_dry_and_saturated(self):
        r=sensitivity(self.days)
        self.assertFalse(r['actionable'] or r['publication_allowed'] or r['measured'])
        self.assertEqual(len(r['scenarios']),45)
        self.assertEqual(r['scenarios'][0]['depletion_pct'][0],12.5)
        self.assertEqual(r['scenarios'][-1]['depletion_pct'],[100.]*7)
        for d in self.days:
            d['raw_rain_mm']=500
        v=sensitivity(self.days)['scenarios']
        self.assertEqual(v[-1]['depletion_pct'],[3.125]*7)
        self.assertEqual(v[-3]['depletion_pct'],[100.]*7)

    def test_incomplete(self):
        for ch in [dict(date='2027-01-06'),dict(kc=float('nan')),dict(raw_rain_mm=-1),dict(crop_et_mm=4)]:
            with self.assertRaises(ValueError):
                sensitivity(self.days[:-1]+[dict(self.days[-1],**ch)])
        with self.assertRaises(ValueError):
            sensitivity(self.days[:-1])
