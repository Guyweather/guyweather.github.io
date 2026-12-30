"""Synthetic timing tests have no acceptance value."""
from datetime import datetime, timedelta, UTC
from unittest import TestCase
from unittest.mock import patch
from primary_window import review, SIX


class Window(TestCase):
    def setUp(self):
        self.last = datetime(2026,12,29,12,tzinfo=UTC)
        self.rows = {}
        previous = self.last - 5*SIX + timedelta(seconds=2)
        for n in range(5):
            t = self.last - (4-n)*SIX
            end = t + timedelta(seconds=2)
            self.rows[t] = dict(slot=t.isoformat(), start=t.isoformat(), completed=end.isoformat(),
                last_completed=previous.isoformat(), source_run=10+n, source_job=20+n,
                state='done', origin='scheduled_log_import', publication_allowed=False,
                cycle_sha256='cycle', ridge_sha256='ridge', wind_sha256='wind', response_sha256='raw')
            previous = end
        self.count = 882

    def check(self):
        def extract(t, run):
            d = self.rows[t]
            return dict(triggered_utc=d['start'], completed_utc=d['completed'], scheduled_utc=t.isoformat(),
                        issue=(t-SIX).isoformat(), publication_allowed=False, status='withheld',
                        site_days=36, wind_sha256='wind', response_sha256='raw'), 'cycle', 'ridge'
        with patch('primary_window.extract', extract), patch('primary_window.checked_source'), patch('primary_window.screen', return_value={'reasons': []}):
            return review(self.last, lambda t:(self.rows[t], t),
                          lambda log, issue:dict(replayed=self.count, rejected=[]))

    def test_inclusive(self):
        result = self.check()
        self.assertEqual(result['consecutive_intervals'], 4)
        self.assertFalse(result['automatic_approval'] or result['publication_allowed'])

    def test_one_microsecond(self):
        for field, offset in [('start',0), ('completed',2)]:
            with self.subTest(field=field):
                d = self.rows[self.last]
                original = d[field]
                d[field] = (self.last + timedelta(seconds=offset,microseconds=1)).isoformat()
                self.assertEqual(self.check()['consecutive_intervals'], 0)
                d[field] = original

    def test_missing(self):
        del self.rows[self.last-SIX]
        with self.assertRaises(KeyError):
            self.check()

    def test_bad_evidence(self):
        for k,v in dict(source_run=10, publication_allowed=True, state='leased',
                        cycle_sha256='other', last_completed=self.last.isoformat()).items():
            with self.subTest(k=k), patch.dict(self.rows[self.last], {k:v}), self.assertRaises(ValueError):
                self.check()

    def test_partial_replay(self):
        self.count = 881
        with self.assertRaises(ValueError):
            self.check()
