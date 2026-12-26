import unittest
from consume_refresh import decide,valid,datetime,UTC,SIX,timedelta

class Consumer(unittest.TestCase):
    def test_expiry(self):
        slot=datetime(2026,12,31,18,tzinfo=UTC)
        valid(slot,slot)
        valid(slot,slot+SIX-timedelta(microseconds=1))
        for t in [slot+SIX,slot-timedelta(seconds=1)]:
            with self.assertRaises(ValueError):
                valid(slot,t)

    def test_no_ambiguous_fallback(self):
        self.assertEqual(decide(dict(run=23)),'timed')
        for problem in ('missing marker','failure','cancelled','timed_out','queued','in_progress'):
            self.assertEqual(decide(dict(problem=problem)),'primary')
        for row in [dict(problem='marker rewritten'),dict(problem='API outage'),
                    dict(problem='expected one worker',count=2)]:
            with self.assertRaises(ValueError):
                decide(row)
