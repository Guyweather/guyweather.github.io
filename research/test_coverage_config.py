"""A new forecast point must never inherit a pilot site's privileges."""
import unittest
from build_preview import render
from coverage_config import BASE, coverage, load_coverage
from ai_promotion import LOCATIONS


class Coverage(unittest.TestCase):
    def setUp(self):
        self.places, self.pilot = load_coverage()
        self.points = {n: [p["lat"], p["lon"]] for n, p in self.pilot.items()}
        self.extra = dict(self.pilot["Lethem"], name="Fixture only", lat=3.381)

    def test_same_region_is_weather_only(self):
        expanded = self.places + [self.extra]
        self.assertEqual(coverage(expanded, self.points), self.pilot)
        self.assertEqual(set(self.pilot), LOCATIONS)
        self.assertNotIn(self.extra["name"], LOCATIONS)

    def test_no_identity_drift(self):
        for patch in (dict(name="leTHem"), dict(lon=-59.8, lat=3.38),
                      dict(lat=float("nan")), dict(lat=True), dict(lon=181),
                      dict(approved=True), dict(name="  ")):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                coverage(self.places + [dict(self.extra, **patch)], self.points)
        other = [p for p in self.places if p["name"] != "Lethem"]
        for tail in ([], [dict(self.extra, name="Lethem")]):
            with self.assertRaises(ValueError):
                coverage(other + tail, self.points)

    def test_bundles_current(self):
        preview = (BASE.parent / "preview.html").read_text()
        expected = render(preview, self.places, self.pilot)
        self.assertEqual(expected, (preview, (BASE / "pilot_sites.mjs").read_text(),
                                    (BASE.parent / "Guyana-Weather-Preview.html").read_text()))
        extra = dict(self.extra, name="</script><script>test")
        html, config, bundle = render(preview, self.places + [extra], self.pilot)
        self.assertEqual(config, expected[1])
        self.assertNotIn(extra["name"], bundle)
        self.assertIn(r"\u003c/script>", html)

    def test_unlisted_field_rejected(self):
        from local_field import run
        from test_local_field import example
        with self.assertRaises(ValueError):
            run(example(name=self.extra["name"]))
