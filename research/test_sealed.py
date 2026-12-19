"""Exercise the closed-window path offline with synthetic references."""
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json, csv, math
import score_cohort as sc
from prospective_check import forecasts
from cohort_detail import report


class Replay(TestCase):
    def setUp(self):
        self.rows = forecasts(None)
        self.batch = []
        for i, site in enumerate(sc.NAMES):
            times = [(sc.START + h*sc.HOUR).strftime('%Y-%m-%dT%H:%M') for h in range(96)]
            hourly = {v:[10.0]*96 for v in sc.VARIABLES}
            self.batch.append(dict(location_id=i, latitude=sc.SITES[site]['lat'],
                longitude=sc.SITES[site]['lon'], utc_offset_seconds=0, timezone='GMT',
                hourly_units=dict(time='iso8601', **sc.UNITS), hourly=dict(time=times, **hourly)))

    def test_scoring(self):
        with TemporaryDirectory() as tmp, patch.object(sc,'urlopen') as fetch, patch.object(sc,'datetime',wraps=datetime) as clock:
            clock.now.return_value = sc.START + 96*sc.HOUR
            response = fetch.return_value.__enter__.return_value
            response.status, response.url = 200, sc.URL
            response.read.return_value = json.dumps(self.batch).encode()
            out = Path(tmp)/'result'
            sc.main(None, out)
            with (out/'diagnostic.csv').open() as f:
                table = list(csv.DictReader(f))
            self.assertEqual(len(table),16)
            for group in table:
                part = [r for r in self.rows if r['variable']==group['variable'] and
                        r['nominal_day']==int(group['nominal_day']) and r['model']==group['model']]
                self.assertEqual(len(part),36)
                for col, field in [('raw_mae','raw'),('mae','value')]:
                    self.assertAlmostEqual(float(group[col]), math.fsum(abs(r[field]-10) for r in part)/36, places=12)
            self.assertEqual(json.loads((out/'era5.json').read_bytes()),self.batch)
            self.assertTrue(report(self.rows, sc.references(self.batch)))

    def test_early(self):
        with patch.object(sc,'datetime',wraps=datetime) as clock, patch.object(sc,'urlopen') as fetch:
            clock.now.return_value = sc.START + 95*sc.HOUR
            with self.assertRaisesRegex(ValueError,'window'):
                sc.main(None, None)
            fetch.assert_not_called()

    def test_bad_reference(self):
        for key,value in [('location_id',3),('timezone','GYT'),('utc_offset_seconds',-14400),('hourly_units',{})]:
            with patch.dict(self.batch[0], {key:value}), self.assertRaises(ValueError):
                sc.references(self.batch)
        for bad in [None, float('nan'), True, -1]:
            self.batch[-1]['hourly']['precipitation'][-1] = bad
            with self.assertRaises(ValueError):
                sc.references(self.batch)

    def test_changed_forecast(self):
        self.rows[0]['value'] += .001
        with patch('prospective_check.Path.read_bytes',return_value=json.dumps(self.rows).encode()):
            with self.assertRaisesRegex(ValueError,'commitment'):
                forecasts(None)

    def test_diagnostic_counts(self):
        self.batch[0]['hourly']['temperature_2m'][0] = None
        self.batch[-1]['hourly']['relative_humidity_2m'][-1] = 101
        with self.assertRaises(sc.Incomplete) as error:
            sc.references(self.batch)
        self.assertEqual(error.exception.valid, 2302)
        self.assertEqual(error.exception.gaps, {
            '2026-12-15 Aishalton temperature_2m missing': 1,
            '2026-12-18 Surama relative_humidity_2m invalid': 1})

    def test_probe_never_scores(self):
        with patch.object(sc,'urlopen') as fetch, patch.object(sc,'datetime',wraps=datetime) as clock, patch.object(sc,'score') as score:
            clock.now.return_value = sc.START + 96*sc.HOUR
            response = fetch.return_value.__enter__.return_value
            response.status, response.url = 200, sc.URL
            response.read.return_value = json.dumps(self.batch).encode()
            sc.main(None,None,probe=True)
            self.batch[0]['hourly']['precipitation'][0] = None
            response.read.return_value = json.dumps(self.batch).encode()
            with self.assertRaises(sc.Incomplete):
                sc.main(None,None)
            score.assert_not_called()
