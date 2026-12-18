from unittest import TestCase
from unittest.mock import patch, Mock
import json, tempfile
from pathlib import Path
from datetime import datetime
import pandas as pd
import late_wind as w
from late_audit import extra_runs


class Wind(TestCase):
    def setUp(self):
        self.run = w.read_runs([w.ORIGIN])[w.ORIGIN]
        self.rows = w.build(self.run, lambda _: 2.0)
        self.batch = [
            dict(
                location_id=i,
                latitude=w.SITES[n]["lat"],
                longitude=w.SITES[n]["lon"],
                utc_offset_seconds=0,
                timezone="GMT",
                hourly_units={"time": "iso8601", w.WIND: "km/h"},
                hourly={
                    "time": [
                        (w.START + h * w.HOUR).strftime("%Y-%m-%dT%H:%M")
                        for h in range(72)
                    ],
                    w.WIND: [1.0] * 72,
                },
            )
            for i, n in enumerate(w.NAMES)
        ]

    def test_scope(self):
        self.assertEqual(len(extra_runs()), 8)
        model = Mock(return_value=2.0)
        rows = w.build(self.run, model)
        self.assertEqual(model.call_count, 32)
        self.assertEqual(len({(r["valid"], r["site"]) for r in rows}), 36)
        for r in rows:
            self.assertIn(datetime.fromisoformat(r["valid"]).hour, (12, 15))
            fallback = r["site"] == "Karasabai" and r["nominal_day"] < 7
            self.assertEqual(r["model"] == "raw", fallback)
            self.assertEqual(r["value"], r["raw"] if fallback else 2.0)
        with self.assertRaises(ValueError):
            w.build((w.AS_OF + w.HOUR, self.run[1]), model)

    def test_reject(self):
        x = self.batch[0]
        x["hourly_units"][w.WIND] = "m/s"
        with self.assertRaises(ValueError):
            w.references(self.batch)
        x["hourly_units"][w.WIND] = "km/h"
        x["hourly"][w.WIND][12] = None
        with self.assertRaises(ValueError):
            w.references(self.batch)
        with patch.object(w, "LOCK") as lock, patch.object(
            w, "urlopen"
        ) as fetch, patch.object(w, "datetime") as clock:
            lock.read_text.return_value = json.dumps(w.seal(self.rows))
            clock.now.return_value = w.START
            with self.assertRaisesRegex(ValueError, "Window"):
                w.score(self.rows, "unused")
            self.rows[0]["value"] += 1
            with self.assertRaisesRegex(ValueError, "lock"):
                w.score(self.rows, "unused")
            fetch.assert_not_called()

    def test_paired_report(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            w, "LOCK"
        ) as lock, patch.object(w, "urlopen") as fetch, patch.object(
            w, "datetime"
        ) as clock:
            lock.read_text.return_value = json.dumps(w.seal(self.rows))
            clock.now.return_value = w.START + 72 * w.HOUR
            response = fetch.return_value.__enter__.return_value
            response.status, response.url = 200, w.URL
            response.read.return_value = json.dumps(self.batch).encode()
            output = Path(tmp) / "report"
            w.score(self.rows, output)
            table = pd.read_csv(output / "diagnostic.csv")
            self.assertEqual(table.n.sum(), 36)
            self.assertTrue((table[table.model == "mlp"].mae == 1).all())
            raw = table[table.model == "raw"]
            self.assertTrue((raw.mae == raw.raw_mae).all())
