"""Audit a saved rehearsal report without refitting or changing any model."""
import csv
from itertools import product
import math
from pathlib import Path
import unittest
from paired_export import MODELS, VARIABLES


def check(rows):
    scope = set(product(["2025-11", "2025-12"], VARIABLES, (*MODELS, "lstm")))
    if len(rows) != len(scope) or {(r["month"], r["variable"], r["family"]) for r in rows} != scope:
        raise ValueError("Incomplete or duplicate refits")
    for row in rows:
        if row["issuance_verified"] != "False" or row["publication_allowed"] != "False":
            raise ValueError("Not a withheld run")
        if row["convergence_warning"] not in ("True", "False") or int(row["training"]) != 42*(360-23):
            raise ValueError("Bad model status or training grid")
        for period in ("validation", "holdout"):
            error = float(row[period+"_mae"])
            count = int(row[period])
            if (count != 42*(240-23) or not 0 <= int(row[period+"_raw_fallback"]) <= count
                    or not math.isfinite(error) or error < 0):
                raise ValueError("Bad paired sample")


class Report(unittest.TestCase):
    def test_withheld_scope(self):
        with Path(__file__).with_name("family_rehearsal.csv").open() as src:
            rows = list(csv.DictReader(src))
        check(rows)
        for patch in [dict(publication_allowed="True"),dict(holdout_mae="nan"),
                      dict(training=0),dict(issuance_verified="True"),dict(validation_raw_fallback=-1)]:
            with self.assertRaises(ValueError):
                check([dict(rows[0],**patch)]+rows[1:])
        with self.assertRaises(ValueError):
            check(rows[1:]+rows[1:2])


if __name__ == "__main__":
    import sys
    with open(sys.argv[1]) as src:
        check(list(csv.DictReader(src)))
    print("PASS 48 chronological refits, 6 families, 4 variables, 2 months, publication disabled")
