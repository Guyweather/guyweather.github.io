"""Exercise the actual dated scheduler without feeding printed outcomes back."""
from datetime import date, timedelta
import unittest
from crop_water import dated_threshold_schedule
from fao56_example38 import ETO, PRINTED, replay
from field_diagnostic import evaluate
import test_field_diagnostic as fixtures

CONFIG=dict(tew_mm=18.,rew_mm=8.,initial_surface_depletion_mm=18.,
            initial_wetted_fraction=.8,refill_increment_mm=1.,wetting_time='early')


def example():
    days=[]
    for i,eto in enumerate(ETO):
        rain=6. if i==5 else 0.
        days.append(dict(date=(date(2000,1,1)+timedelta(days=i)).isoformat(),
            source='FAO-56 example 38, synthetic calendar',eto=eto,
            taw=130*(.30+i*.06/11),p=.60,added_layer_depletion_fraction=0.,
            significant_rain=bool(rain),rain=rain,rain_low=rain,rain_high=rain,runoff_low=0.,capillary=0.,
            max_gross_mm=50.,infiltration_limit_mm=50.,
            kcb=.30+.10*i/9,kcmax=1.2+.024*.1**.3,
            exposed_fraction=.92-.06*i/9,irrigation_wetted_fraction=.8))
    days[0]['observed_net_mm']=40.
    return days


def schedule(days,config=CONFIG):
    return dated_threshold_schedule(days,days[0]['taw']*.6,1.,1.,dual=config)


class DualSchedule(unittest.TestCase):
    def test_equation_and_printed_targets(self):
        rows=schedule(example())
        self.assertEqual([(i+1,r['net_irrigation_mm']) for i,r in enumerate(rows)
                          if r['net_irrigation_mm']],[(1,40.),(12,28.)])
        keys=dict(kc='kc',ke='ke',etc='actual_etc',start='after_wetting_mm',
                  end='depletion',dp='deep_percolation',surface_end='surface_depletion_mm',
                  surface_dp='surface_drainage_mm',net='net_irrigation_mm',prior='start_depletion_mm')
        for result,expected in zip(rows,replay(),strict=True):
            for field,output in keys.items():
                self.assertAlmostEqual(result[output],expected[field],places=10)
            self.assertFalse(result['actionable'] or result['publication_allowed'])
        for key,places in dict(kc=2,ke=2,etc=1,start=0,end=0,dp=0).items():
            diff=[i+1 for i,r in enumerate(rows) if round(r[keys[key]],places)!=PRINTED[key][i]]
            self.assertEqual(diff,[1] if key=='dp' else [],key)
        self.assertAlmostEqual(rows[0]['deep_percolation'],11.14587178,places=6)
        self.assertFalse(rows[11]['applied_observation'])
        print('Dated dual scheduler: 12 daily equation matches. Printed drainage discrepancy on day 1.')

    def test_limits(self):
        for bad in [dict(capillary=1),dict(exposed_fraction=0),dict(kcb=None),dict(kcmax=.2),
                    dict(observed_net_mm=51),dict(eto=True),dict(added_layer_depletion_fraction=None)]:
            days=example()
            days[1].update(bad)
            with self.assertRaises(ValueError):
                schedule(days)
        for bad in [dict(tew_mm=8),dict(wetting_time='late'),dict(rew_mm=float('nan'))]:
            with self.assertRaises(ValueError):
                schedule(example(),dict(CONFIG,**bad))
        day=example()[0]
        del day['observed_net_mm']
        day.update(infiltration_limit_mm=0.)
        r=schedule([day])[0]
        self.assertEqual(r['net_irrigation_mm'],0)
        self.assertTrue(r['threshold_exceeded'])

    def test_field_link(self):
        f=fixtures.FieldTests()
        f.setUp()
        base=f.evaluate()
        with self.assertRaises(ValueError):
            evaluate(f.field,f.crop,f.cycle,f.days,dual=CONFIG)
        f.field['mode']='enhanced'
        for day in f.days:
            day.update(kcb=.4,kcmax=1.2,exposed_fraction=.8,irrigation_wetted_fraction=.8)
        rows=evaluate(f.field,f.crop,f.cycle,f.days,dual=CONFIG)
        for original,row in zip(base,rows,strict=True):
            b=row['diagnostic_balance']
            self.assertEqual(b['method'],'dual_early')
            self.assertEqual(row['raw_rain_mm'],original['raw_rain_mm'])
            self.assertEqual(row['single_demand_mm'],original['crop_et_mm'])
            self.assertAlmostEqual(row['crop_et_mm'],row['kc']*row['eto_mm_day'])
            self.assertFalse(row['publication_allowed'] or b['actionable'])
            self.assertLessEqual(b['gross_irrigation_mm'],40)
            self.assertAlmostEqual(b['net_irrigation_mm'],b['gross_irrigation_mm']*.8)
        del f.days[1]['kcb']
        with self.assertRaises(ValueError):
            evaluate(f.field,f.crop,f.cycle,f.days,dual=CONFIG)

    def test_conservation_and_rain_budget(self):
        import random
        rng=random.Random(38)
        for _ in range(1000):
            day=example()[0]
            del day['observed_net_mm']
            rain=rng.uniform(0,80)
            limit=rng.uniform(0,45)
            runoff=rng.uniform(0,rain)
            eff=rng.uniform(.2,1)
            day.update(eto=rng.uniform(0,8),rain=rain,rain_low=rain,rain_high=rain,
                       significant_rain=True,runoff_low=runoff,infiltration_limit_mm=limit,irrigation_wetted_fraction=1.)
            d=rng.uniform(0,30)
            r=dated_threshold_schedule([day],d,eff,.7,dual=CONFIG)[0]
            incoming=r['rain_infiltrated_mm']+r['net_irrigation_mm']
            self.assertLessEqual(incoming,limit+1e-10)
            self.assertAlmostEqual(rain,runoff+r['rain_infiltrated_mm']+r['surface_excess_mm'])
            self.assertAlmostEqual(d+r['actual_etc']+r['deep_percolation'],r['depletion']+incoming)
            self.assertAlmostEqual(r['gross_total_litres'],r['net_irrigation_mm']/eff*7000)

    def test_wetting_requires_explicit_classification(self):
        day=example()[5]
        del day['significant_rain']
        with self.assertRaisesRegex(ValueError,'Declare'):
            dated_threshold_schedule([day],5.,1.,1.,dual=CONFIG)
        for significant,fw in [(True,1.),(False,.8)]:
            r=dated_threshold_schedule([dict(day,significant_rain=significant)],5.,1.,1.,dual=CONFIG)[0]
            self.assertEqual(r['wetted_fraction'],fw)
