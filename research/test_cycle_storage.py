"""Offline checks for retained, issue-keyed six-site weather responses."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from single_audit import BUNDLE, HISTORY, validate
from single_collect import fetch


class CycleStorage(unittest.TestCase):
    def setUp(self):
        self.issue = HISTORY[0]
        self.name = self.issue.strftime("%Y%m%dT%HZ.json")
        with ZipFile(BUNDLE) as bundle:
            self.record = json.loads(bundle.read(self.name))

    def test_continuity_even_if_digest_matches(self):
        data = json.loads(self.record["body"])
        times = data[5]["hourly"]["time"]
        times[100] = times[99]
        body = json.dumps(data)
        with self.assertRaisesRegex(ValueError, "site, time or units"):
            validate(dict(self.record, body=body,
                          sha256=hashlib.sha256(body.encode()).hexdigest()), self.issue)

    def test_no_overwrite_or_refetch_of_corrupt_record(self):
        with tempfile.TemporaryDirectory() as tmp, patch("single_collect.urlopen") as http:
            folder = Path(tmp)
            target = folder / self.name
            target.write_text(json.dumps(self.record))
            before = target.read_bytes()
            fetch(self.issue, folder)
            self.assertEqual(target.read_bytes(), before)
            target.write_text("{}")
            with self.assertRaises((KeyError, ValueError)):
                fetch(self.issue, folder)
            self.assertEqual(target.read_text(), "{}")
            http.assert_not_called()

    def test_competing_writer_keeps_first_receipt(self):
        from datetime import datetime
        with tempfile.TemporaryDirectory() as tmp, patch("single_collect.urlopen") as http, \
                patch("single_collect.datetime") as clock:
            folder = Path(tmp)
            target = folder / self.name
            original = json.dumps(self.record, indent=2)
            rec = self.record
            clock.now.side_effect = [datetime.fromisoformat(rec[k]) for k in ("requested", "received")]
            response = http.return_value.__enter__.return_value
            response.status, response.url = 200, rec["url"]
            response.headers = {"Date":rec["server_date"]}
            def read():
                target.write_text(original)
                return rec["body"].encode()
            response.read.side_effect = read
            fetch(self.issue, folder)
            self.assertEqual(target.read_text(), original)
