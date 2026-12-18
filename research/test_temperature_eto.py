import unittest, json, hashlib
from zipfile import ZipFile
import pandas as pd
import temperature_eto as t


class Impact(unittest.TestCase):
    def test_isolation(self):
        models = {0: lambda x: 25.0, 2: lambda x: 60.0, 3: lambda x: 10.0}
        index = pd.MultiIndex.from_product([t.NAMES, range(1, 8)])
        zero = pd.Series(0.0, index=index)
        frame = t.recent(models, zero)
        self.assertTrue(frame.original.equals(frame.adjusted))
        self.assertEqual(len(t.evaluate(frame, 6)), 126)
        self.assertEqual(set(frame.day), {f"2026-12-0{i}" for i in range(1, 7)})
        changed = t.recent(models, zero - 1.0)
        self.assertTrue(
            frame[["raw", "original", "reference"]].equals(
                changed[["raw", "original", "reference"]]
            )
        )
        self.assertFalse(changed.original.equals(changed.adjusted))
        with self.assertRaises(ValueError):
            t.evaluate(frame.iloc[1:], 6)
        bad = frame.copy()
        bad.loc[0, "reference"] += 0.1
        with self.assertRaises(ValueError):
            t.evaluate(bad, 6)

    def test_radiation(self):
        with ZipFile(t.FLUX) as z, ZipFile(t.ZIP) as w:
            record = json.loads(z.read("era5.json"))
            url = json.loads(w.read("era5.json"))["url"]
        era, _ = t.december()
        for key, value in (
            ("time", "2025-01-01T00:00"),
            (t.SOLAR, None),
            (t.SOLAR, -1),
        ):
            data = json.loads(record["body"])
            data[0]["hourly"][key][12] = value
            body = json.dumps(data)
            with self.assertRaises(ValueError):
                t.radiation(
                    dict(
                        record,
                        body=body,
                        sha256=hashlib.sha256(body.encode()).hexdigest(),
                    ),
                    url,
                    era,
                    [t.SOLAR],
                )
