"""Direct Chromium or curl-backed live preview smoke check, no fixture fallback."""

import argparse
import gzip
import hashlib
import asyncio
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from datetime import datetime, timezone
from playwright.async_api import async_playwright
from astra_live_smoke import SITES, request, url, validate


async def run(folder, relay, probe):
    folder = folder.resolve()
    if Path.cwd().resolve() in folder.parents:
        raise SystemExit("Use an external scratch directory")
    folder.mkdir()
    source = "https://guyweather.github.io/index.html"
    proxy = (
        {"server": os.environ["HTTPS_PROXY"]} if "HTTPS_PROXY" in os.environ else None
    )
    results = []
    captures = []
    geo = next(i for i, s in enumerate(SITES) if s["name"] == "Georgetown")
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            executable_path=os.getenv("CHROME_BIN"), proxy=proxy
        )

        async def worker(indices):
            page = await browser.new_page(timezone_id="UTC")
            page.set_default_timeout(26000)
            row = {}
            page.on("requestfailed", lambda req: row.update(network=req.failure))

            async def fetch(route):
                u = urlsplit(route.request.url)
                if (u.scheme, u.netloc, u.path, parse_qs(u.query)) != (
                    "https",
                    "api.open-meteo.com",
                    "/v1/forecast",
                    parse_qs(urlsplit(url(site)).query),
                ):
                    row["mismatch"] = True
                    await route.abort()
                elif relay:
                    target = folder / str(indices[1] if len(indices) > 1 else 0)
                    target.mkdir(exist_ok=True)
                    details = await asyncio.to_thread(request, (i, site, target))
                    row.update(details)
                    if details["passed"]:
                        await route.fulfill(
                            path=target / f"{i:02}.json",
                            content_type="application/json",
                            headers={"access-control-allow-origin": "*"},
                        )
                    else:
                        await route.abort()
                else:
                    await route.continue_()

            await page.route("https://api.open-meteo.com/**", fetch)
            for n, i in enumerate(indices):
                site = SITES[i]
                row = {
                    "site": site["name"],
                    "transport": "curl relay" if relay else "Chromium",
                }
                try:
                    async with page.expect_response(
                        "https://api.open-meteo.com/**"
                    ) as response_info:
                        if not n:
                            home = await page.goto(source)
                            assert home.ok and home.url == source
                            assert await home.body() == Path("index.html").read_bytes()
                        else:
                            await page.select_option("#place", str(i))
                        await page.locator("#status").filter(
                            has_not_text="Retrieving"
                        ).wait_for()
                        status = await page.inner_text("#status")
                        row["visible_error"] = "Forecast unavailable" in status
                        row["hidden"] = await page.is_hidden("#result")
                        if not status.startswith(site["name"] + " · Retrieved"):
                            raise ValueError("Unavailable")
                    response = await response_info.value
                    payload = await response.body()
                    row.update(api_sha256=hashlib.sha256(payload).hexdigest(),
                               received=datetime.now(timezone.utc).isoformat(),
                               index_sha256=hashlib.sha256(Path("index.html").read_bytes()).hexdigest())
                    data = json.loads(payload)
                    today = validate(data, datetime.now(timezone.utc))
                    rows = await page.evaluate(
                        """() => Array.from(document.querySelector('#day').options,o=>{
                      const d=document.querySelector('#day'); d.value=o.value;
                      d.dispatchEvent(new Event('change'));
                      return Array.from(document.querySelectorAll('#rows tr'),tr=>
                        [o.value,...Array.from(tr.cells,c=>c.textContent)]);
                    }).flat()"""
                    )
                    h = data["hourly"]
                    for r, k in zip(rows, range(24, 264, 3), strict=True):
                        raw = [
                            h["temperature_2m"][k],
                            sum(h["precipitation"][k - 2 : k + 1]),
                            h["wind_speed_10m"][k],
                            h["relative_humidity_2m"][k],
                        ]
                        if r[0] + "T" + r[1] != h["time"][k] or any(
                            abs(float(a) - b) > 0.051
                            for a, b in zip(r[2:], raw, strict=True)
                        ):
                            raise ValueError("raw mismatch")
                    if not relay and not probe:
                        captures.append(dict(site=site["name"], url=response.url,
                                             received=row["received"], body=payload.decode("utf-8"),
                                             api_sha256=row["api_sha256"], rows=rows))
                    body = await page.inner_text("main")
                    row.update(
                        day=today,
                        rendered=len(rows),
                        ok=bool(
                            response.ok
                            and not row["hidden"] and not row.get("mismatch") and not row["visible_error"]
                            and "Version 1 · External numerical forecasts" in body
                            and "NOAA GFS model" in body
                        ),
                    )
                except Exception as exc:
                    row.update(ok=False, failure=type(exc).__name__)
                results.append(row)
                print(site["name"], row["ok"], row.get("network", ""), flush=True)
            await page.close()

        others = [i for i in range(len(SITES)) if i != geo]
        # Each tab initially loads Georgetown. Use a single tab for a direct probe.
        if probe:
            await worker([geo])
        else:
            await asyncio.gather(*(worker([geo] + others[k::3]) for k in range(3)))
        await browser.close()
    (folder / "browser.json").write_text(json.dumps(results, indent=2) + "\n")
    if not relay and not probe and len(results)==len(captures)==42 and all(r["ok"] for r in results):
        record=dict(origin=source, index_sha256=results[0]["index_sha256"], captures=captures)
        (folder/"responses.json.gz").write_bytes(gzip.compress(json.dumps(record, separators=(",",":")).encode(), mtime=0))
    if not all(r["ok"] for r in results):
        raise SystemExit("Browser failures recorded")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--relay", action="store_true")
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    asyncio.run(run(args.folder, args.relay, args.probe))
