"""Bounded offline refits. No registry access, model selection, or live release."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import sys
import warnings

import joblib
import numpy as np
import pandas as pd
import torch
from lightgbm import LGBMRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor
from monthly_rehearsal import complete, data, windows, GAP, FEATURES, VARIABLES
from run_lstm_export import LSTM

FAMILIES = ("ridge", "random_forest", "xgboost", "lightgbm", "mlp", "lstm")


def tabular():
    return [
        Ridge(),
        RandomForestRegressor(n_estimators=60, max_depth=15, n_jobs=1, random_state=42),
        XGBRegressor(n_estimators=150, max_depth=6, n_jobs=1, random_state=42),
        LGBMRegressor(n_estimators=150, n_jobs=1, verbosity=-1, random_state=42),
        make_pipeline(StandardScaler(), MLPRegressor(
            hidden_layer_sizes=(64, 32), max_iter=40, random_state=42)),
    ]


def panel(frame, start, end):
    # complete enforces one row per hour for each of 42 site and lead groups.
    rows = complete(frame, start, end)
    x = rows[FEATURES].to_numpy(dtype=float).reshape(42, -1, len(FEATURES))
    seq = np.lib.stride_tricks.sliding_window_view(x, 24, axis=1)
    seq = seq.transpose(0, 1, 3, 2).reshape(-1, 24, len(FEATURES))
    y = rows[VARIABLES].to_numpy(dtype=float).reshape(42, -1, 4)[:, 23:].reshape(-1, 4)
    return seq, y


def recurrent(x, y):
    torch.manual_seed(42)
    scale = StandardScaler().fit(x.reshape(-1, len(FEATURES)))
    inputs = torch.tensor((x-scale.mean_)/scale.scale_, dtype=torch.float32)
    mean, sd = float(y.mean()), float(y.std()) or 1.
    targets = torch.tensor((y-mean)/sd, dtype=torch.float32)
    model = LSTM(len(FEATURES))
    optim = torch.optim.AdamW(model.parameters(), lr=.001)
    for _ in range(8):
        for batch in torch.randperm(len(y)).split(512):
            optim.zero_grad()
            loss = (model(inputs[batch])-targets[batch]).square().mean()
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite training loss")
            loss.backward()
            optim.step()
    return model.eval(), scale, mean, sd


def predict(model, x, j, family):
    if family == "lstm":
        net, scaler, mean, sd = model
        with torch.no_grad():
            inputs = torch.tensor((x-scaler.mean_)/scaler.scale_, dtype=torch.float32)
            p = torch.cat([net(chunk) for chunk in inputs.split(512)]).numpy()*sd+mean
    else:
        values = x[:, -1]
        if family == "lightgbm":
            values = pd.DataFrame(values, columns=model.feature_name_)
        p = model.predict(values)
    if p.shape != (len(x),) or not np.isfinite(p).all():
        raise ValueError("Invalid predictions")

    return p if j == 0 else np.clip(p, 0, 100 if j == 2 else np.inf)


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def verify_bundle(folder, version, pins):
    manifest = folder / version / "manifest.json"
    if digest(manifest) != pins[version]:
        raise ValueError("Unexpected manifest")
    files = json.loads(manifest.read_bytes())
    if set(files) != {f"{v}-{f}" for v in VARIABLES for f in FAMILIES}:
        raise ValueError("Incomplete registry")
    for name, sha in files.items():
        if digest(manifest.parent / name) != sha:
            raise ValueError("Corrupt artifact")


def activate(folder, version, pins):
    # Exercise pointer switching only inside a disposable test directory.
    verify_bundle(folder, version, pins)
    pending = folder / "pending"
    pending.write_text(version)
    pending.replace(folder / "active")


def rehearse(archive, *, retain=None):
    torch.set_num_threads(1)
    d = data(archive)
    results, pins = [], {}
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for month in ("2025-11", "2025-12"):
            end, v0, v1, h0, h1 = windows(pd.Timestamp(month, tz="UTC"))
            if min(v0-end, h0-v1) < GAP:
                raise ValueError("Insufficient embargo")
            x, y = panel(d, end-pd.Timedelta(days=15), end)
            tests = [panel(d, a, b) for a, b in [(v0,v1), (h0,h1)]]
            root = folder / month
            root.mkdir()
            files = {}
            for j, variable in enumerate(VARIABLES):
                for family, estimator in zip(FAMILIES, tabular()+[None], strict=True):
                    with warnings.catch_warnings(record=True) as logged:
                        warnings.simplefilter("always", ConvergenceWarning)
                        model = (recurrent(x, y[:,j]) if family == "lstm" else
                                 estimator.fit(x[:, -1], y[:,j]))
                    converged = not any(issubclass(w.category, ConvergenceWarning) for w in logged)
                    path = root / f"{variable}-{family}"
                    joblib.dump(model, path)
                    files[path.name] = digest(path)
                    # Reload only the model written here, in our temporary directory.
                    restored = joblib.load(path)
                    metrics, rejected = [], []
                    for sample, observed in tests:
                        pred = predict(restored, sample, j, family)
                        np.testing.assert_array_equal(pred, predict(model, sample, j, family))
                        invalid = (pred <= -80) | (pred >= 65) if j == 0 else np.zeros(len(pred), bool)
                        rejected.append(int(invalid.sum()))
                        if invalid.any():
                            print(month, family, variable, "rejected", invalid.sum(), pred.min(), pred.max(), flush=True)
                            raw = sample[:, -1, j]
                            if ((raw <= -80) | (raw >= 65)).any():
                                raise ValueError("Invalid fallback")
                            pred = np.where(invalid, raw, pred)
                        metrics.append(float(np.abs(pred-observed[:,j]).mean()))
                    results.append(dict(month=month, variable=variable, family=family,
                        training=len(x), validation=len(tests[0][0]), holdout=len(tests[1][0]),
                        validation_mae=metrics[0], holdout_mae=metrics[1],
                        validation_raw_fallback=rejected[0], holdout_raw_fallback=rejected[1],
                        convergence_warning=not converged, issuance_verified=False,
                        publication_allowed=False))
                print(month, variable, "six families round-tripped", flush=True)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps(files, sort_keys=True))
            pins[month] = digest(manifest)
            activate(folder, month, pins)
        if retain is not None:
            retain(folder, pins.copy(), pd.DataFrame(results))
        first, last = pins
        assert (folder / "active").read_text() == last
        activate(folder, first, pins)
        (folder / last / "temperature_2m-lstm").write_bytes(b"corrupt")
        try:
            activate(folder, last, pins)
        except ValueError as exc:
            if str(exc) != "Corrupt artifact":
                raise
        else:
            raise AssertionError("Corruption not detected")
        assert (folder / "active").read_text() == first
        print("PASS complete rollback and corrupted candidate rejection")
    return pd.DataFrame(results)


if __name__ == "__main__":
    rehearse(sys.argv[1]).to_csv(sys.argv[2], index=False, mode="x")
