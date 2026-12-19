import base64
import csv
import gzip
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from datetime import timedelta

import forward_receipt as f
from crop_pair import compare, benchmark
from refresh_guard import wake, completion, next_wake, SIX


class Clock(unittest.TestCase):
    def setUp(self):
        self.slot = f.FIRST
        self.last = self.slot-SIX+f.H/2
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)

    def attempt(self, now, source, received):
        return wake(self.db,self.slot,now,source,received,self.last)['state']

    def test_early(self):
        s = self.slot
        self.assertEqual(next_wake(s,s-f.H,self.last,f.H/4),s-f.H/4)
        self.assertEqual(next_wake(s,s-f.H/4,self.last,f.H/4),s)
        self.assertEqual(self.attempt(s-f.H,None,None),'wait_for_slot')
        self.assertEqual(self.attempt(s,None,None),'wait_for_data')

    def test_late_and_stale(self):
        s = self.slot
        self.assertEqual(self.attempt(s,s-2*SIX,s),'reject_source')
        self.assertEqual(self.attempt(s,s-SIX,s+f.H),'reject_source')
        self.assertEqual(self.attempt(s+SIX,s-SIX,s),'missed')
        self.assertTrue(wake(self.db,s,s+f.H,s-SIX,s,self.last)['overdue'])

    def test_restart(self):
        s = self.slot
        with tempfile.TemporaryDirectory() as tmp:
            for expected in ('claimed','duplicate'):
                db = sqlite3.connect(Path(tmp)/'guard.db')
                try:
                    self.assertEqual(wake(db,s,s,s-SIX,s,self.last)['state'],expected)
                finally:
                    db.close()

    def test_measured_breach(self):
        times = [f.stamp(t+'+00:00') for t in ['2026-12-19T00:00:00',
                 '2026-12-19T01:08:08.117017','2026-12-19T01:08:22.853434',
                 '2026-12-18T18:58:06.219662']]
        self.assertAlmostEqual(completion(*times)['overrun_seconds'],616.633772)
        self.assertTrue(completion(self.slot,self.slot,self.slot+SIX,self.last)['crossed_slot'])


class Forward(unittest.TestCase):
    def setUp(self):
        s = f.FIRST
        t = (s+SIX).isoformat()
        sha = hashlib.sha256(b'{}').hexdigest()
        self.env = json.dumps(dict(body='{}',sha256=sha,requested=t,received=t)).encode()
        self.cycle = dict(task='cycle',issue=s.isoformat(),site_days=36,status='withheld',
            publication_allowed=False,response_sha256=hashlib.sha256(self.env).hexdigest(),
            scheduled_utc=t,triggered_utc=t,received=t,completed_utc=t)
        self.record = dict(model=f.MODEL,issue=s.isoformat(),created=t,source_run='1',
            source=sha,publication_allowed=False,rows=[
                [site,d,(s+(24*d+h)*f.H).isoformat(),var,25,25,True]
                for site in sorted(f.SITES) for d in (2,3,4) for h in range(24)
                for var in sorted(f.VARS)])

    def verify(self):
        raw = json.dumps(self.record).encode()
        data = base64.b64encode(gzip.compress(raw)).decode()
        log = f"Z FORWARD_FILE {hashlib.sha256(raw).hexdigest()} {len(data)}\nZ FORWARD_PART 0 {data}"
        return f.verify(log,1,self.cycle,self.env)

    def test_complete(self):
        self.assertEqual(self.verify()['rows'],864)
        self.assertFalse(self.verify()['skill_verified'])

    def test_shadow_only(self):
        with self.assertRaisesRegex(ValueError,'no retained'):
            f.verify('Z SHADOW scheduled 1',1,self.cycle,self.env)

    def test_time(self):
        self.record['created'] = (f.FIRST+2*SIX).isoformat()
        with self.assertRaises(ValueError):
            self.verify()

    def test_duplicate(self):
        self.record['rows'][0] = self.record['rows'][1]
        with self.assertRaises(ValueError):
            self.verify()

    def test_bad_fallback(self):
        self.record['rows'][0][5] = 26
        with self.assertRaises(ValueError):
            self.verify()

    def test_before_lock(self):
        self.record['issue'] = (f.FIRST-SIX).isoformat()
        for row in self.record['rows']:
            row[2] = (f.stamp(row[2])-SIX).isoformat()
        self.assertLess(f.check_grid(self.record), f.FIRST)
        with self.assertRaises(ValueError):
            self.verify()

    def test_corrupt_envelope(self):
        self.env += b' '
        with self.assertRaises(ValueError):
            self.verify()

    def test_wrong_digest(self):
        self.record['source'] = self.cycle['response_sha256']
        with self.assertRaises(ValueError):
            self.verify()


class Field(unittest.TestCase):
    def setUp(self):
        with Path(__file__).with_name('weekly_eto.csv').open() as stream:
            self.rows = list(csv.DictReader(stream))[:3]
        self.days = [dict(date=r['day'],kc=1.,taw=100.,p=.5,rain=0.,rain_low=0.,
                     rain_high=0.,runoff_low=0.,capillary=0.,max_gross_mm=15.,
                     infiltration_limit_mm=12.) for r in self.rows]

    def paired(self):
        return compare(self.rows,self.days,49.,.8,2.)

    def test_units_and_limits(self):
        self.days[1]['max_gross_mm'] = 0.
        for a,b in self.paired():
            for row in (a,b):
                self.assertFalse(row['actionable'] or row['publication_allowed'])
                self.assertAlmostEqual(row['gross_total_litres'],20000*row['gross_irrigation_mm'])
                self.assertAlmostEqual(row['depletion'],row['start_depletion_mm']
                    +row['actual_etc']-row['net_irrigation_mm']+row['deep_percolation'])
        self.assertEqual(self.paired()[1][0]['gross_irrigation_mm'],0.)

    def test_day_mismatch(self):
        self.days[0]['date'] = self.days[1]['date']
        with self.assertRaises(ValueError):
            self.paired()

    def test_full_replay(self):
        groups,n,deltas = benchmark()
        self.assertEqual((groups,n),(156,1056))
        self.assertAlmostEqual(deltas['potential_etc'],1.1*1.08470213,places=6)
