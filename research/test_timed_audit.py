import unittest
from timed_audit import *


def sample(t):
    s=(t+timedelta(seconds=2)).isoformat()
    return dict(start=s,completed=s,ready=s)


class Audit(unittest.TestCase):
    def test_before_first(self):
        self.assertEqual(review(FIRST,sample)['slots'],[])

    def test_exact_bound(self):
        r=review(FIRST+4*SIX+HALF,sample)
        self.assertEqual(r['observed_streak'],4)
        self.assertFalse(r['automatic_approval'])

    def test_missing(self):
        r=review(FIRST+4*SIX+HALF,lambda t:dict(problem='missing') if t==FIRST+2*SIX else sample(t))
        self.assertEqual(r['observed_streak'],1)

    def test_microsecond(self):
        for k in ('start','completed','ready'):
            def late(t):
                row=sample(t)
                if t==FIRST+4*SIX:
                    row[k]=(utc(row[k])+timedelta(microseconds=1)).isoformat()
                return row
            self.assertEqual(review(FIRST+4*SIX+HALF,late)['observed_streak'],0)

    def test_log_identity(self):
        t=FIRST.isoformat()
        c=dict(task='cycle',scheduled_utc=t,triggered_utc=t,received=t,forecast_completed=t,
               completed_utc=t,issue=(FIRST-SIX).isoformat(),site_days=36,
               publication_allowed=False,status='withheld')
        log=f'Z EXTERNAL_CLOCK wake push external 10 {t}\nZ FINISHED wake {t} {t} {t} {t} 294\nZ {json.dumps(c)}'
        self.assertEqual(read_result(log,10,FIRST)['run'],10)
        for changed in ('Z Attempt failed cycle 1 TimeoutError\n'+log,log.replace('wake','probe'),log.replace('294','293'),log+'\n'+log):
            with self.assertRaises(ValueError):
                read_result(changed,10,FIRST)
