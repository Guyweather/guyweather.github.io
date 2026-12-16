import unittest
from audit_locked import compare


class LockedTests(unittest.TestCase):
    def test_only_single_lstm_rounding_unit(self):
        row = dict(model="lstm", value=4.0, adjusted=5.0, raw=6.0)
        self.assertEqual(compare([row], [row]), (0, 0))
        self.assertEqual(compare([row], [dict(row, value=4.0001)])[0], 1)
        for patch in (dict(raw=6.0001), dict(model="raw"), dict(value=4.0002),
                      dict(adjusted=float("nan")), dict(extra=True)):
            with self.assertRaises(ValueError):
                compare([row], [dict(row, **patch)])
        for family in ("mlp", "raw"):
            other = dict(row, model=family)
            with self.assertRaises(ValueError):
                compare([other], [dict(other, value=4.0001)])
        with self.assertRaises(ValueError):
            compare([row], [])

    def test_one_decimal_unit_still_blocks_replay(self):
        import audit_locked as audit
        from unittest.mock import patch
        import json

        name = "20261214T18Z"
        rows = json.loads((audit.ROOT / "locked" / (name + ".json")).read_bytes())
        row = next(r for r in rows if r["site"] == "Surama"
                   and r["variable"] == "relative_humidity_2m"
                   and r["valid"] == "2026-12-16T20:00:00+00:00")
        self.assertEqual(row["value"], 64.15)
        row["value"] = 64.1501
        with patch.object(audit, "load_models", return_value={}), \
             patch.object(audit, "predictions", return_value=rows), \
             patch("builtins.print") as logged, \
             self.assertRaisesRegex(ValueError, "not byte exact"):
            audit.audit(None)
        self.assertIn("Replay divergence", str(logged.call_args_list))
