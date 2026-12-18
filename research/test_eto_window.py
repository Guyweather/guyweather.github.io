"""Retained-fixture checks. Synthetic soils and crop stages are never advice."""

import hashlib, json, unittest
from zipfile import ZipFile
import pandas as pd
from crop_registry import REFERENCE
from crop_water import (
    dated_threshold_schedule,
    stage_coefficient,
    total_available_water,
)
from eto_window import DATA, ROOT, SITES, read_flux, summarize, uncertainty


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.days = pd.read_csv(DATA / "eto_daily.csv.gz")

    def test_archives(self):
        for name, digest in [
            (
                "flux.zip",
                "2c360bbe49cedfd4ab4d75d42234d85f7c5b9948ac891359165f9c1b0a503dcb",
            ),
            (
                "eto_daily.csv.gz",
                "b6a8aead52f2c73f677ea7922b812709c2cb814b149fcf2c1cf6c725ed0c8f9a",
            ),
        ]:
            self.assertEqual(
                hashlib.sha256((DATA / name).read_bytes()).hexdigest(), digest
            )
        with ZipFile(DATA / "flux.zip") as z:
            for name, site in SITES.items():
                for kind in ("era5", "gfs"):
                    payload = json.loads(z.read(f"{name}_{kind}.json"))
                    read_flux(payload, site, kind, payload["response"]["elevation"])
            payload["response"]["hourly"]["time"][1] = payload["response"]["hourly"][
                "time"
            ][0]
            with self.assertRaises(ValueError):
                read_flux(payload, site, kind, payload["response"]["elevation"])

    def test_rain_contract(self):
        for value in (-1, float("nan"), float("inf"), float("-inf")):
            bad = self.days.copy()
            bad.loc[bad.index[-1], "raw_rain_mm"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "raw_rain_mm"):
                summarize(bad)
        for bad in (self.days.drop(columns="raw_rain_mm"),
                    self.days.assign(raw_rain_mm=False),
                    self.days.assign(raw_rain_mm="0"),
                    self.days.assign(raw_rain_mm=pd.Series(pd.NA, index=self.days.index, dtype="Float64"))):
            with self.assertRaisesRegex(ValueError, "raw_rain_mm"):
                uncertainty(bad, 14)
        pd.testing.assert_frame_equal(summarize(self.days.assign(raw_rain_mm=0)), summarize(self.days))

    def test_paired_days(self):
        stats = summarize(self.days)
        pd.testing.assert_frame_equal(
            stats, pd.read_csv(ROOT / "eto_window.csv"), atol=2e-8, rtol=0
        )
        self.assertEqual((stats.raw_mae > stats.candidate_mae).sum(), 41)
        self.assertEqual(self.days.groupby(["site", "day"]).ngroups, 1056)
        for bad in (
            self.days.iloc[1:],
            pd.concat([self.days.iloc[1:], self.days.iloc[1:2]]),
        ):
            with self.assertRaises(ValueError):
                summarize(bad)
        lo, hi = uncertainty(self.days, 14)
        self.assertAlmostEqual(lo, 38.84, places=2)
        self.assertAlmostEqual(hi, 54.85, places=2)

    def test_water_balance_chains(self):
        # Fixed hypothetical 176-day seasons, explicitly bounded capacity.
        count = 0
        for (_, lead), group in self.days.groupby(["site", "lead"]):
            for crop, kc in REFERENCE.items():
                for field in ("raw", "wind_fallback"):
                    taw = total_available_water(0.30, 0.12, 0.5)
                    inputs = []
                    for index, r in enumerate(group.sort_values("day").itertuples()):
                        rain = r.raw_rain_mm
                        inputs.append(
                            dict(
                                date=r.day,
                                source="retrospective fixture",
                                eto=getattr(r, field),
                                kc=stage_coefficient(index, [30, 45, 65, 36], kc),
                                rain=rain,
                                rain_low=rain,
                                rain_high=rain,
                                runoff_low=max(0, rain - 35),
                                infiltration_limit_mm=35,
                                capillary=0,
                                max_gross_mm=25,
                                taw=taw,
                                p=0.5,
                            )
                        )
                    previous = 30.0
                    results = dated_threshold_schedule(inputs, previous, 0.8, 2)
                    for x, y in zip(inputs, results, strict=True):
                        self.assertFalse(y["actionable"])
                        self.assertEqual(y["date"], x["date"])
                        self.assertAlmostEqual(y["start_depletion_mm"], previous)
                        gross = y["gross_irrigation_mm"]
                        self.assertTrue(0 <= gross <= 25)
                        self.assertAlmostEqual(y["gross_total_litres"], gross * 20000)
                        incoming = x["rain"] - x["runoff_low"] + 0.8 * gross
                        self.assertLessEqual(incoming, 35 + 1e-9)
                        self.assertAlmostEqual(
                            taw - previous + incoming,
                            taw
                            - y["depletion"]
                            + y["actual_etc"]
                            + y["deep_percolation"],
                            places=8,
                        )
                        previous = y["depletion"]
                        count += 1
        self.assertEqual(count, 59136)
