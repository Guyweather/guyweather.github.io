import unittest
from explicit_replay import (
    ISSUE,
    ROOT,
    HOUR,
    VARIABLES,
    records,
    explicit_inputs,
    sources,
    receipt,
    _features,
)


class Explicit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs, _ = sources(ISSUE, ROOT)
        cls.cutoff = cls.runs[ISSUE][0]

    def target(self, site="Lethem", day=2, offset=2, j=0):
        return dict(
            site=site,
            nominal_day=day,
            valid=(ISSUE + (24 * day + offset) * HOUR).isoformat(),
            model="mlp" if j == 3 else "lstm",
            variable=VARIABLES[j],
        )

    def test_reconstruction(self):
        target = self.target()
        seq = records(self.runs, target)
        allowed = {receipt(row) for row in seq}
        x = explicit_inputs(seq, target, allowed, self.cutoff)
        self.assertEqual(len(x), 24)
        self.assertTrue(all(len(v) == 11 and v[4] == 2 for v in x))
        with self.assertRaisesRegex(ValueError, "Lead outside"):
            _features(seq, self.cutoff, allowed)
        with self.assertRaises(ValueError):
            explicit_inputs(seq, target, set(), self.cutoff)
        with self.assertRaises(ValueError):
            explicit_inputs(seq[1:], target, allowed, self.cutoff)
        for change in [
            dict(issued=seq[0]["issued"] - 6 * HOUR),
            dict(available=seq[0]["valid"]),
            dict(location="Annai"),
            dict(valid=seq[1]["valid"]),
            dict(previous_day=1),
        ]:
            changed = [dict(seq[0], **change), *seq[1:]]
            with self.assertRaises(ValueError):
                explicit_inputs(
                    changed, target, {receipt(r) for r in changed}, self.cutoff
                )

    def test_scope(self):
        for target in [
            self.target(j=1),
            self.target(day=5),
            self.target(day=8, j=3),
            self.target(day=7, j=3, offset=1),
            self.target(site="Karasabai", day=5, j=3, offset=0),
        ]:
            with self.assertRaises(ValueError):
                rows = records(self.runs, target)
                explicit_inputs(
                    rows, target, {receipt(row) for row in rows}, self.cutoff
                )
        target = self.target(day=7, j=3, offset=0)
        seq = records(self.runs, target)
        allowed = {receipt(seq[0])}
        self.assertEqual(
            explicit_inputs(seq, target, allowed, self.cutoff),
            _features(seq, self.cutoff, allowed),
        )
