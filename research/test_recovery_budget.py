from datetime import timedelta, datetime, UTC
import unittest
from shared_refresh import claim, SIX, TTL
from recovery_budget import budget, TICK


class RecoveryBudget(unittest.TestCase):
    def setUp(self):
        self.slot = datetime(2026,12,20,12,tzinfo=UTC)
        self.first = claim(None,self.slot,self.slot,'1:1')

    def prior(self,lag):
        t = (self.slot-SIX+lag).isoformat()
        return dict(start=t,completed=t,ready=t)

    def test_insufficient_time(self):
        r = budget(self.first,self.prior(timedelta(seconds=2)),(self.slot+TTL).isoformat())
        self.assertEqual(r['after_expiry_s'],-1198.)
        self.assertFalse(r['within_ready_bound'] or r['clean_interval'])

    def test_exact_and_late(self):
        lag = timedelta(minutes=25)
        for delay,expected in [(timedelta(0),True),(TICK,False)]:
            r = budget(self.first,self.prior(lag),(self.slot+lag+delay).isoformat())
            self.assertEqual(r['maximum_elapsed_s'],1500)
            self.assertEqual(r['within_ready_bound'],expected)
            self.assertFalse(r['clean_interval'] or r['publication_allowed'])

    def test_no_restart(self):
        second = claim(self.first,self.slot,self.slot+TTL,'2:1')
        with self.assertRaises(ValueError):
            budget(second,self.prior(TTL))

    def test_reject_early_takeover(self):
        with self.assertRaises(ValueError):
            budget(self.first,self.prior(TTL),(self.slot+TTL-TICK).isoformat())
