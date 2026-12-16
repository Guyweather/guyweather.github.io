"""Offline monthly Ridge refits and recovery. No live model or registry access."""

import hashlib
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from ai_promotion import LOCATIONS, candidate_skill
from paired_export import FEATURES, VARIABLES
from phase1_replay import PIN

STOP = pd.Timestamp("2026-01-01", tz="UTC")
GAP = pd.Timedelta(days=8)
HOUR = pd.Timedelta(hours=1)


def windows(start):
    if (
        start.tzinfo is None
        or str(start.tzinfo) != "UTC"
        or start != start.normalize()
        or start.day != 1
    ):
        raise ValueError("Require a UTC month boundary")
    stop = start + pd.offsets.MonthBegin()
    if stop > STOP:
        raise ValueError("No use of the project's validation or test period")
    return (
        start - GAP,
        start,
        start + pd.Timedelta(days=10),
        stop - pd.Timedelta(days=10),
        stop,
    )


def data(path):
    with open(path, "rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != PIN:
            raise ValueError("Unexpected archive")
        stream.seek(0)
        with ZipFile(stream) as z:
            with z.open("paired.parquet") as src:
                frame = pd.read_parquet(
                    src, filters=[("time", "<", "2026-01-01T00:00")]
                )
    t = pd.to_datetime(frame.time, utc=True)
    if t.isna().any() or (t >= STOP).any():
        raise ValueError("Out of range")
    frame["time"] = t
    frame["hs"] = np.sin(2 * np.pi * t.dt.hour / 24)
    frame["hc"] = np.cos(2 * np.pi * t.dt.hour / 24)
    frame["ds"] = np.sin(2 * np.pi * t.dt.dayofyear / 365.25)
    frame["dc"] = np.cos(2 * np.pi * t.dt.dayofyear / 365.25)
    return frame


def complete(frame, start, stop):
    expected = pd.date_range(start, stop, freq="h", inclusive="left")
    part = frame[(frame.time >= start) & (frame.time < stop)].sort_values(
        ["location", "lead", "time"]
    )
    groups = part.groupby(["location", "lead"])
    if set(groups.groups) != {(s, d) for s in LOCATIONS for d in range(1, 8)}:
        raise ValueError("Scope mismatch")
    if not np.isfinite(part[FEATURES + VARIABLES].to_numpy()).all():
        raise ValueError("Incomplete input")
    for _, group in groups:
        if not pd.DatetimeIndex(group.time).equals(expected):
            raise ValueError("Non-contiguous holdout")
    return part


def refit(frame, start):
    end_train, v0, v1, h0, h1 = windows(start)
    if h0 - v1 < GAP:
        raise ValueError("Insufficient embargo")
    train = frame[frame.time < end_train].dropna(subset=FEATURES + VARIABLES)
    if len(train) < 200000 or train.time.max() != end_train - HOUR:
        raise ValueError("Incomplete training period")
    sample = train.sample(200000, random_state=42)
    parts = [complete(frame, a, b) for a, b in [(v0, v1), (h0, h1)]]
    rows, weights = [], {}
    for j, variable in enumerate(VARIABLES):
        model = Ridge().fit(sample[FEATURES].to_numpy(), sample[variable].to_numpy())
        weights[variable] = [model.intercept_, *model.coef_]
        windows_by_key = {}
        for part in parts:
            pred = model.predict(part[FEATURES].to_numpy())
            if j:
                pred = np.clip(pred, 0, 100 if j == 2 else np.inf)
            for key, g in part.assign(pred=pred).groupby(["location", "lead"]):
                pairs = list(zip(g.time, g[variable], g[f"f{j}"], g.pred, strict=True))
                windows_by_key.setdefault(key, []).append(pairs)
        for (site, lead), (val, test) in sorted(windows_by_key.items()):
            lead = int(
                lead
            )  # pandas GroupBy uses numpy integer keys. Scope was checked above.
            better = candidate_skill(site, variable, lead, "ridge", val, test)
            observed, raw, estimate = np.asarray([p[1:] for p in test]).T
            vo, vr, vp = np.asarray([p[1:] for p in val]).T
            if better != bool(
                np.abs(vp - vo).mean() < np.abs(vr - vo).mean()
                and np.abs(estimate - observed).mean() < np.abs(raw - observed).mean()
            ):
                raise ValueError("Paired error comparison inconsistent")
            rows.append(
                dict(
                    month=start.strftime("%Y-%m"),
                    site=site,
                    lead=lead,
                    variable=variable,
                    validation_hours=len(val),
                    holdout_hours=len(test),
                    validation_raw_mae=np.abs(vr - vo).mean(),
                    validation_ridge_mae=np.abs(vp - vo).mean(),
                    raw_mae=np.abs(raw - observed).mean(),
                    ridge_mae=np.abs(estimate - observed).mean(),
                    lower_mae_both=better,
                    issuance_verified=False,
                    publication_allowed=False,
                )
            )
    bundle = dict(
        month=start.strftime("%Y-%m"),
        features=FEATURES,
        weights=weights,
        publication_allowed=False,
    )
    return json.dumps(bundle, allow_nan=False, sort_keys=True).encode(), rows


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def switch(folder, digest):
    """Atomic switch in the isolated rehearsal directory only."""
    if len(digest) != 64 or set(digest) - set("0123456789abcdef"):
        raise ValueError("Invalid pin")
    payload = (folder / digest).read_bytes()
    if sha(payload) != digest:
        raise ValueError("Digest mismatch")
    obj = json.loads(payload)
    if (
        obj["publication_allowed"] is not False
        or obj["features"] != FEATURES
        or set(obj["weights"]) != set(VARIABLES)
    ):
        raise ValueError("Unsafe bundle")
    for w in obj["weights"].values():
        if len(w) != len(FEATURES) + 1 or not np.isfinite(w).all():
            raise ValueError("Bad coefficients")
    pending = folder / "pending"
    pending.write_bytes(payload)
    os.replace(pending, folder / "trial.json")


def rehearse(archive):
    frame = data(archive)
    records = []
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        pins = []
        for start in pd.date_range("2025-11-01", periods=2, freq="MS", tz="UTC"):
            payload, rows = refit(frame, start)
            pin = sha(payload)
            (folder / pin).write_bytes(payload)
            switch(folder, pin)
            if sha((folder / "trial.json").read_bytes()) != pin:
                raise ValueError("Switch failed")
            pins.append(pin)
            records.extend(rows)
        (folder / pins[1]).write_bytes(b"bad")
        try:
            switch(folder, pins[1])
        except ValueError:
            if sha((folder / "trial.json").read_bytes()) != pins[1]:
                raise ValueError("Failed switch changed running copy")
        else:
            raise ValueError("Corrupt model loaded")
        switch(folder, pins[0])
        if sha((folder / "trial.json").read_bytes()) != pins[0]:
            raise ValueError("Rollback failed")
    return pd.DataFrame(records)


if __name__ == "__main__":
    results = rehearse(sys.argv[1])
    results.to_csv(sys.argv[2], index=False, float_format="%.6f")
    print(results.groupby(["month", "variable"]).lower_mae_both.sum())
    print("Offline refits, corrupt bundle rejection and byte-exact rollback passed")
