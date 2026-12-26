"""Compare explicitly selected historical GFS runs on the frozen ERA5 site-days."""
import csv
import gzip
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
import sys

from eto_daily import daily_eto
from single_audit import validate, SITES, NAMES, HOUR, VARIABLES, SOLAR

ROOT = Path(__file__).resolve().parent
FIRST = datetime(2026, 6, 1, tzinfo=timezone.utc)
ISSUES = [FIRST + 168*i*HOUR for i in range(26)]
DATA = ROOT / "validation_retained"
PIN = "b6a8aead52f2c73f677ea7922b812709c2cb814b149fcf2c1cf6c725ed0c8f9a"


def reference():
    saved = (DATA / "20261214/eto_daily.csv.gz").read_bytes()
    if hashlib.sha256(saved).hexdigest() != PIN:
        raise ValueError("Unexpected reference panel")
    rows = csv.DictReader(io.StringIO(gzip.decompress(saved).decode()))
    targets = {}
    for r in rows:
        key = (r["site"], r["day"])
        value = float(r["reference"])
        if targets.setdefault(key, value) != value:
            raise ValueError("Inconsistent reference")
    if len(targets) != 1056:
        raise ValueError("Missing site-days")
    return targets


def compare(records):
    targets = reference()
    for issue, record in zip(ISSUES, records, strict=True):
        received, sites = validate(record, issue)
        for site, meta in zip(NAMES, json.loads(record["body"]), strict=True):
            h = sites[site]
            for day in range(1, 8):
                i = 24*day+4
                date = (issue+i*HOUR).date()
                if date > (FIRST+176*24*HOUR).date():
                    continue
                ref = targets.pop((site,date.isoformat()))
                points = {issue+k*HOUR: tuple(h[VARIABLES[j]][k] for j in (0,2,3))
                          for k in range(i,i+24)}
                flux = {issue+k*HOUR: h[SOLAR][k] for k in range(i+1,i+25)}
                et = daily_eto(date,points,flux,SITES[site]["lat"],meta["elevation"],
                               record["url"])["eto_mm_day"]
                yield dict(issue_utc=issue.isoformat(),retrieved_utc=received.isoformat(),
                           site=site,day=date.isoformat(),day_after_issue=day,
                           gfs_mm_day=f"{et:.8f}",era5_mm_day=f"{ref:.8f}",
                           availability_verified=False,publication_allowed=False)
    if targets:
        raise ValueError("Missing predictions")


def load():
    payload = (DATA / "20261217/weekly.json.gz").read_bytes()
    expected = (ROOT / "weekly.sha256").read_text().strip()
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError("Changed input archive")
    return json.loads(gzip.decompress(payload))


def report(stream):
    rows = list(compare(load()))
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    errors = [float(r["gfs_mm_day"])-float(r["era5_mm_day"]) for r in rows]
    print("Explicit GFS run retrospective",len(rows),"MAE",mean(map(abs,errors)),
          "RMSE",mean(e*e for e in errors)**.5,"bias",mean(errors),file=sys.stderr)


if __name__ == "__main__":
    report(sys.stdout)
