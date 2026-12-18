from copy import deepcopy
from pathlib import Path
import csv
import unittest
from wind_followup import evaluate, load, reference, WIND


class FollowUp(unittest.TestCase):
    def test_scope_and_keys(self):
        with Path(__file__).with_name("wind_followup.csv").open() as f:
            recorded=list(csv.DictReader(f))
        rows=list(evaluate(load(),lambda _: 7.0))
        self.assertEqual(len(rows),294)
        self.assertEqual(len({(r['site'],r['valid']) for r in rows}),78)
        self.assertEqual(sum(r["fallback"] for r in rows),14)
        for row, saved in zip(rows,recorded,strict=True):
            for k,v in row.items():
                if k!='candidate' or row["fallback"]:
                    self.assertEqual(str(v),saved[k])
            self.assertEqual(row["candidate"],row["raw"] if row["fallback"] else 7)
            self.assertFalse(row["publication_allowed"] or row["operational_availability"])

    def test_corrupt_or_wrong_source(self):
        records=load()
        for key in ("url","body","sha256"):
            with self.assertRaises(ValueError):
                reference(dict(records["era5"],**{key:"changed"}))
        for cycles in (records["cycles"][1:],records["cycles"][::-1]):
            with self.assertRaises(ValueError):
                list(evaluate(dict(records,cycles=cycles),lambda _:0))
