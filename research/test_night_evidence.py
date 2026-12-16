"""Review recorded direct browser evidence offline, without claiming a new live run."""
from pathlib import Path
import hashlib
import json
import unittest

BASE = Path(__file__).resolve().parent
REPORT = BASE / "validation_retained/20261216/night"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RecordedSmoke(unittest.TestCase):
    def test_live_reports(self):
        sites = {x["name"] for x in json.loads((BASE / "locations.json").read_text())}
        self.assertEqual(len(sites), 40)
        api = json.loads((REPORT / "api.json").read_text())
        self.assertEqual(len(api), 40)
        self.assertEqual({r["site"] for r in api}, sites)
        for r in api:
            self.assertIs(r["passed"], True)
            self.assertEqual((r["http"], r["curl"], r["local_day"]), ("200", 0, "2026-12-16"))
            self.assertRegex(r["sha256"], r"^[a-f0-9]{64}$")
        for name in ("public", "preview"):
            rows = json.loads((REPORT / (name+".json")).read_text())
            self.assertEqual(len(rows), 42)
            self.assertEqual({r["site"] for r in rows}, sites)
            self.assertEqual(sum(r["site"]=="Georgetown" for r in rows), 3)
            for r in rows:
                self.assertIs(r["ok"], True)
                self.assertIs(r["hidden"], False)
                self.assertIs(r["visible_error"], False)
                self.assertFalse(r.get("mismatch") or r.get("network"))
                self.assertEqual((r["transport"],r["rendered"],r["day"]),
                                 ("Chromium",80,"2026-12-16"))
                if name=="public":
                    self.assertEqual(r["index_sha256"], "ddbdd2cd7ef58ede8a3f45320ec450bf8defa1a7bedbb903a150497a30b996ad")
                    self.assertRegex(r["api_sha256"], r"^[a-f0-9]{64}$")
        # Do not attribute this dated run to subsequent changed builds.
        for filename, pin in [("index.html","ddbdd2cd7ef58ede8a3f45320ec450bf8defa1a7bedbb903a150497a30b996ad"),
                              ("Guyana-Weather-Preview.html","3917bc8747c5f6cb59583570dcb8292e5c85c133916989a79a762a46ffacb32c")]:
            print(filename, "matches Dec 16 live check", digest(BASE.parent/filename)==pin)
