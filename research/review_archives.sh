#!/usr/bin/env bash
# Reproduce the specialist audits with one verified copy of the training archive.
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
archive=${1:?Provide the original training archive}
data=research/validation_retained/20261214
echo "2c360bbe49cedfd4ab4d75d42234d85f7c5b9948ac891359165f9c1b0a503dcb  $data/flux.zip" | sha256sum -c -
echo "b6a8aead52f2c73f677ea7922b812709c2cb814b149fcf2c1cf6c725ed0c8f9a  $data/eto_daily.csv.gz" | sha256sum -c -
python -c 'import sys; sys.exit(0 if __debug__ else "Audit requires assertions")'
python research/independent_split_joint.py "$archive" > "$work/split.csv"
sed -n '/^location,lead,split,rows/,$p' "$work/split.csv"
python research/single_audit.py "$archive" "$work/single.csv" "$work/leads.csv" > "$work/offsets.txt"
cmp research/single_audit.csv "$work/single.csv"
cmp research/single_leads.csv "$work/leads.csv"
ONEDNN_MAX_CPU_ISA=AVX2 ATEN_CPU_CAPABILITY=avx2 python research/audit_locked.py "$archive"
python research/artifact_matrix.py "$archive"
python research/refresh_shadow.py "$archive"
python research/eto_window.py "$archive" "$data/flux.zip" "$work/groups.csv" "$work/days.csv"
cmp research/eto_window.csv "$work/groups.csv"
gzip -dc "$data/eto_daily.csv.gz" | cmp - "$work/days.csv"
python - "$work/days.csv" <<'PY'
import sys
import pandas as pd
d = pd.read_csv(sys.argv[1])
dates = pd.date_range("2026-06-02", "2026-11-24").strftime("%Y-%m-%d")
sites = ["Aishalton","Annai","Karasabai","Lethem","Rupunau","Surama"]
expected = pd.MultiIndex.from_product([sites, dates, range(1,8)])
observed = pd.MultiIndex.from_frame(d[["site","day","lead"]])
assert observed.is_unique and observed.sort_values().equals(expected)
assert not d[["issuance_verified","publication_allowed"]].any().any()
assert not d.isna().any().any()
print("PASS 1056 unique site-days across 42 complete series. Retrospective only.")
PY
python research/monthly_rehearsal.py "$archive" "$work/monthly.csv"
python - "$work/monthly.csv" <<'PY'
import sys
import pandas as pd
observed = pd.read_csv(sys.argv[1])
expected = pd.read_csv("research/monthly_rehearsal.csv")
pd.testing.assert_frame_equal(observed, expected, rtol=0, atol=1e-6)
assert len(observed)==336 and not observed[["issuance_verified","publication_allowed"]].any().any()
print("PASS two monthly Ridge rehearsals, 336 paired checks, live replacement disabled")
PY

# Small refits on training-only dates, isolated from the release registry.
python research/family_rehearsal.py "$archive" "$work/families.csv"
python research/test_family_report.py "$work/families.csv"

python research/weekly_eto.py > "$work/weekly.csv"
cmp research/weekly_eto.csv "$work/weekly.csv"
python research/qa_weekly.py "$archive" --out "$work/weekly-independent.csv"
python research/wind_followup.py "$archive" > "$work/wind-followup.csv"
cmp research/wind_followup.csv "$work/wind-followup.csv"
