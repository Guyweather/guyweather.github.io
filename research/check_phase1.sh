#!/usr/bin/env bash
# Offline developer regression, from any directory. See phase1_review.md for dependencies.
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export FIELD_TEST_DIR="$work"
archive=research/validation_retained/20261213/expansion.zip
echo "bb21798f9d7939f7bf9eb50dd9d2a41061018fd03c1423bc045ee1af1219b1e2  $archive" | sha256sum -c -
python research/audit_expansion_provenance.py "$archive"
(
  cd research
  python -m unittest discover -v
  python ai_sequence.py
  python ai_promotion.py
  for test in test*.mjs; do node "$test"; done
)
for kind in modular standalone; do
  unset PREVIEW_URL
  if [[ $kind == standalone ]]; then export PREVIEW_URL="file://$PWD/Guyana-Weather-Preview.html"; fi
  rm -f "$work"/{accurate,baseline,enhanced}.json
  python research/browser_check.py --fixture
  python research/test_phase1_field.py "$work"
done
if [[ -n ${ARCHIVE:-} ]]; then
  python research/phase1_replay.py "$ARCHIVE" "$work/overall.csv" "$work/sites.csv"
  cmp research/phase1_replay.csv "$work/overall.csv"
  cmp research/phase1_site_errors.csv "$work/sites.csv"
  echo "Both historical reports reproduced"
else
  echo "Historical replay skipped. Set ARCHIVE to the pinned original training ZIP."
fi
if [[ -n ${ARCHIVE:-} ]]; then
  python research/phase1_eto.py "$ARCHIVE" "$work/eto.csv" "$work/weather.csv"
  cmp research/phase1_eto.csv "$work/eto.csv"
  gzip -dc research/validation_retained/20261214/weather.csv.gz | cmp - "$work/weather.csv"
  echo "ET0 inputs and results reproduced"
fi
