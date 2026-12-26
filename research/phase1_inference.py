"""Offline shadow inference. Only load trusted local train.py output.

Model pins and issuance receipts are supplied separately by the reviewer,
never by the forecast payload. No default approvals or publication path.
"""

from datetime import timedelta
from hashlib import sha256
from io import BytesIO
import json
from math import isfinite
from pathlib import Path

from ai_promotion import MODELS, LOCATIONS
from forecast_features import FEATURES, VARIABLES, UNITS, vector


def receipt(row):
    """Stable identifier for an independently reconciled forecast record."""
    data = {k: row[k] for k in ("source", "location", "units", "raw", "previous_day")}
    for k in ("issued", "available", "valid"):
        data[k] = row[k].isoformat()
    return sha256(
        json.dumps(
            data, sort_keys=True, allow_nan=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _features(rows, as_of, receipts):
    last = rows[-1]
    result = []
    for i, row in enumerate(rows):
        if receipt(row) not in receipts:
            raise ValueError("unverified issuance")
        if i and (
            row["valid"] - rows[i - 1]["valid"] != timedelta(hours=1)
            or row["issued"] < rows[i - 1]["issued"]
            or row["location"] != last["location"]
            or row["previous_day"] != last["previous_day"]
        ):
            raise ValueError("inconsistent sequence")
        # History may have elapsed, but each forecast must have been available
        # before its own valid hour AND by the present decision time.
        cutoff = (
            as_of
            if row is last
            else min(as_of, row["valid"] - timedelta(microseconds=1))
        )
        x = vector(row, cutoff)
        if not -80 < x[0] < 65:
            raise ValueError("invalid temperature")
        result.append(x)
    return result


def fixed_projection(hidden, weight, bias):
    """One-row float32 output layer, matching the original CPU sum order.

    The locked model has exactly 16 hidden units. Separate multiply/add
    operations prevent fused instructions and CPU-specific BLAS reductions.
    The order was recovered with cancellation probes, not forecast values.
    """
    import numpy as np

    if hidden.shape != (16,) or weight.shape != (16,):
        raise ValueError("Expected a single 16-unit projection")
    terms = np.multiply(hidden, weight, dtype=np.float32)
    # Four scalar terms, two groups of four lanes, four scalar terms.
    partial = ((terms[0] + terms[1]) + terms[2]) + terms[3]
    lanes = terms[4:8].copy()
    lanes[0] += partial
    lanes += terms[8:12]
    total = (lanes[0] + lanes[2]) + (lanes[1] + lanes[3])
    for value in terms[12:]:
        total += value
    return total + np.float32(bias)


def _load_lstm(data):
    import numpy as np
    import torch
    from run_lstm_export import LSTM

    # Legacy train.py stores NumPy arrays. Only externally pinned local files
    # are eligible for deserialization, as with joblib.
    ck = torch.load(data, map_location="cpu", weights_only=False)
    n = len(FEATURES)
    mean, scale = (np.asarray(ck[k], dtype=float) for k in ("mean", "scale"))
    ym, ys = float(ck["ym"]), float(ck["ys"])
    if (
        ck["sequence_length"] != 24
        or mean.shape != (n,)
        or scale.shape != (n,)
        or not np.isfinite(mean).all()
        or not np.isfinite(scale).all()
        or (scale <= 0).any()
        or not isfinite(ym)
        or not isfinite(ys)
        or ys <= 0
    ):
        raise ValueError("bad scaling")
    model = LSTM(n)
    model.load_state_dict(ck["state"], strict=True)
    model.eval()
    head_weight = model.head.weight.detach()[0].numpy()
    head_bias = model.head.bias.detach()[0].item()

    def predict(xs):
        x = np.asarray(xs, dtype=np.float32)
        with torch.inference_mode():
            z = torch.tensor((x - mean) / scale, dtype=torch.float32).unsqueeze(0)
            last = model.rnn(z)[0][0, -1].numpy()
            projection = fixed_projection(last, head_weight, head_bias)
            return (torch.tensor(projection, dtype=torch.float32) * ys + ym).item()

    return predict


def _load(root, variable, family, digest):
    if variable not in VARIABLES or family not in MODELS:
        raise ValueError("unknown model")
    suffix = "pt" if family == "lstm" else "joblib"
    path = Path(root) / f"{variable}_{family}.{suffix}"
    payload = path.read_bytes()
    if sha256(payload).hexdigest() != digest:
        raise ValueError("artifact digest mismatch")
    stream = BytesIO(payload)
    if family == "lstm":
        return _load_lstm(stream)
    import joblib

    model = joblib.load(stream)
    if model.n_features_in_ != len(FEATURES):
        raise ValueError("feature mismatch")

    def predict(xs):
        output = model.predict(xs)
        if output.shape != (1,):
            raise ValueError("bad output shape")
        return float(output[0])

    return predict


class Shadow:
    """Pins keyed by (site, variable, previous_day) -> (family, SHA256)."""

    def __init__(self, root, pins, receipts):
        self.root, self.pins = root, dict(pins)
        self.receipts = frozenset(receipts)
        self.cache = {}

    def forecast(self, rows, as_of):
        """Apply Phase 1 exclusions before any model is loaded.

        The raw feed is always separate. No shadow result is actionable.
        predict() remains available for research comparisons of excluded models.
        """
        feed = Shadow(self.root, {}, ())
        result = {}
        for variable in VARIABLES:
            raw = feed.predict(rows, as_of, variable)
            result[variable] = raw
            if raw["raw"] is None:
                continue
            site = rows[-1].get("location")
            lead = rows[-1].get("previous_day")
            if variable == "precipitation":
                raw["reason"] = "raw rainfall"
            elif (
                type(site) is not str
                or site not in LOCATIONS
                or type(lead) is not int
                or not 1 <= lead <= 7
            ):
                raw["reason"] = "outside correction scope"
            elif (
                site == "Karasabai" and variable == "wind_speed_10m" and lead in (5, 6)
            ):
                raw["reason"] = "raw wind at excluded site and lead"
            else:
                result[variable] = self.predict(rows, as_of, variable)
        return result

    def predict(self, rows, as_of, variable):
        if variable not in VARIABLES:
            raise ValueError("unknown variable")
        out = dict(
            variable=variable,
            raw=None,
            candidate=None,
            publication_allowed=False,
            reason="invalid raw input",
        )
        try:
            row = rows[-1]
            raw = row["raw"][variable]
            if (
                row["units"] != UNITS
                or row["source"] != "gfs_seamless"
                or type(raw) not in (int, float)
                or not isfinite(raw)
                or not row["issued"] <= row["available"] <= as_of < row["valid"]
                or any(
                    t.utcoffset() != timedelta(0)
                    for t in (row["issued"], row["available"], as_of, row["valid"])
                )
                or (not -80 < raw < 65 if variable == VARIABLES[0] else raw < 0)
                or (variable == VARIABLES[2] and raw > 100)
            ):
                return out
            out.update(raw=raw, reason="no scoped model")
            scope = (row["location"], variable, row["previous_day"])
            if scope not in self.pins:
                return out
            family, digest = self.pins[scope]
            out["reason"] = "unverified or incomplete forecast history"
            size = 24 if family == "lstm" else 1
            if len(rows) < size:
                return out
            x = _features(rows[-size:], as_of, self.receipts)
            key = variable, family, digest
            out["reason"] = "artifact unavailable or inconsistent"
            if key not in self.cache:
                self.cache[key] = _load(self.root, *key)
            out["reason"] = "invalid prediction"
            y = self.cache[key](x)
            if not isfinite(y) or (variable == VARIABLES[0] and not -80 < y < 65):
                return out
            if variable != VARIABLES[0]:
                y = max(0.0, y)
            if variable == VARIABLES[2]:
                y = min(100.0, y)
            out.update(candidate=y, model=family, sha256=digest, reason="shadow only")
        except Exception as exc:
            # Isolate model/runtime faults, preserving the raw channel and a
            # diagnostic class without exposing local paths or payloads.
            out["error"] = type(exc).__name__
        return out
