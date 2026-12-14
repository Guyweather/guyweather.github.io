"""Temperature-only diagnostic. No publication or operational receipt claims."""

from pathlib import Path
from zipfile import ZipFile
import hashlib, json, sys
import numpy as np
import pandas as pd
from eto_window import weather
from november_check import validated_batch, inputs, START, HERE, HOUR, NAMES, VARIABLES
from prospective_check import vector, load_models

DEC = START + 120 * HOUR
ZIP = HERE / "validation_retained/20261214/december.zip"
PIN = "d158a20bb7e3e7ad386b500fc6e928a325ace26a49326db634d404cf39c9f9ac"
KEYS = ["location", "lead"]
ARMS = ["raw", "lstm", "adjusted", "equal"]
DAY = pd.Timedelta(days=1)


def december():
    if hashlib.sha256(ZIP.read_bytes()).hexdigest() != PIN:
        raise ValueError("Wrong December data")
    with ZipFile(ZIP) as z:
        return [
            validated_batch(json.loads(z.read(m + ".json")), m, DEC - 24 * HOUR, 192)
            for m in ("era5", "gfs_seamless")
        ]


def recent(predict):
    old = inputs()
    new = december()
    rows = []
    for site, a, b, c, d in zip(NAMES, *old, *new, strict=True):
        if len({x["elevation"] for x in (a, b, c, d)}) != 1:
            raise ValueError("Elevation mismatch")
        for left, right in ((a, c), (b, d)):
            for k, vals in left["hourly"].items():
                if vals[-24:] != right["hourly"][k][:24]:
                    raise ValueError("November 30 overlap changed")
        for lead in range(1, 8):
            raw = {}
            for v in VARIABLES:
                key = f"{v}_previous_day{lead}"
                raw[v] = b["hourly"][key] + d["hourly"][key][24:]
            times = [START + i * HOUR for i in range(288)]
            xs = [vector(raw, i, site, t, lead) for i, t in enumerate(times)]
            targets = a["hourly"][VARIABLES[0]] + c["hourly"][VARIABLES[0]][24:]
            for i in range(23, len(times)):
                y = predict(xs[i - 23 : i + 1])
                if not -80 < y < 65:
                    raise ValueError("Invalid LSTM result")
                rows.append(
                    (site, lead, times[i].replace(tzinfo=None), xs[i][0], y, targets[i])
                )
    return pd.DataFrame(rows, columns=KEYS + ["time", "f0", "a0", VARIABLES[0]])


def window(d, start, hours):
    stop = start + hours * HOUR
    x = d[(d.time >= start) & (d.time < stop)].copy()
    if (
        len(x) != 42 * hours
        or set(x.location) != set(NAMES)
        or set(x.lead) != set(range(1, 8))
        or not x.time.isin(pd.date_range(start, periods=hours, freq="h")).all()
        or x.duplicated(KEYS + ["time"]).any()
        or not np.isfinite(x[["a0", "f0", VARIABLES[0]]].to_numpy()).all()
    ):
        raise ValueError("Incomplete or invalid panel")
    return x


def calibration(history, anchor):
    x = window(history, anchor - 30 * DAY, 336)
    return (
        (x.a0 - x[VARIABLES[0]]).groupby([x.location, x.lead]).mean().rename("offset")
    )


def evaluate(x, offsets):
    d = x.join(offsets, on=KEYS, validate="many_to_one")
    corrected = d.a0 - d.offset
    if not ((corrected > -80) & (corrected < 65)).all():
        raise ValueError("Invalid adjusted temperature")
    result = d[KEYS + ["time"]].copy()
    for arm, y in zip(ARMS, [d.f0, d.a0, corrected, (d.f0 + d.a0) / 2], strict=True):
        result[arm] = y - d[VARIABLES[0]]
    return result


def metrics(frame, keys):
    melted = frame.melt(
        id_vars=keys, value_vars=ARMS, var_name="method", value_name="error"
    )
    melted["absolute"] = melted.error.abs()
    melted["square"] = melted.error**2
    stats = melted.groupby(keys + ["method"]).agg(
        n=("error", "size"),
        mae=("absolute", "mean"),
        bias=("error", "mean"),
        rmse=("square", "mean"),
    )
    stats.rmse = np.sqrt(stats.rmse)
    return stats.round(4)


def run(history, fresh, folder):
    anchor = pd.Timestamp("2026-12-01")
    offsets = calibration(history, anchor)
    frames = []
    for label, start, hours in [
        ("december", anchor, 168),
        ("november", anchor - 120 * HOUR + 23 * HOUR, 97),
    ]:
        frames.append(
            evaluate(window(fresh, start, hours), offsets).assign(period=label)
        )
    sample = pd.concat(frames)
    historical = []
    start = anchor - 5 * DAY - 7 * DAY
    while start - 30 * DAY >= pd.Timestamp("2026-06-02"):
        historical.append(
            evaluate(window(history, start, 168), calibration(history, start)).assign(
                period=str(start.date())
            )
        )
        start -= 7 * DAY
    if len(historical) != 21:
        raise ValueError("Unexpected historical coverage")
    pooled = metrics(pd.concat([sample, *historical]), ["period"])
    groups = metrics(sample, ["period", *KEYS])
    print(pooled.loc[["november", "december"]])
    print(pooled.mae.unstack().drop(["december", "november"]).mean())
    folder.mkdir(exist_ok=False)
    offsets.round(6).to_csv(folder / "offsets.csv")
    pooled.to_csv(folder / "periods.csv")
    groups.to_csv(folder / "groups.csv")


if __name__ == "__main__":
    run(weather(sys.argv[1]), recent(load_models(sys.argv[1])[0]), Path(sys.argv[2]))
