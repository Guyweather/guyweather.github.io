"""Recheck the full meteorology pilot offline, with no model publication."""

import unittest
from pathlib import Path
import hashlib
import pandas as pd
from phase1_eto import ZIP, calculate, START
from eto_daily import daily_eto
from datetime import timedelta


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = ZIP.with_name("weather.csv.gz")
        if (
            hashlib.sha256(source.read_bytes()).hexdigest()
            != "1e23d397473bd8575a651578785335588208c904b7b34e7d3c0b76e7ababe9db"
        ):
            raise ValueError("Unexpected weather subset")
        cls.pairs = pd.read_csv(source)

    def test_reproduce(self):
        actual = calculate(self.pairs)
        expected = pd.read_csv(Path(__file__).with_name("phase1_eto.csv"))
        pd.testing.assert_frame_equal(actual, expected, atol=1e-8, rtol=0)
        self.assertEqual(len(actual), 84)
        self.assertEqual(actual.groupby(["site", "date"]).ngroups, 12)
        self.assertFalse(
            actual.publication_allowed.any() or actual.issuance_verified.any()
        )

    def test_lethem_first_day(self):
        import json, zipfile

        with zipfile.ZipFile(ZIP) as z:
            flux = json.loads(z.read("Lethem_gfs.json"))["response"]["hourly"][
                "shortwave_radiation_previous_day1"
            ]
        g = self.pairs.query("location=='Lethem' and lead==1").sort_values("time")
        hours = [START + timedelta(hours=i) for i in range(4, 29)]
        weather = dict(zip(hours[:24], g[["f0", "f2", "f3"]].values[4:28], strict=True))
        radiation = dict(zip(hours[1:], flux[5:29], strict=True))
        result = daily_eto(START.date(), weather, radiation, 3.38, 84, "GFS pilot")
        first = (
            calculate(self.pairs).query("site=='Lethem' and previous_day==1").iloc[0]
        )
        self.assertAlmostEqual(result["eto_mm_day"], first.raw_gfs_mm, places=9)

    def test_reject_corruption(self):
        for key, value in [
            ("f0", float("nan")),
            ("f2", 110),
            ("f3", -1),
            ("temperature_2m", -50),
            ("lat", 10),
            ("time", "2025-09-01T06:00"),
        ]:
            g = self.pairs.copy()
            g.loc[5, key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                calculate(g)
        with self.assertRaises(ValueError):
            calculate(self.pairs.iloc[1:])
