"""Verify the exact original research commitments and audit a CPU replay separately.

The forecast rows are research-only. No re-locking, scoring or promotion here.
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from cycle_review import UTC, check, load_models, manifest, predictions, sha, sources

ROOT = Path(__file__).resolve().parent
PINS = {
    "20261214T18Z": "886e48689366dbec90a73c7e739a7810708950fd23afee1092608e2997554e47",
    "20261215T00Z": "b7f1d4b09ab2659ad487592dd3eb21ff8b0c15c78d5474111962cc544724357d",
}


def compare(original, replay):
    # A one-unit difference in the fourth decimal can occur when the CPU
    # rounds a float32 network output across a decimal boundary.
    changed = 0
    largest = 0
    for old, new in zip(original, replay, strict=True):
        if old == new:
            continue
        if old["model"] != "lstm" or set(old) != set(new):
            raise ValueError("Non-LSTM change or key mismatch")
        if any(old[k] != new[k] for k in old if k not in ("value", "adjusted")):
            raise ValueError("Forecast identity or raw inputs changed")
        for k in ("value", "adjusted"):
            diff = abs(old[k] - new[k])
            if not diff <= 0.000100000001:
                raise ValueError("LSTM replay exceeds one stored decimal unit")
            largest = max(largest, diff)
        changed += 1
    return changed, largest


def audit(archive):
    inputs = ROOT / "validation_retained/20261215"
    models = load_models(archive)
    for name, digest in PINS.items():
        origin = datetime.strptime(name, "%Y%m%dT%HZ").replace(tzinfo=UTC)
        locks = inputs / (name + ".lock.json")
        payload = (ROOT / "locked" / (name + ".json")).read_bytes()
        if sha(payload) != digest:
            raise ValueError("Changed original forecast bytes")
        original = json.loads(payload)
        runs, evidence = sources(origin, inputs)
        check(locks, manifest(origin, evidence, original), datetime.now(UTC))
        current = predictions(origin, runs, models)
        count, delta = compare(original, current)
        exact = manifest(origin, evidence, current)["sha256"] == digest
        print(name, "original SHA256 verified", digest, "replay byte exact", exact,
              "changed LSTM rows", count, "max absolute change", delta)
        if not exact:
            raise ValueError("Replay is not byte exact. Original lock remains mandatory.")


if __name__ == "__main__":
    audit(sys.argv[1])
