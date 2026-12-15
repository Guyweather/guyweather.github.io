"""Loopback research preview. Accept field inputs, return only non-actionable checks."""

from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import hashlib, json, math, subprocess
from single_audit import validate, SITES, NAMES, HOUR, VARIABLES, SOLAR
from field_diagnostic import evaluate
from crop_registry import REFERENCE
from phase1_field import CHECK

HERE = Path(__file__).resolve().parent
ISSUE = datetime(2026, 12, 15, tzinfo=timezone.utc)
SOURCE = HERE / "validation_retained/20261215/20261215T00Z.json"
PIN = "584ec032e8a8b01171d392ecd2b56d9f8218176a22005481a373f5324bb74d17"


def source(site):
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Weather archive mismatch")
    record = json.loads(raw)
    received, group = validate(record, ISSUE)
    if received >= ISSUE + 28 * HOUR:
        raise ValueError("Late weather input")
    elevation = json.loads(record["body"])[NAMES.index(site)]["elevation"]
    h = group[site]
    times = [ISSUE + i * HOUR for i in range(240)]
    return dict(
        location=site,
        issue=ISSUE,
        latitude=SITES[site]["lat"],
        elevation=elevation,
        source="Open-Meteo GFS Seamless · archived 2026-12-15 00 UTC",
        weather={
            t: tuple(h[VARIABLES[j]][i] for j in (0, 2, 3)) for i, t in enumerate(times)
        },
        radiation=dict(zip(times, h[SOLAR], strict=True)),
        raw_rain=dict(zip(times, h[VARIABLES[1]], strict=True)),
    )


def run(payload):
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
    cycle = source(field["location"])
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
    for i in range(1, 7):
        start = ISSUE + (24 * i + 4) * HOUR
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
    if len(result) != 6:
        raise ValueError("Incomplete result")
    for row in result:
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
            change = b["start_depletion_mm"] - b["depletion"]
            net = (
                b["rain_low"] * (1 - runoff)
                + cap
                + b["net_irrigation_mm"]
                - b["actual_etc"]
                - b["deep_percolation"]
            )
            if not math.isclose(change, net, abs_tol=1e-8):
                raise ValueError("Balance failed")
    return dict(
        site=field["location"],
        mode=field["mode"],
        days=len(result),
        balance_checked=soil,
        actionable=False,
        publication_allowed=False,
    )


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
            200, (page + (HERE / "local_panel.html").read_text()).encode(), "text/html"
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
            data = json.dumps(
                run(json.loads(self.rfile.read(length))), allow_nan=False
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


def server(port=0):
    app = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    app.address = f"127.0.0.1:{app.server_port}"
    return app


if __name__ == "__main__":
    with server() as app:
        print("Local research preview http://" + app.address + "/", flush=True)
        app.serve_forever()
