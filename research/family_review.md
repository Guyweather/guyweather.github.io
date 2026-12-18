# Six-family update rehearsal · 17 December

The [48-fit report](family_rehearsal.csv) covers November and December 2025. For each month all six families fit temperature, precipitation, relative humidity and wind. Raw rain remains the only operational rainfall source. Original training artifacts, model choices, approval files and the public site are unchanged.

This bounded exercise tests update mechanics. It uses only dates in the original training period and does not estimate unseen operational skill. For each month a complete 15-day fit window ends eight days before the month starts. The first ten days of the month are the validation window and the last ten the test window. At least eight days separate them. Within each window and each of the 42 site and nominal lead series, the first 23 hours supply sequence history only. This leaves 14,154 training targets and 9,114 targets per comparison window for every family. The same raw inputs and target times are used across families.

The short training window exposed poor MLP extrapolation. All eight MLP fits reported convergence warnings. In the November temperature holdout 1,233 predictions breached the existing physical limits and reverted to raw values. The corresponding mean absolute error, including fallback, was 27.36 °C. This disqualifies the experimental fit. No claims about the previously trained artifacts follow from it. No family is eligible for publication from this exercise.

The temporary directory is a test registry only. Every fitted model is saved, reloaded, and required to reproduce predictions exactly. A manifest binds all 24 files per version. The test changes a temporary pointer, restores the first version, corrupts a file in the second version and verifies that replacement fails without altering the restored pointer. It does not change an operational model. Files are deleted on exit.

The [wind replay](refresh_shadow.py) separately checks five consecutive issue timestamps from December 16 06 UTC to December 17 06 UTC. Receipt times vary. Each issued cycle contains 42 site and lead pairs, 40 unreleased wind predictions and two raw exclusions. It verifies predictions were computed before their target timestamps. Consecutive issue timestamps alone do not prove uninterrupted scheduled execution.

Run from the candidate root with the original pinned training archive and project dependencies. The standard candidate workflow runs the same checks. A new output path is required.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
work=$(mktemp -d)
python research/refresh_shadow.py "$ARCHIVE"
python research/family_rehearsal.py "$ARCHIVE" "$work/families.csv"
python research/test_family_report.py "$work/families.csv"
```
