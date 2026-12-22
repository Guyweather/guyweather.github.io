import unittest
from worker_watch import BRANCH,REPO,UTC,datetime,timedelta,measure,wake
from recovery_replay import timing


class Watch(unittest.TestCase):
    def setUp(self):
        self.slot=datetime(2027,1,1,tzinfo=UTC)
        self.iso=lambda i:(self.slot+timedelta(seconds=i)).isoformat()
        self.run=dict(workflow_id=460996056,event='push',head_repository=dict(full_name=REPO),
            head_branch=BRANCH,run_attempt=1,status='completed',head_sha='a')
        self.detail=dict(sha='a',files=[dict(filename='wake/20270101T00Z.txt',status='added')],
                         commit=dict(committer=dict(date=self.iso(-1200))))

    def test_midnight(self):
        self.assertEqual(wake(self.run,self.detail),self.slot)

    def test_wrong_run(self):
        for patch in [dict(head_branch='main'),dict(run_attempt=2),dict(head_sha='wrong'),
                      dict(event='schedule'),dict(head_repository=dict(full_name='other'))]:
            with self.assertRaises(ValueError):
                wake(dict(self.run,**patch),self.detail)

    def test_bad_marker(self):
        for path in ('probe/20270101T00Z.txt','wake/20261231T00Z.txt','wake/20270101T01Z.txt'):
            with self.assertRaises(ValueError):
                wake(self.run,dict(self.detail,files=[dict(filename=path,status='added')]))

    def test_replay_has_no_live_latency(self):
        s=self.iso
        receipt=dict(issue=s(-21600),job=5,delivered_by_utc=s(1))
        for extra in [0,.000001]:
            row=dict(job=5,start=s(0),completed=s(2),ready=s(61+extra))
            now=self.slot+timedelta(seconds=301+extra)
            a=measure(self.slot,row,receipt,now,True)
            self.assertEqual(a['over_proposed_60s'],extra>0)
            self.assertEqual(a['review_after_5min'],extra>0)
            self.assertIsNone(measure(self.slot,row,receipt,now,False)['audit_after_delivery_s'])

    def test_crash(self):
        s=self.iso
        a=dict(slot=s(0),start=s(1),until=s(1201),worker='1:1',generation=1,
               state='leased',publication_allowed=False)
        b=dict(a,start=s(1202),until=s(2402),worker='1:2',generation=2)
        c=dict(scheduled_utc=s(0),issue=s(-21600),triggered_utc=s(1203),received=s(1204),
               forecast_completed=s(1205),completed_utc=s(1206),publication_allowed=False,
               response_sha256='a',wind_sha256='b',status='withheld',site_days=36)
        d=dict(b,origin='controlled_interruption',state='done',scheduled_credit=False,
               lease_acquired=True,completed=s(1206),response_sha256='a',wind_sha256='b')
        r=dict(issue=c['issue'],publication_allowed=False,completed=s(1207))
        blocked=self.slot+timedelta(seconds=6)
        self.assertEqual(timing(a,blocked,b,c,d,r)['first_claim_to_restored_s'],1206)
        for patch in [dict(scheduled_credit=True),dict(wind_sha256='c'),dict(worker='1:1')]:
            with self.assertRaises(ValueError):
                timing(a,blocked,b,c,dict(d,**patch),r)
        with self.assertRaises(ValueError):
            timing(a,blocked,dict(b,start=s(1200)),c,dict(d,start=s(1200)),r)
