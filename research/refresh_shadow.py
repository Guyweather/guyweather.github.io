"""Candidate-only six-hour wind checks. No feedback to the farmer interface."""

from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from field_refresh import HOUR, VARIABLES, UTC
from forecast_features import UNITS
from phase1_inference import Shadow, receipt

WIND = VARIABLES[3]
DIGEST = "69cd3a00a64c5ab0d316225720753203d719b15846235cb52e687a00202fab22"


def endpoints(snapshot):
    # Only the exact 24d boundary satisfies both the existing operational
    # window and the explicit-cycle comparison. Never interpolate a lead.
    for name, site in snapshot.sites.items():
        for lead in range(1, 8):
            valid = snapshot.issue + lead * 24 * HOUR
            temperature, humidity, wind = site["weather"][valid]
            yield dict(
                location=name,
                issued=snapshot.issue,
                available=snapshot.received,
                valid=valid,
                previous_day=lead,
                source="gfs_seamless",
                units=UNITS,
                raw=dict(
                    zip(
                        VARIABLES,
                        (temperature, site["raw_rain"][valid], humidity, wind),
                        strict=True,
                    )
                ),
            )


def evaluate(snapshot, archive, as_of):
    if not snapshot.usable(as_of):
        raise ValueError("Expired or future cycle")
    rows = list(endpoints(snapshot))
    filename = WIND + "_mlp.joblib"
    with TemporaryDirectory() as tmp:
        # Read, hash and deserialize the same pinned bytes.
        with ZipFile(archive) as src:
            payload = src.read(filename)
        if sha256(payload).hexdigest() != DIGEST:
            raise ValueError("Wrong wind artifact")
        (Path(tmp) / filename).write_bytes(payload)
        pins = {(r["location"], WIND, r["previous_day"]): ("mlp", DIGEST) for r in rows}
        engine = Shadow(tmp, pins, {receipt(r) for r in rows})
        result = []
        for row in rows:
            values = engine.forecast([row], as_of)
            excluded = row["location"] == "Karasabai" and row["previous_day"] in (5, 6)
            for key, output in values.items():
                if (
                    output["publication_allowed"]
                    or output["raw"] != row["raw"][key]
                    or (output["candidate"] is not None)
                    != (key == WIND and not excluded)
                ):
                    raise ValueError("Inconsistent shadow output")
            wind = values[WIND]
            result.append(
                dict(
                    site=row["location"],
                    valid=row["valid"].isoformat(),
                    lead=row["previous_day"],
                    raw=wind["raw"],
                    candidate=wind["candidate"],
                )
            )
    if len(result) != 42:
        raise ValueError("Missing site or lead")
    return dict(
        issued=snapshot.issue.isoformat(),
        received=snapshot.received.isoformat(),
        input_sha256=snapshot.digest,
        model_sha256=DIGEST,
        as_of=as_of.isoformat(),
        publication_allowed=False,
        wind_kmh=result,
    )


def record(snapshot, archive, folder, clock=lambda: datetime.now(UTC)):
    """Write the first successful shadow output once. No backdated execution."""
    target = folder / snapshot.issue.strftime("%Y%m%dT%HZ.wind.json")
    if target.exists():
        raise FileExistsError(target)
    result = evaluate(snapshot, archive, clock())
    with TemporaryDirectory(dir=folder) as tmp:
        entry = Path(tmp) / target.name
        completed = clock()
        if not snapshot.usable(completed) or completed < datetime.fromisoformat(
            result["as_of"]
        ):
            raise ValueError("Cycle changed during inference")
        result["completed"] = completed.isoformat()
        entry.write_text(json.dumps(result, allow_nan=False, sort_keys=True))
        target.hardlink_to(entry)
        return sha256(entry.read_bytes()).hexdigest()


def verify(archive):
    """Compare to the actual pre-valid-time capture without issuing a new one."""
    from field_refresh import read_snapshot

    base = Path(__file__).resolve().parent / "validation_retained/20261216"
    for hour, source_digest, output_digest in (
        (6, "09527e946b1b214ca515c68b11ed5133738a0b301f10d4a05b1353679c899f02",
         "176f3f4b19b91eea8c01a6d61a34dce89952c29232eabf2afcfe70ad4c3628d0"),
        (12, "8c3d71affd5af2ad7c98cb69c580fd794ae88634677ded21df26146b5cc6ef01",
         "1da6204a1a06386eba25a6621483c21149a6830c7f40cec93067cfdd37b325fd"),
    ):
        issue = datetime(2026, 12, 16, hour, tzinfo=UTC)
        stem = issue.strftime("%Y%m%dT%HZ")
        snapshot = read_snapshot(base / (stem + ".json"), issue, source_digest)
        payload = (base / (stem + ".wind.json")).read_bytes()
        verify_record(archive, snapshot, payload, output_digest)


def verify_record(archive, snapshot, payload, output_digest):
    from math import isclose

    if sha256(payload).hexdigest() != output_digest:
        raise ValueError("Changed wind capture")
    saved = json.loads(payload)
    started = datetime.fromisoformat(saved["as_of"])
    completed = datetime.fromisoformat(saved.pop("completed"))
    if completed < started or not snapshot.usable(completed):
        raise ValueError("Invalid original execution time")
    current = evaluate(snapshot, archive, started)
    expected, actual = saved.pop("wind_kmh"), current.pop("wind_kmh")
    if saved != current:
        raise ValueError("Provenance changed")
    for old, new in zip(expected, actual, strict=True):
        if datetime.fromisoformat(old["valid"]) <= completed:
            raise ValueError("Execution was not prospective")
        a, b = old.pop("candidate"), new.pop("candidate")
        if old != new or ((a is None) != (b is None)):
            raise ValueError("Forecast key, fallback or raw value changed")
        if a is not None and not isclose(a, b, abs_tol=1e-10, rel_tol=0):
            raise ValueError("Wind prediction changed")
    print(
        f"{snapshot.issue:%H} UTC capture verified at 42 site/lead endpoints, 40 wind shadows, 2 raw exclusions"
    )


if __name__ == "__main__":
    import sys

    verify(sys.argv[1])
