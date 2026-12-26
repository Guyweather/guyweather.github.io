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


class Reconciliation(unittest.TestCase):
    def test_one_final_writer(self):
        from receipt_policy import reconcile
        import base64,json
        slot=datetime(2026,12,26,18,tzinfo=UTC)
        row=dict(slot=slot.isoformat(),origin='scheduled_log_import',source_run=1,
                 state='done',cycle_sha256='abc',publication_allowed=False)
        read=lambda _:dict(sha='digest',content=base64.b64encode(json.dumps(row).encode()))
        for kind,live,winner in [('timed',True,False),('primary',True,True),
                                  ('timed',True,False),('primary',False,False)]:
            self.assertEqual(reconcile(kind,live,slot,1,'abc',read)['final'],winner)
        for run,pin in [(2,'abc'),(1,'wrong')]:
            with self.assertRaises(ValueError):
                reconcile('primary',True,slot,run,pin,read)

    def test_year_boundary(self):
        from receipt_policy import calendar
        start=datetime(2026,12,18,14,23,tzinfo=UTC)
        issue=datetime(2027,1,18,12,tzinfo=UTC)
        self.assertTrue(calendar(issue,start,'2026-12-05')['rollover_due'])
        self.assertFalse(calendar(issue+SIX,start.replace(year=2027,month=1),'2027-01-05')['rollover_due'])
        for t in [issue+11*SIX,issue-40*timedelta(days=1)]:
            with self.assertRaises(ValueError):
                calendar(t,start,'2026-12-05')
