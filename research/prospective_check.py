"""Sealed research-only forecast cohort. No publication or operational receipts."""

import hashlib, json, math, sys, tempfile
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile
from single_collect import UTC, HOUR, NAMES, SITES, VARIABLES
from phase1_inference import _load

HERE = Path(__file__).parent
ORIGIN = datetime(2026, 12, 14, 12, tzinfo=UTC)

AS_OF = datetime(2026, 12, 14, 20, 25, tzinfo=UTC)
LOCK = HERE / "prospective_lock.json"
FAMILIES = {0: "lstm", 2: "lstm", 3: "mlp"}


def vector(row, idx, site, valid, lead):
    h = math.tau * valid.hour / 24
    d = math.tau * valid.timetuple().tm_yday / 365.25
    return [row[k][idx] for k in VARIABLES] + [
        lead,
        SITES[site]["lat"],
        SITES[site]["lon"],
        math.sin(h),
        math.cos(h),
        math.sin(d),
        math.cos(d),
    ]


def window(runs, site, lead, offset, *, origin=ORIGIN, cutoff=AS_OF):
    """Separate research adapter for sampled six-hour blocks, days 1 through 4."""
    if site not in NAMES or lead not in range(1, 5) or offset not in range(6):
        raise ValueError("Outside sampled scope")
    last = origin + (24 * lead + offset) * HOUR
    vectors = []
    for lag in reversed(range(24)):
        valid = last - lag * HOUR
        issue = valid - ((24 * lead) + valid.hour % 6) * HOUR
        received, group = runs[issue]
        if not issue <= received <= cutoff or not cutoff < last:
            raise ValueError("Unavailable cycle")
        if received >= valid:
            vectors = []
            continue
        row = group[site]
        idx = 24 * lead + valid.hour % 6
        if row["time"][idx] != valid.strftime("%Y-%m-%dT%H:%M"):
            raise ValueError("Misaligned history")
        vectors.append(vector(row, idx, site, valid, lead))
    if not vectors:
        raise ValueError("No timely forecast")
    return last, vectors


def build(runs, models, *, origin=ORIGIN, cutoff=AS_OF):
    output = []
    for site in NAMES:
        for lead in range(1, 5):
            for offset in range(6):
                valid, x = window(
                    runs, site, lead, offset, origin=origin, cutoff=cutoff
                )
                for j, variable in enumerate(VARIABLES):
                    raw = x[-1][j]
                    family = FAMILIES.get(j)
                    if family == "lstm" and len(x) != 24:
                        family = None
                    y = models[j](x if family == "lstm" else x[-1:]) if family else raw
                    if not math.isfinite(y) or (j == 0 and not -80 < y < 65):
                        raise ValueError("Invalid output")
                    if j == 2:
                        y = min(100.0, max(0.0, y))
                    if j == 3:
                        y = max(0.0, y)
                    output.append(
                        dict(
                            site=site,
                            valid=valid.isoformat(),
                            nominal_day=lead,
                            variable=variable,
                            raw=raw,
                            model=family or "raw",
                            value=round(y, 4),
                        )
                    )
    return output


def seal(rows):
    return dict(
        sha256=hashlib.sha256(
            json.dumps(
                rows, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()
        ).hexdigest(),
        as_of=AS_OF.isoformat(),
        cycle=ORIGIN.isoformat(),
        first=min(r["valid"] for r in rows),
        last=max(r["valid"] for r in rows),
        counts={k: sum(r["model"] == k for r in rows) for k in ("lstm", "mlp", "raw")},
        publication_allowed=False,
    )


def load_models(path):
    from single_audit import PIN
    import torch, pandas as pd

    torch.set_num_threads(1)
    pins = (
        pd.read_csv(HERE / "phase1_replay.csv").set_index(["variable", "model"]).sha256
    )
    with Path(path).open("rb") as f, tempfile.TemporaryDirectory() as tmp:
        if hashlib.file_digest(f, "sha256").hexdigest() != PIN:
            raise ValueError("Archive mismatch")
        models = {}
        with ZipFile(f) as z:
            for j, m in FAMILIES.items():
                v = VARIABLES[j]
                filename = v + "_" + m + (".pt" if m == "lstm" else ".joblib")
                (Path(tmp) / filename).write_bytes(z.read(filename))
                models[j] = _load(tmp, v, m, pins.loc[(v, m)])
        return models


def forecasts(path):
    if path is None:
        from cohort_detail import validate
        rows = json.loads((HERE / "sealed_dec14.json").read_bytes())
        validate(rows)
        if seal(rows) != json.loads(LOCK.read_bytes()):
            raise ValueError("Lock mismatch")
        return rows
    from single_audit import read_runs, PROSPECTIVE
    return build(read_runs(PROSPECTIVE), load_models(path))


def score(rows, references):
    """References map (site, UTC valid ISO string, variable) to matching ERA5 units."""
    if seal(rows) != json.loads(LOCK.read_text()):
        raise ValueError("Predictions differ from lock")
    return paired_errors(rows, references)


def paired_errors(rows, references):
    import pandas as pd

    records = []
    for r in rows:
        key = r["site"], r["valid"], r["variable"]
        y = references[key]
        if type(y) not in (int, float) or not math.isfinite(y):
            raise ValueError("Invalid reference")
        records.append(
            {**r, "raw_error": abs(y - r["raw"]), "error": abs(y - r["value"])}
        )
    return (
        pd.DataFrame(records)
        .groupby(["variable", "model", "nominal_day"])
        .agg(n=("error", "size"), raw_mae=("raw_error", "mean"), mae=("error", "mean"))
    )


if __name__ == "__main__":
    predictions = forecasts(sys.argv[1])
    digest = seal(predictions)
    if sys.argv[2] == "freeze":
        if datetime.now(UTC) >= datetime.fromisoformat(digest["first"]):
            raise ValueError("Too late to freeze")
        with LOCK.open("x") as f:
            json.dump(digest, f, indent=2)
    elif sys.argv[2] != "verify" or digest != json.loads(LOCK.read_text()):
        raise ValueError("Cannot verify cohort")
    print(digest)
