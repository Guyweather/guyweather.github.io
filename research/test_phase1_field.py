import unittest, json, sys
from pathlib import Path
import test_gfs_field_input as fixture
from phase1_field import run


def example():
    data = fixture.PointTests()
    data.setUp()
    days = [
        dict(
            date=d["date"],
            root_depth_m=0.5,
            rain_low=0,
            rain_high=5,
            max_gross_mm=40,
            runoff_low=0,
            capillary=0,
            infiltration_limit_mm=35,
        )
        for d in data.days
    ]
    return json.loads(
        json.dumps(
            dict(
                location="Lethem",
                crop_id="cassava_first_year",
                as_of=data.now,
                durations=[20, 30, 40, 30],
                p=0.5,
                records=data.rows,
                days=days,
            ),
            default=lambda x: x.isoformat(),
        )
    )


class ExportTest(unittest.TestCase):
    def test_missing_or_conflicting(self):
        field = dict(
            location="Lethem",
            mode="accurate",
            crop_id="cassava_first_year",
            planting_date="2026-12-01",
            area_ha=2,
            efficiency_fraction=0.8,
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
        payload = dict(version=1, field=field)
        self.assertFalse(
            run(payload, example())["days"][0]["diagnostic_balance"]["actionable"]
        )
        for key in [
            "infiltration_mm_h",
            "conductivity_mm_h",
            "texture",
            "groundwater_relevant",
        ]:
            with self.assertRaises(ValueError):
                run(
                    dict(version=1, field={k: v for k, v in field.items() if k != key}),
                    example(),
                )
        for changes in [
            dict(capillary=1),
            dict(infiltration_limit_mm=97),
            dict(infiltration_limit_mm=None),
        ]:
            scenario = example()
            scenario["days"][0].update(changes)
            with self.assertRaises(ValueError):
                run(payload, scenario)


if __name__ == "__main__":
    for mode in ["baseline", "accurate", "enhanced"]:
        export = json.loads((Path(sys.argv[1]) / (mode + ".json")).read_text())
        report = run(export, example())
        assert not report["publication_allowed"] and not report["actionable"]
        assert len(report["days"]) == 2
        for day in report["days"]:
            assert day["mode"] == mode and not day["publication_allowed"]
            assert day["crop_et_mm"] > 0 and day["eto_mm_day"] > 0
            assert ("diagnostic_balance" in day) == (mode != "baseline")
            if mode != "baseline":
                assert not day["diagnostic_balance"]["actionable"]
        print(mode, "passed")
