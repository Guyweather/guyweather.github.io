import ast
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from forecast_features import FEATURES, VARIABLES, UNITS, vector, sequence


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.t=datetime(2026,1,1,tzinfo=timezone.utc)
        self.row=dict(location='Lethem',issued=self.t,available=self.t,
                      valid=self.t+timedelta(hours=6),previous_day=1,
                      raw=dict(zip(VARIABLES,[26,1,80,10])),units=UNITS,source='gfs_seamless')

    def test_order(self):
        tree=ast.parse(Path(__file__).with_name('train.py').read_text())
        for key, values in [('features',FEATURES),('V',VARIABLES)]:
            assignment=next(n for n in tree.body if isinstance(n,ast.Assign)
                            and getattr(n.targets[0],'id',None)==key)
            self.assertEqual(ast.literal_eval(assignment.value),values)
        x=vector(self.row,self.t)
        self.assertEqual(x[:5],[26,1,80,10,1])
        self.assertAlmostEqual(x[7],1)
        self.assertAlmostEqual(x[8],0)
        self.assertAlmostEqual(x[9],.0172015754)

    def test_exclusions(self):
        for patch in [dict(available=self.t+timedelta(hours=1)),dict(location='Linden'),
                      dict(previous_day=8),dict(previous_day=2),dict(units={}),dict(valid=self.t)]:
            with self.assertRaises((ValueError,KeyError)):
                vector(dict(self.row,**patch),self.t)

    def test_window(self):
        rows=[dict(self.row,valid=self.t+timedelta(hours=i)) for i in range(1,25)]
        self.assertEqual(len(sequence(rows,self.t)),24)
        rows[1]=rows[0]
        with self.assertRaises(ValueError): sequence(rows,self.t)
