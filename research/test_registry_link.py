import unittest
from registry_link import ROOT,pack,load,evaluate,digest,base64,gzip,json,datetime

DATA=ROOT/'validation_retained/20261218'
PIN='f043c6be1da622a083446955ab726d1179f01a1ef0f62da82ff0d663658a698d'


def captured(log):
    chunks={}
    pins={}
    for line in (DATA/log).read_text().splitlines():
        if ' CLOCK_FILE ' in line:
            _,_,name,pin,size=line.split()
            chunks[name]=''
            pins[name]=pin
        if ' CLOCK_PART ' in line:
            _,_,name,offset,part=line.split()
            if int(offset)!=len(chunks[name]):
                raise ValueError('Log gap')
            chunks[name]+=part
    result={}
    for name,data in chunks.items():
        raw=gzip.decompress(base64.b64decode(data))
        if digest(raw)!=pins[name]:
            raise ValueError('Receipt mismatch')
        result[name]=json.loads(raw)
    receipt,=[v for k,v in result.items() if k.startswith('cycle-') and not k.endswith('start.json')]
    issue=datetime.fromisoformat(receipt['issue'])
    return issue,result[issue.strftime('%Y%m%dT%HZ.json')]


class Registry(unittest.TestCase):
    def setUp(self):
        self.name,self.raw=pack((DATA/'ridge.json').read_bytes(),PIN,
                                (DATA/'inputs.gz.b64').read_text(),50282210855)

    def test_both_cycles(self):
        obj,receipt=load(self.name,self.raw)
        self.assertTrue(receipt['rejected_corruption'])
        self.assertFalse(receipt['publication_allowed'])
        for log in ['scheduled.log','second.log']:
            issue,weather=captured(log)
            values=evaluate(obj,weather,issue)
            self.assertEqual(len({tuple(v[:2]) for v in values}),294)

    def test_integrity(self):
        for bad in [self.raw+b' ',self.raw[:-1]]:
            with self.assertRaises(ValueError):
                load(self.name,bad)
        obj,_=load(self.name,self.raw)
        issue,weather=captured('second.log')
        obj['versions'][max(obj['versions'])]['offset'][0]=500
        with self.assertRaisesRegex(ValueError,'nonphysical'):
            evaluate(obj,weather,issue)
        with self.assertRaisesRegex(ValueError,'Stale'):
            evaluate(obj,weather,issue.replace(year=2027))

    def test_prior_recovered(self):
        from unittest.mock import patch,MagicMock
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from registry_link import attach
        issue,weather=captured('second.log')
        with TemporaryDirectory() as folder,patch.dict('sys.modules',field_refresh=MagicMock()):
            root=Path(folder)
            import field_refresh
            field_refresh.read_snapshot.return_value.digest="fixture"
            (root/issue.strftime('%Y%m%dT%HZ.json')).write_text(json.dumps(weather))
            good=root/self.name
            good.write_bytes(self.raw)
            bad=root/('2099-'+self.name)
            bad.write_bytes(self.raw[:-1])
            record=dict(issue=issue.isoformat(),response_sha256='fixture',publication_allowed=False,status='withheld')
            with self.assertRaisesRegex(ValueError,'No verified'):
                attach(root,record,[bad])
            attach(root,record,[good,bad])
            data=json.loads((root/'withheld-ridge.json').read_bytes())
            self.assertEqual(data['registry'],self.name)
            self.assertEqual(data['rejected'][0][0],bad.name)
            self.assertFalse(data['publication_allowed'])
