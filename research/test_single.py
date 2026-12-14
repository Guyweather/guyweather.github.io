import json, unittest
from zipfile import ZipFile
from single_audit import (
    BUNDLE,
    HISTORY,
    read_runs,
    validate,
    HOUR,
    PROSPECTIVE,
    NAMES,
    VARIABLES,
)
from prospective_check import build, seal, score, AS_OF
from score_cohort import references, START, UNITS, SITES
from unittest.mock import patch


class Runs(unittest.TestCase):
    def test_sources(self):
        self.assertEqual(len(read_runs(HISTORY)), 8)
        with ZipFile(BUNDLE) as z:
            entry = json.loads(z.read("20260701T00Z.json"))
        for change in [
            dict(body="{}"),
            dict(received="2025-01-01T00:00Z"),
            dict(url="wrong"),
        ]:
            with self.assertRaises(ValueError):
                validate(dict(entry, **change), HISTORY[0])

    def test_fallback_and_receipt(self):
        runs = read_runs(PROSPECTIVE)
        model = {j: lambda x: 20.0 for j in (0, 2, 3)}
        rows = build(runs, model)
        self.assertEqual(seal(rows)["counts"], {"lstm": 216, "mlp": 144, "raw": 216})
        for r in rows:
            self.assertGreater(r["valid"], AS_OF.isoformat())
            if r["variable"] == "precipitation" or (
                r["nominal_day"] == 1 and r["variable"] in (VARIABLES[0], VARIABLES[2])
            ):
                self.assertEqual(r["value"], r["raw"])
        ref = {(r["site"], r["valid"], r["variable"]): r["raw"] for r in rows}
        with patch("prospective_check.LOCK") as lock:
            lock.read_text.return_value = json.dumps(seal(rows))
            result = score(rows, ref)
            self.assertEqual(len(result), 16)
            self.assertTrue((result.raw_mae == 0).all())
            rows[1]["value"] += 1.0
            with self.assertRaises(ValueError):
                score(rows, ref)
        runs[PROSPECTIVE[-1]] = (AS_OF + HOUR, runs[PROSPECTIVE[-1]][1])
        with self.assertRaises(ValueError):
            build(runs, model)

    def test_reference_rejection(self):
        batch = [
            dict(
                location_id=i,
                latitude=SITES[name]["lat"],
                longitude=SITES[name]["lon"],
                utc_offset_seconds=0,
                timezone="GMT",
                hourly_units={"time": "iso8601", **UNITS},
                hourly=dict(
                    time=[
                        (START + i * HOUR).strftime("%Y-%m-%dT%H:%M") for i in range(96)
                    ],
                    **{v: [1] * 96 for v in VARIABLES}
                ),
            )
            for i, name in enumerate(NAMES)
        ]
        self.assertEqual(len(references(batch)), 6 * 96 * 4)
        batch[0]["hourly"]["temperature_2m"][15] = None
        with self.assertRaises(ValueError):
            references(batch)
