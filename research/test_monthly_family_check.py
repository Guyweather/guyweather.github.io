import unittest
from tempfile import TemporaryDirectory
import numpy as np
from registry_link import pack
from pathlib import Path
from monthly_family_check import series
from test_registry_link import DATA,PIN


class MonthlyInput(unittest.TestCase):
    def test_lead_histories(self):
        name,data=pack((DATA/'ridge.json').read_bytes(),PIN,(DATA/'inputs.gz.b64').read_text(),50282210855)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/name
            path.write_bytes(data)
            x,y=series(path)
            self.assertEqual(x.shape,(7098,24,11))
            self.assertEqual(y.shape,(7098,4))
            for i in range(42):
                z=x[i*169:(i+1)*169]
                self.assertTrue(np.all(z[:,:,4]==(i%7)+1))
                np.testing.assert_array_equal(z[1:,:-1],z[:-1,1:])
            path.write_bytes(data[:-1])
            with self.assertRaises(ValueError):
                series(path)
