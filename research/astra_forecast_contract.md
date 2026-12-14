# Raw GFS preview contract

Target: PR #3 at 60e45fff36bcbda9bc8a19c1ab3200a20a391dd7. Scope: the inline weather script in preview.html and Guyana-Weather-Preview.html. These offline checks provide developer evidence for Integration QA. They do not grant release approval.

## Reproduce

Run from this branch with Node.js 22 or later (tested on 24.24.0), Git and both preview blobs in the local Git object database. No package installation, credentials, weather service or CI runner is needed for the test. If the commit is missing, fetch the PR branch once from the project remote before going offline.

```sh
git fetch origin integration/weather-planner-preview
```

Then run offline.

```sh
set -eu
ref=60e45fff36bcbda9bc8a19c1ab3200a20a391dd7
tmp=$(mktemp -d)
for build in preview.html Guyana-Weather-Preview.html; do
  git show "$ref:$build" > "$tmp/$build"
  TZ=Asia/Tokyo node research/astra_forecast_contract.mjs "$tmp/$build"
done
```

The runner checks the full SHA-256 digest against the two reviewed files before executing the weather script. A changed build requires an explicit review of the new input. A Node VM is not a security boundary. Use trusted project inputs only. A minimal DOM, synthetic data, a controllable clock and mock fetch isolate behavior from browser installation and network access. No test data is uploaded to the site.

## Checklist

- [x] Match 40 distinct site names and coordinates against research/locations.json. Check endpoint, GFS seamless model, four variables, Guyana timezone, wind units, one previous day, ten forecast days and no-store request mode.
- [x] Require 264 consecutive hourly timestamps and equally long arrays. The window begins at 00:00 yesterday and ends at 23:00 on day ten in Guyana. Reject short and oversized windows, duplicate hours, a wrong UTC offset, an incorrect unit and all-null data.
- [x] Render exactly eight rows per day from 00:00 through 21:00. Compare all 80 rows against independent indexing of the fixture. Temperature in °C, relative humidity in % and wind in km/h use the hour shown. Rain in mm sums the three preceding hourly intervals ending at the displayed hour. At midnight use 22:00, 23:00 and 00:00. Include days eight through ten.
- [x] Check 03:59:59 UTC on 1 January and the next second. The local date changes at 04:00 UTC. On refresh, reject the old window and accept the new one. The test does not require an already open tab to refresh automatically.
- [x] Keep missing rainfall distinct from zero. A missing interval produces a dash and partial warning while a complete dry interval shows 0.0.
- [x] Clear obsolete rows, chart and dates on HTTP 503, network failure or invalid JSON. Show an error with retry guidance. Confirm recovery on the next valid request.
- [x] Ignore a superseded request whether it succeeds or fails after another location has loaded. The latest location and its own forecast must remain visible.

## Limits

**Issuance age is unavailable.** A matching valid-time window, retrieval clock, HTTP Date or cache setting cannot establish model initialization or first availability. Do not infer same-day cycle freshness, scientific accuracy or promotion eligibility without authenticated source issuance metadata and independent validation. These checks do not evaluate AI, irrigation, real browser layout, TLS, CORS or the deployed origin. Those remain separate review responsibilities.

## Local result

16 tests passed per build with both UTC and Asia/Tokyo as host timezones. These are 16 distinct cases repeated across configurations. The 40-site request loop uses synthetic payloads. It is not a live availability measurement.
