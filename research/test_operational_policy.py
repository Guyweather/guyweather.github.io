"""Engineering checks only. Synthetic data never count toward validation."""
import json
from datetime import datetime, UTC, timedelta
from unittest import TestCase

from operational_policy import classify, screen, SIX, HOUR, PILOT, LIMITS


class Bands(TestCase):
    def test_edges(self):
        for minutes, left, right in [(375,'normal','monitor'), (390,'monitor','warning'),
                                      (420,'warning','critical')]:
            edge = timedelta(minutes=minutes)
            over = edge + timedelta(microseconds=1)
            self.assertEqual(classify(SIX, edge), left)
            self.assertEqual(classify(over, SIX), right)
            self.assertEqual(classify(SIX, over), right)

    def test_observed_gaps(self):
        for gap in [21998.712895,22137.993049]:
            self.assertEqual(classify(SIX, timedelta(seconds=gap)), 'normal')

    def test_bad_clock(self):
        for seconds in (0,-1):
            with self.assertRaises(ValueError):
                classify(SIX, timedelta(seconds=seconds))


class Weather(TestCase):
    issue = datetime(2026,12,31,12,tzinfo=UTC)

    def source(self, origin, change=None):
        times = [(origin+i*HOUR).strftime('%Y-%m-%dT%H:%M') for i in range(36)]
        sites = [dict(hourly=dict(time=times, **{k:[0.]*36 for k in LIMITS})) for _ in PILOT]
        if change:
            change(sites[0]['hourly'])
        return dict(received=(origin+SIX).isoformat(), body=json.dumps(sites))

    def run_check(self, change=None, age=HOUR):
        return screen(self.issue, self.source(self.issue, change), self.issue+SIX+age,
                      self.source(self.issue-SIX))

    def test_clear_never_authorizes(self):
        result = self.run_check()
        self.assertFalse(result['review_required'] or result['publication_allowed']
                         or result['automatic_approval'] or result['irrigation_allowed'])

    def test_expiry(self):
        self.assertTrue(self.run_check(age=SIX-timedelta(microseconds=1))['reasons']==[])
        self.assertIn('expired_cycle', self.run_check(age=SIX)['reasons'])
        with self.assertRaises(ValueError):
            self.run_check(age=-HOUR)

    def test_changes(self):
        for k, value in LIMITS.items():
            result = self.run_check(lambda h:h[k].__setitem__(10,value))
            self.assertEqual(list(result['site_flags']), ['Aishalton'])
            flags = result['site_flags']['Aishalton']
            self.assertIn('revision_'+k, flags)
            self.assertIn('hourly_change_'+k, flags)
            if k == 'precipitation':
                self.assertIn('rain_expected', flags)

    def test_revision_without_hourly_jump(self):
        r = self.run_check(lambda h:h.update(temperature_2m=[4.]*36))
        self.assertEqual(r['site_flags']['Aishalton'], ['revision_temperature_2m'])

    def test_missing_previous(self):
        r = screen(self.issue, self.source(self.issue), self.issue+SIX)
        self.assertIn('no_previous_comparison', r['reasons'])

    def test_invalid(self):
        for k,v in [('time','wrong'),('precipitation',None),('wind_speed_10m',float('nan'))]:
            with self.assertRaises(ValueError):
                self.run_check(lambda h:h[k].__setitem__(8,v))
