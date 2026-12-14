# Direct Chromium follow-up · 13 December 2026, Guyana

**Result**  The Georgetown probe and all 42 loads in the separate full sweep passed. The sweep ran from 21:23:41 to 21:23:52 Guyana time (01:23:41–01:23:52 UTC on 14 December, from output directory creation and result modification times). Three tabs started in Georgetown. The remaining 39 sites loaded once each. All 40 distinct locations displayed 80 three-hour rows each, including days 8–10. The first local date was 13 December in all tabs, even though the browser clock used UTC.

**Scope**  The standalone preview at 506624786d0588d10126786c333e84ba55d451eb was opened locally. Chromium fetched the Open-Meteo endpoint through the environment's standard HTTPS proxy. Playwright checked request parameters and continued the original requests. No response substitution, CORS header injection, fixture, pinned clock or certificate exception was used. No changes to the homepage or preview were required.

The first probe in astra_live_smoke_results.json failed with ERR_CERT_AUTHORITY_INVALID. For this follow-up the environment proxy CA was verified against the existing system CA bundle and made available to Chromium through a disposable NSS profile. That profile was removed when the sweep finished. System and user trust settings were unchanged. Use the normal trusted browser configuration on an independent runner.

**Reproduction**  At the repository root with Python 3.12, Playwright and a trusted Chromium installation, run the following. Set CHROME_BIN if using a separate executable. This check used Playwright 1.62.0 and Chromium 133.0.6943.0.

```sh
scratch=$(mktemp -d)
python research/astra_live_smoke_browser.py "$scratch/probe" --probe
python research/astra_live_smoke_browser.py "$scratch/sweep"
python research/astra_live_smoke_test.py
```

The two browser runs write browser.json under their respective directories. Both sets of observations are preserved in astra_live_smoke_direct.json. All five offline date and input tests also passed. The browser test checks time labels, four values against each returned payload within display rounding, preceding three-hour precipitation and visible notices withholding AI corrections and irrigation advice.

**Remaining review**  This resolves the local certificate failure for this test environment. It does not verify the deployed origin, independent release acceptance, upstream cache age, forecast issue time or scientific accuracy. Integration QA retains B002 and the release checklist. No new release is requested.
