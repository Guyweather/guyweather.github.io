"""Compare input representations, never use a reference outcome."""

import sys
from zipfile import ZipFile
import pandas as pd
import numpy as np
from late_audit import extra_runs
from late_wind import wind_model, vector
from single_audit import HOUR, read_runs, HISTORY


def sensitivity(path):
    model = wind_model(path)
    with ZipFile(path) as archive, archive.open("paired.parquet") as f:
        df = pd.read_parquet(f).set_index(
            ["location", "time", "lead"], verify_integrity=True
        )
    data = []
    for sample, runs in (
        ("initial", read_runs(HISTORY)),
        ("replication", extra_runs()),
    ):
        for issue, (_, group) in runs.items():
            for site, row in group.items():
                for lead in (5, 6, 7):
                    if site == "Karasabai" and lead < 7:
                        continue
                    for offset in range(6):
                        i = lead * 24 + offset
                        x = vector(row, i, site, issue + i * HOUR, lead)
                        r = df.loc[(site, row["time"][i], lead)]
                        y = [r.f0, r.f1, r.f2, r.f3] + x[4:]
                        if not np.isfinite(y).all() or (r.lat, r.lon) != tuple(x[5:7]):
                            raise ValueError("Invalid paired inputs")
                        a, b = model([x]), model([y])
                        if not np.isfinite([a, b]).all():
                            raise ValueError("Invalid wind output")
                        diff = abs(max(0, a) - max(0, b))
                        data.append(
                            dict(
                                sample=sample,
                                aligned=offset % 3 == 0,
                                wind=abs(x[3] - y[3]),
                                prediction=diff,
                                changed=round(max(0, a), 4) != round(max(0, b), 4),
                            )
                        )
    return (
        pd.DataFrame(data)
        .groupby(["sample", "aligned"])
        .agg(
            n=("wind", "size"),
            wind_mean=("wind", "mean"),
            wind_max=("wind", "max"),
            changed=("changed", "sum"),
            mlp_mean=("prediction", "mean"),
            mlp_max=("prediction", "max"),
        )
        .round(6)
    )


if __name__ == "__main__":
    table = sensitivity(sys.argv[1])
    print(table.to_string())
    table.to_csv(sys.argv[2])
