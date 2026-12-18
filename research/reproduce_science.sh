#!/usr/bin/env bash
# Offline reproducibility for QA. This does not authorize a release.
set -euo pipefail
archive=$(realpath "${1:?Supply trusted original training ZIP}")
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
python -m unittest test_science_review test_temperature test_temperature_eto test_single test_late_wind
python timing_review.py "$archive" "$out/timing.csv"
cmp timing_review.csv "$out/timing.csv"
python humidity_check.py "$archive" "$out/humidity"
for file in offsets comparison; do
    cmp "humidity_results/$file.csv" "$out/humidity/$file.csv"
done
python temperature_eto.py "$archive" "$out/eto.csv"
cmp temperature_results/eto.csv "$out/eto.csv"
python temperature_shadow.py "$archive" verify
python temperature_shadow.py "$archive" verify --humidity
python late_wind.py "$archive" verify
echo 'Timing and humidity reports, prior ET0 and prospective digests reproduced. Independent decision still required.'
