"""Independent operational boundary regressions for Phase 1.

Run from repository root:
PYTHONPATH=research python -m unittest -v test_operational_inference_regression

Or from research/:
python -m unittest -v test_operational_inference_regression
"""
import unittest
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import tempfile

from forecast_features import VARIABLES, UNITS, sequence
from phase1_inference import Shadow, receipt


class OperationalInferenceRegression(unittest.TestCase):
    def setUp(self):
        self.origin = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.as_of = self.origin + timedelta(minutes=30)
        self.rows = [
            dict(
                location="Lethem", issued=self.origin,
                available=self.as_of,
                valid=self.origin + timedelta(hours=i),
                previous_day=1, source="gfs_seamless", units=UNITS,
                raw=dict(zip(VARIABLES, [25.0 + i / 10, 1.0, 80.0, 11.0])),
            )
            for i in range(1, 25)
        ]
        self.receipts = {receipt(row) for row in self.rows}
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def shadow(self):
        # Deliberately unusable digest: fallback must occur before model loading
        # when history is incomplete or its receipt is late.
        pins = {("Lethem", VARIABLES[0], 1): ("ridge", "0" * 64)}
        return Shadow(Path(self.tmp.name), pins, self.receipts)

    def test_exactly_24_hours_required_not_23(self):
        self.assertEqual(len(sequence(self.rows, self.as_of)), 24)
        with self.assertRaisesRegex(ValueError, "Invalid LSTM sequence"):
            sequence(self.rows[:-1], self.as_of)

    def test_duplicate_and_gap_are_rejected(self):
        duplicate = list(self.rows)
        duplicate[12] = dict(duplicate[11])
        with self.assertRaises(ValueError):
            sequence(duplicate, self.as_of)
        gap = list(self.rows)
        gap[12] = dict(gap[12], valid=gap[12]["valid"] + timedelta(hours=1))
        with self.assertRaises(ValueError):
            sequence(gap, self.as_of)

    def test_late_target_receipt_suppresses_raw_and_candidate(self):
        late = list(self.rows)
        late[-1] = dict(late[-1], available=self.as_of + timedelta(minutes=1))
        out = self.shadow().predict(late, self.as_of, VARIABLES[0])
        self.assertIsNone(out["raw"])
        self.assertIsNone(out["candidate"])
        self.assertFalse(out["publication_allowed"])

    def test_ridge_uses_only_target(self):
        from unittest.mock import patch
        late = list(self.rows)
        late[4] = dict(late[4], available=late[4]["valid"] + timedelta(minutes=1))
        # A tabular model must see exactly one eligible row.
        with patch("phase1_inference._load", autospec=True) as load:
            load.return_value.return_value = 25.0
            result = self.shadow().predict(late, self.as_of, VARIABLES[0])
            self.assertEqual(result["candidate"], 25.0)
            self.assertEqual(len(load.return_value.call_args.args[0]), 1)
            self.assertFalse(result["publication_allowed"])

    def test_late_historical_receipt_preserves_eligible_raw_only(self):
        late_history = list(self.rows)
        late_history[4] = dict(
            late_history[4],
            available=late_history[4]["valid"] + timedelta(minutes=1),
        )
        receipts = {receipt(row) for row in late_history}
        runner = Shadow(
            Path(self.tmp.name),
            {("Lethem", VARIABLES[0], 1): ("lstm", "0" * 64)},
            receipts,
        )
        out = runner.predict(late_history, self.as_of, VARIABLES[0])
        self.assertEqual(out["raw"], 27.4)
        self.assertIsNone(out["candidate"])
        self.assertEqual(out["reason"], "unverified or incomplete forecast history")
        self.assertFalse(out["publication_allowed"])


if __name__ == "__main__":
    unittest.main()
