"""Double precision evaluation of saved LSTM weights for portable CSVs.

Retain and check the float32 production-format replay on every eligible row.
Only the diagnostic replay changes precision. The saved network is unchanged.
"""

from pathlib import Path
import pandas as pd
from paired_export import VARIABLES
import numpy as np
import torch
from run_lstm_export import LSTM, predict
from ai_sequence import contiguous_windows
from paired_export import FEATURES


def checked_predict(frame, checkpoint, variable, *, check_archive=False):
    original, used = predict(frame, checkpoint, variable)
    model = LSTM(len(FEATURES))
    model.load_state_dict(checkpoint["state"])
    model.double().eval()
    result = frame["f" + str(variable)].to_numpy(dtype=float).copy()
    mask = np.zeros(len(frame), dtype=bool)
    with torch.inference_mode():
        for _, g in frame.groupby(["split", "location", "lead"], sort=False):
            g = g.sort_values("time")
            if len(g) < 24:
                continue
            x = g[FEATURES].to_numpy(dtype=np.float64)
            x = (x - checkpoint["mean"]) / checkpoint["scale"]
            seq = (
                torch.from_numpy(np.ascontiguousarray(x))
                .unfold(0, 24, 1)
                .transpose(1, 2)
            )
            starts = np.flatnonzero(contiguous_windows(g.time.to_numpy(), 24))
            for i in range(0, len(starts), 1024):
                chunk = starts[i : i + 1024]
                values = model(seq[chunk]).numpy() * checkpoint["ys"] + checkpoint["ym"]
                if not np.isfinite(values).all():
                    raise ValueError("Invalid LSTM result")
                rows = g.index.to_numpy()[chunk + 23]
                result[rows] = values
                mask[rows] = True
    if variable == 2:
        result[mask] = np.clip(result[mask], 0, 100)
    elif variable in (1, 3):
        result[mask] = np.maximum(result[mask], 0)
    # Keep the native float32 metrics check against the previous replay.
    if check_archive:
        if len(frame) != 42 * (3624 + 4272):
            raise ValueError("Unexpected native replay coverage")
        baseline = pd.read_csv(Path(__file__).with_name("phase1_float32.csv"))
        key = VARIABLES[variable]
        expected = baseline[
            (baseline.variable == key) & (baseline.model == "lstm")
        ].iloc[0]
        errors = np.abs(original - frame[key].to_numpy())
        test = frame.split.to_numpy() == "test"
        np.testing.assert_allclose(
            [
                errors[~test].mean(),
                errors[test].mean(),
                np.sqrt((errors[test] ** 2).mean()),
            ],
            [expected.validation_mae, expected.test_mae, expected.test_rmse],
            atol=1e-6,
            rtol=0,
        )
    np.testing.assert_array_equal(mask, used)
    np.testing.assert_array_equal(result[~mask], original[~mask])
    np.testing.assert_allclose(result, original, atol=1e-4, rtol=1e-5)
    print(
        "LSTM max absolute difference",
        variable,
        float(np.max(np.abs(original - result))),
        flush=True,
    )
    return result, mask
