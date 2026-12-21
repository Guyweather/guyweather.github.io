import unittest
from datetime import timedelta
from availability_review import *


class Availability(unittest.TestCase):
    def test_missing(self):
        rows=review(dict(slots=[dict(slot=BEGIN.isoformat(),problem='missing marker')]),None)['slots']
        self.assertEqual(rows[0]['status'],'investigate')

    def test_no_publication_inference(self):
        for minutes in (0,20,70):
            iso=lambda s:(BEGIN+timedelta(seconds=s)).isoformat()
            row=dict(slot=iso(0),start=iso(0),completed=iso(minutes*60+2),ready=iso(minutes*60+3),
                     job=1,replay=dict(source_digest='hash'),within_bound=False)
            cycle=dict(task='cycle',scheduled_utc=iso(0),issue=(BEGIN-SIX).isoformat(),
                       triggered_utc=iso(0),received=iso(minutes*60),completed_utc=row['completed'],
                       response_sha256='hash')
            read=lambda j:'Z '+json.dumps(cycle)
            result=review(dict(slots=[row]),read)['slots'][0]
            self.assertEqual(result['status'],'unverified')
            self.assertEqual(result['receipt_to_ready_s'],3)
            self.assertIsNone(result['availability_to_ready_s'])
            self.assertTrue(result['freshness_review'])
            cycle['response_sha256']='changed'
            with self.assertRaises(ValueError):
                review(dict(slots=[row]),read)
