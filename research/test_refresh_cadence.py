"""Real six-site response bodies with an accelerated receipt clock. No HTTP."""
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from field_refresh import Refresh, HOUR, target


class Cadence(TestCase):
    def test_five_issues_and_outages(self):
        root = Path(__file__).resolve().parent / "validation_retained"
        first = datetime(2026,12,16,6,tzinfo=timezone.utc)
        windows = [first+i*6*HOUR for i in range(5)]
        files = {t: root/t.strftime("%Y%m%d/%Y%m%dT%HZ.json") for t in windows}
        times = {t: datetime.fromisoformat(json.loads(p.read_bytes())["received"])
                 for t,p in files.items()}
        now = first + 6*HOUR
        store = Refresh(root, clock=lambda: now)
        seen, unavailable = [], set()

        def preview(issue, folder):
            self.assertEqual(issue, target(now))
            if now < times[issue]:
                raise OSError("No receipt at this time")
            return files[issue]

        def advance(seconds):
            nonlocal now
            self.assertTrue(0 < seconds <= 900)
            issue = target(now)
            current = store.current()
            # The 18Z receipt precedes Guyana midnight. At 04 UTC the
            # six-day field scenario is no longer allowed to start today.
            crossed_midnight = (now-4*HOUR).date() != (times[issue]-4*HOUR).date()
            if now < times[issue] or crossed_midnight:
                unavailable.add(issue)
                self.assertIsNone(current)
            else:
                self.assertIsNotNone(current,(now,issue,times[issue],store.snapshot.expires if store.snapshot else None))
                self.assertEqual(current.issue, issue)
                self.assertEqual(current.received, times[issue])
                self.assertTrue(current.usable(now))
                if not seen or seen[-1] != issue:
                    seen.append(issue)
            now += timedelta(seconds=seconds)
            if now >= windows[-1]+12*HOUR:
                store.stop.set()

        with patch("field_refresh.collect", side_effect=preview), patch.object(
            store.stop, "wait", side_effect=advance
        ), self.assertLogs(level="WARNING"):
            store.loop()
        self.assertIsNone(store.current())
        self.assertEqual(seen, windows)
        self.assertEqual(unavailable, set(windows))
        print("Five real cycles passed accelerated refresh, outage withholding and recovery")
