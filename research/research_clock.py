"""Local research runner. Keep receipt and attempt records outside the site."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import time

from field_refresh import target, Refresh, daily
from refresh_shadow import verify_record

UTC = timezone.utc


def now():
    return datetime.now(UTC)


def save_once(path, data):
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        pending = Path(tmp) / "record"
        pending.write_text(json.dumps(data, allow_nan=False, indent=2))
        path.hardlink_to(pending)


def guard(rows):
    """No registry update without complete, timely, independently accepted evidence."""
    if len(rows) != 48 or rows.convergence_warning.any():
        return "hold_convergence_or_coverage"
    if rows.validation_raw_fallback.any() or rows.holdout_raw_fallback.any():
        return "hold_physical_fallback"
    if not rows.issuance_verified.all():
        return "hold_issuance"
    return "hold_independent_review"


def retain_trial(folder, triggered, source, pins, rows):
    """Save verified, withheld bundles separately from any active model."""
    import shutil
    from family_rehearsal import verify_bundle

    if set(pins) != {"2025-11", "2025-12"}:
        raise ValueError("Incomplete monthly trial")
    status = guard(rows)
    report = rows.to_csv(index=False)
    meta = dict(status=status, fits=len(rows), report=report,
                report_sha256=hashlib.sha256(report.encode()).hexdigest(),
                active_changed=False, manifests=pins, eligible=False)
    registry = folder / "withheld"
    registry.mkdir(exist_ok=True)
    version = triggered.strftime("%Y%m%dT%H%M%S%fZ")
    with tempfile.TemporaryDirectory(dir=registry) as tmp:
        staged = Path(tmp) / "bundles"
        staged.mkdir()
        for month in pins:
            verify_bundle(source, month, pins)
            shutil.copytree(source/month, staged/month)
            verify_bundle(staged, month, pins)
        (staged/"decision.json").write_text(json.dumps(meta,allow_nan=False))
        staged.rename(registry/version)
    return dict(meta, version=version)


def monthly(folder, archive, triggered, clock):
    from family_rehearsal import rehearse
    result = {}
    def retain(source, pins, rows):
        result.update(retain_trial(folder, triggered, source, pins, rows))
    rehearse(archive, retain=retain)
    if clock().strftime("%Y%m") != triggered.strftime("%Y%m"):
        raise ValueError("Month expired during run")
    if not result:
        raise ValueError("Missing trial record")
    return result


def cycle(folder, archive, triggered, clock):
    issue = target(triggered)
    store = Refresh(folder, clock, archive)
    store.update()
    snap = store.current()
    if snap is None or snap.issue != issue:
        raise ValueError("Stale or mismatched cycle")
    payload = (folder / issue.strftime("%Y%m%dT%HZ.wind.json")).read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    verify_record(archive, snap, payload, digest)
    finished = datetime.fromisoformat(json.loads(payload)["completed"])
    if not snap.received <= finished <= clock() or store.current() is not snap:
        raise ValueError("Bad completion window")
    return dict(status="withheld", issue=issue.isoformat(), received=snap.received.isoformat(),
                forecast_completed=finished.isoformat(), site_days=len(list(daily(snap))),
                response_sha256=snap.digest, wind_sha256=digest)


def run_once(folder, archive, kind, clock=now):
    folder.mkdir(parents=True, exist_ok=True)
    start = clock()
    if start.utcoffset() != timedelta(0):
        raise ValueError("UTC required")
    if kind == "monthly":
        due = start.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        job = monthly
    elif kind == "cycle":
        due = target(start) + timedelta(hours=6)
        job = cycle
    else:
        raise ValueError("Unknown job")
    key = kind + due.strftime("-%Y%m%dT%HZ")
    done = folder / (key+".json")
    if done.exists():
        return "already_recorded"
    attempt = key + start.strftime("-%H%M%S%f")
    meta = dict(task=kind, scheduled_utc=due.isoformat(), triggered_utc=start.isoformat(),
                delay_seconds=(start-due).total_seconds(), publication_allowed=False)
    save_once(folder/(attempt+".start.json"), meta)
    try:
        result = job(folder, archive, start, clock)
        end = clock()
        if end < start or (kind == "cycle" and target(end) != target(start)):
            raise ValueError("Clock or window changed")
        save_once(done, dict(meta, **result, completed_utc=end.isoformat()))
        return result["status"]
    except Exception as error:
        save_once(folder/(attempt+".failed.json"),
                  dict(meta, failed_utc=clock().isoformat(), failure=type(error).__name__))
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if Path(__file__).resolve().parents[1] in (args.folder.resolve(), *args.folder.resolve().parents):
        parser.error("Use a directory outside the repository")
    while True:
        failed = False
        for kind in ("cycle", "monthly"):
            try:
                print(kind, run_once(args.folder, args.archive, kind), flush=True)
            except Exception as exc:
                print(kind, type(exc).__name__, flush=True)
                failed = True
        if args.once:
            return int(failed)
        current = now()
        boundary = target(current) + timedelta(hours=12)
        time.sleep(max(1,min(900,(boundary-current).total_seconds())))


if __name__ == "__main__":
    raise SystemExit(main())
