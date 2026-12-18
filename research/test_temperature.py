import unittest, tempfile, json
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import temperature_check as t
import temperature_shadow as s


class Temperature(unittest.TestCase):
    def test_cutoff_and_direction(self):
        anchor = pd.Timestamp("2026-12-01")
        history = pd.MultiIndex.from_product(
            [t.NAMES, range(1, 8), pd.date_range("2026-11-01", periods=337, freq="h")],
            names=t.KEYS + ["time"],
        ).to_frame(index=False)
        history["a0"] = 24.0
        history["f0"] = 27.0
        history[t.VARIABLES[0]] = 25.0
        history.loc[history.time >= pd.Timestamp("2026-11-15"), "a0"] = 42.0
        offsets = t.calibration(history, anchor)
        self.assertTrue(offsets.eq(-1).all())
        x = t.evaluate(history.head(1), offsets).iloc[0]
        self.assertEqual((x.adjusted, x.equal, x.raw, x.lstm), (0, 0.5, 2, -1))
        with self.assertRaises(ValueError):
            t.calibration(history.iloc[1:], anchor)
        with self.assertRaises(ValueError):
            t.calibration(pd.concat([history, history.head(1)]), anchor)
        with self.assertRaises(ValueError):
            t.evaluate(history.head(1), offsets.iloc[1:])

    def test_history(self):
        def predict(xs):
            self.assertEqual(len(xs), 24)
            self.assertEqual(len({tuple(row[4:7]) for row in xs}), 1)
            return 26.0

        panel = t.recent(predict)
        self.assertEqual(len(t.window(panel, pd.Timestamp("2026-12-01"), 168)), 7056)
        self.assertEqual(len(panel), 42 * 265)

    def test_frozen_comparison(self):
        rows = [
            dict(
                variable=t.VARIABLES[0],
                site=site,
                nominal_day=d,
                valid=(s.START + ((d - 1) * 24 + h) * s.HOUR).isoformat(),
                raw=24.0,
                value=24.0,
                model="raw" if d == 1 else "lstm",
            )
            for site in t.NAMES
            for d in range(1, 5)
            for h in range(12, 18)
        ]
        with patch.object(s, "LOCK") as original, patch.object(
            s, "SHADOW"
        ) as lock, patch.object(
            s, "datetime", wraps=s.datetime
        ) as clock, tempfile.TemporaryDirectory() as tmp:
            original.read_text.return_value = json.dumps(s.seal(rows))
            shadow = s.adjusted(rows)
            self.assertEqual(sum(r["value"] != r["adjusted"] for r in shadow), 108)
            self.assertTrue(
                all(r["adjusted"] == r["raw"] for r in shadow if r["nominal_day"] == 1)
            )
            lock.read_text.return_value = json.dumps(s.digest(shadow))
            clock.now.return_value = s.START
            with self.assertRaisesRegex(ValueError, "Window"):
                s.score(shadow, Path(tmp))
            clock.now.return_value = s.START + 97 * s.HOUR
            folder = Path(tmp)
            (folder / "source.txt").write_text(
                s.URL + "\n" + clock.now.return_value.isoformat()
            )
            (folder / "era5.json").write_text("[]")
            with patch.object(
                s,
                "references",
                return_value={
                    (r["site"], r["valid"], r["variable"]): 25.0 for r in rows
                },
            ):
                table = s.score(shadow, folder)
                self.assertEqual(table.loc[(1, "adjusted"), "mae"], 1.0)
                self.assertEqual(table.loc[(4, "raw"), "bias"], -1.0)
            shadow[1]["adjusted"] += 1
            with self.assertRaisesRegex(ValueError, "mismatch"):
                s.score(shadow, folder)
            rows[0]["value"] += 1
            with self.assertRaisesRegex(ValueError, "changed"):
                s.adjusted(rows)
