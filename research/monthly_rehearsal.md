# Monthly model update rehearsal

This offline engineering test fits four Ridge models in each of two historical months, November and December 2025. It cannot authorize a production model. The script uses a temporary registry and never modifies the deployed model, the original training ZIP or the approved scope. All temporary model files disappear when the rehearsal ends.

## Reproduce

Use the pinned [review environment](phase1_review.md) and trusted training archive. From the candidate root run

```sh
python research/monthly_rehearsal.py "$ARCHIVE" /tmp/monthly-review.csv
(cd research && python -m unittest test_monthly_rehearsal)
```

The existing archive review compares the [336 stored results](monthly_rehearsal.csv) with a fresh computation. Absolute tolerance for the rounded MAEs is 0.000001. Skill flags must agree.

## Design and outcome

Use only records before January 2026. The original project's 2026 validation and test periods remain outside this exercise. For each month, end training eight days before the month starts. Draw 200,000 complete earlier rows with the original seed 42. Use the original tabular features and Ridge settings. The first ten days of the month form the assessment window and the last ten days provide a second check, leaving at least ten days between them. Every comparison uses 240 identical hours per window. Verify hourly coverage for every site and lead. No hyperparameter search or model selection occurs.

The counts below show where the Ridge trial had lower mean absolute error than raw GFS in both windows, out of 42 site and lead combinations for each variable.

| Month | Temperature | Humidity | Wind | Rain |
|---|---:|---:|---:|---:|
| November 2025 | 42 | 42 | 40 | 13 |
| December 2025 | 42 | 40 | 42 | 14 |

The source months were previously part of project training. These are retrospective software checks using ERA5 references. The comparisons share valid times across leads, and historical issuance times remain unverified. They cannot establish prospective accuracy or support replacing raw rainfall. The first development run passed NumPy group identifiers to a strict integer validator and produced false negatives. The final script checks scope, normalizes lead keys and cross-checks every verdict against a separate direct MAE comparison.

The rehearsal saves model coefficients with their feature order and digest, switches between two temporary versions, rejects a damaged copy, verifies that the active copy was unaffected and restores the first version exactly. The atomic replacement test covers a single writer. It does not exercise a production service, all six model families, or automatic monthly deployment. Independent approval, demonstrated forecast availability, an untouched future comparison and a production rollback test remain open.
