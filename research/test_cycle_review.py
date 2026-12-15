import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import cycle_review as c
from single_audit import HERE, ORIGIN, HOUR, VARIABLES, NAMES

ROOT = HERE / "validation_retained/20261215"
ISSUE = ORIGIN + 6 * HOUR
MODELS = {j: lambda xs: 20.0 for j in (0, 2, 3)}


class Cycle(unittest.TestCase):
    def setUp(self):
        self.runs, self.evidence = c.sources(ISSUE, ROOT)
        self.rows = c.predictions(ISSUE, self.runs, MODELS)

    def test_scope(self):
        meta = c.manifest(ISSUE, self.evidence, self.rows)
        self.assertEqual(meta["counts"], dict(raw=172, mlp=176, lstm=264))
        self.assertFalse(meta["publication_allowed"])
        self.assertEqual(len(self.evidence), 5)
        for row in self.rows:
            lead = row["nominal_day"]
            hour = c.datetime.fromisoformat(row["valid"]).hour
            self.assertIn(hour, (18, 21) if lead > 4 else range(18, 24))
            if lead > 4:
                self.assertEqual(row["variable"], VARIABLES[3])
            if row["variable"] == VARIABLES[1] or (
                row["site"] == "Karasabai" and lead in (5, 6)
            ):
                self.assertEqual(row["model"], "raw")
            if row["model"] == "raw":
                self.assertEqual(row["adjusted"], row["raw"])
            if lead == 1 and row["variable"] in (VARIABLES[0], VARIABLES[2]):
                self.assertEqual(row["model"], "raw" if hour < 20 else "lstm")

    def test_stale_or_missing(self):
        with tempfile.TemporaryDirectory() as missing, self.assertRaises(
            FileNotFoundError
        ):
            c.sources(ISSUE + 6 * HOUR, Path(missing))
        with self.assertRaises(ValueError):
            c.sources(ISSUE + HOUR, ROOT)
        received, group = self.runs[ISSUE]
        self.runs[ISSUE] = (ISSUE + 24 * HOUR, group)
        with self.assertRaises(ValueError):
            c.predictions(ISSUE, self.runs, MODELS)
        self.runs[ISSUE] = (received, group)
        group[NAMES[0]]["time"][24] = "1990-01-01T00:00"
        with self.assertRaises(ValueError):
            c.predictions(ISSUE, self.runs, MODELS)

    def test_collection(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(c, "fetch") as fetch:
            folder = Path(tmp)
            filename = ISSUE.strftime("%Y%m%dT%HZ.json")
            record = json.loads((ROOT / filename).read_bytes())
            fetch.side_effect = lambda issue, d: (d / filename).write_text(
                json.dumps(dict(record, body="{}"))
            )
            with self.assertRaises(ValueError):
                c.collect(ISSUE, folder)
            self.assertFalse((folder / filename).exists())
            fetch.side_effect = lambda issue, d: (d / filename).write_text(
                json.dumps(record)
            )
            target = c.collect(ISSUE, folder)
            self.assertEqual(c.collect(ISSUE, folder), target)
            self.assertEqual(fetch.call_count, 2)
            target.write_text(json.dumps(dict(record, body="{}")))
            with self.assertRaises(ValueError):
                c.collect(ISSUE, folder)
            self.assertEqual(fetch.call_count, 2)

    def test_lock(self):
        meta = c.manifest(ISSUE, self.evidence, self.rows)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "lock"
            for now in (ISSUE, ISSUE + 24 * HOUR):
                with self.assertRaises(ValueError):
                    c.check(p, meta, now, True)
            c.check(p, meta, ISSUE + 8 * HOUR, True)
            with self.assertRaises(FileExistsError):
                c.check(p, meta, ISSUE + 8 * HOUR, True)
            self.rows[1]["value"] += 1
            with self.assertRaises(ValueError):
                c.check(
                    p, c.manifest(ISSUE, self.evidence, self.rows), ISSUE + 8 * HOUR
                )

    def test_scoring(self):
        for late, n, provider in [
            (False, 576, c.score_cohort),
            (True, 36, c.late_wind),
        ]:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp)
                with self.assertRaisesRegex(ValueError, "open"):
                    c.reference(ISSUE, late, p, ISSUE + HOUR)
                now = ISSUE + 200 * HOUR
                (p / "source.txt").write_text(provider.URL + "\n" + now.isoformat())
                (p / "era5.json").write_text("[]")
                refs = {
                    (r["site"], r["valid"], r["variable"]): r["raw"] for r in self.rows
                }
                with patch.object(provider, "references", return_value=refs) as f:
                    table = c.score(self.rows, late, c.reference(ISSUE, late, p, now))
                    f.assert_called_once_with([], provider.START)
                self.assertEqual(table.n.sum(), 3 * n)
                self.assertTrue((table.xs("raw", level="arm").mae == 0).all())
                with self.assertRaises(ValueError):
                    c.reference(ISSUE + 6 * HOUR, late, p, now)
