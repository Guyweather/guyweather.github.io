from unittest import TestCase
from cycle_transfer import *
from check_local import audit
import tempfile


class Transfer(TestCase):
    def setUp(self):
        self.data=load(Path('local.log'))
        self.source=next(Path('.').glob('2026-12-05-50321443300-*.json')).read_bytes()

    def test_archive(self):
        with self.assertRaises(ValueError):
            replay(self.source[:-1],self.data)

    def test_changed_model(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'log'
            p.write_text(Path('local.log').read_text().replace(MODEL,'0'*64))
            with self.assertRaises(ValueError):
                load(p)

    def test_release(self):
        self.data['publication_allowed']=True
        with self.assertRaises(ValueError):
            replay(self.source,self.data)

    def test_stress(self):
        rows=decode(Path('earlier.log').read_text())
        audit(self.data,rows)
        self.data['stress'][0]['candidate']+=.1
        with self.assertRaises(ValueError):
            audit(self.data,rows)

    def test_replay(self):
        frame=replay(self.source,self.data)
        self.assertEqual(len(frame),6912)
        self.assertEqual(frame.groupby(['variable','site','lead']).size().tolist(),[192]*36)
        with self.assertRaises(ValueError):
            assess(pd.concat([frame.iloc[1:],frame.tail(1)]))
