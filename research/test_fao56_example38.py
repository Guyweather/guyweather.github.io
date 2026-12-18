"""Separate regression agreement from published discrepancies."""

import io
from pathlib import Path
import unittest
from fao56_example38 import PRINTED, replay, report


class Reference(unittest.TestCase):
    def test_printed_precision(self):
        rows = list(replay())
        self.assertEqual(len(rows), 12)
        self.assertEqual(
            [(r["day"], r["net"]) for r in rows if r["net"]], [(1, 40), (12, 28)]
        )
        for key, places in dict(kc=2, ke=2, etc=1, start=0, end=0, dp=0).items():
            missed = [
                r["day"]
                for r, expected in zip(rows, PRINTED[key], strict=True)
                if round(r[key], places) != expected
            ]
            self.assertEqual(missed, [1] if key == "dp" else [], key)
        self.assertAlmostEqual(rows[0]["dp"], 11.14587178, places=5)
        self.assertEqual(rows[0]["printed_dp"], 12)
        print(
            "FAO-56 printed agreement: 12/12 Kc, Ke, ETc and start/end depletion. Drainage 11/12, day 1 unresolved."
        )

    def test_separate_water_balances(self):
        rows = list(replay())
        for i, r in enumerate(rows):
            self.assertEqual(r["ks"], 1.0)
            self.assertAlmostEqual(r["taw"], 39 + i * 7.8 / 11)
            self.assertAlmostEqual(r["raw"], r["taw"] * 0.6)
            for prefix in ("", "immediate_"):
                self.assertAlmostEqual(
                    r[prefix + "prior"] + r[prefix + "etc"] + r[prefix + "dp"],
                    r[prefix + "end"] + r["net"] + r["rain"],
                )
                if i:
                    self.assertAlmostEqual(
                        r[prefix + "prior"], rows[i - 1][prefix + "end"]
                    )
        self.assertAlmostEqual(rows[0]["immediate_dp"], 16.6)
        self.assertAlmostEqual(rows[0]["immediate_end"], rows[0]["etc"])
        self.assertAlmostEqual(rows[0]["end"], 0.0)
        self.assertAlmostEqual(rows[0]["surface_dp"], 32.0)
        self.assertAlmostEqual(rows[5]["rain"], 6.0)
        self.assertAlmostEqual(rows[-1]["end"], 7.9299, places=4)

    def test_retained_comparison(self):
        buf = io.StringIO()
        report(buf)
        self.assertEqual(
            buf.getvalue(), Path(__file__).with_name("fao56_example38.csv").read_text()
        )

    def test_stress_on_basal_only(self):
        from crop_water import dual_root_zone_day

        data = dict(
            eto=5,
            kcb=1.0,
            ke=0.2,
            taw=100,
            p=0.5,
            depletion=75,
            rain_net=0,
            irrigation_net=0,
        )
        r = dual_root_zone_day(**data)
        self.assertAlmostEqual(r["ks"], 0.5)
        self.assertAlmostEqual(r["etc"], 3.5)
        self.assertFalse(r["publication_allowed"] or r["actionable"])
        for patch in (
            dict(depletion=100),
            dict(p=1),
            dict(ke=-0.5),
            dict(eto=float("nan")),
            dict(irrigation_net=True),
        ):
            with self.assertRaises(ValueError):
                dual_root_zone_day(**dict(data, **patch))
