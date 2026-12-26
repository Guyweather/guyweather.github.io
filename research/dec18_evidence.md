# December 18 · Research automation and wind sensitivity

## Reproduce the first hosted run

The [startup job](https://github.com/Guyweather/guyweather.github.io/actions/runs/50224448081/job/154899475738) executed the fixed 657591a candidate at 04:25 UTC. The [workflow](https://github.com/Guyweather/guyweather.github.io/blob/b4fdcffd9db65352f3daf3c3b2e301db9fea8c2f/.github/workflows/phase1-clock.yml) uses a public standard runner with read-only repository permissions. The push triggered the startup. The receipt shows 15,936 seconds of delay from the 00 UTC slot. Treat every retrieval of the same GFS issue as one sample.

The retained log contains only CLOCK_FILE and CLOCK_PART lines. Compare them with the original job log. To check receipt consistency and recompute predictions use the original training archive (15943989706) and the candidate environment.

```sh
python research/clock_receipts.py research/validation_retained/20261218/clock.log "$ARCHIVE" cycle monthly
(cd research && python -m unittest test_clock_evidence)
python research/wind_overlap.py
```

The cycle verified 36 site-days and 42 wind endpoints, comprising 40 withheld predictions and two raw fallbacks. The monthly rehearsal produced 48 historical refits with eight convergence warnings. It left the active settings unchanged. Its runner-local model files expire with the job. Only evidence survives in the logs. The archive must remain available and match the pinned SHA-256. Missing inputs stop the job. There is no automatic promotion or production release.

Scheduled starts are requested for 00:13, 06:13, 12:13 and 18:13 UTC daily and 01:43 UTC on the first of each month for the historical rehearsal. Verify event type, timestamps, gaps and earliest forecast validity on each independent run. A push, late retry or historical trial cannot demonstrate regular maintenance. Operational monthly training on updated observations and durable storage of verified bundles remain open.

## Sealed comparison

The [reference check](https://github.com/Guyweather/guyweather.github.io/blob/d09a3937feeb71e984891baf52a4c5c93f69b7dc/.github/workflows/phase1-reference.yml) verifies the exact digest of 576 entries including raw fallbacks. The first scheduled evaluation is December 19 at 00:31 UTC, then daily through December 30, 2026. Require the first complete, valid ERA5 response. Preserve any later revisions separately. A green run can mean waiting for observations. Only a diagnostic CSV with the complete reference and its source qualifies for review. No inference of historical issuance, calibration or scientific approval follows from this test.

## Wind error sensitivity

Using the fixed December 17 follow-up CSV, define improvement as raw absolute error minus candidate absolute error in km/h. Group all sites and leads on the same UTC verification date together. The 294 comparisons reuse 78 site-time outcomes across just 13 dates. The pooled improvement was 0.923. Giving each verification date equal weight yielded 1.051. Removing each contiguous seven-day block in turn left a pooled improvement between 0.530 and 1.375. Lethem worsened in every such comparison (improvement −2.092 to −1.256). The sign for Rupunau depended on the omitted block (−1.344 to 1.875). Keep raw GFS available at all sites.

The [full output](wind_overlap.json) also covers one-day and three-day omissions and whole forecast issues. These ranges describe sensitivity only. They are not confidence intervals and the small sample cannot establish generalization.
