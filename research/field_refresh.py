"""Six-hour GFS research snapshots. All field values stay on loopback."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from threading import Event, Lock
import hashlib
import json
import logging
import math

from cycle_review import collect
from single_audit import validate, SITES, NAMES, HOUR, UTC, VARIABLES, SOLAR
from eto_daily import daily_eto, GUYANA


def target(now):
    """Request the preceding cycle, allowing six hours for model availability."""
    if now.utcoffset() != timedelta(0):
        raise ValueError("Expected UTC")
    return (
        now.replace(hour=now.hour // 6 * 6, minute=0, second=0, microsecond=0)
        - 6 * HOUR
    )


@dataclass(frozen=True)
class Snapshot:
    issue: datetime
    received: datetime
    digest: str
    start: datetime
    expires: datetime
    sites: dict

    def usable(self, now):
        return self.received <= now < self.expires and target(now) == self.issue

    @property
    def dates(self):
        return [self.start + i * 24 * HOUR for i in range(6)]


def read_snapshot(path, issue, expected=None):
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if expected is not None and digest != expected:
        raise ValueError("Weather archive mismatch")
    record = json.loads(raw)
    received, group = validate(record, issue)
    if received >= issue + 24 * HOUR:
        raise ValueError("Late weather input")
    local = received.astimezone(GUYANA)
    start = (
        local.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    ).astimezone(UTC)
    times = [issue + i * HOUR for i in range(240)]
    sites = {}
    for site, meta in zip(NAMES, json.loads(record["body"]), strict=True):
        elevation = meta["elevation"]
        if type(elevation) not in (int, float) or not -500 <= elevation <= 9000:
            raise ValueError("Invalid elevation")
        h = group[site]
        sites[site] = dict(
            location=site,
            issue=issue,
            latitude=SITES[site]["lat"],
            elevation=elevation,
            source=f"Open-Meteo GFS Seamless {issue:%Y-%m-%d %H} UTC",
            weather={
                t: tuple(h[VARIABLES[j]][i] for j in (0, 2, 3))
                for i, t in enumerate(times)
            },
            radiation=dict(zip(times, h[SOLAR], strict=True)),
            raw_rain=dict(zip(times, h[VARIABLES[1]], strict=True)),
        )
    return Snapshot(
        issue,
        received,
        digest,
        start,
        min(issue + 12 * HOUR, received + 6 * HOUR, start),
        sites,
    )


def daily(snapshot):
    for name, site in snapshot.sites.items():
        for t in snapshot.dates:
            day = daily_eto(
                t.date(),
                site["weather"],
                site["radiation"],
                site["latitude"],
                site["elevation"],
                site["source"],
            )
            rain = math.fsum(site["raw_rain"][t + i * HOUR] for i in range(1, 25))
            if (
                day["validated"]
                or day["publication_allowed"]
                or not math.isfinite(day["eto_mm_day"])
                or day["eto_mm_day"] < 0
            ):
                raise ValueError("Invalid research day")
            yield name, day["date"], day["eto_mm_day"], rain


class Refresh:
    """One writer. Readers never wait on HTTP or receive a partially checked cycle."""

    def __init__(self, folder, clock=lambda: datetime.now(UTC), model_archive=None):
        self.model_archive = model_archive
        self.folder = Path(folder)
        self.clock = clock
        self.lock = Lock()
        self.stop = Event()
        self.snapshot = None

    def current(self):
        with self.lock:
            snap = self.snapshot
        return snap if snap and snap.usable(self.clock()) else None

    def update(self):
        now = self.clock()
        if self.current():
            return
        issue = target(now)
        path = collect(issue, self.folder)
        snapshot = read_snapshot(path, issue)
        if len(list(daily(snapshot))) != 36 or not snapshot.usable(self.clock()):
            raise ValueError("Stale, future or incomplete snapshot")
        with self.lock:
            self.snapshot = snapshot
        logging.info("Received %s, SHA256 %s", issue, snapshot.digest)
        if self.model_archive is not None:
            from refresh_shadow import record

            try:
                digest = record(snapshot, self.model_archive, self.folder, self.clock)
                logging.info("Wind shadow SHA256 %s", digest)
            except FileExistsError:
                logging.info("Retaining earlier wind file, no new inference")
            except Exception:
                logging.exception("Wind shadow failed. Field checks remain on raw GFS")

    def loop(self):
        while not self.stop.is_set():
            try:
                self.update()
            except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
                logging.warning("Field preview unavailable (%s)", type(error).__name__)
            snap = self.current()
            wait = (
                max(1, (snap.expires - self.clock()).total_seconds()) if snap else 900
            )
            self.stop.wait(min(wait, 900))
