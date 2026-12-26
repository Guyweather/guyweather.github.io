import unittest
import local_field as m


def example(mode="accurate", name="Lethem"):
    field = dict(
        location=name,
        area_ha=2,
        mode=mode,
        planting_date="2026-12-01",
        crop_id="cassava_first_year",
        efficiency_fraction=0.8,
    )
    if mode != "baseline":
        field.update(
            field_capacity=0.3,
            wilting_point=0.1,
            current_moisture=0.2,
            conductivity_mm_h=5,
            infiltration_mm_h=4,
            soil_depth_m=1,
            slope_percent=0,
            texture="loam",
            groundwater_relevant=False,
        )
    if mode == "enhanced":
        field.update(bulk_density_g_cm3=1.3, porosity=0.5, organic_matter_fraction=0.02)
    return dict(
        field=field,
        durations=[20, 30, 40, 30],
        depth=0.5,
        depletion=0.5,
        capacity=30,
        infiltration=35,
        runoff=0.1,
        capillary=0,
    )


class Local(unittest.TestCase):
    def test_all_sites(self):
        for site in m.NAMES:
            for mode in ("baseline", "accurate", "enhanced"):
                report = m.run(example(mode, site))
                rows = report.pop("daily")
                self.assertEqual(len(rows), 7)
                for i, row in enumerate(rows):
                    self.assertEqual(row["date"], f"2026-12-{16+i}")
                    self.assertAlmostEqual(
                        row["crop_et_mm"], row["kc"] * row["eto_mm_day"]
                    )
                    self.assertEqual("rain_infiltrated_mm" in row, mode != "baseline")
                    self.assertFalse(any("irrigation" in key for key in row))
                self.assertEqual(
                    report,
                    dict(
                        site=site,
                        mode=mode,
                        days=7,
                        balance_checked=mode != "baseline",
                        actionable=False,
                        publication_allowed=False,
                    ),
                )

    def test_reject(self):
        for changes in [
            dict(durations=[1, 2, 3, 4]),
            dict(capillary=1),
            dict(infiltration=97),
            dict(depth=2),
            dict(runoff=1.1),
            dict(capacity=float("inf")),
        ]:
            with self.assertRaises(ValueError):
                m.run(dict(example(), **changes))

    def test_hourly_to_field(self):
        from eto import eto

        snapshot = m.archive()
        for site, cycle in snapshot.sites.items():
            case = example("enhanced", site)
            case.update(infiltration=0.01, runoff=0.25)
            rows = m.run(case, snapshot)["daily"]
            for start, row in zip(m.planning_dates(snapshot), rows, strict=True):
                # Points at 00..23 local, accumulated intervals ending 01..24.
                points = [cycle["weather"][start + i * m.HOUR] for i in range(24)]
                t, rh, wind = zip(*points)
                ends = [start + i * m.HOUR for i in range(1, 25)]
                rain = sum(cycle["raw_rain"][end] for end in ends)
                solar = sum(cycle["radiation"][end] for end in ends) * 3600 / 1e6
                reference = eto(
                    min(t),
                    max(t),
                    min(rh),
                    max(rh),
                    sum(wind) / 24,
                    cycle["latitude"],
                    cycle["elevation"],
                    start.timetuple().tm_yday,
                    solar,
                )["eto_mm_day"]
                self.assertAlmostEqual(row["raw_rain_mm"], rain)
                self.assertAlmostEqual(
                    row["rain_infiltrated_mm"], min(0.01, 0.75 * rain)
                )
                self.assertAlmostEqual(row["eto_mm_day"], reference)
                # Age 21 is one day into a 30-day development stage.
                self.assertAlmostEqual(row["crop_et_mm"], reference * (0.30 + (0.50 / 30 if start.day == 22 else 0)))


class PrivateSchedule(unittest.TestCase):
    def test_default_hides_amounts(self):
        for mode in ("baseline", "accurate", "enhanced"):
            payload = dict(example(mode), audit=True)
            for row in m.run(payload)["daily"]:
                self.assertNotIn("audit", row)

    def test_full_soil(self):
        for mode in ("accurate", "enhanced"):
            payload = example(mode)
            payload["field"]["current_moisture"] = payload["field"]["field_capacity"]
            report = m.run(payload, audit=True)
            for row in report["daily"]:
                for item in row["audit"]:
                    self.assertEqual(item["litres"], 0)
                    self.assertEqual(item["reason"], "no irrigation needed")


class SeventhDay(unittest.TestCase):
    def test_no_truncated_schedule(self):
        for stream, offset in (("weather",23), ("radiation",24), ("raw_rain",24)):
            snap = m.archive()
            end = snap.start + (6 * 24 + offset) * m.HOUR
            del snap.sites["Lethem"][stream][end]
            for mode in ("baseline", "accurate", "enhanced"):
                with self.subTest(stream=stream, mode=mode):
                    with self.assertRaises((ValueError,KeyError)):
                        m.run(example(mode), snap, audit=True)
