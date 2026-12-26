"""Use original archived inputs with a controlled clock, no provider calls."""

from datetime import datetime
from pathlib import Path
import unittest
from unittest.mock import patch
from field_refresh import Refresh, UTC, HOUR, daily, target, read_snapshot
from local_field import run, panel, archive
from test_local_field import example

FOLDER = Path(__file__).resolve().parent / "validation_retained/20261216"
ISSUE = datetime(2026, 12, 16, 6, tzinfo=UTC)
PIN = "09527e946b1b214ca515c68b11ed5133738a0b301f10d4a05b1353679c899f02"
PATH = FOLDER / "20261216T06Z.json"


class RefreshTests(unittest.TestCase):
    def setUp(self):
        self.now = ISSUE + 7 * HOUR
        self.store = Refresh(FOLDER, lambda: self.now)

    def test_live_field_scenarios(self):
        self.store.update()
        snap = self.store.current()
        self.assertEqual(snap.digest, PIN)
        self.assertEqual(snap.start.isoformat(), "2026-12-17T04:00:00+00:00")
        self.assertEqual(snap.dates[-1].date().isoformat(), "2026-12-22")
        self.assertEqual(len(list(daily(snap))), 36)
        for name in snap.sites:
            for mode in ("baseline", "accurate", "enhanced"):
                check = run(example(mode, name), snap)
                self.assertEqual(check["days"], 7)
                self.assertEqual(check["balance_checked"], mode != "baseline")
                self.assertFalse(check["actionable"] or check["publication_allowed"])

    def test_cycle_boundary_and_outage(self):
        with patch("field_refresh.collect", return_value=PATH) as fetch:
            self.store.update()
            self.now = ISSUE + 12 * HOUR - HOUR / 3600
            self.store.update()
            self.assertIsNotNone(self.store.current())
            fetch.assert_called_once()
            self.now += HOUR / 3600
            self.assertIsNone(self.store.current())
            fetch.side_effect = OSError("offline")
            with self.assertRaises(OSError):
                self.store.update()
            self.assertIsNone(self.store.current())
            self.assertNotIn("scenario", panel(self.store.current(), True))
            self.assertEqual(fetch.call_args.args[0], ISSUE + 6 * HOUR)

    def test_receipt_and_clock(self):
        snap = read_snapshot(PATH, ISSUE, PIN)
        self.assertFalse(snap.usable(snap.received - HOUR / 60))
        self.assertTrue(snap.usable(snap.received))
        self.assertFalse(snap.usable(snap.expires))
        self.assertEqual(target(ISSUE - 6 * HOUR), ISSUE - 12 * HOUR)
        with self.assertRaises(ValueError):
            read_snapshot(PATH, ISSUE, "bad")
        with self.assertRaises(ValueError):
            read_snapshot(PATH, ISSUE + 6 * HOUR)
        with self.assertRaises(ValueError):
            target(ISSUE.replace(tzinfo=None))

    def test_panel_binding(self):
        snap = read_snapshot(PATH, ISSUE)
        html = panel(snap, True)
        self.assertIn(snap.digest, html)
        self.assertIn("2026-12-17 through 2026-12-23", html)
        self.assertIn("REFRESHED WEATHER", html)
        self.assertNotIn("@@", html)
        self.assertIn("ARCHIVED WEATHER", panel(archive(), False))

    def test_shadow_failure_retains_raw(self):
        store = Refresh(FOLDER, lambda: self.now, model_archive="missing.zip")
        with patch(
            "refresh_shadow.record", side_effect=ValueError("bad model")
        ), self.assertLogs(level="ERROR"):
            store.update()
        self.assertEqual(store.current().digest, PIN)

    def test_expired_and_changed_model_rejected(self):
        from refresh_shadow import evaluate, record, WIND
        from zipfile import ZipFile
        from tempfile import TemporaryDirectory

        snap = read_snapshot(PATH, ISSUE, PIN)
        with self.assertRaisesRegex(ValueError, "Expired"):
            evaluate(snap, "unused", snap.expires)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            bad = folder / "bad.zip"
            with ZipFile(bad, "w") as z:
                z.writestr(WIND + "_mlp.joblib", b"corrupt")
            with self.assertRaisesRegex(ValueError, "Wrong wind"):
                record(snap, bad, folder, lambda: self.now)
            path = folder / "20261216T06Z.wind.json"
            self.assertFalse(path.exists())
            path.write_text("first")
            with self.assertRaises(FileExistsError):
                record(snap, bad, folder, lambda: self.now)
            self.assertEqual(path.read_text(), "first")

    def test_worker_advances_and_stops(self):
        # Simulate a fresh later receipt at the next issue and an outage in between.
        from dataclasses import replace

        first = read_snapshot(PATH, ISSUE, PIN)
        second = replace(
            first,
            issue=ISSUE + 6 * HOUR,
            received=first.received + 6 * HOUR,
            expires=first.expires + 6 * HOUR,
            digest="next",
        )
        with patch("field_refresh.collect", side_effect=[PATH, OSError(), PATH]), patch(
            "field_refresh.read_snapshot", side_effect=[first, second]
        ), patch.object(self.store.stop, "wait") as wait:
            visited = []

            def advance(seconds):
                visited.append(self.store.current())
                if len(visited) == 1:
                    self.now += 6 * HOUR
                elif len(visited) == 3:
                    self.store.stop.set()

            wait.side_effect = advance
            with self.assertLogs(level="WARNING"):
                self.store.loop()
            self.assertEqual(visited, [first, None, second])
