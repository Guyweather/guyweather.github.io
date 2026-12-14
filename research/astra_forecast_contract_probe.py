"""Offline observation of the pinned standalone preview. No website writes."""

import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

digest = "fcbda09bb8cd48a0e77323a06937b88c4c98fec4de9382c974eb675b8bd4689f"
page_url = "https://preview.invalid/"
case = "valid"


def sample():
    """Synthetic test input only. A leap-day midnight boundary in Guyana."""
    start = datetime(2028, 2, 28)
    data = dict(
        timezone="America/Guyana",
        utc_offset_seconds=-14400,
        hourly_units=dict(
            time="iso8601",
            temperature_2m="°C",
            precipitation="mm",
            wind_speed_10m="km/h",
            relative_humidity_2m="%",
        ),
        hourly=dict(
            time=[
                (start + timedelta(hours=i)).isoformat(timespec="minutes")
                for i in range(264)
            ],
            temperature_2m=[28] * 264,
            precipitation=[0] * 264,
            wind_speed_10m=[10] * 264,
            relative_humidity_2m=[75] * 264,
        ),
    )
    if case == "humidity":
        data["hourly"]["relative_humidity_2m"][24] = 120
    elif case == "wind":
        data["hourly"]["wind_speed_10m"][24] = -5
    elif case == "zone":
        data["timezone"] = "America/Barbados"
    elif case == "missing_rain":
        data["hourly"]["precipitation"][23] = None
    return data


def intercept(route):
    if route.request.url == page_url:
        route.fulfill(body=html, content_type="text/html; charset=utf-8")
    elif route.request.url.startswith("https://api.open-meteo.com/v1/forecast?"):
        route.fulfill(json=sample(), headers={"access-control-allow-origin": "*"})
    else:
        route.abort()


def observe(page):
    loc = page.locator
    visible = loc("#result").is_visible()
    status = loc("#status").inner_text()
    return dict(
        visible=visible,
        warning="Partial forecast" in status or "unavailable" in status,
        date=loc("#day").input_value() if visible else None,
        first_row=(
            loc("#rows tr").first.locator("td").all_text_contents() if visible else []
        ),
    )


if __name__ == "__main__":
    html = Path(sys.argv[1]).read_bytes()
    if hashlib.sha256(html).hexdigest() != digest:
        raise SystemExit("Use the reviewed 60e45fff standalone build")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
        page = browser.new_page(timezone_id="UTC", service_workers="block")
        page.set_default_timeout(5000)
        page.route("**/*", intercept)
        before = datetime(2028, 3, 1, 3, 59, 59, tzinfo=timezone.utc)
        page.clock.set_fixed_time(before)
        page.goto(page_url)
        page.locator("#result").wait_for()
        observed = {}
        for case in ("valid", "humidity", "wind", "zone", "missing_rain", "restored"):
            page.evaluate("() => document.getElementById('refresh').onclick()")
            observed[case] = observe(page)
        page.clock.set_fixed_time(before + timedelta(seconds=2))
        page.evaluate("() => window.dispatchEvent(new Event('pageshow'))")
        observed["next_day_before_refresh"] = observe(page)
        page.evaluate("() => document.getElementById('refresh').onclick()")
        observed["next_day_after_refresh"] = observe(page)
        browser.close()
        print(json.dumps(observed, indent=2, ensure_ascii=False))
