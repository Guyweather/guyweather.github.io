"""Run real loopback API with archived weather and synthetic field parameters."""

import os, threading, json
from pathlib import Path
from playwright.sync_api import sync_playwright
from local_field import server
from test_local_field import example

expected = json.loads(Path(__file__).with_name("qa_schedule_oracle.json").read_text())
with server(audit=True) as app, sync_playwright() as pw:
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
        el("#check-result").filter(has_text="Seven days checked for Lethem").wait_for()
        assert ("balance verified" in el("#check-result").inner_text()) == (
            mode != "baseline"
        )
        assert el("#daily-review").is_visible()
        assert el("#daily-rows tr").count() == 7
        assert el("#daily-rows th").first.inner_text() == "2026-12-16"
        assert el("#daily-rows th").last.inner_text() == "2026-12-22"
        assert el("#soil-heading").is_visible() == (mode != "baseline")
        assert el("#daily-rows tr").first.locator("td").count() == (
            4 if mode == "baseline" else 5
        )
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert el("#audit-panel").is_visible()
        actual = el("#audit-rows tr").evaluate_all(
            "rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent))")
        assert len(actual) == 14
        for j, cells in enumerate(actual):
            day = expected[mode][j//2]
            ref = day["dry" if j%2 else "point"]
            assert cells[:2] == [day["date"], "Dry" if j%2 else "GFS"]
            assert abs(float(cells[2])-ref["net_mm"]) <= .000501
            assert abs(float(cells[3])-ref["gross_mm"]) <= .000501
            assert abs(float(cells[4])-ref["gross_l"]) <= .050001
            assert cells[5].strip()
        # A failed transport must hide both tables and allow a clean retry.
        page.route("**/check", lambda route: route.abort(), times=1)
        el("#scenario button").click()
        el("#check-result").filter(has_text="Weather check interrupted").wait_for()
        assert el("#scenario button").is_enabled()
        assert el("#daily-rows tr").count() == el("#audit-rows tr").count() == 0
        el("#scenario button").click()
        el("#audit-panel").wait_for()
        assert el("#daily-rows tr").count() == 7 and el("#audit-rows tr").count() == 14
        print(mode, "14 dated QA scenarios matched independent net, gross and litre values")
        if mode != "baseline":
            el("[name=capacity]").fill("0")
            assert el("#audit-rows tr").count() == 0
            el("#scenario button").click()
            el("#audit-panel").wait_for()
            assert el("#audit-rows tr").count() == 14
            assert all(float(x)==0 for x in el("#audit-rows td:nth-child(5)").all_text_contents())
            assert "Residual stress" in el("#audit-rows").inner_text()
        el("[name=stage0]").fill("25")
        assert el("#audit-rows tr").count() == 0
        assert not el("#check-result").inner_text()
        assert el("#daily-rows tr").count() == 0
        print(mode, "seven-day check passed")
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

# Live path using a real six-site cycle and a controlled clock. Separate from
# the fixed archival preview above. Never call the weather provider in CI.
from test_field_refresh import ISSUE, FOLDER, HOUR
from field_refresh import Refresh

now = ISSUE + 7 * HOUR
store = Refresh(FOLDER, lambda: now)
store.update()
with server(refresh=store, audit=True) as app, sync_playwright() as pw:
    thread = threading.Thread(target=app.serve_forever, daemon=True)
    thread.start()
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
    page = browser.new_page(viewport=dict(width=375, height=820))
    page.set_default_timeout(6000)
    page.clock.install(time=now)
    page.route("https://api.open-meteo.com/**", lambda route: route.abort())
    origin = "http://" + app.address
    page.goto(origin + "/")
    el = page.locator
    # Same refreshed snapshot across the six pilot sites and all modes.
    for site in sorted(store.current().sites):
        el("#place").select_option(label=site)
        for mode in ("baseline", "accurate", "enhanced"):
            case = example(mode, site)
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
            el("#check-result").filter(has_text="Seven days checked for "+site).wait_for()
            assert ("balance verified" in el("#check-result").inner_text()) == (
                mode != "baseline"
            )
            assert el("#daily-review").is_visible()
            assert el("#daily-rows tr").count() == 7
            assert el("#daily-rows th").first.inner_text() == "2026-12-17"
            assert el("#daily-rows th").last.inner_text() == "2026-12-23"
            assert el("#audit-rows tr").count() == 14
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert "No irrigation advice issued" in el("#check-result").inner_text()
            assert "sensitivity tests" in el("#audit-panel").inner_text()
            print(site,mode,"refreshed schedule verified")
    assert len(store.current().sites)==6

    def submit(token):
        return page.request.post(
            origin + "/check",
            data=dict(case, snapshot=token),
            headers={"Origin": origin},
        ).status

    digest = store.current().digest
    assert submit(digest) == 200 and submit("different") == 409
    now = ISSUE + 12 * HOUR
    assert submit(digest) == 409
    el("#scenario button").click()
    el("#check-result").filter(has_text="Weather changed").wait_for()
    assert el("#daily-rows tr").count() == 0
    assert el("#audit-rows tr").count() == 0
    assert el("#scenario button").is_disabled()
    el("[name=stage0]").fill("25")
    assert el("#scenario button").is_disabled()
    assert "Weather changed" in el("#check-result").inner_text()
    assert el("#scenario").get_attribute("aria-busy") == "false"
    page.clock.fast_forward(5 * 3600 * 1000 + 5000)
    assert el("#scenario button").is_disabled()
    page.reload()
    assert "Field weather unavailable" in page.locator("body").inner_text()
    assert el("#scenario").count() == 0
    browser.close()
    app.shutdown()
    print("Six-hour snapshot binding, stale rejection and outage passed")
