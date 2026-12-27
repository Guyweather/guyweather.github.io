import unittest,subprocess
from independent_receipts import FIRST, SIX, classify, scan
class Watch(unittest.TestCase):
    def test_absent_even_without_a_run(self):
        def get(path):
            return [] if path.startswith('commits?') else dict(total_count=0,workflow_runs=[])
        old,current=scan(FIRST+SIX,get)['slots']
        self.assertEqual(len(old['flags']),3)
        self.assertEqual(len(current['flags']),2)
        self.assertFalse(current['final'])

    def test_api_outage_is_not_absence(self):
        def down(path):
            raise subprocess.TimeoutExpired('gh',40)
        with self.assertRaises(subprocess.TimeoutExpired):
            scan(FIRST,down)

    def test_race_and_digest(self):
        s=FIRST.isoformat()
        t=dict(slot=s,live=True,publication_allowed=False,automatic_approval=False,site_days=42,
               monthly=dict(replayed=882),receipt=dict(issue=(FIRST-SIX).isoformat(),delivered_by_utc=s),
               finished=s,trigger='timed',authority=dict(final=False),route='timed',trigger_run=1,
               selected_run=1,et0_rain_digest='a',first='day1',last='day7',delivery_to_consumed_s=0)
        p=dict(t,trigger='primary',trigger_run=2,authority=dict(final=True,slot_key='refresh/20261227T00Z.json'))
        self.assertTrue(classify(FIRST,[p,t],True)['final'])
        self.assertFalse(classify(FIRST,[t],False)['final'])
        for rows in [[p,p],[p,dict(t,et0_rain_digest='b')],[dict(t,authority=dict(final=True))]]:
            with self.assertRaises(ValueError):
                classify(FIRST,rows,True)
