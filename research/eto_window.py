"""Historical ET0 comparison only. Nominal offsets do not establish issuance."""

import os

if __name__ == "__main__":
    os.environ.update(
        ONEDNN_MAX_CPU_ISA="AVX2",
        ATEN_CPU_CAPABILITY="avx2",
        OMP_NUM_THREADS="1",
        OPENBLAS_NUM_THREADS="1",
    )
import hashlib, json, sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit, parse_qs
from zipfile import ZipFile
import joblib
import torch
import numpy as np
import pandas as pd
from forecast_features import SITES, FEATURES
from phase1_eto import MET, SOLAR, ZIP, DIGEST, response
from phase1_replay import PIN
from eto_daily import daily_eto
from run_lstm_export import predict

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "validation_retained/20261214"
START = datetime(2026, 6, 1, tzinfo=timezone.utc)
HOURS = [START + timedelta(hours=h) for h in range(4272)]
LABELS = [h.strftime("%Y-%m-%dT%H:%M") for h in HOURS]
# June 1 contains 19 valid hours without complete LSTM inputs. November 25
# lacks the following UTC morning. Use the same full days in every arm.
DAYS = [START.date() + timedelta(days=d) for d in range(1, 177)]


def read_flux(data, site, kind, elevation):
    p = parse_qs(urlsplit(data["request"]).query)
    d = data["response"]
    model = "era5" if kind == "era5" else "gfs_seamless"
    keys = (
        [SOLAR] if kind == "era5" else [f"{SOLAR}_previous_day{i}" for i in range(1, 8)]
    )
    if (
        p["models"] != [model]
        or float(p["latitude"][0]) != site["lat"]
        or float(p["longitude"][0]) != site["lon"]
        or d["elevation"] != elevation
        or d["utc_offset_seconds"] != 0
        or d["timezone"] != "GMT"
        or d["hourly"]["time"] != LABELS
        or d["hourly_units"] != {"time": "iso8601", **dict.fromkeys(keys, "W/m²")}
    ):
        raise ValueError("Radiation source, unit, site or timestamp mismatch")
    result = []
    for k in keys:
        values = d["hourly"][k]
        if len(values) != len(HOURS) or any(
            type(v) not in (int, float) or not np.isfinite(v) or v < 0 for v in values
        ):
            raise ValueError("Missing or invalid radiation")
        result.append(dict(zip(HOURS, values, strict=True)))
    return result


def weather(archive):
    with Path(archive).open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != PIN:
            raise ValueError("Wrong training archive")
        with ZipFile(src) as z:
            with z.open("paired.parquet") as f:
                d = pd.read_parquet(f)
            d = (
                d[d.time.isin(LABELS)]
                .sort_values(["location", "lead", "time"])
                .reset_index(drop=True)
            )
            if (
                len(d) != 179424
                or d.duplicated(["location", "lead", "time"]).any()
                or d.isna().any().any()
            ):
                raise ValueError("Unexpected paired coverage")
            d["time"] = pd.to_datetime(d.time, utc=True).dt.tz_localize(None)
            t = d.time.dt
            for key, step, period in [("h", t.hour, 24), ("d", t.dayofyear, 365.25)]:
                d[key + "s"] = np.sin(2 * np.pi * step / period)
                d[key + "c"] = np.cos(2 * np.pi * step / period)
            d["split"] = "test"
            for j in [0, 2]:
                with z.open(MET[j // 2] + "_lstm.pt") as f:
                    ck = torch.load(f, map_location="cpu", weights_only=False)
                d["a" + str(j)], used = predict(d, ck, j, stable_head=True)
                if not np.array_equal(used, np.tile(np.arange(4272) >= 23, 42)):
                    raise ValueError("LSTM history gap")
            with z.open("wind_speed_10m_mlp.joblib") as f:
                d["a3"] = np.maximum(0, joblib.load(f).predict(d[FEATURES].to_numpy()))
    # Verify that the exact historical candidates match the pre-existing
    # held-out MAEs, before daily aggregation or omission of the first day.
    scores = pd.read_csv(ROOT / "phase1_float32.csv").set_index(["variable", "model"])
    for var, col, m in zip(MET, ["a0", "a2", "a3"], ["lstm", "lstm", "mlp"]):
        np.testing.assert_allclose(
            np.mean(abs(d[var] - d[col])),
            scores.loc[(var, m), "test_mae"],
            atol=1e-6,
            rtol=0,
        )
    return d


def compare(d, flux_path):
    if hashlib.sha256(ZIP.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unverified elevation archive")
    if (
        hashlib.sha256(Path(flux_path).read_bytes()).hexdigest()
        != "2c360bbe49cedfd4ab4d75d42234d85f7c5b9948ac891359165f9c1b0a503dcb"
    ):
        raise ValueError("Wrong radiation archive")
    records = []
    with ZipFile(ZIP) as pilot, ZipFile(flux_path) as flux:
        for name, site in sorted(SITES.items()):
            elev = response(pilot, site, "elevation")

            def load(kind):
                return read_flux(
                    json.loads(flux.read(f"{name}_{kind}.json")), site, kind, elev
                )

            obs = load("era5")[0]
            gfs = load("gfs")
            baseline = None
            for lead in range(1, 8):
                g = d.loc[(d.location == name) & (d.lead == lead)]
                if (
                    g.time.dt.strftime("%Y-%m-%dT%H:%M").tolist() != LABELS
                    or not (g.lat == site["lat"]).all()
                    or not (g.lon == site["lon"]).all()
                ):
                    raise ValueError("Misaligned hourly data")

                def mapping(keys):
                    return dict(
                        zip(
                            HOURS,
                            g[keys].itertuples(index=False, name=None),
                            strict=True,
                        )
                    )

                ref = mapping(MET)
                if baseline is not None and baseline != ref:
                    raise ValueError("ERA5 changed with lead")
                baseline = ref
                raw = mapping(["f0", "f2", "f3"])
                ai = mapping(["a0", "a2", "a3"])
                exception = name == "Karasabai" and lead in (5, 6)
                policy = mapping(["a0", "a2", "f3"]) if exception else ai
                rain = dict(zip(HOURS, g.f1, strict=True))
                for day in DAYS:
                    start = START + timedelta(days=(day - START.date()).days, hours=4)
                    amounts = [rain[start + timedelta(hours=h)] for h in range(1, 25)]
                    if not np.isfinite(amounts).all() or min(amounts) < 0:
                        raise ValueError("Invalid rain")

                    def et(met, radiation):
                        return daily_eto(
                            day, met, radiation, site["lat"], elev, "offline comparison"
                        )["eto_mm_day"]

                    candidate = et(ai, gfs[lead - 1])
                    records.append(
                        dict(
                            site=name,
                            day=day.isoformat(),
                            lead=lead,
                            raw_rain_mm=sum(amounts),
                            reference=et(ref, obs),
                            raw=et(raw, gfs[lead - 1]),
                            candidate=candidate,
                            wind_fallback=(
                                et(policy, gfs[lead - 1]) if exception else candidate
                            ),
                            issuance_verified=False,
                            publication_allowed=False,
                        )
                    )
    return pd.DataFrame(records)


def summarize(frame):
    # This paired table also feeds the soil balance. Reject damaged rainfall
    # even though rainfall does not enter the reference ET equation.
    rain = frame.get("raw_rain_mm")
    if (not isinstance(rain, pd.Series) or rain.dtype.kind not in "iuf"
            or rain.isna().any() or not np.isfinite(rain).all() or (rain < 0).any()):
        raise ValueError("Invalid raw_rain_mm in daily comparison")
    if (
        len(frame) != 7392
        or frame.duplicated(["site", "day", "lead"]).any()
        or set(frame.site) != set(SITES)
        or set(frame.lead) != set(range(1, 8))
        or set(frame.day) != {d.isoformat() for d in DAYS}
        or not np.isfinite(frame[["reference", "raw", "candidate", "wind_fallback"]])
        .all()
        .all()
        or (frame[["reference", "raw", "candidate", "wind_fallback"]] < 0).any().any()
        or frame.groupby(["site", "day"]).reference.nunique().max() != 1
        or frame.publication_allowed.any()
        or frame.issuance_verified.any()
    ):
        raise ValueError("Incomplete comparison or unexpected release status")
    rows = []
    for (site, lead), g in frame.groupby(["site", "lead"]):
        raw = g.raw - g.reference
        ai = g.candidate - g.reference
        rows.append(
            dict(
                site=site,
                lead=lead,
                days=len(g),
                raw_mae=raw.abs().mean(),
                candidate_mae=ai.abs().mean(),
                fallback_mae=(g.wind_fallback - g.reference).abs().mean(),
                raw_bias=raw.mean(),
                candidate_bias=ai.mean(),
                raw_rmse=np.sqrt((raw**2).mean()),
                candidate_rmse=np.sqrt((ai**2).mean()),
                publication_allowed=False,
            )
        )
    return pd.DataFrame(rows)


def uncertainty(frame, block):
    """Resample dates in circular blocks, preserving all sites and leads together."""
    summarize(frame)
    if type(block) is not int or not 1 <= block <= len(DAYS):
        raise ValueError("Invalid block length")
    daily = (
        frame[["raw", "candidate"]]
        .sub(frame.reference, axis=0)
        .abs()
        .groupby(frame.day)
        .mean()
    )
    n = len(daily)
    starts = np.random.default_rng(20261214).integers(
        n, size=(5000, (n + block - 1) // block)
    )
    indices = ((starts[:, :, None] + np.arange(block)) % n).reshape(5000, -1)[:, :n]
    scores = daily.values[indices].mean(axis=1)
    if np.any(scores[:, 0] <= 0):
        raise ValueError("Undefined relative error reduction")
    return np.percentile(100 * (1 - scores[:, 1] / scores[:, 0]), [2.5, 97.5])


if __name__ == "__main__":
    frame = compare(weather(sys.argv[1]), Path(sys.argv[2]))
    totals = summarize(frame)
    totals.to_csv(sys.argv[3], index=False, float_format="%.8f")
    if len(sys.argv) > 4:
        frame.to_csv(sys.argv[4], index=False, float_format="%.8f")
    print(
        len(frame),
        "daily pairs",
        len(totals),
        "groups",
        sum(totals.candidate_mae < totals.raw_mae),
        "lower MAE",
    )
    print(
        totals[
            ["raw_mae", "candidate_mae", "fallback_mae", "raw_bias", "candidate_bias"]
        ].mean()
    )
    for block in (7, 14, 28):
        print("block days", block, uncertainty(frame, block))
