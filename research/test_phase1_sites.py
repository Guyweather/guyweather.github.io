"""Regression checks for paired comparisons and train/holdout separation."""

from pathlib import Path
import unittest
import numpy as np
import pandas as pd
from phase1_replay import site_errors
from paired_export import MODELS, LOCATIONS, VARIABLES


class Sites(unittest.TestCase):
    def test_selection_uses_validation_only(self):
        rows = pd.DataFrame(
            dict(
                location="Lethem",
                lead=1,
                split=["validation", "test"],
                observed=0.0,
                raw_gfs=2.0,
                time=[1, 2],
                lstm=[1.0, 9.0],
                **{model: [3.0, 0.0] for model in MODELS}
            )
        )
        used = np.array([True, True])
        scores = site_errors(rows, "temperature_2m", used)
        self.assertTrue((scores.pooled_validation_choice == "lstm").all())
        self.assertEqual(
            scores.loc[scores.split == "test", "mae_reduction"].item(), -7.0
        )
        rows.loc[0, "ridge"] = np.nan
        with self.assertRaises(ValueError):
            site_errors(rows, "temperature_2m", used)

    def test_reconcile(self):
        base = Path(__file__).parent
        data = pd.read_csv(base / "phase1_site_errors.csv")
        pooled = pd.read_csv(base / "phase1_replay.csv")
        self.assertEqual(set(data.location), LOCATIONS)
        self.assertEqual(set(data.variable), set(VARIABLES))
        self.assertEqual(set(data.lead), set(range(1, 8)))
        self.assertEqual(set(data.split), {"validation", "test"})
        self.assertEqual(len(data), 336)
        self.assertFalse(
            data.duplicated(["location", "variable", "lead", "split"]).any()
        )
        for row in pooled.itertuples():
            for split in ("validation", "test"):
                group = data[(data.variable == row.variable) & (data.split == split)]
                self.assertTrue(
                    (group.rows == (4272 if split == "test" else 3624)).all()
                )
                self.assertTrue((group.lstm_raw_rows == 23).all())
                self.assertAlmostEqual(
                    np.average(group[row.model], weights=group.rows),
                    getattr(row, split + "_mae"),
                    delta=1e-6,
                )
