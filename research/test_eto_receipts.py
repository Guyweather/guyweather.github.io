import io
import unittest
from unittest.mock import patch
import eto_receipts as audit


class ReceiptReplay(unittest.TestCase):
    def test_common_grid(self):
        rows = list(audit.replay())
        targets = {(r["site"], r["guyana_date"]) for r in rows}
        self.assertEqual(targets, {(s, f"2026-12-{d}") for s in audit.NAMES for d in (18,19,20)})
        self.assertEqual(len(rows), 108)
        self.assertEqual(len({(r["issue_utc"], r["site"], r["guyana_date"]) for r in rows}), 108)
        self.assertFalse(any(r["publication_allowed"] for r in rows))
        buf = io.StringIO()
        audit.report(buf)
        self.assertEqual(buf.getvalue(), (audit.ROOT / "eto_receipts.csv").read_text())
        print("ET0 common panel passed across 6 receipts, 6 sites, 18 distinct site-days, 108 cycle rows")

    def test_reversed_or_corrupt(self):
        bad = dict(audit.PINS)
        first = next(iter(bad))
        bad[first] = [bad[first][0], '0'*64]
        for pins in (bad, dict(reversed(audit.PINS.items()))):
            with patch.object(audit, "PINS", pins), self.assertRaises(ValueError):
                list(audit.replay())
