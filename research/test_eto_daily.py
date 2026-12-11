import unittest
from datetime import date, datetime, timedelta, timezone
from eto_daily import daily_eto

class DailyTests(unittest.TestCase):
    def test_contract(self):
        d=date(2025,9,1)
        h=datetime(2025,9,1,4,tzinfo=timezone.utc)
        m={h+timedelta(hours=i):(25,80,10) for i in range(24)}
        r={h+timedelta(hours=i+1):100 for i in range(24)}
        def run(m,r): return daily_eto(d,m,r,3,100,'fixture')
        out=run(m,r)
        self.assertAlmostEqual(out['rs_mj_m2_day'],8.64)
        self.assertFalse(out['publication_allowed'])
        self.assertEqual(run(m,None)['radiation_source'],'temperature_estimate')
        with self.assertRaises(ValueError): run(m,{k:v for k,v in r.items() if k!=max(r)})
        with self.assertRaises(ValueError): run({k:v for k,v in m.items() if k!=min(m)},r)
        with self.assertRaises(ValueError): run(m,{k-timedelta(hours=1):v for k,v in r.items()})
