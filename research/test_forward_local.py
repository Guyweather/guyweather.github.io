from unittest import TestCase
from forward_local import *


class Forward(TestCase):
    def setUp(self):
        self.files=archive(Path('evening.log'))
        self.model=load(Path('local.log'))
        self.now=datetime(2026,12,19,2,tzinfo=UTC)

    def run_model(self):
        return build(self.files,self.model,self.now)

    def test_grid(self):
        result=self.run_model()
        self.assertFalse(result['publication_allowed'])
        self.assertEqual(len({tuple(r[:4]) for r in result['rows']}),864)
        self.assertTrue(all(stamp(r[2])>self.now for r in result['rows']))
        self.assertEqual(set(r[3] for r in result['rows']),set(V))

    def test_old_or_future(self):
        for h in (0,6):
            self.now=self.now.replace(hour=h)
            with self.assertRaises(ValueError):
                self.run_model()

    def test_modified_response(self):
        self.files['20261218T18Z.json']['body']+=' '
        with self.assertRaises(ValueError):
            self.run_model()

    def test_hold(self):
        self.model['publication_allowed']=True
        with self.assertRaises(ValueError):
            self.run_model()

    def test_fallback(self):
        for m in self.model['models'].values():
            m['selected']=[False,False]
        self.assertTrue(all(r[4]==r[5] and r[6] for r in self.run_model()['rows']))

    def test_shifted_hours(self):
        record=self.files['20261218T18Z.json']
        data=json.loads(record['body'])
        data[0]['hourly']['time'][48]=data[0]['hourly']['time'][49]
        record['body']=json.dumps(data)
        record['sha256']=hashlib.sha256(record['body'].encode()).hexdigest()
        with self.assertRaises(ValueError):
            self.run_model()
