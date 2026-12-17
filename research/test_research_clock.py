import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
import pandas as pd
import research_clock as runner


class Clock(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.t = datetime(2026,12,31,18,tzinfo=timezone.utc)

    def execute(self, kind):
        return runner.run_once(self.root, Path("unused"), kind, lambda:self.t)

    def test_month_boundary_and_restarts(self):
        with patch.object(runner,"monthly",return_value=dict(status="hold")) as job:
            self.assertEqual(self.execute("monthly"),"hold")
            self.t += timedelta(hours=5)
            self.assertEqual(self.execute("monthly"),"already_recorded")
            self.t += timedelta(hours=1)
            self.assertEqual(self.execute("monthly"),"hold")
            self.assertEqual(job.call_count,2)

    def test_retry_and_next_cycle(self):
        with patch.object(runner,"cycle",side_effect=[OSError(),dict(status="ok"),dict(status="ok")]):
            with self.assertRaises(OSError):
                self.execute("cycle")
            self.t += timedelta(minutes=15)
            self.assertEqual(self.execute("cycle"),"ok")
            self.assertEqual(self.execute("cycle"),"already_recorded")
            self.t += timedelta(hours=6)
            self.assertEqual(self.execute("cycle"),"ok")
        failures=list(self.root.glob("*.failed.json"))
        self.assertEqual(len(failures),1)
        self.assertEqual(json.loads(failures[0].read_text())["failure"],"OSError")
        row=json.loads((self.root/"cycle-20261231T18Z.json").read_text())
        self.assertEqual(row["delay_seconds"],900)
        self.assertFalse(row["publication_allowed"])

    def test_reject_crossing_six_hour_boundary(self):
        def late(*args):
            self.t += timedelta(hours=6)
            return {"status":"ok"}
        with patch.object(runner,"cycle",side_effect=late), self.assertRaises(ValueError):
            self.execute("cycle")
        self.assertFalse((self.root/"cycle-20261231T18Z.json").exists())

    def test_no_implicit_promotion(self):
        report=pd.read_csv(Path(__file__).with_name("family_rehearsal.csv"))
        self.assertEqual(runner.guard(report),"hold_convergence_or_coverage")
        report["convergence_warning"]=False
        self.assertEqual(runner.guard(report),"hold_physical_fallback")
        report["holdout_raw_fallback"]=0
        self.assertEqual(runner.guard(report),"hold_issuance")
        report["issuance_verified"]=True
        self.assertEqual(runner.guard(report),"hold_independent_review")

    def test_retained_attempts(self):
        import hashlib
        directory = Path(__file__).parent / "validation_retained/20261217/clock"
        for kind in ("cycle", "monthly"):
            [path] = directory.glob(kind+"-*.start.json")
            start = json.loads(path.read_bytes())
            report = json.loads((directory/(path.name.split("-")[0]+"-"+path.name.split("-")[1]+".json")).read_bytes())
            self.assertTrue(all(report[k]==v for k,v in start.items()))
            self.assertFalse(report["publication_allowed"])
            parse = lambda key: datetime.fromisoformat(report[key])
            self.assertLessEqual(parse("triggered_utc"),parse("completed_utc"))
            self.assertEqual((parse("triggered_utc")-parse("scheduled_utc")).total_seconds(), report["delay_seconds"])
            if kind == "monthly":
                self.assertEqual(report["fits"],48)
                self.assertFalse(report["active_changed"])
                self.assertEqual(report["status"],"hold_convergence_or_coverage")
                self.assertEqual(hashlib.sha256(report["report"].encode()).hexdigest(),report["report_sha256"])
                self.assertEqual(report["report"],Path(__file__).with_name("family_rehearsal.csv").read_text())
            else:
                self.assertTrue(parse("triggered_utc") <= parse("received") <=
                                parse("forecast_completed") <= parse("completed_utc"))
                for suffix,key in [(".json","response_sha256"),(".wind.json","wind_sha256")]:
                    data=(directory/(parse("issue").strftime("%Y%m%dT%HZ")+suffix)).read_bytes()
                    self.assertEqual(hashlib.sha256(data).hexdigest(),report[key])

    def test_persistent_quarantine_and_corruption(self):
        from family_rehearsal import FAMILIES, VARIABLES, digest, verify_bundle
        source = self.root/"trial"
        source.mkdir()
        pins={}
        for month in ("2025-11","2025-12"):
            folder=source/month
            folder.mkdir()
            files={}
            for family in FAMILIES:
                for variable in VARIABLES:
                    p=folder/f"{variable}-{family}"
                    p.write_text("synthetic artifact")
                    files[p.name]=digest(p)
            manifest=folder/"manifest.json"
            manifest.write_text(json.dumps(files))
            pins[month]=digest(manifest)
        active=self.root/"active"
        active.write_text("raw-gfs")
        rows=pd.read_csv(Path(__file__).with_name("family_rehearsal.csv"))
        decision=runner.retain_trial(self.root,self.t,source,pins,rows)
        self.assertFalse(decision['eligible'] or decision['active_changed'])
        held=self.root/'withheld'/decision['version']
        for month in pins:
            verify_bundle(held,month,pins)
        (source/"2025-12"/"temperature_2m-lstm").write_text("damaged")
        with self.assertRaisesRegex(ValueError,"Corrupt artifact"):
            runner.retain_trial(self.root,self.t+timedelta(seconds=1),source,pins,rows)
        self.assertEqual(list(held.parent.iterdir()),[held])
        self.assertEqual(active.read_text(),"raw-gfs")
        verify_bundle(held,"2025-12",pins)
