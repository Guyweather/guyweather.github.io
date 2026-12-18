# Can native GFS timestamps be assigned to the training inputs?

**No evidence supports that substitution.** Across three known cycles, six Region 9 sites and seven daily offsets, zero of 126 aligned rows matched all three instantaneous variables within the diagnostic half-step thresholds. B001 remains open. This is a screening comparison, not a test of forecasting skill or proof of leakage.

| Quantity | Absolute difference threshold | Within threshold | Median absolute difference |
|---|---:|---:|---:|
| Temperature | 0.05 °C | 1/126 | 0.676 °C |
| Relative humidity | 0.5 percentage points | 16/126 | 2.05 percentage points |
| Wind speed | 0.05 km/h | 3/126 | 1.340 km/h |

The thresholds describe rounding to a tenth of a degree, an integer percentage and a tenth of a km/h respectively. They are comparison assumptions, not provider guarantees. Native 0.25° grid points can differ from provider target coordinates, elevation adjustments, interpolation, blending and time processing. Even identical values cannot establish issuance or when a forecast became available.

The [table](cycle_crosscheck.csv) joins site, valid UTC hour and nominal day to the corresponding 24-hour multiple from January 1 at 00 UTC, February 1 at 06 UTC and March 1 at 12 UTC in 2026. Only the native side has known cycle times. Temperature was converted from kelvin and wind from vector components to km/h. Rainfall was excluded because native accumulated precipitation and the single training hour describe different intervals. Days 8–10 have no comparable training features.

For independent review, keep the original training issue fields unknown. Require source-specific issuance and actual availability evidence before generating any inference receipts. Preserve native cycle records separately. Do not replace provider values with native grid values under the same model identity.

## Reproduction

Use the [pinned environment and training archive](phase1_review.md). From the repository root, with ARCHIVE set to the absolute original training ZIP path, run the following in Bash.

```sh
set -eo pipefail
result=$(mktemp)
python research/cycle_crosscheck.py "$ARCHIVE" "$result"
cmp "$result" research/cycle_crosscheck.csv
(cd research && python -m unittest test_cycle_crosscheck)
```

The full command checks the training archive hash before reading the paired table. The hosted unit tests use retained rows and both archived native sources. They reject malformed cycles, duplicate keys, missing components and spatial inconsistencies. The exact-match fixture verifies that even perfect numerical agreement issues no approval.
