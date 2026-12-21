import unittest
from adaptive_trial import *


class Trial(unittest.TestCase):
    def test_partial_even_if_gate_declines(self):
        raw=np.array([10.,10.,10.,10.])
        got=choose(raw,np.array([4.,-4.,4.,4.]),np.array([-.1,.2,.1,.3]),
                   np.array([.25,2.,-.1,.5]),.1,np.array([True,True,True,False]))
        np.testing.assert_array_equal(got,[[10,14,10,10,11],[10,6,6,6,6],[10,14,10,10,10],[10]*5])

    def test_nonfinite_fallback(self):
        a=np.ones(3)
        got=choose(a,[np.nan,1,1],np.array([1,np.nan,1]),np.array([1,1,np.inf]),0,a>0)
        np.testing.assert_array_equal(got,np.ones((3,5)))

    def test_purge_and_future_mutation(self):
        t=pd.date_range('2025-01-01',periods=3000,freq='h',tz='UTC')
        train,val=masks(t,t[2000],t[2500])
        self.assertLess(t[train].max(),t[2000]-pd.Timedelta(days=14))
        self.assertEqual(val.sum(),500)
        x=np.arange(len(t))[:,None]
        y=np.sin(x[:,0])
        p=predict(fit(x[train],y[train]),x[val])
        y[~train]=999
        np.testing.assert_array_equal(p,predict(fit(x[train],y[train]),x[val]))
