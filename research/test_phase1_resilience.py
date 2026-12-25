"""Offline stress tests with synthetic fields and a versioned fake store."""
import subprocess
import unittest
from unittest.mock import patch
from datetime import date,timedelta
import numpy as np
import test_shared_refresh as fixture
import shared_refresh as refresh
from adaptive_trial import choose
from crop_water import dated_threshold_schedule


class Receipt(unittest.TestCase):
    setUp=fixture.Shared.setUp
    cycle=fixture.Shared.cycle
    run_slot=fixture.Shared.run_slot

    def test_lost_acknowledgements(self):
        def delayed(path,payload=None):
            result=self.store(path,payload)
            if payload:
                raise subprocess.TimeoutExpired('gh',45)
            return result
        with patch.object(refresh,'api',delayed):
            done=self.run_slot()
            self.assertEqual(done['state'],'done')
            self.assertFalse(done['publication_allowed'])
            with self.assertRaises(refresh.Busy):
                self.run_slot('3:1')
        self.assertEqual(self.store.writes,2)

    def test_another_worker_won(self):
        lease=refresh.claim(None,self.s,self.now,'1:1')
        refresh.put(lease,None)
        def lost(path,payload=None):
            if payload:
                raise subprocess.TimeoutExpired('gh',45)
            return self.store(path)
        with patch.object(refresh,'api',lost),self.assertRaises(ValueError):
            self.run_slot()
        self.assertEqual(self.store.writes,1)


class Selection(unittest.TestCase):
    def test_no_cross_site_broadcast(self):
        a=np.ones(6)
        for bad in (a[:,None],a[:5]):
            with self.assertRaises(ValueError):
                choose(a,bad,a,a,0,a>0)
        with self.assertRaises(ValueError):
            choose(a,a,a,a,0,a)

    def test_gate_and_invalid_proposal(self):
        x=np.array([5.,6.,7.,1e308])
        y=choose(x,[4.,4.,4.,1e308],[.2,.1,.3,.4],[.25,.5,1.,1.],.1,[True,True,False,True])
        np.testing.assert_array_equal(y[:,3],[6.,6.,7.,1e308])
        np.testing.assert_array_equal(y[2:,:],np.repeat(x[2:,None],5,axis=1))


class Field(unittest.TestCase):
    def test_seven_day_rollover(self):
        n=0
        for rain in (0.,6.,60.):
            for cap in (0.,5.,30.):
                for efficiency in (.5,.8,1.):
                    days=[dict(date=(date(2026,12,29)+timedelta(days=i)).isoformat(),
                        source='synthetic',rain_low=rain,rain_high=rain,rain=rain,runoff_low=0.,
                        max_gross_mm=cap,infiltration_limit_mm=12.,taw=80.,eto=6.,kc=1.,
                        capillary=0.,p=.5) for i in range(7)]
                    result=dated_threshold_schedule(days,45.,efficiency,2.)
                    self.assertEqual(result[-1]['date'],'2027-01-04')
                    prior=45.
                    for row in result:
                        self.assertAlmostEqual(row['start_depletion_mm'],prior)
                        prior=row['depletion']
                        self.assertLessEqual(row['gross_irrigation_mm'],cap+1e-9)
                        self.assertLessEqual(row['rain_infiltrated_mm']+row['net_irrigation_mm'],12.+1e-9)
                        self.assertAlmostEqual(row['gross_total_litres']*efficiency,20000*row['net_irrigation_mm'])
                        self.assertFalse(row['actionable'])
                        n+=1
        self.assertEqual(n,189)
