import json, unittest
from unittest.mock import patch
import pandas as pd
import timing_review as t
import humidity_check as h
import temperature_shadow as s


def panel(start, hours):
    d = pd.MultiIndex.from_product(
        [sorted(t.SITES), range(1, 8), pd.date_range(start, periods=hours, freq="h")],
        names=t.KEYS,
    ).to_frame(index=False)
    for v in [*t.VARIABLES, "f0", "f1", "f2", "f3", "a0", "a2", "a3"]:
        d[v] = 20.0
    d["a2"] = 26.0
    d["a3"] = 21.0
    return d


class Review(unittest.TestCase):
    def test_boundary(self):
        d = panel(t.BOUNDARY, 4272)
        for gap, n in [(0, 174426), (7, 167370), (14, 160314)]:
            x = t.screened(d, gap)
            self.assertEqual(len(x), n)
            for lead, group in x.groupby("lead"):
                self.assertEqual(
                    group.time.min(), t.BOUNDARY + ((gap + lead) * 24 + 23) * t.HOUR
                )
            self.assertTrue(t.comparison(x, 1).equals(x.f1))
            self.assertEqual(
                (t.comparison(x, 3) == 20).sum(),
                len(x[(x.location == "Karasabai") & x.lead.isin([5, 6])]),
            )
        with self.assertRaises(ValueError):
            t.screened(d.iloc[1:], 0)
        with self.assertRaises(ValueError):
            t.screened(d, 1)

    def test_offsets(self):
        d = panel("2026-11-01", 337)
        d.loc[d.time >= pd.Timestamp("2026-11-15"), "a2"] = 99
        bias = h.offsets(d, h.ANCHOR)
        self.assertTrue(bias.eq(6).all())
        with self.assertRaisesRegex(ValueError, "humidity calibration"):
            h.recent({}, None, bias.iloc[1:])
        bias.iloc[0] = float("nan")
        with self.assertRaisesRegex(ValueError, "humidity calibration"):
            h.recent({}, None, bias)
        d.loc[0, "a2"] = 101
        with self.assertRaises(ValueError):
            h.offsets(d, h.ANCHOR)
        with self.assertRaises(ValueError):
            h.offsets(d.iloc[1:], h.ANCHOR)

    def test_shadow(self):
        rows = [
            dict(
                site=site,
                nominal_day=lead,
                valid=(s.START + ((lead - 1) * 24 + hour) * s.HOUR).isoformat(),
                variable=t.VARIABLES[2],
                value=1.0,
                raw=1.0,
                model="raw" if lead == 1 else "lstm",
            )
            for site in s.NAMES
            for lead in range(1, 5)
            for hour in range(12, 18)
        ]
        with patch.object(s, "LOCK") as lock:
            lock.read_text.return_value = json.dumps(s.seal(rows))
            result = s.adjusted(rows, humidity=True)
            self.assertEqual(len(result), 144)
            self.assertTrue(all(0 <= r["adjusted"] <= 100 for r in result))
            self.assertTrue(
                all(r["adjusted"] == 1 for r in result if r["nominal_day"] == 1)
            )
            self.assertEqual(s.digest(result, humidity=True)["adjusted"], 108)
            with self.assertRaisesRegex(ValueError, "mismatch"):
                s.score(result, None, humidity=True)
            rows[0]["value"] = 2.0
            with self.assertRaises(ValueError):
                s.adjusted(rows, humidity=True)
