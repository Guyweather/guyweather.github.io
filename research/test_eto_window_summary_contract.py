"""Summary-table regression only; this does not replace raw archive replay.

Run from repository root:
    python -m unittest research.test_eto_window_summary_contract -v
"""
import csv
import unittest
from pathlib import Path

TABLE = Path(__file__).with_name("eto_window.csv")
EXPECTED_SITES = {
    "Aishalton", "Annai", "Karasabai", "Lethem", "Rupunau", "Surama"
}


class EToWindowSummaryContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TABLE.open(newline="", encoding="utf-8") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_complete_six_by_seven_summary_grid(self):
        self.assertEqual(len(self.rows), 42)
        self.assertEqual({r["site"] for r in self.rows}, EXPECTED_SITES)
        self.assertEqual({int(r["lead"]) for r in self.rows}, set(range(1, 8)))
        keys = [(r["site"], int(r["lead"])) for r in self.rows]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertTrue(all(int(r["days"]) == 176 for r in self.rows))
        # 6 sites × 176 common dates = 1,056 expected site-days.
        # The summary CSV cannot independently prove date uniqueness.
        self.assertEqual(len(EXPECTED_SITES) * 176, 1056)

    def test_publication_is_disabled(self):
        self.assertTrue(all(r["publication_allowed"].lower() == "false"
                            for r in self.rows))

    def test_mae_summary_and_known_exception(self):
        improved = [
            r for r in self.rows
            if float(r["raw_mae"]) > float(r["candidate_mae"])
        ]
        self.assertEqual(len(improved), 41)
        exceptions = [
            (r["site"], int(r["lead"])) for r in self.rows
            if float(r["raw_mae"]) <= float(r["candidate_mae"])
        ]
        self.assertEqual(exceptions, [("Surama", 1)])


if __name__ == "__main__":
    unittest.main()
