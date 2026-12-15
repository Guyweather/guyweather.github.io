"""Run real loopback API with archived weather and synthetic field parameters."""

import os, threading
from playwright.sync_api import sync_playwright
from local_field import server
from test_local_field import example

with server() as app, sync_playwright() as pw:
    thread = threading.Thread(target=app.serve_forever, daemon=True)
    thread.start()
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
    page = browser.new_page(viewport=dict(width=375, height=820))
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.route("https://api.open-meteo.com/**", lambda route: route.abort())
    page.goto("http://" + app.address + "/")
    el = page.locator
    el("#place").select_option(label="Lethem")
    for mode in ("baseline", "accurate", "enhanced"):
        case = example(mode)
        el("#mode").select_option(mode)
        for k, v in case["field"].items():
            if k in ("mode", "location"):
                continue
            item = el("[name=" + k + "]")
            if k in ("crop_id", "texture", "groundwater_relevant"):
                item.select_option(str(v).lower())
            else:
                item.fill(str(v))
        el("#farm button").click()
        el("#experiment").wait_for()
        for i, value in enumerate(case["durations"]):
            el(f"[name=stage{i}]").fill(str(value))
        if mode != "baseline":
            for k in (
                "depth",
                "depletion",
                "capacity",
                "infiltration",
                "runoff",
                "capillary",
            ):
                el("[name=" + k + "]").fill(str(case[k]))
        el("#scenario button").click()
        el("#check-result").filter(has_text="Six days checked for Lethem").wait_for()
        assert ("balance verified" in el("#check-result").inner_text()) == (
            mode != "baseline"
        )
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        el("[name=stage0]").fill("25")
        assert not el("#check-result").inner_text()
        print(mode, "six-day check passed")
    el("#place").select_option(label="Georgetown")
    assert el("#experiment").is_hidden()
    assert (
        page.request.post(
            "http://" + app.address + "/check",
            data=example(),
            headers={"Origin": "https://example.org"},
        ).status
        == 403
    )
    assert not errors, errors
    browser.close()
    app.shutdown()
