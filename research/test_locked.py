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
