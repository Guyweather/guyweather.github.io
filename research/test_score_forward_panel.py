import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from score_forward_panel import *
from forward_receipt import MODEL

class TestPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel={}
        cls.ref={}
        for issue in SLOTS:
            rows=[]
            for site in SITES:
                for lead in (2,3,4):
                    for k in range(24):
                        valid=(issue+(24*lead+k)*H).isoformat()
                        for v in VARS:
                            cls.ref[site,valid,v]=23.
                            rows.append([site,lead,valid,v,25.,24.,False])
            cls.panel[issue]=dict(issue=issue.isoformat(),rows=rows,publication_allowed=False,model=MODEL)

    def test_full(self):
        out=compare(self.panel,self.ref)
        self.assertEqual((out['rows'],out['distinct_reference_cells']),(24192,2808))
        self.assertEqual(len(out['metrics']),120)
        self.assertTrue(all(r['difference']==-1 for r in out['metrics']))
        self.assertEqual(sum(r['n'] for r in out['metrics'] if r['group']=='overall'),24192)
        self.assertFalse(out['publication_allowed'] or out['automatic_approval'])

    def test_partial(self):
        with self.assertRaises(ValueError):
            compare(dict(list(self.panel.items())[1:]),self.ref)
        one=dict(self.ref)
        one.pop(next(iter(one)))
        with self.assertRaises(LookupError):
            compare(self.panel,one)

    def test_invalid(self):
        one=dict(self.ref)
        one[next(iter(one))]=float('nan')
        with self.assertRaises(ValueError):
            compare(self.panel,one)

    def test_do_not_fetch(self):
        with patch('score_forward_panel.urlopen') as request, TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                reference(END-H)
            main(d,d)
            request.assert_not_called()

    def test_wrong_origin(self):
        one=dict(self.panel)
        one[SLOTS[0]]=one[SLOTS[1]]
        with self.assertRaises(ValueError):
            compare(one,self.ref)

class TestCommonReference(unittest.TestCase):
    def test_constant_gain(self):
        TestPanel.setUpClass()
        out=compare(TestPanel.panel,TestPanel.ref)
        for row in out['paired_sensitivity'].values():
            self.assertEqual((row['rows'],row['reference_cells'],row['valid_hours']),(12096,1404,234))
            self.assertEqual(row['equal_reference_weight'],-1)
            self.assertEqual(set(row['omit_valid_utc_date'].values()),{-1})
            for b in row['block_hours'].values():
                self.assertEqual((b['p2_5'],b['p97_5']),(-1.,-1.))

    def test_weighting_and_reproducibility(self):
        field={}
        for i in range(234):
            for s in SITES:
                count=sum(1 for offset in range(0,168,6) if offset<=i<offset+72)
                field[FIRST+i*H,s]=[float(i<6)]*count
        a=summarize(field,SITES)
        self.assertEqual(a,summarize(dict(reversed(list(field.items()))),SITES))
        self.assertAlmostEqual(a['row_weighted'],6*6/12096)
        self.assertAlmostEqual(a['equal_reference_weight'],6/234)
        self.assertGreater(a['block_hours']['24']['p97_5'],0.)
        field[next(iter(field))].append(0.)
        with self.assertRaises(ValueError):
            summarize(field,SITES)

    def test_gap(self):
        with self.assertRaises(ValueError):
            summarize({},SITES)
