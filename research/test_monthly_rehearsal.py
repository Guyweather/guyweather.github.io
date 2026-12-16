import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import pandas as pd
from monthly_rehearsal import (
    windows,
    complete,
    sha,
    switch,
    GAP,
    HOUR,
    VARIABLES,
    FEATURES,
    LOCATIONS,
)


class Monthly(unittest.TestCase):
    def test_chronology(self):
        start = pd.Timestamp("2025-12-01", tz="UTC")
        cutoff, a, b, c, d = windows(start)
        self.assertEqual(a - cutoff, GAP)
        self.assertGreaterEqual(c - b, GAP)
        self.assertEqual(b - a, 240 * HOUR)
        self.assertEqual(d - c, 240 * HOUR)
        for bad in (start + HOUR, start.tz_localize(None), d):
            with self.assertRaises(ValueError):
                windows(bad)

    def test_all_groups_and_hours(self):
        start = pd.Timestamp("2025-11-01", tz="UTC")
        rows = pd.DataFrame(
            [
                dict.fromkeys(FEATURES + VARIABLES, 1.0)
                | dict(location=n, lead=i, time=start + j * HOUR)
                for i in range(1, 8)
                for n in LOCATIONS
                for j in range(2)
            ]
        )
        stop = start + 2 * HOUR
        self.assertEqual(len(complete(rows, start, stop)), 84)
        for bad in (
            rows.iloc[1:],
            pd.concat([rows, rows.iloc[:1]]),
            rows.assign(f0=float("nan")),
            rows[rows.lead != 1],
        ):
            with self.assertRaises(ValueError):
                complete(bad, start, stop)

    def test_bad_bundle_never_changes_active_trial(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            model = dict(
                publication_allowed=False,
                features=FEATURES,
                weights={v: [1.0] * (len(FEATURES) + 1) for v in VARIABLES},
            )
            good = json.dumps(model).encode()
            (root / sha(good)).write_bytes(good)
            switch(root, sha(good))
            for change in (
                dict(publication_allowed=True),
                dict(features=FEATURES[::-1]),
                dict(weights={}),
                dict(weights={v: [0] for v in VARIABLES}),
            ):
                bad = json.dumps(dict(model, **change)).encode()
                (root / sha(bad)).write_bytes(bad)
                with self.assertRaises(ValueError):
                    switch(root, sha(bad))
                self.assertEqual((root / "trial.json").read_bytes(), good)
