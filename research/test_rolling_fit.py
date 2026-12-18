import json
from datetime import datetime
import unittest
from pathlib import Path
from rolling_fit import UTC,period,encode
from recover_fit import extract,digest,recover,check

ROOT=Path(__file__).parent/'validation_retained/20261218'
PIN='f043c6be1da622a083446955ab726d1179f01a1ef0f62da82ff0d663658a698d'


class Rolling(unittest.TestCase):
    def test_calendar(self):
        self.assertEqual(period(datetime(2026,12,18,tzinfo=UTC))[0].date().isoformat(),'2026-11-28')
        self.assertEqual(period(datetime(2027,1,18,tzinfo=UTC))[0].date().isoformat(),'2026-12-29')
        with self.assertRaises(ValueError):
            period(datetime(2026,12,17,tzinfo=UTC))

    def test_recovery(self):
        data=(ROOT/'ridge.json').read_bytes()
        log='RESEARCH_DIGEST '+PIN+'\nRESEARCH_BUNDLE '+data.decode()+'\n'
        self.assertTrue(recover(*extract(log))['rejected_corruption'])
        with self.assertRaises(ValueError):
            extract(log+log)
        with self.assertRaises(ValueError):
            recover(data+b'x',PIN)
        for patch in [dict(publication_allowed=True),dict(issuance_verified=True),dict(sources={})]:
            changed=encode(dict(json.loads(data),**patch))
            with self.assertRaises(ValueError):
                check(changed,digest(changed))
