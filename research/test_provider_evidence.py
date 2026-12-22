import unittest
from email.utils import format_datetime
from provider_evidence import *


class Evidence(unittest.TestCase):
    def setUp(self):
        self.issue=datetime(2026,12,22,6,tzinfo=UTC)
        self.now=self.issue+SIX
        i=int(self.issue.timestamp())
        self.data=dict(last_run_initialisation_time=i,last_run_modification_time=i+100,
                       last_run_availability_time=i+200,update_interval_seconds=21600)

    def test_availability_not_modification(self):
        self.assertEqual(component(self.data,self.now)['lag_s'],200)

    def test_invalid_metadata(self):
        for patch in [dict(last_run_availability_time=1),dict(last_run_availability_time=True),
                      dict(last_run_availability_time=int(self.now.timestamp())+1),
                      dict(update_interval_seconds=3600)]:
            with self.assertRaises(ValueError):
                component(dict(self.data,**patch),self.now)

    def test_exact_response(self):
        iso=lambda i:(self.now+timedelta(seconds=i)).isoformat()
        row=dict(slot=iso(0),start=iso(0),completed=iso(3),ready=iso(4),job=1,
                 replay=dict(issue=self.issue.isoformat()))
        hours=dict(time=[(self.issue+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M') for i in range(240)])
        hours.update({k:[1]*240 for k in UNITS})
        sites=[dict(latitude=PILOT[n][0],longitude=PILOT[n][1],hourly=hours,location_id=i,
                    timezone='GMT',utc_offset_seconds=0,hourly_units=dict(UNITS,time='iso8601'))
               for i,n in enumerate(sorted(PILOT))]
        def make(data):
            body=json.dumps(data)
            return dict(requested=iso(1),received=iso(2),body=body,sha256=digest(body.encode()),
                        url=address(self.issue),server_date=format_datetime(self.now))
        s=make(sites)
        r=delivery(s,self.issue,row)
        self.assertIsNone(r['first_available_utc'])
        self.assertEqual(r['receipt_to_ready_s'],2)
        hours['temperature_2m'][-1]=None
        for bad in [make(sites),make(sites[:5]),dict(s,url=address(self.now)),
                    dict(s,sha256='wrong'),dict(s,received=iso(5))]:
            with self.assertRaises(ValueError):
                delivery(bad,self.issue,row)
