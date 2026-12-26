"""Offline recount of the Dec 17 public page. No network, browser or model."""

from collections import Counter
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import unittest
from urllib.parse import urlsplit, parse_qs

BASE = Path(__file__).resolve().parent
DATA = BASE / "validation_retained/20261217/responses.json.gz"
PIN = "30494e3917bb40b4cf488e8a9fbd085d8a155a5e6e999ef72dd7d4e4efd0a9d8"
SITE_HASH = "ddbdd2cd7ef58ede8a3f45320ec450bf8defa1a7bedbb903a150497a30b996ad"
UNITS = {
    "temperature_2m": "°C",
    "precipitation": "mm",
    "wind_speed_10m": "km/h",
    "relative_humidity_2m": "%",
}
GY = timezone(timedelta(hours=-4))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(record):
    if (
        record["origin"] != "https://guyweather.github.io/index.html"
        or record["index_sha256"] != SITE_HASH
    ):
        raise ValueError("unexpected public origin")
    sites = {s["name"]: s for s in json.loads((BASE / "locations.json").read_text())}
    counts = Counter(c["site"] for c in record["captures"])
    if len(sites) != 40 or counts != Counter(sites.keys()) + Counter(Georgetown=2):
        raise ValueError("wrong site coverage")
    seen = set()
    for c in record["captures"]:
        site = sites[c["site"]]
        url = urlsplit(c["url"])
        query = parse_qs(url.query, keep_blank_values=True, strict_parsing=True)
        if (url.scheme, url.netloc, url.path) != (
            "https",
            "api.open-meteo.com",
            "/v1/forecast",
        ) or query != dict(
            latitude=[str(site["lat"])],
            longitude=[str(site["lon"])],
            hourly=[",".join(UNITS)],
            models=["gfs_seamless"],
            timezone=["America/Guyana"],
            forecast_days=["10"],
            past_days=["1"],
            wind_speed_unit=["kmh"],
        ):
            raise ValueError("wrong request")
        if sha(c["body"].encode()) != c["api_sha256"]:
            raise ValueError("response digest")
        payload = json.loads(c["body"])
        h = payload["hourly"]
        receipt = datetime.fromisoformat(c["received"])
        if (
            receipt.utcoffset() != timedelta(0)
            or receipt.astimezone(GY).date().isoformat() != "2026-12-17"
        ):
            raise ValueError("wrong receipt date")
        if (
            payload["utc_offset_seconds"] != -14400
            or payload["timezone"] != "America/Guyana"
        ):
            raise ValueError("local time")
        times = [
            (datetime(2026, 12, 16) + timedelta(hours=i)).isoformat(timespec="minutes")
            for i in range(264)
        ]
        if h["time"] != times:
            raise ValueError("hour grid")
        for key, unit in UNITS.items():
            if (
                payload["hourly_units"][key] != unit
                or len(h[key]) != 264
                or any(
                    type(v) not in (int, float)
                    or not math.isfinite(v)
                    or (not -80 < v < 65 if key == "temperature_2m" else v < 0)
                    or (key == "relative_humidity_2m" and v > 100)
                    for v in h[key]
                )
            ):
                raise ValueError("units or physical bounds")
        for i, row in zip(range(24, 264, 3), c["rows"], strict=True):
            stamp = row[0] + "T" + row[1]
            if stamp != times[i]:
                raise ValueError("display time")
            expected = (
                h["temperature_2m"][i],
                math.fsum(h["precipitation"][i - 2 : i + 1]),
                h["wind_speed_10m"][i],
                h["relative_humidity_2m"][i],
            )
            for value, source in zip(row[2:], expected, strict=True):
                if not abs(float(value) - source) <= 0.0500000001:
                    raise ValueError("display value")
            seen.add((c["site"], stamp))
    return len(seen)


class PublicCapture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = DATA.read_bytes()
        if sha(data) != PIN:
            raise ValueError("unexpected evidence file")
        cls.record = json.loads(gzip.decompress(data))

    def test_public_rows(self):
        self.assertEqual(check(self.record), 3200)
        match = sha((BASE.parent / "index.html").read_bytes()) == SITE_HASH
        print(
            "Dec 17 public origin replay: 42 loads, 40 sites, 3200 distinct three-hour rows, 12800 values. Current index matches:",
            match,
        )

    def test_mutations(self):
        from copy import deepcopy

        for key in ("rain", "missing", "site", "body", "request"):
            record = deepcopy(self.record)
            c = record["captures"][0]
            if key == "rain":
                c["rows"][-1][3] = "nan"
            if key == "missing":
                c["rows"].pop()
            if key == "site":
                record["captures"].pop()
            if key == "body":
                c["body"] += " "
            if key == "request":
                c["url"] = c["url"].replace("gfs_seamless", "wrong")
            with self.subTest(key=key), self.assertRaises(ValueError):
                check(record)
