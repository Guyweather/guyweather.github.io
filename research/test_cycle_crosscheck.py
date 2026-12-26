import unittest
from pathlib import Path
import pandas as pd
from cycle_crosscheck import sources, points, crosscheck, SITES


class CycleTests(unittest.TestCase):
    def test_native(self):
        data = sources()
        for change in [
            {"valid": data[0]["issue"]},
            {"units": "C"},
            {"grid_lat": 42},
            {"source": "invalid"},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                points([dict(data[0], **change)] + data[1:])
        for bad in [data[1:], data + [data[0]]]:
            with self.assertRaises(ValueError):
                points(bad)

    def test_recompute(self):
        original = pd.read_csv(Path(__file__).with_name("cycle_crosscheck.csv"))
        rows = pd.DataFrame(
            [
                dict(
                    location=r.site,
                    time=r.valid_utc,
                    lead=r.nominal_day,
                    lat=SITES[r.site]["lat"],
                    lon=SITES[r.site]["lon"],
                    f0=r.training_temperature_c,
                    f2=r.training_humidity_pct,
                    f3=r.training_wind_kmh,
                )
                for r in original.itertuples()
            ]
        )
        native = points(sources())
        observed = crosscheck(native, rows)
        pd.testing.assert_frame_equal(original, observed, rtol=0, atol=1e-9)
        self.assertEqual(observed.groupby("native_issue").size().tolist(), [42] * 3)
        self.assertFalse(observed.issuance_verified.any())
        self.assertFalse(observed.filter(like="within_half_step").all(axis=1).any())
        with self.assertRaises(ValueError):
            crosscheck(native, pd.concat([rows, rows.iloc[:1]]))

    def test_even_exact_matches_do_not_prove_issue(self):
        key = ("Lethem", "2026-01-02T00:00", 1)
        native = points(sources())[key]
        native.update(
            {
                ":TMP:2 m above ground:": 300.15,
                ":RH:2 m above ground:": 80,
                ":UGRD:10 m above ground:": 3,
                ":VGRD:10 m above ground:": 4,
            }
        )
        frame = pd.DataFrame(
            [
                dict(
                    location=key[0],
                    time=key[1],
                    lead=1,
                    lat=3.38,
                    lon=-59.8,
                    f0=27,
                    f2=80,
                    f3=18,
                )
            ]
        )
        result = crosscheck({key: native}, frame)
        self.assertTrue(result.filter(like="within_half_step").all(axis=None))
        self.assertFalse(result.issuance_verified.any())
