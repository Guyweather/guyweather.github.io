import os,unittest
from locked_recheck import *


@unittest.skipUnless(os.getenv('LOCKED_LOG') and os.getenv('LOCKED_ROWS'),'needs retained receipts')
class Locked(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.log=Path(os.environ['LOCKED_LOG']).read_text(encoding='utf-8-sig')
        cls.raw=Path(os.environ['LOCKED_ROWS']).read_bytes()
        cls.files=decode(cls.log)

    def test_all(self):
        verify(self.files,match(self.files,self.raw))

    def test_modified_prediction(self):
        with self.assertRaises(ValueError):
            match(self.files,self.raw+b' ')

    def test_missing_or_repeated_chunk(self):
        part=next(l for l in self.log.splitlines() if 'Z REFERENCE_PART era5.json ' in l)
        for bad in (self.log.replace(part,''),self.log+'\n'+part):
            with self.assertRaises(ValueError):
                decode(bad)

    def test_unmatched_site_time_or_value(self):
        for field in ('latitude','time','temperature_2m'):
            data=json.loads(self.files['era5.json'])
            if field=='latitude':
                data[0][field]+=1
            else:
                data[0]['hourly'][field][-1]=None
            with self.assertRaises(ValueError):
                match({**self.files,'era5.json':json.dumps(data)},self.raw)

    def test_detect_wrong_score(self):
        s=self.files['paired_detail.csv']
        first=s.splitlines()[1].split(',')[6]
        with self.assertRaises(ValueError):
            verify({**self.files,'paired_detail.csv':s.replace(first,'100',1)},match(self.files,self.raw))
