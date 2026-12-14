# Forecast contract edge cases

Developer evidence for Integration QA · 14 December 2026 · PR #3 revision 60e45fff36bcbda9bc8a19c1ab3200a20a391dd7

The Chromium probe targeted the unchanged standalone preview. All forecast responses were intercepted offline. The unusual readings below are deliberately constructed test cases. They say nothing about the incidence of bad measurements in Guyana.

| Input or action | Pinned preview observation | Proposed reference behavior |
|---|---|---|
| 120% relative humidity | Displays 120.0 without warning | Omit this value, preserve other samples and warn |
| −5 km/h wind speed | Displays −5.0 without warning | Omit this value, preserve other samples and warn |
| America/Barbados with UTC−4 | Accepts the matching offset | Flag the unexpected zone identifier for review |
| One missing hourly precipitation interval | Displays a dash and a partial warning | Same |
| Show the page again just after Guyana midnight | Previous local date remains visible | Invalidate the old window and request fresh data |
| Refresh with prior window after midnight | Hides results and warns | Same |

The same-offset case is a stricter metadata proposal. This test does not show a time displacement. The midnight case uses a controlled clock and a dispatched pageshow event, not a full device sleep cycle.

## Scope of the candidate

The standalone guard accepts a decoded response and an explicit receipt instant in epoch milliseconds. It checks the 264 hourly records against the expected Guyana window and returns 80 raw display rows. Each missing or invalid value is null, including any negative wind or rain, non-finite data and humidity outside 0–100%. A zero measurement remains zero. An empty forecast is unavailable. The expiry instant is the next local midnight. Call current again on resume, before rendering and at expiry. An unavailable report has no rows. The guard does not schedule a timer, fetch data or change PR #3.

Authenticated issuance metadata remains absent. Issuance age is always unknown. Expiry tests concern the local calendar window only. These results provide no independent acceptance or forecast skill claim.

## Reproduce offline

Run at this branch root with Node 22+ and Python with Playwright and Chromium already installed. The probe requires the reviewed standalone blob locally. Set CHROME_BIN if using a system Chromium.

```sh
set -eu
for zone in UTC Asia/Tokyo America/Guyana; do
  TZ="$zone" node research/astra_forecast_contract_guard_test.mjs
done
tmp=$(mktemp -d)
git show 60e45fff36bcbda9bc8a19c1ab3200a20a391dd7:Guyana-Weather-Preview.html > "$tmp/preview.html"
python research/astra_forecast_contract_probe.py "$tmp/preview.html" > "$tmp/results.json"
cat "$tmp/results.json"
```

The probe reports observations. Its exit code alone does not indicate that the preview met the proposed behavior. Two Chromium runs produced identical observations, SHA-256 6411439c8caa006f6b411563d01242e7642f3db5989682a651d763dbc38d0a88.

The offline reference passed 17 cases under each host timezone. Tests place a gap at each of 264 hourly positions to verify the affected rainfall bin, then check that 240 hourly intervals contribute once to the displayed total. The original 16 checks still pass for both pinned builds.

An optional eighteenth test replays a local array of 40 previously captured Open-Meteo responses with a supplied UTC instant in the same Guyana day. The original capture is excluded from the repository. The retained local capture from 14 December at 01:14:39 UTC passed all 3,200 row comparisons, including all four variables. This is replay only.

```sh
node research/astra_forecast_contract_guard_test.mjs "$CAPTURE_JSON" "$CAPTURE_UTC"
```

Integration QA can decide whether to adopt the proposed handling while reviewing PR #3. The preview, CI, release checklist, model code and five schedules are unchanged.
