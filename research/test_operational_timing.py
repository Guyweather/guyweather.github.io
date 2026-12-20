import unittest
from datetime import timedelta
from operational_timing import BEGIN, SIX, report, band
from timed_audit import review


def sample(slot, delay=0):
    t = (slot+timedelta(seconds=delay)).isoformat()
    return dict(start=t,completed=t,ready=t)


class Operational(unittest.TestCase):
    def test_edges(self):
        self.assertEqual([band(x) for x in (0,60,60.000001,300,300.000001,900,900.000001)],
                         ['excellent','excellent','acceptable','acceptable','warning','warning','failure'])

    def test_future_only(self):
        self.assertFalse(report(review(BEGIN,sample))['slots'])

    def test_strict_result_intact(self):
        a = review(BEGIN+SIX+timedelta(hours=1),lambda t:sample(t,1.590937 if t>BEGIN else 0))
        r = report(a)
        self.assertFalse(a['slots'][-1]['within_bound'])
        self.assertEqual(a['observed_streak'],0)
        self.assertIsNone(r['slots'][0]['interval_band'])
        self.assertEqual(r['slots'][1]['interval_band'],'excellent')
        self.assertFalse(r['automatic_approval'] or r['publication_allowed'])

    def test_drift(self):
        a = review(BEGIN+SIX+timedelta(hours=1),lambda t:sample(t,905))
        r = report(a)['slots'][-1]
        self.assertEqual((r['interval_band'],r['status']),('excellent','failure'))

    def test_missing(self):
        a = review(BEGIN+2*SIX+timedelta(hours=1),
                   lambda t:dict(problem='missing') if t==BEGIN+SIX else sample(t))
        rows = report(a)['slots']
        self.assertEqual(rows[1]['status'],'failure')
        self.assertIsNone(rows[2]['interval_band'])

    def test_each_clock(self):
        for k in ('start','completed','ready'):
            a = sample(BEGIN,240)
            b = sample(BEGIN+SIX,240)
            for clock in ('start','completed','ready'):
                a[clock] = BEGIN.isoformat()
                if clock == k:
                    break
            rows = report(dict(slots=[dict(a,slot=BEGIN.isoformat()),dict(b,slot=(BEGIN+SIX).isoformat())]))['slots']
            self.assertEqual(rows[-1]['overrun_seconds'][k],240)
