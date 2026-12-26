# Phase 1 · Forecast timing and prospective check

## What the archive can establish

The [single-run endpoint](https://open-meteo.com/en/docs/single-runs-api) selects an initialization in UTC. The [previous-runs feed](https://open-meteo.com/en/docs/previous-runs-api) groups forecasts by nominal day offsets. Initialization, first availability and retrieval are different events. The collection records the exact request, returned response bytes as UTF-8, SHA-256, client request and completion times and HTTP Date. These timestamps establish receipt in this experiment, without reconstructing the original publication time.

The earlier [native-grid comparison](cycle_crosscheck.md) did not identify equivalent inputs. This check instead uses Open-Meteo GFS Seamless for both sides. Fixed sample dates were July 1 and October 1, 2026 at 00, 06, 12 and 18 UTC. For each of six locations and seven nominal leads d, the procedure compares forecast hours 24d through 24d+5 with training rows for those UTC hours. The two adjacent six-hour blocks are negative controls. Half-step tolerances for temperature, rain, humidity and wind are 0.05 °C, 0.05 mm, 0.5 percentage points and 0.05 km/h.

| Nominal offset | Exact rows across all four variables | Within half-step across all four |
|---|---:|---:|
| Days 1–4 | 1,152 / 1,152 | 1,152 / 1,152 |
| Days 5–7 | 379 / 864 | 446 / 864 |

Only 7 of 4,032 adjacent control comparisons were within all four thresholds. At offsets 5–7 the exact multiples of three hours meet all four tolerances. The intervening hours diverge, especially for wind. Cause remains unverified. These observations do not establish a mapping across the entire archive or prove original availability. B001 remains open. [Hourly results](single_audit.csv) and [offset breakdown](single_leads.csv).

## Prospective experiment

The [locked digest](prospective_lock.json) covers the 12 UTC December 14 run. Four earlier runs supply history. All were received by the input cutoff of 20:25 UTC December 14. The cutoff describes inputs only. The Git commit timestamp independently places the digest before the first forecast target. The digest covers ordered rows with forecast values rounded to four decimals. Forecast values are withheld from the public interface.

- Targets are 12 through 17 UTC each day from December 15 through 18, 2026. Six sites × four days × six hours × four variables yields 576 comparisons. These share a cycle and are statistically dependent.
- This experiment uses the six-hour alignment seen at nominal offsets 1–4 only. It is isolated from the live adapter and independent approval process. Each LSTM takes 24 consecutive valid hours at a fixed nominal lead across source cycles. Inputs must have arrived before their own valid hour and by the cutoff. Day 1 lacks sufficient timely history. Its temperature and humidity stay raw. Rain always stays raw. The original wind MLP is evaluated on all four days.
- There are 216 LSTM, 144 MLP and 216 raw fallback values. Scores must preserve these groups and compare the candidate with raw GFS on identical targets. Do not recalculate the lock if reproduction fails.
- Only after December 19 00 UTC and complete ERA5 availability can the scoring command retrieve reference values. It checks the digest first and refuses incomplete or mismatched inputs. No automatic scoring job is configured. No skill claim, deployment decision or training approval follows from this one experiment.

## Reproduce

Use the pinned [offline dependencies and training ZIP](phase1_review.md). The original [13 source responses](validation_retained/20261214/single_runs.zip) are retained. The historical comparisons and prospective digest verification run offline from the repository root.

```sh
set -eo pipefail
out=$(mktemp -d)
python research/single_audit.py "$ARCHIVE" "$out/hours.csv" "$out/leads.csv"
cmp research/single_audit.csv "$out/hours.csv"
cmp research/single_leads.csv "$out/leads.csv"
python research/prospective_check.py "$ARCHIVE" verify
(cd research && python -m unittest test_single)
```

After the observation window closes, use `python research/score_cohort.py "$ARCHIVE" new_output_directory` to obtain the reference and paired report. The destination must be new. The scoring code is fixture-tested only until actual observations are available.
