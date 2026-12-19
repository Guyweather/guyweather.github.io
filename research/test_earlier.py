import unittest
from earlier_check import check,decode,Path


class TestReplay(unittest.TestCase):
    def setUp(self):
        self.rows=decode(Path('earlier.log').read_text())

    def test_reference_count(self):
        self.assertEqual(check(self.rows),720)

    def test_missing_duplicate(self):
        for rows in (self.rows[:-1],self.rows+[self.rows[0]]):
            with self.assertRaises(ValueError):
                check(rows)

    def test_rain_untouched(self):
        next(r for r in self.rows if r['variable']=='precipitation')['value']+=1
        with self.assertRaisesRegex(ValueError,'fallback'):
            check(self.rows)

    def test_inconsistent_reference(self):
        seen=set()
        for r in self.rows:
            k=r['site'],r['valid'],r['variable']
            if k in seen:
                r['era5']+=.01
                break
            seen.add(k)
        with self.assertRaisesRegex(ValueError,'Reference changed'):
            check(self.rows)

    def test_nonfinite(self):
        self.rows[0]['era5']=float('nan')
        with self.assertRaises(ValueError):
            check(self.rows)
