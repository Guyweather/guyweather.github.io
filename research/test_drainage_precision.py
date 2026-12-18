"""Day-one sensitivity. Only the full-precision path is a model result."""
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
import unittest

from fao56_example38 import replay


class DrainagePrecision(unittest.TestCase):
    def test_prior_rounding_changes_printed_agreement(self):
        with localcontext() as ctx:
            ctx.prec = 40
            # Recalculate independently of the float implementation.
            prior = D('0.60') * 1000 * (D('0.23') - D('0.10')) * D('0.30')
            kc = D('1.2') + D('0.024') * D('0.1') ** D('0.3')
            etc = D('4.5') * kc
            dp = D(40) - prior - etc
            day = next(replay())
            self.assertLess(abs(dp - D(str(day['dp']))), D('1e-12'))
            self.assertEqual(prior, D('23.4'))
            self.assertEqual(dp.quantize(D(1), rounding=ROUND_HALF_UP), 11)
            # Even the smallest ET consistent with printed 5.5 cannot give 12.
            self.assertLess(D(40) - prior - D('5.45'), D('11.5'))
            # Counterfactual only. Rounding the prior can produce the printed 12.
            alternate = D(40) - prior.quantize(D(1), rounding=ROUND_HALF_UP) - etc
            self.assertEqual(alternate.quantize(D(1), rounding=ROUND_HALF_UP), 12)
            self.assertEqual(day['printed_dp'], 12)
            self.assertEqual(day['prior'], 23.4)
