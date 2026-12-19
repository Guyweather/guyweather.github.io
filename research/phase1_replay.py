"""Reproduce retained artifact metrics. Diagnostic use only, no issuance claims."""

import os
import sys, tempfile, zipfile, hashlib

# Keep the command-line replay on a common x86 CPU path. Different oneDNN
# kernels can round float32 LSTM outputs differently at CSV precision.
# Do not change the calling application's environment on library import.
if __name__ == "__main__":
    os.environ["ONEDNN_MAX_CPU_ISA"] = "AVX2"
    os.environ["ATEN_CPU_CAPABILITY"] = "avx2"
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from paired_export import MODELS, VARIABLES, FEATURES, export_pairs
from phase1_inference import _load

PIN = "e27c85e99192d3170a5c4f1b1b0b7c1fb96a9154bf20eacf1f402f8c3ca5d723"


def site_errors(pairs, variable, used):
    """Paired MAE by site and nominal lead, with the original pooled validation choice."""
    columns = ["raw_gfs", *MODELS, "lstm"]
    keys = ["location", "lead", "split"]
    if pairs.duplicated(keys[:2] + ["time"]).any():
        raise ValueError("Duplicate valid time")
    errors = pairs[columns].sub(pairs.observed, axis=0).abs()
    if not np.isfinite(errors.to_numpy()).all():
        raise ValueError("Unpaired or nonfinite errors")
    choice = errors.loc[pairs.split == "validation"].mean().idxmin()
    grouped = errors.assign(**{k: pairs[k] for k in keys}, fallback=~used).groupby(keys)
    result = grouped[columns].mean()
    result["rows"] = grouped.size()
    result["lstm_raw_rows"] = grouped.fallback.sum()
    result["variable"] = variable
    result["pooled_validation_choice"] = choice
    result["choice_mae"] = result[choice]
    result["mae_reduction"] = result.raw_gfs - result.choice_mae
    return result.reset_index()


def replay(root, site_path=None):
    import torch
    from replay_precision import checked_predict as predict
    df = pd.read_parquet(root / "paired.parquet")
    original = pd.read_csv(root / "metrics.csv").set_index(["variable", "model"])
    print("Rows", len(df), "incomplete", df.isna().any(axis=1).sum(), flush=True)
    report = []
    sites = []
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
        pairs["lstm"], used = predict(x, ck, j, check_archive=True)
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
        sites.append(site_errors(pairs, v, used))
        print(v, "reproduced", flush=True)
    if site_path is not None:
        pd.concat(sites, ignore_index=True).to_csv(
            site_path, index=False, float_format="%.8f"
        )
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
        replay(Path(tmp), sys.argv[3] if len(sys.argv) > 3 else None).to_csv(
            sys.argv[2], index=False, float_format="%.7f"
        )
