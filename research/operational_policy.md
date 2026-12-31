# Primary refresh monitoring • director-approved timing criterion

Run `python primary_window.py 20261230T06Z` from research with authenticated gh, substituting the latest expected UTC slot. Preserve the five original scheduled receipts and their job hashes. When a record is missing or inconsistent the audit stops. Investigate missing data separately from access errors. Never substitute an older success.

Use the larger of the elapsed start and completion gaps for adjacent verified primary cycles. The six-hour schedule stays fixed.

| Elapsed gap | Monitoring band | Operator response |
|---|---|---|
| Through 6 h 15 min | Normal | Continue monitoring |
| Over 6 h 15 through 6 h 30 | Monitor | Check the next cycle and investigate repeats |
| Over 6 h 30 through 7 h | Warning | Inspect the worker, source and fallback before use |
| Over 7 h | Critical | Escalate incident and withhold guidance until recovery is verified |

Record the strict six-hour result, provider availability, first usable delivery, final confirmation, failed attempts and recoveries separately. A favorable timing band cannot clear a missing or stale source. Do not count a replay or a provisional output as a final receipt. The project director authorized a 375-minute inclusive limit for future timing acceptance only. The first eligible interval ends at the 2026-12-31 18 UTC slot. Use 12 UTC as baseline only. Require four consecutive verified primary intervals. Missing or invalid evidence blocks credit. Timing alone cannot approve service. Independent QA retains scoring authority. The 21600-second series remains a strict diagnostic. No past result or acceptance score changes.

The consumer retains the exact scheduled issue and expires at the next six-hour UTC boundary. A single receipt lacks a previous comparison. The primary audit compares consecutive validated forecasts at matching UTC hours, using the current hour and six following hours for each pilot. Review an hourly jump or same-hour revision of at least 1 mm precipitation, 3 °C temperature or 10 km/h wind, or at least 1 mm rain in any of the next six hours. These provisional engineering screens have no local field calibration. Recheck before use. Forecast changes cannot detect every local storm or replace official warnings.

The audit reports weather at historical completion and separately at review time. An expired record never supplies a current screen. All outputs remain research only, with no irrigation authorization, operational release, dispatch or automatic approval.
