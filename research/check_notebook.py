"""Offline smoke check. Run from research with Playwright and CHROME_BIN."""
import csv
import os
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
from field_holdout import COLUMNS, GY, summarize


def download(page):
    with page.expect_download(timeout=4000) as event:
        page.locator("button").click()
    file = event.value
    with file.path().open(newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == COLUMNS
        row, = reader
    return file.suggested_filename, row


with sync_playwright() as runtime:
    browser = runtime.chromium.launch(executable_path=os.getenv("CHROME_BIN"), args=["--no-sandbox"])
    page = browser.new_page(offline=True, viewport={"width": 320, "height": 700})
    network = []
    page.on("request", lambda r: network.append(r.url) if not r.url.startswith("file:") else None)
    page.goto(Path(__file__).with_name("field_notebook.html").resolve().as_uri())
    def fill(key, value):
        page.locator(f"[name={key}]").fill(str(value))
    fill("plot_id", "=bad")
    fill("day", "2026-12-16")
    assert not page.locator("form").evaluate("f=>f.checkValidity()")
    fill("plot_id", "A-1")
    fill("rain_mm", 0)
    name, row = download(page)
    assert name.endswith("_partial.csv") and row["rain_mm"] == "0" and row["irrigation_gross_mm"] == ""
    fill("theta_end", 22)
    assert not page.locator("form").evaluate("f=>f.checkValidity()")
    page.locator("summary").click()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    fill("planting_date", "2026-12-01")
    page.select_option("select", "field_maize")
    for key, value in zip(COLUMNS[4:], [20,30,40,30,.5,.3,.1,.5,.8,.2,.221,5,1,0,10,5,20], strict=True):
        fill(key, value)
    name, row = download(page)
    result = summarize([row], datetime(2026,12,17,tzinfo=GY))
    assert name.endswith("_review.csv") and result["storage_mae_mm"] < 1e-8
    assert not result["publication_allowed"] and not network
    browser.close()
    print("PASS offline, mobile, invalid input, partial, zero, full synthetic balance, no publication")
