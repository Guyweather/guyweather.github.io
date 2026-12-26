"""Loopback research preview. Accept field inputs, return only non-actionable checks."""

from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse, json, logging, math, subprocess, threading
from field_refresh import Refresh, read_snapshot, NAMES, HOUR
from field_diagnostic import evaluate
from crop_registry import REFERENCE
from phase1_field import CHECK

HERE = Path(__file__).resolve().parent
ISSUE = datetime(2026, 12, 15, tzinfo=timezone.utc)
SOURCE = HERE / "validation_retained/20261215/20261215T00Z.json"
PIN = "584ec032e8a8b01171d392ecd2b56d9f8218176a22005481a373f5324bb74d17"


def planning_dates(snapshot):
    """Seven complete Guyana days. Preserve the separate six-day weather audit."""
    return [snapshot.start + i * 24 * HOUR for i in range(7)]


def archive():
    return read_snapshot(SOURCE, ISSUE, PIN)


def run(payload, snapshot=None, *, audit=False):
    snapshot = snapshot or archive()
    field = payload["field"]
    if (
        not isinstance(field, dict)
        or field.get("location") not in NAMES
        or field.get("crop_id") not in REFERENCE
    ):
        raise ValueError("Unsupported field")
    if subprocess.run(
        ["node", "--input-type=module", "-e", CHECK],
        input=json.dumps(field, allow_nan=False),
        cwd=HERE,
        text=True,
        timeout=5,
        capture_output=True,
    ).returncode:
        raise ValueError("Invalid field")
    durations = payload["durations"]
    if len(durations) != 4 or any(type(v) != int or v <= 0 for v in durations):
        raise ValueError("Four positive stage lengths required")
    crop = dict(
        crop_id=field["crop_id"],
        durations=durations,
        coefficients=REFERENCE[field["crop_id"]],
    )
    cycle = snapshot.sites[field["location"]]
    soil = field["mode"] != "baseline"
    if soil:

        def value(k):
            v = payload[k]
            if type(v) not in (float, int) or not math.isfinite(v) or v < 0:
                raise ValueError("Invalid scenario")
            return v

        crop["p"] = value("depletion")
        depth = value("depth")
        cap = value("capillary")
        runoff = value("runoff")
        limit = value("infiltration")
        capacity = value("capacity")
        if (
            runoff > 1
            or limit > 24 * field["infiltration_mm_h"]
            or (not field["groundwater_relevant"] and cap)
        ):
            raise ValueError("Inconsistent water inputs")
    days = []
    for start in planning_dates(snapshot):
        row = dict(date=start.date().isoformat())
        if soil:
            rain = math.fsum(cycle["raw_rain"][start + h * HOUR] for h in range(1, 25))
            row.update(
                root_depth_m=depth,
                rain_low=rain,
                rain_high=rain,
                runoff_low=runoff * rain,
                capillary=cap,
                infiltration_limit_mm=limit,
                max_gross_mm=capacity,
            )
        days.append(row)
    result = evaluate(field, crop, cycle, days)
    if len(result) != 7:
        raise ValueError("Incomplete result")
    if audit and soil:
        # Recompute all seven days with zero effective rain. Carry a separate
        # depletion history and preserve the original GFS record.
        dry = evaluate(field, crop, cycle, [
            dict(day, rain_low=0.0, runoff_low=0.0) for day in days
        ])
    daily = []
    for start, row in zip(planning_dates(snapshot), result, strict=True):
        if row["date"] != start.date().isoformat():
            raise ValueError("Date mismatch")
        daily.append(
            {
                k: row[k]
                for k in ("date", "raw_rain_mm", "eto_mm_day", "kc", "crop_et_mm")
            }
        )
        if (
            row["publication_allowed"]
            or row["validated"]
            or not all(
                math.isfinite(row[k])
                for k in ["raw_rain_mm", "eto_mm_day", "crop_et_mm"]
            )
        ):
            raise ValueError("Invalid output")
        if soil:
            b = row["diagnostic_balance"]
            if b["actionable"] or not math.isfinite(b["gross_total_litres"]):
                raise ValueError("Invalid balance")
            if (
                b["date"] != row["date"]
                or b["rain_infiltrated_mm"] + b["net_irrigation_mm"] > limit + 1e-8
                or b["gross_irrigation_mm"] > capacity + 1e-8
                or not math.isclose(
                    b["rain_infiltrated_mm"] + b["surface_excess_mm"],
                    row["raw_rain_mm"] * (1 - runoff),
                    abs_tol=1e-8,
                )
            ):
                raise ValueError("Invalid daily water allocation")
            daily[-1]["rain_infiltrated_mm"] = b["rain_infiltrated_mm"]
            change = b["start_depletion_mm"] - b["depletion"]
            net = (
                b["rain_infiltrated_mm"]
                + cap
                + b["net_irrigation_mm"]
                - b["actual_etc"]
                - b["deep_percolation"]
            )
            if not math.isclose(change, net, abs_tol=1e-8):
                raise ValueError("Balance failed")
        if audit:
            efficiency = field["efficiency_fraction"]
            def amount(balance, effective):
                if balance is None:
                    net = max(0.0, row["crop_et_mm"] - effective)
                    reason = "Conditional replacement" if net else "Rain covers demand"
                else:
                    net = balance["net_irrigation_mm"]
                    reason = balance["reason"]
                    if balance["threshold_exceeded"]:
                        reason = "Residual stress risk at daily limit"
                gross = net / efficiency
                litres = gross * field["area_ha"] * 10000
                if not all(math.isfinite(x) and x >= 0 for x in (net, gross, litres)):
                    raise ValueError("Invalid QA volume")
                return dict(net=net, gross=gross, litres=litres, reason=reason)
            other = dry[len(daily)-1]["diagnostic_balance"] if soil else None
            daily[-1]["audit"] = [
                amount(row.get("diagnostic_balance"), row["raw_rain_mm"]),
                amount(other, 0.0),
            ]
    return dict(
        site=field["location"],
        mode=field["mode"],
        days=len(result),
        daily=daily,
        balance_checked=soil,
        actionable=False,
        publication_allowed=False,
    )


def panel(snapshot, live, audit=False):
    if snapshot is None:
        return "<p>Field weather unavailable. Reload later. No irrigation advice issued.</p>"
    template = (HERE / "local_panel.html").read_text()
    values = dict(
        audit="true" if audit else "false",
        kind="REFRESHED" if live else "ARCHIVED",
        issue=snapshot.issue.strftime("%Y-%m-%d %H UTC"),
        received=snapshot.received.strftime("%Y-%m-%d %H:%M UTC"),
        first=planning_dates(snapshot)[0].date().isoformat(),
        last=planning_dates(snapshot)[-1].date().isoformat(),
        token=snapshot.digest,
        expires=str(int(snapshot.expires.timestamp() * 1000) if live else 0),
    )
    for key, value in values.items():
        template = template.replace("@@" + key + "@@", value)
    return template


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, data, mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address or self.path != "/":
            return self.reply(404, b"{}")
        page = (HERE.parent / "Guyana-Weather-Preview.html").read_text()
        self.reply(
            200,
            (page + panel(self.server.snapshot(), self.server.live, self.server.audit)).encode(),
            "text/html",
        )

    def do_POST(self):
        if (
            self.path != "/check"
            or self.headers.get("Host") != self.server.address
            or self.headers.get("Origin") != "http://" + self.server.address
            or self.headers.get_content_type() != "application/json"
        ):
            return self.reply(403, b"{}")
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 8192:
                raise ValueError
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError
            snap = self.server.snapshot()
            if snap is None or payload.get("snapshot") != snap.digest:
                return self.reply(409, b"{}")
            report = run(payload, snap, audit=self.server.audit)
            if self.server.snapshot() is not snap:
                return self.reply(409, b"{}")
            data = json.dumps(
                dict(report, snapshot=snap.digest), allow_nan=False
            ).encode()
        except (
            ValueError,
            TypeError,
            KeyError,
            OverflowError,
            subprocess.SubprocessError,
        ):
            return self.reply(422, b"{}")
        self.reply(200, data)


def server(port=0, refresh=None, *, audit=False):
    app = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    app.audit = audit is True  # Test harness only. No CLI or request switch.
    app.live = refresh is not None
    if app.live:
        app.snapshot = refresh.current
    else:
        frozen = archive()
        app.snapshot = lambda: frozen
    app.address = f"127.0.0.1:{app.server_port}"
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh-dir", type=Path)
    parser.add_argument("--model-archive", type=Path)
    args = parser.parse_args()
    if args.model_archive and not args.refresh_dir:
        parser.error("--model-archive requires --refresh-dir")
    logging.basicConfig(level=logging.INFO)
    live = (
        Refresh(args.refresh_dir, model_archive=args.model_archive)
        if args.refresh_dir
        else None
    )
    if live:
        threading.Thread(target=live.loop, daemon=True).start()
    with server(refresh=live) as app:
        print("Local research preview http://" + app.address + "/", flush=True)
        try:
            app.serve_forever()
        finally:
            if live:
                live.stop.set()
