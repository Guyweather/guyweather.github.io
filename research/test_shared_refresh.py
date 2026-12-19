"""Reproduce lease races using a versioned in-memory Contents transport."""
from datetime import datetime, UTC, timedelta
import base64
import subprocess
import unittest
from unittest.mock import patch

import shared_refresh as g


class Store:
    def __init__(self):
        self.obj = None
        self.writes = 0

    def __call__(self,path,payload=None):
        if payload is None:
            assert path.endswith('?ref='+g.BRANCH)
            if path.startswith('refresh/19991231T18Z.json?'):
                return dict(content=base64.b64encode(g.encoded(self.prior).encode()))
            return self.obj
        assert payload['branch']==g.BRANCH
        assert path=='refresh/20000101T00Z.json'
        version = self.obj['sha'] if self.obj else None
        if payload.get('sha') != version:
            raise subprocess.CalledProcessError(1,['gh'])
        self.writes += 1
        self.obj = dict(content=payload['content'],sha=f'{self.writes:040x}')
        return {'content':self.obj}


class Shared(unittest.TestCase):
    def setUp(self):
        self.s = datetime(2000,1,1,tzinfo=UTC)
        self.now = self.s
        self.store = Store()
        self.s -= g.SIX
        self.now = self.s
        prior = g.claim(None,self.s,self.s,'9:1')
        self.store.prior = g.finish(prior,self.cycle(),self.s,self.s-g.SIX)
        self.s += g.SIX
        self.now = self.s
        self.enterContext(patch.object(g,'api',self.store))
        case = self

        class Clock(datetime):
            @classmethod
            def now(cls, tz):
                return case.now

        self.enterContext(patch.object(g,'datetime',Clock))

    def cycle(self):
        k = self.now.isoformat()
        return dict(task='cycle',status='withheld',publication_allowed=False,site_days=36,
                    scheduled_utc=self.s.isoformat(),issue=(self.s-g.SIX).isoformat(),
                    triggered_utc=k,received=k,forecast_completed=k,completed_utc=k,
                    response_sha256='0'*64,wind_sha256='1'*64)

    def run_slot(self,worker='2:1'):
        return g.guarded_cycle(self.s,worker,self.cycle)

    def test_live_claim(self):
        g.acquire(self.s,'1:1')
        self.now += g.TTL-timedelta(microseconds=1)
        with self.assertRaises(g.Busy):
            self.run_slot()
        self.assertEqual(self.store.writes,1)

    def test_recover_after_crash(self):
        def crash():
            raise RuntimeError('stopped')
        with self.assertRaises(RuntimeError):
            g.guarded_cycle(self.s,'1:1',crash)
        self.now += g.TTL
        result = self.run_slot()
        self.assertEqual((result['generation'],result['overrun_seconds']),(2,1200))
        self.assertFalse(result['publication_allowed'])
        self.now += g.TTL
        with self.assertRaises(g.Busy):
            self.run_slot('3:1')
        self.assertEqual(self.store.writes,3)

    def test_delayed_write(self):
        lease,sha = g.acquire(self.s,'1:1')
        old = g.finish(lease,self.cycle(),self.now,self.s-g.SIX)
        self.now += g.TTL
        self.run_slot()
        with self.assertRaises(subprocess.CalledProcessError):
            g.put(old,sha)
        self.assertEqual(self.store.writes,3)

    def test_expired_and_malformed(self):
        lease,_ = g.acquire(self.s,'1:1')
        for bad in [dict(publication_allowed=True),dict(site_days=35),
                    dict(wind_sha256='x'),dict(issue=self.s.isoformat())]:
            with self.assertRaises(ValueError):
                g.finish(lease,dict(self.cycle(),**bad),self.now,self.s-g.SIX)
        self.now += g.TTL
        with self.assertRaises(ValueError):
            g.finish(lease,self.cycle(),self.now,self.s-g.SIX)

    def test_clock_boundary(self):
        for now in [self.s-timedelta(seconds=1),self.s+g.SIX]:
            with self.assertRaises(ValueError):
                g.claim(None,self.s,now,'1:1')
        lease = g.claim(None,self.s,self.s+g.SIX-timedelta(seconds=1),'1:1')
        self.assertEqual(lease['until'],(self.s+g.SIX).isoformat())

    def test_inconsistent_previous_slot(self):
        original = self.store.prior
        for patch_row in [dict(state='leased'),dict(publication_allowed=True),
                          dict(slot=self.s.isoformat()),dict(overrun_seconds=15),
                          dict(completed=self.s.isoformat())]:
            self.store.prior = dict(original,**patch_row)
            with self.assertRaises(ValueError):
                self.run_slot()
        self.assertEqual(self.store.writes,0)

    def test_missing_history(self):
        with patch.object(g,'api',side_effect=subprocess.CalledProcessError(1,['gh'])):
            with self.assertRaises(subprocess.CalledProcessError):
                self.run_slot()
        self.assertEqual(self.store.writes,0)

    def test_transport_timeout(self):
        with patch.object(g,'api',side_effect=subprocess.TimeoutExpired('gh',45)):
            with self.assertRaises(subprocess.TimeoutExpired):
                self.run_slot()
        self.assertEqual(self.store.writes,0)
