import random
import datetime
import unittest
from paddy import simulate_paddy

class PaddyConservation(unittest.TestCase):
    def test_random(self):
        r=random.Random(56)
        for i in range(1000):
            d=[dict(date=str(datetime.date(2026,1,1)+datetime.timedelta(days=j)),eto=r.random()*10,kc=r.random()*2,rain=r.random()*100,irrigation=r.random()*30,seepage=r.random()*5,percolation=r.random()*5) for j in range(10)]
            out=simulate_paddy(d,20,50,.7)
            for a,b in zip(d,out):
                self.assertLess(abs(b['start_depth']+a['rain']+.7*a['irrigation']-b['end_depth']-b['overflow']-b['combined_actual_loss']),1e-9)
                self.assertTrue(0<=b['end_depth']<=50)
            self.assertTrue(all(a['end_depth']==b['start_depth'] for a,b in zip(out,out[1:])))

if __name__=='__main__':
    unittest.main()
