"""Offline receipt-bound diagnostic for one pinned cycle. No approval mechanism."""

from datetime import datetime
import json, sys, math
import pandas as pd
from single_audit import (
    HERE,
    HOUR,
    ORIGIN,
    VARIABLES,
    SITES,
    UNITS,
    read_runs,
    HISTORY,
    compare,
)
from late_audit import extra_runs
from phase1_inference import _features, receipt
from cycle_review import sources, load_models, predictions, manifest, check, UTC

ISSUE = ORIGIN + 6 * HOUR
ROOT = HERE / "validation_retained/20261215"
LOCK = ROOT / "20261214T18Z.lock.json"


def records(runs, r):
    last = datetime.fromisoformat(r["valid"])
    site, lead = r["site"], r["nominal_day"]
    rows = []
    for lag in reversed(range(24 if r["model"] == "lstm" else 1)):
        valid = last - lag * HOUR
        cycle = valid.replace(hour=6 * (valid.hour // 6)) - 24 * lead * HOUR
        received, group = runs[cycle]
        i = int((valid - cycle) / HOUR)
        h = group[site]
        if h["time"][i] != valid.strftime("%Y-%m-%dT%H:%M"):
            raise ValueError("Unmatched source hour")
        rows.append(
            dict(
                source="gfs_seamless",
                location=site,
                previous_day=lead,
                issued=cycle,
                valid=valid,
                available=received,
                units=UNITS,
                raw={v: h[v][i] for v in VARIABLES},
            )
        )
    return rows


def explicit_inputs(rows, run, allowed, cutoff):
    if run["model"] not in ("lstm", "mlp"):
        raise ValueError("Raw target")
    site, lead = run["site"], run["nominal_day"]
    last = datetime.fromisoformat(run["valid"])
    delta = (last - ISSUE) / HOUR - 24 * lead
    j = VARIABLES.index(run["variable"])
    if (
        site not in SITES
        or lead not in range(1, 8)
        or delta not in (range(6) if lead <= 4 else (0, 3))
        or (
            j == 3 and (run["model"] != "mlp" or site == "Karasabai" and lead in (5, 6))
        )
        or (j != 3 and (j not in (0, 2) or lead > 4 or run["model"] != "lstm"))
        or len(rows) != (1 if j == 3 else 24)
        or not ISSUE <= cutoff < last
    ):
        raise ValueError("Outside experiment")
    vectors = []
    for lag, row in zip(reversed(range(len(rows))), rows, strict=True):
        valid = last - lag * HOUR
        issue = row["issued"]
        if (
            receipt(row) not in allowed
            or row["location"] != site
            or row["previous_day"] != lead
            or row["source"] != "gfs_seamless"
            or row["units"] != UNITS
            or row["valid"] != valid
            or issue.hour % 6
            or issue.minute
            or issue.second
            or issue.microsecond
            or (valid - issue) / HOUR - 24 * lead not in range(6)
            or not issue <= row["available"] <= cutoff
            or row["available"] >= valid
        ):
            raise ValueError("Receipt, interval or availability mismatch")
        h = math.tau * valid.hour / 24
        d = math.tau * valid.timetuple().tm_yday / 365.25
        vectors.append(
            [row["raw"][v] for v in VARIABLES]
            + [
                lead,
                SITES[site]["lat"],
                SITES[site]["lon"],
                math.sin(h),
                math.cos(h),
                math.sin(d),
                math.cos(d),
            ]
        )
    return vectors


def verify(archive):
    runs, evidence = sources(ISSUE, ROOT)
    models = load_models(archive)
    targets = predictions(ISSUE, runs, models)
    check(LOCK, manifest(ISSUE, evidence, targets), datetime.now(UTC))
    cutoff = runs[ISSUE][0]
    samples = [(r, records(runs, r)) for r in targets if r["model"] != "raw"]
    # Reconstructed from committed sources, never independent provider authentication.
    allowed = frozenset(receipt(row) for _, seq in samples for row in seq)
    results = []
    for r, seq in samples:
        x = explicit_inputs(seq, r, allowed, cutoff)
        j = VARIABLES.index(r["variable"])
        y = models[j](x)
        if not math.isfinite(y):
            raise ValueError("Bad output")
        if j == 2:
            y = max(0.0, min(100.0, y))
        if j == 3:
            y = max(0.0, y)
        if x[-1][j] != r["raw"] or round(y, 4) != r["value"]:
            raise ValueError("Prediction mismatch")
        try:
            legacy = _features(seq, cutoff, allowed)
        except ValueError as exc:
            if str(exc) != "Lead outside candidate window":
                raise
            status = "outside_window"
        else:
            if legacy != x:
                raise ValueError("Feature disagreement")
            status = "compatible"
        results.append((r["model"], r["nominal_day"], status))
    print(
        pd.DataFrame(results, columns=["model", "lead", "legacy"])
        .value_counts()
        .sort_index()
    )
    print(len(allowed), "unique input records;", len(samples), "reproduced values")


def alignment(archive):
    runs = {**read_runs(HISTORY), **extra_runs()}
    data = compare(archive, runs)
    out = []
    for label, offsets in [("preceding", range(-5, 1)), ("following", range(6))]:
        x = data[data.delta.isin(offsets)]
        for lead, g in x.groupby("lead"):
            out.append(
                dict(
                    window=label,
                    lead=lead,
                    n=len(g),
                    exact=g.exact.sum(),
                    within=g.within.sum(),
                )
            )
    return pd.DataFrame(out)


if __name__ == "__main__":
    verify(sys.argv[1])
    frame = alignment(sys.argv[1])
    print(frame.to_string(index=False))
    frame.to_csv(sys.argv[2], index=False)
