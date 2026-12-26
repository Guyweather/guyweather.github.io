"""Offline field export + explicit meteorological scenario -> research diagnostics."""

from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
from crop_registry import profile
from gfs_field_input import diagnose

CHECK = """
import {validateIrrigationInputs} from './irrigation_inputs.mjs';
import {fields} from './staged_farmer_form.mjs';
import {readFileSync} from 'node:fs';
const x=JSON.parse(readFileSync(0,'utf8'));
const errors=validateIrrigationInputs(x);
if(errors.length || Object.keys(x).some(k=>k!=='mode' &&
  !fields(x.mode,x.groundwater_relevant).includes(k))) process.exit(1);
"""


def run(export, scenario):
    if type(export.get("version")) is not int or export["version"] != 1:
        raise ValueError("Unsupported field format")
    f = export["field"]
    checked = subprocess.run(
        ["node", "--input-type=module", "-e", CHECK],
        cwd=Path(__file__).resolve().parent,
        input=json.dumps(f, allow_nan=False),
        text=True,
        timeout=10,
    )
    if (
        checked.returncode
        or f["crop_id"] != scenario["crop_id"]
        or f["location"] != scenario["location"]
    ):
        raise ValueError("Invalid or mismatched field")
    crop = profile(f["crop_id"], scenario["durations"], scenario["p"])
    records = []
    for item in scenario["records"]:
        row = dict(item)
        for key in ("issued", "valid", "available"):
            row[key] = datetime.fromisoformat(row[key])
        records.append(row)
    days = scenario["days"]
    if f["mode"] != "baseline":
        for day in days:
            limit = day.get("infiltration_limit_mm")
            if (
                type(limit) not in (int, float)
                or not 0 <= limit <= 24 * f["infiltration_mm_h"]
            ):
                raise ValueError(
                    "Require an explicit compatible daily infiltration cap"
                )
            if not f["groundwater_relevant"] and day["capillary"] != 0:
                raise ValueError("Unexpected capillary contribution")
    results = diagnose(
        f, crop, records, datetime.fromisoformat(scenario["as_of"]), days
    )
    return dict(
        publication_allowed=False,
        actionable=False,
        crop_id=f["crop_id"],
        crop_source=crop["source"],
        locally_calibrated=False,
        days=results,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            run(*(json.loads(Path(p).read_text()) for p in sys.argv[1:])),
            allow_nan=False,
            indent=2,
        )
    )
