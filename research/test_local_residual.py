from unittest import TestCase
from local_residual import *


class Checks(TestCase):
    def setUp(self):
        self.h=np.tile(np.arange(24),200)
        self.x=np.tile([25.,70.],(len(self.h),1))
        self.model=fit(self.x,self.x+[1.,-2.],self.h)

    def test_recovery(self):
        p,b=predict(self.model,self.x,self.h)
        self.assertFalse(b.any())
        np.testing.assert_allclose(p-self.x,np.tile([1.,-2.],(len(p),1))*200/224)

    def test_bad_output(self):
        self.model[0,2,1]=40
        y,b=predict(self.model,self.x,self.h)
        self.assertEqual(y[0,1],70)
        self.assertFalse(b[0,0])
        self.assertTrue(b[0,1])

    def test_outlier(self):
        self.x[1,0]=38
        p,b=predict(self.model,self.x,self.h)
        self.assertTrue(b[1].all())
        np.testing.assert_array_equal(p[1],self.x[1])

    def test_input(self):
        self.x[0,0]=np.nan
        with self.assertRaises(ValueError):
            predict(self.model,self.x,self.h)

    def test_reject_weak_month(self):
        t=pd.date_range('2026-01-01',periods=5,freq='MS')
        obs=pd.Series([1.]*5,index=t)
        self.assertTrue(select(obs,obs*0,obs))
        self.assertFalse(select(obs,obs*0,obs*0))
        self.assertFalse(select(obs,obs*0,pd.Series([1,1,1,1,3],index=t)))

    def test_no_skill_passthrough(self):
        models={f'{s}/{d}':dict(weights=self.model.tolist(),selected=[False,False])
                for s in LOCATIONS for d in (2,3,4)}
        extra=stress(decode(Path('earlier.log').read_text()),models)
        self.assertEqual(len(extra),432)
        self.assertTrue(all(r['candidate']==r['raw'] for r in extra))
