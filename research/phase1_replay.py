"""Reproduce retained artifact metrics. Diagnostic use only, no issuance claims."""

import sys, tempfile, zipfile, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import joblib, torch
from paired_export import MODELS, VARIABLES, FEATURES, export_pairs
from run_lstm_export import predict
from phase1_inference import _load

PIN = "e27c85e99192d3170a5c4f1b1b0b7c1fb96a9154bf20eacf1f402f8c3ca5d723"


def replay(root):
    df = pd.read_parquet(root / "paired.parquet")
    original = pd.read_csv(root / "metrics.csv").set_index(["variable", "model"])
    print("Rows", len(df), "incomplete", df.isna().any(axis=1).sum(), flush=True)
    report = []
    for j, v in enumerate(VARIABLES):
        paths = {m: root / f"{v}_{m}.joblib" for m in MODELS}
        paths["lstm"] = root / f"{v}_lstm.pt"
        models = {m: joblib.load(paths[m]) for m in MODELS}
        pairs = export_pairs(df, v, models)
        del models
        t = pairs.time.dt
        x = df.loc[pairs.index].copy()
        x["hs"] = np.sin(2 * np.pi * t.hour / 24)
        x["hc"] = np.cos(2 * np.pi * t.hour / 24)
        x["ds"] = np.sin(2 * np.pi * t.dayofyear / 365.25)
        x["dc"] = np.cos(2 * np.pi * t.dayofyear / 365.25)
        x["time"] = pairs.time.dt.tz_convert("UTC").dt.tz_localize(None)
        x["split"] = pairs.split
        x = x.reset_index(drop=True)
        pairs = pairs.reset_index(drop=True)
        ck = torch.load(paths["lstm"], weights_only=False, map_location="cpu")
        pairs["lstm"], used = predict(x, ck, j)
        if pairs.groupby(["location", "lead", "split"]).ngroups != 84:
            raise ValueError("Missing site, lead or split")
        for m in ["raw_gfs", *paths]:
            digest = ""
            if m in paths:
                digest = hashlib.sha256(paths[m].read_bytes()).hexdigest()
                single = _load(root, v, m, digest)
                n = 24 if m == "lstm" else 1
                if not used[-1]:
                    raise ValueError("No contiguous final sample")
                value = single(x[FEATURES].tail(n).values.tolist())
                if j:
                    value = max(0, value)
                if j == 2:
                    value = min(100, value)
                np.testing.assert_allclose(
                    value, pairs[m].iloc[-1], atol=1e-4, rtol=1e-5
                )
                del single
            ref = original.loc[(v, m)]
            errors = (pairs[m] - pairs.observed).abs()
            test = pairs.split == "test"
            vals = [
                errors[~test].mean(),
                errors[test].mean(),
                np.sqrt((errors[test] ** 2).mean()),
            ]
            expected = [ref.validation_mae, ref.test_mae, ref.test_rmse]
            if test.sum() != ref.n_test:
                raise ValueError("Sample count mismatch")
            np.testing.assert_allclose(vals, expected, rtol=1e-5, atol=1e-5)
            report.append(
                [
                    v,
                    m,
                    *vals,
                    int(test.sum()),
                    int((~used & test).sum()) if m == "lstm" else 0,
                    digest,
                ]
            )
        print(v, "reproduced", flush=True)
    return pd.DataFrame(
        report,
        columns=[
            "variable",
            "model",
            "validation_mae",
            "test_mae",
            "test_rmse",
            "test_rows",
            "lstm_raw_fallback_rows",
            "sha256",
        ],
    )


if __name__ == "__main__":
    archive = Path(sys.argv[1])
    with archive.open("rb") as f, tempfile.TemporaryDirectory() as tmp:
        if hashlib.file_digest(f, "sha256").hexdigest() != PIN:
            raise ValueError("Unexpected training run archive")
        with zipfile.ZipFile(f) as z:
            z.extractall(tmp)
        replay(Path(tmp)).to_csv(sys.argv[2], index=False, float_format="%.7f")
