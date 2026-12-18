"""Developer-only model loading and fallback test. No publication or skill claim.

Run from PR #5 root with python research/artifact_matrix.py training.zip
The input weather is archived. Synthetic timely receipts are positive controls
only. The actual late receipt is tested separately. No model is promoted.
"""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from datetime import datetime, timedelta
import csv, json, math, sys
from phase1_inference import Shadow, receipt
from single_audit import validate, NAMES, VARIABLES, UNITS, PIN
from paired_export import MODELS

if not __debug__:
    raise RuntimeError("Assertions required")
archive = Path(sys.argv[1])
assert sha256(archive.read_bytes()).hexdigest() == PIN
origin = datetime.fromisoformat("2026-12-15T00:00:00+00:00")
record = Path("research/validation_retained/20261215/20261215T00Z.json")
assert sha256(record.read_bytes()).hexdigest() == "584ec032e8a8b01171d392ecd2b56d9f8218176a22005481a373f5324bb74d17"
actual, data = validate(json.loads(record.read_bytes()), origin)
control = origin + timedelta(minutes=30)
assert control < origin + timedelta(hours=1) < actual < origin + timedelta(hours=24)
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["family","variable","site","artifact_sha256","control_loaded",
                 "actual_receipt_candidate","raw_preserved","publication_allowed"])
with TemporaryDirectory() as tmp, ZipFile(archive) as z:
    for family in (*MODELS, "lstm"):
        for variable in VARIABLES:
            filename = variable + "_" + family + (".pt" if family=="lstm" else ".joblib")
            path = Path(tmp) / filename
            path.write_bytes(z.read(filename))
            pin = sha256(path.read_bytes()).hexdigest()
            for site in NAMES:
                rows = [dict(location=site, issued=origin, previous_day=1,
                             available=control, valid=origin+timedelta(hours=i),
                             units=UNITS, source="gfs_seamless",
                             raw={k:data[site][k][i] for k in VARIABLES})
                        for i in range(1,25)]
                observed = [dict(r, available=actual) for r in rows]
                accepted = {receipt(r) for r in rows+observed}
                runner = Shadow(tmp, {(site,variable,1):(family,pin)}, accepted)
                positive = runner.predict(rows,control,variable)
                assert positive["candidate"] is not None and math.isfinite(positive["candidate"]), positive
                short = runner.predict(rows[1:],control,variable)
                assert (short["candidate"] is None) == (family=="lstm")
                real = runner.predict(observed,actual,variable)
                assert (real["candidate"] is None) == (family=="lstm"), real
                before = runner.predict(observed,control,variable)
                assert before["raw"] is None and before["candidate"] is None
                gated = runner.forecast(observed,actual)[variable]
                assert (gated["candidate"] is None) == (family=="lstm" or variable=="precipitation")
                for r in (positive,short,real,gated):
                    assert r["raw"] == rows[-1]["raw"][variable] and not r["publication_allowed"]
                writer.writerow([family,variable,site,pin,True,gated["candidate"] is not None,True,False])
                del runner
            path.unlink()
