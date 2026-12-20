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
