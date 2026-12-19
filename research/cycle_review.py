"""Repeatable six-hourly offline comparisons. Never authorize publication."""

import argparse, hashlib, json, math, tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl, urlencode
import pandas as pd
import single_audit as source
from single_collect import UTC, HOUR, VARIABLES, url, fetch
from prospective_check import load_models, build
import late_wind, score_cohort


def sha(data):
    return hashlib.sha256(data).hexdigest()


def collect(origin, folder):
    """Store only complete cycles. Never overwrite a receipt or fetch a replacement."""
    url(origin)
    if origin <= source.ORIGIN:
        raise ValueError("Use the existing source bundle")
    folder.mkdir(exist_ok=True, parents=True)
    target = folder / origin.strftime("%Y%m%dT%HZ.json")
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            fetch(origin, Path(tmp))
            path = Path(tmp) / target.name
            receipt, _ = source.validate(json.loads(path.read_bytes()), origin)
            if receipt >= origin + 24 * HOUR:
                raise ValueError("Missed first target")
            target.hardlink_to(path)
    receipt, _ = source.validate(json.loads(target.read_bytes()), origin)
    if receipt >= origin + 24 * HOUR:
        raise ValueError("Late receipt")
    return target


def sources(origin, folder):
    url(origin)  # enforce a six-hour UTC boundary
    issues = [origin - i * 6 * HOUR for i in range(4, -1, -1)]
    runs = source.read_runs([i for i in issues if i in source.PROSPECTIVE])
    evidence = []
    for i in issues:
        if i in runs:
            digest = sha(source.BUNDLE.read_bytes())
            name = source.BUNDLE.name
        else:
            name = i.strftime("%Y%m%dT%HZ.json")
            data = (folder / name).read_bytes()
            digest = sha(data)
            runs[i] = source.validate(json.loads(data), i)
        evidence.append(
            dict(
                cycle=i.isoformat(),
                receipt=runs[i][0].isoformat(),
                source=name,
                sha256=digest,
            )
        )
    return runs, evidence


def adjustments():
    import temperature_shadow as calibration
    tables = {}
    for j, file, pin, key in [
        (0, calibration.FILE, calibration.PIN, "offset"),
        (2, calibration.RH_FILE, calibration.RH_PIN, "rh_bias"),
    ]:
        if sha(file.read_bytes()) != pin:
            raise ValueError("Offset file changed")
        tables[VARIABLES[j]] = pd.read_csv(file).set_index(
            ["location", "lead"], verify_integrity=True
        )[key]
    return tables


def predictions(origin, runs, models):
    cutoff = runs[origin][0]
    if not source.ORIGIN < origin <= cutoff < origin + 24 * HOUR or any(
        not i <= receipt <= cutoff for i, (receipt, _) in runs.items()
    ):
        raise ValueError("Late or inconsistent receipt")
    rows = build(runs, models, origin=origin, cutoff=cutoff)
    rows += late_wind.build(runs[origin], models[3], origin=origin, cutoff=cutoff)
    offsets = adjustments()
    for r in rows:
        y = r["value"]
        if r["model"] == "lstm":
            y = round(
                y - float(offsets[r["variable"]].loc[r["site"], r["nominal_day"]]), 4
            )
            if not math.isfinite(y):
                raise ValueError("Nonfinite adjustment")
            if r["variable"] == VARIABLES[2]:
                y = min(100.0, max(0.0, y))
            elif not -80 < y < 65:
                raise ValueError("Bad temperature")
        r["adjusted"] = y
    if (
        len(rows) != 612
        or len({(r["site"], r["valid"], r["variable"]) for r in rows}) != 612
    ):
        raise ValueError("Missing or duplicate target")
    return rows


def manifest(origin, evidence, rows):
    import temperature_shadow as calibration
    return dict(
        cycle=origin.isoformat(),
        inputs=evidence,
        training_sha256=source.PIN,
        temperature_sha256=calibration.PIN,
        humidity_sha256=calibration.RH_PIN,
        first=min(r["valid"] for r in rows),
        last=max(r["valid"] for r in rows),
        counts={k: sum(r["model"] == k for r in rows) for k in ("raw", "mlp", "lstm")},
        sha256=sha(
            json.dumps(
                rows, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()
        ),
        publication_allowed=False,
    )


def check(path, meta, now, freeze=False):
    if freeze:
        if (
            not max(datetime.fromisoformat(r["receipt"]) for r in meta["inputs"])
            <= now
            < datetime.fromisoformat(meta["first"])
        ):
            raise ValueError("Outside freeze window")
        with path.open("x") as f:
            json.dump(meta, f, indent=2)
    if meta != json.loads(path.read_text()):
        raise ValueError("Cycle lock mismatch")


def reference(origin, late, folder, now):
    provider = late_wind if late else score_cohort
    start = origin.replace(hour=0) + (120 if late else 24) * HOUR
    end = start + (72 if late else 96) * HOUR
    if now < end:
        raise ValueError("Reference period open")
    parts = urlsplit(provider.URL)
    params = dict(parse_qsl(parts.query))
    params.update(start_date=str(start.date()), end_date=str((end - HOUR).date()))
    expected = parts._replace(query=urlencode(params)).geturl()
    actual, stamp = (folder / "source.txt").read_text().splitlines()
    if actual != expected or not end <= datetime.fromisoformat(stamp) <= now:
        raise ValueError("Reference provenance mismatch")
    return provider.references(json.loads((folder / "era5.json").read_bytes()), start)


def score(rows, late, refs):
    records = []
    for r in rows:
        if (r["nominal_day"] > 4) != late:
            continue
        y = refs[r["site"], r["valid"], r["variable"]]
        for arm in ("raw", "value", "adjusted"):
            err = r[arm] - y
            records.append(
                (
                    r["nominal_day"],
                    r["variable"],
                    r["model"],
                    arm,
                    err,
                    abs(err),
                    err**2,
                )
            )
    if len(records) != 3 * (36 if late else 576):
        raise ValueError("Unpaired targets")
    frame = pd.DataFrame(
        records,
        columns=["day", "variable", "model", "arm", "error", "absolute", "squared"],
    )
    table = frame.groupby(["day", "variable", "model", "arm"]).agg(
        n=("error", "size"),
        mae=("absolute", "mean"),
        bias=("error", "mean"),
        rmse=("squared", "mean"),
    )
    table.rmse = table.rmse**0.5
    return table


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive")
    p.add_argument("origin", type=datetime.fromisoformat)
    p.add_argument("folder", type=Path)
    p.add_argument(
        "mode", choices=["freeze", "verify", "score", "score-wind", "collect"]
    )
    p.add_argument("--references", type=Path)
    a = p.parse_args()
    if a.mode == "collect":
        print(collect(a.origin, a.folder))
        raise SystemExit(0)
    runs, evidence = sources(a.origin, a.folder)
    rows = predictions(a.origin, runs, load_models(a.archive))
    meta = manifest(a.origin, evidence, rows)
    now = datetime.now(UTC)
    path = a.folder / a.origin.strftime("%Y%m%dT%HZ.lock.json")
    check(path, meta, now, a.mode == "freeze")
    if a.mode.startswith("score"):
        if not a.references:
            p.error("Expected --references folder")
        late = a.mode == "score-wind"
        print(
            score(rows, late, reference(a.origin, late, a.references, now)).to_csv(),
            end="",
        )
    else:
        print(meta["sha256"], meta["counts"], meta["first"], meta["last"])
