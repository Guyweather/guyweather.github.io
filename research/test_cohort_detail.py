import unittest
from cohort_detail import SITES,VARIABLES,ORIGIN,timedelta,paired,validate


class Details(unittest.TestCase):
    def setUp(self):
        self.rows=[]
        self.refs={}
        for s in SITES:
            for d in range(1,5):
                for h in range(6):
                    t=(ORIGIN+timedelta(days=d,hours=h)).isoformat()
                    for v in VARIABLES:
                        raw=v=='precipitation' or (d==1 and v!='wind_speed_10m')
                        self.rows.append(dict(site=s,valid=t,nominal_day=d,variable=v,raw=1,
                                         model='raw' if raw else 'test',value=1 if raw else 2))
                        self.refs[s,t,v]=0 if s=='Lethem' else 2

    def test_hidden_regression_and_fallback(self):
        result={(r['variable'],r['scope'],r['group'],r['label']):r for r in paired(self.rows,self.refs)}
        get=lambda *k:result[VARIABLES[0],'with_fallback',*k]
        self.assertAlmostEqual(get('overall','all')['gain'],.5)
        self.assertAlmostEqual(get('site','Lethem')['gain'],-.75)
        self.assertAlmostEqual(get('omit_site','Lethem')['gain'],.75)
        self.assertEqual(get('lead_day',1)['raw_count'],36)
        self.assertEqual(result[VARIABLES[0],'corrected_only','overall','all']['n'],108)
        self.assertEqual(result['precipitation','with_fallback','overall','all']['gain'],0)
        self.assertFalse(any(r['publication_allowed'] for r in result.values()))

    def test_incomplete_and_changed(self):
        with self.assertRaises(ValueError):
            validate(self.rows)
        for rows in [self.rows[:-1],self.rows+[self.rows[0]]]:
            with self.assertRaises(ValueError):
                list(paired(rows,self.refs))
        for value in [None,True,float('nan')]:
            self.refs[next(iter(self.refs))]=value
            with self.assertRaises(ValueError):
                list(paired(self.rows,self.refs))
