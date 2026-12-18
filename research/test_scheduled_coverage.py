from datetime import timedelta
from pathlib import Path
import unittest
from scheduled_coverage import FIRST, STEP, OFFSET, inventory, read_log


def attempt(run,i):
    start=FIRST+STEP*i
    return run,start,start+OFFSET,start+OFFSET+timedelta(minutes=1)


class CoverageTests(unittest.TestCase):
    def test_attempts(self):
        out=inventory(FIRST+STEP*3+OFFSET,[attempt(1,0),attempt(2,2),attempt(3,2)])
        self.assertEqual([r['state'] for r in out],['verified','no_verified_receipt','verified','pending'])
        self.assertEqual(out[2]['gap_s'],43200)
        self.assertEqual(len(out[2]['run_ids']),2)

    def test_reject(self):
        for bad in [[attempt(1,0),attempt(1,0)],[attempt(3,5)]]:
            with self.assertRaises(ValueError):
                inventory(FIRST+STEP,bad)
        with self.assertRaises(ValueError):
            read_log(Path(__file__).parent/'validation_retained/20261218/clock.log','unused')
