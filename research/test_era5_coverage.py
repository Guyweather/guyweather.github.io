from unittest import TestCase
from era5_coverage import coverage, SITES, VARS, END, H


class Coverage(TestCase):
    def setUp(self):
        self.v = {(site,(END-i*H).isoformat(),var):0.0
                  for site in SITES for i in range(1,235) for var in VARS}

    def test_complete_zero_and_extra(self):
        self.v['Annai',END.isoformat(),VARS[0]] = None
        r = coverage(self.v)
        self.assertTrue(r['complete'])
        self.assertEqual(r['present'],2808)
        self.assertFalse(r['publication_allowed'] or r['automatic_approval'])

    def test_missing(self):
        self.assertEqual(coverage({})['missing'],2808)
        for i in (1,2,4,234):
            self.v['Annai',(END-i*H).isoformat(),VARS[0]] = None
        r = coverage(self.v)
        self.assertEqual(r['missing'],4)
        self.assertEqual(len(r['missing_utc_half_open']),3)
        self.assertEqual(r['missing_utc_half_open'][-1][2:],[(END-2*H).isoformat(),END.isoformat()])
        self.assertFalse(r['complete'])

    def test_bad_values(self):
        for bad in (True,101,float('nan'),float('inf')):
            self.v['Surama',(END-H).isoformat(),'relative_humidity_2m'] = bad
            with self.assertRaises(ValueError):
                coverage(self.v)
