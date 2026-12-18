"""Chronological ET0 replay for receipt-bound cycles, never a skill score."""
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from field_refresh import read_snapshot, daily, NAMES, HOUR

ROOT = Path(__file__).resolve().parent
PINS = json.loads((ROOT / "eto_receipts.json").read_text())


def replay():
    panels = []
    previous = None
    for name, (path, digest) in PINS.items():
        issue = datetime.strptime(name, "%Y%m%dT%HZ.json").replace(tzinfo=timezone.utc)
        snap = read_snapshot(ROOT / path, issue, digest)
        if previous and (issue <= previous.issue or snap.received <= previous.received):
            raise ValueError("Unordered cycles")
        if not snap.usable(snap.received) or snap.received >= snap.start:
            raise ValueError("Not available before target")
        series = {}
        for site, date, et, rain in daily(snap):
            key = site, date
            if key in series:
                raise ValueError("Duplicate target")
            series[key] = et, rain
        if set(series) != {(s, t.date().isoformat()) for s in NAMES for t in snap.dates}:
            raise ValueError("Incomplete site-day panel")
        panels.append((snap, series))
        previous = snap
    common = set.intersection(*(set(rows) for _, rows in panels))
    if not common:
        raise ValueError("No common targets")
    for snap, rows in panels:
        for site, date in sorted(common):
            et, rain = rows[site, date]
            yield dict(issue_utc=snap.issue.isoformat(), received_utc=snap.received.isoformat(),
                       site=site, guyana_date=date, eto_mm_day=f"{et:.6f}",
                       rain_mm=f"{rain:.6f}", publication_allowed=False)


def report(stream):
    rows = list(replay())
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    report(sys.stdout)
