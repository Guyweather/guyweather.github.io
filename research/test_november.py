import unittest, json, hashlib
from zipfile import ZipFile
import november_check as n


class November(unittest.TestCase):
    def test_coverage(self):
        def lstm(x):
            self.assertEqual(len(x), 24)
            self.assertEqual(len({tuple(row[4:7]) for row in x}), 1)
            return 25.0

        d = n.replay({0: lstm, 2: lstm, 3: lambda x: 2.0})
        self.assertFalse(d.duplicated(["site", "lead", "time", "variable"]).any())
        self.assertEqual(
            d.groupby("model").size().to_dict(), dict(raw=7212, mlp=4800, lstm=8148)
        )
        self.assertTrue((d[d.variable == n.VARIABLES[1]].model == "raw").all())
        self.assertTrue(
            (d[d.model == "raw"].raw == d[d.model == "raw"].candidate).all()
        )
        self.assertEqual(d[d.model == "lstm"].time.min(), n.LABELS[23])
        self.assertEqual(d.iloc[0].local_hour, 20)

    def test_bad_source(self):
        with ZipFile(n.ZIP) as z:
            r = json.loads(z.read("era5.json"))
        with self.assertRaises(ValueError):
            n.batch(r, "gfs_seamless")
        for field, value in [
            ("time", n.LABELS[1]),
            ("wind_speed_10m", None),
            ("relative_humidity_2m", 101),
        ]:
            data = json.loads(r["body"])
            data[0]["hourly"][field][0] = value
            body = json.dumps(data)
            with self.assertRaises(ValueError):
                n.batch(
                    dict(
                        r, body=body, sha256=hashlib.sha256(body.encode()).hexdigest()
                    ),
                    "era5",
                )
