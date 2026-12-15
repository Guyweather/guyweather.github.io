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
                self.assertEqual(
                    m.run(example(mode, site)),
                    dict(
                        site=site,
                        mode=mode,
                        days=6,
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
