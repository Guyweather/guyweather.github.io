import base64
import csv
import gzip
from pathlib import Path
import unittest
from clock_receipts import unpack, digest
from wind_overlap import review


class Evidence(unittest.TestCase):
    def test_chunks(self):
        raw = b'{"publication_allowed":false}'
        data = base64.b64encode(gzip.compress(raw)).decode()
        header = f'timestamp CLOCK_FILE sample.json {digest(raw)} {len(data)}\n'
        part = f'timestamp CLOCK_PART sample.json 0 {data}\n'
        self.assertEqual(unpack(header+part),{'sample.json':raw})
        for bad in ['',header,part,header+part+part,header+header+part,
                    header.replace(digest(raw),'0'*64)+part,header+part.replace(' 0 ',' 3 ')]:
            with self.assertRaises(ValueError):
                unpack(bad)

    def test_sensitivity(self):
        with Path(__file__).with_name('wind_followup.csv').open() as stream:
            rows=list(csv.DictReader(stream))
        out=review(rows)
        self.assertAlmostEqual(out['All']['pooled'],.92335374)
        self.assertGreater(out['All']['drop_7_days'][0],0)
        self.assertLess(out['Lethem']['drop_7_days'][1],0)
        self.assertLess(out['Rupunau']['drop_7_days'][0],0)
        self.assertGreater(out['Rupunau']['drop_7_days'][1],0)
        for bad in [rows[:-1],rows+[rows[0]], [dict(rows[0],valid='wrong')]+rows[1:],
                    [dict(rows[0],raw='NaN')]+rows[1:]]:
            with self.assertRaises(ValueError):
                review(bad)
