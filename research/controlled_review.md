# December 17 · Controlled schedule and ET₀ verification

Run from the repository root in the existing Phase 1 environment.

```sh
python research/qa_schedule_oracle.py
python research/browser_field_link.py
(cd research && python -m unittest test_local_field test_eto_receipts)
python research/eto_receipts.py | cmp - research/eto_receipts.csv
```

## Irrigation schedule

Only the browser test harness starts the loopback server with the audit switch. Neither the normal command line nor a field submission enables it. The public page is unchanged. Synthetic Lethem fields use 2 ha, 80% efficiency and six local days from December 16. The independent test fixture uses the same ET₀ implementation with separately aggregated weather and an alternative storage calculation. It checks schedule arithmetic, not field accuracy.

Baseline replaces daily crop demand less same-day rain with no carryover. This optimistic assumption is paired with zero effective rainfall. The other two modes carry separate soil balances through the GFS and dry cases. Enhanced soil consistency screening does not establish a calibrated adjustment. The scenarios describe sensitivity, not confidence intervals. Dates, net and gross depths and gross field litres are compared in Chromium. No farmer advice or model promotion.

## Six dated GFS issues

The [receipt manifest](eto_receipts.json) pins six files by SHA-256. Each contains the original request URL, retrieval and server timestamps, provider body and body digest. Sources are NOAA GFS Seamless via [Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Each archive is checked for 240 continuous UTC hours per site and receipt before the local target day. Instantaneous samples use local 00–23 hours. Preceding-hour rainfall and shortwave radiation use intervals ending 01–24 hours.

The [comparison](eto_receipts.csv) intersects all six cycles at the same six locations on December 18–20. This gives 108 rows and only 18 unique site-days. There is a gap between December 15 00 UTC and December 16 06 UTC. This sample demonstrates acquisition and replay only. It cannot establish continuous operation, assign timestamps to older training data, replace field observations or measure future accuracy.
