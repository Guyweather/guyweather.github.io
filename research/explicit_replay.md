# B001 diagnostic · nominal day boundaries

The [new cycle](cycle_review.md) supplied an opportunity to test the existing input rule against actual archived runs. This is a developer diagnostic, separate from production and independent review.

## Which hours match the training archive?

For a nominal offset d, compare two six-hour blocks with the matching valid hours in the original paired archive. Both include the exact 24d boundary. Each row must match temperature, precipitation, humidity and wind together. Six sites and 16 explicit GFS Seamless initializations give 576 comparisons per nominal day in each block.

| Forecast hours relative to initialization | Days 1–4 exact | Days 5–7 exact |
|---|---:|---:|
| 24d − 5 through 24d | 387 / 2,304 | 276 / 1,728 |
| 24d through 24d + 5 | 2,304 / 2,304 | 827 / 1,728 |

[Per-day counts](explicit_alignment.csv) include diagnostic rounding comparisons. This reuses the July, August, October and November samples, without adding new historical dates. The earlier block illustrates the end of the existing day window. It is not the entire interval permitted by that rule. For days 5–7 retain only the previously sampled three-hour boundaries for experimental wind. No interpolation.

## What would the existing input adapter accept?

Using the December 14 18 UTC cycle, we reconstructed 716 distinct site, hour and nominal lead input records from the committed responses. The existing adapter permits input ages greater than 24(d−1) and at most 24d hours. Applying its checks to the same records with reconstructed receipt identifiers gave these results.

| Model | Within existing timing rule | Outside timing rule |
|---|---:|---:|
| Temperature and humidity LSTM | 0 | 264 |
| Wind MLP | 40 | 136 |

Even a target exactly on a boundary can have preceding LSTM history beyond the adapter limit. These are compatibility results, not 400 incorrect weather forecasts. Receipt identifiers were rebuilt from the same data, so they cannot confer independent approval. The publisher and existing adapter are unchanged.

The separate replay checks the original lock first, then rebuilds features from the UTC initialization, valid hour and actual receipt. It requires the correct site, continuous history, same nominal day, source, units and availability before the individual valid hour and by the cutoff. It rejects out-of-scope variables, excluded wind groups, unsupported horizons and mismatched records. It reproduced all 440 unadjusted AI values at four decimals. The other 172 targets remain raw. This is numerical reproducibility on captured inputs. It does not prove when historical training data first became available or validate prediction skill.

## Reproduce offline

Use the [pinned dependencies and original archive](phase1_review.md). No network or workflow dispatch is needed.

```sh
set -e
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
out=$(mktemp -d)
python research/explicit_replay.py "$ARCHIVE" "$out/align.csv"
cmp research/explicit_alignment.csv "$out/align.csv"
(cd research && python -m unittest test_explicit_replay test_cycle_review)
```
