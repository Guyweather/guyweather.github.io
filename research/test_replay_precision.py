import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
import torch
from replay_precision import checked_predict, predict, LSTM, FEATURES


class PrecisionTests(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(42)
        self.ck = dict(
            state=LSTM(11).state_dict(),
            mean=np.zeros(11),
            scale=np.ones(11),
            ym=25.0,
            ys=3.0,
            sequence_length=24,
        )
        self.rows = pd.DataFrame(
            np.random.default_rng(2).normal(size=(50, 11)), columns=FEATURES
        )
        self.rows["time"] = pd.date_range("2026-06-01", periods=50, freq="h")
        self.rows["location"] = "Annai"
        self.rows["split"] = "test"
        self.rows["lead"] = 2

    def test_gap_does_not_bridge(self):
        data = self.rows.drop(24).reset_index(drop=True)
        out, eligible = checked_predict(data, self.ck, 0)
        self.assertEqual(np.flatnonzero(eligible).tolist(), [23, 47, 48])
        np.testing.assert_array_equal(out[~eligible], data.f0.values[~eligible])

    def test_disagreement_fails(self):
        values, eligible = predict(self.rows, self.ck, 0)
        values[-1] += 0.01
        with patch("replay_precision.predict", return_value=(values, eligible)):
            with self.assertRaises(AssertionError):
                checked_predict(self.rows, self.ck, 0)
