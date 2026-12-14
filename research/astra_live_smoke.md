# Raw GFS preview check · 13 December 2026, Guyana

**Scope**  PR #3 at 60e45fff36bcbda9bc8a19c1ab3200a20a391dd7. Research checks only. The preview files, homepage, models and CI are unchanged. The preview still identifies local corrections as off and withholds irrigation guidance.

## Observations

- All 40 individual Open-Meteo requests for gfs_seamless returned HTTP 200 via curl with normal certificate verification, without retries. Receipt times ran from 01:13:28 to 01:14:39 UTC on 14 December. All 40 locations were still on 13 December in Guyana (UTC−4).
- Each response contained 264 consecutive local hours from 12 December 00:00 through 22 December 23:00, including one prior day for rainfall sums. All four variable arrays were complete and their units matched the page. The visible ten-day window was 13–22 December. Grid coordinates can differ from the requested locations.
- A direct Chromium probe for Georgetown failed with ERR_CERT_AUTHORITY_INVALID in this environment. It displayed an error and hid the previous result. No TLS verification was disabled. This single failure does not establish the behavior on a user's device.
- The separate live curl relay passed 42 browser loads across 40 distinct sites, including three initial Georgetown loads. All 80 rows per load matched their source responses within display rounding, including midnight rain and days 8–10. This covers 3,200 distinct site/time rows. The browser ran in UTC while the preview used Guyana dates.
- Separately, replaying the first capture in both preview builds passed the 40-site comparisons and injected fault tests. Truncated windows, stale dates, duplicate hours, uneven arrays, empty data, HTTP 503 and transport abort were rejected. Missing rainfall displayed a dash. Refresh restored results. Fault injections are synthetic and confined to tests.
- Five offline test methods passed, including the UTC date changing before Guyana midnight and rejection of yesterday's data at the local year boundary.

**Freshness limit**  The request timestamps, HTTP Date and valid hours describe retrieval and coverage. The first requests returned no Age header. Neither these headers nor gfs_seamless identifies a unique initialization cycle or proves when a forecast first became available. A stale same-day cycle may pass. No skill, forecast issuance or operational irrigation claim follows from these tests.

**Review needed**  Integration QA should rerun the direct browser test on a network with a trusted Chromium certificate chain, including the actual origin and CORS checks. This evidence alone is insufficient for release. Data Quality and Weather AI retain responsibility for issuance provenance.

## Reproduction

Run from the branch root. Tested with Python 3.12, curl 8.14.1, Playwright 1.62.0 and Chromium 133. Use an installed Playwright Chromium or set CHROME_BIN to an executable. Use new temporary directories outside the repository. Keep captures local. Do not run multiple live sweeps concurrently. One API pass uses 40 requests. A full browser sweep uses 42 because three tabs each start at Georgetown. The single-site probe uses one.

```sh
scratch=$(mktemp -d)
python research/astra_live_smoke_test.py
python research/astra_live_smoke.py "$scratch/api"
python research/browser_check.py "$scratch/api/capture.json"
PREVIEW_URL="file://$PWD/Guyana-Weather-Preview.html" python research/browser_check.py "$scratch/api/capture.json"
python research/astra_live_smoke_browser.py "$scratch/probe" --probe
```

The probe exits nonzero on failure. If the direct probe works, run the following for direct browser coverage.

```sh
python research/astra_live_smoke_browser.py "$scratch/direct"
```

For a separate test of rendering using verified curl transport, run the following.

```sh
python research/astra_live_smoke_browser.py "$scratch/relay" --relay
```

The relay checks the preview's request URL and parameters and fetches each response live via curl. Playwright supplies the returned bytes and an allow-origin header to the browser. It tests the local standalone build, excluding browser-to-provider TLS and CORS. It does not use a saved response as a fallback. Replay instead fixes browser time to the captured window. Live tests use the actual clock. If the run crosses midnight in Guyana, repeat on a single local day.

See astra_live_smoke_results.json for per-request outcomes, response SHA-256 values, HTTP dates and receipt times. Hashes identify this run only. Live responses change over time.
