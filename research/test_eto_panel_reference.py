import unittest
from unittest.mock import patch
import eto_panel_reference as p


class Panel(unittest.TestCase):
    def setUp(self):
        self.sites=[]
        for i,(name,(lat,lon)) in enumerate(sorted(p.PILOT.items())):
            hours={v:[x]*len(p.TIMES) for v,x in zip(p.FIELDS,[26,68,10,120])}
            hours['time']=[t.strftime('%Y-%m-%dT%H:%M') for t in p.TIMES]
            self.sites.append(dict(location_id=i,latitude=lat,longitude=lon,utc_offset_seconds=0,
                timezone='GMT',hourly=hours,hourly_units=dict(p.UNITS),elevation=100))
        self.rows=[dict(site=s,issue=t.isoformat(),date=d.isoformat(),raw_eto=4.,adjusted_eto=5.,
                        publication_allowed=False) for s,t,d in sorted(p.expected())]

    def parse(self):
        return p.parse(p.json.dumps(self.sites))

    def test_scope(self):
        self.assertEqual((336,54),(len(self.rows),len(self.parse())))
        self.assertIn('models=era5',p.address())

    def test_flux(self):
        h=self.sites[0]['hourly']['shortwave_radiation']
        h[4]=None
        self.parse()
        h[28]=None
        with self.assertRaises(p.PendingReference):
            self.parse()

    def test_missing(self):
        self.sites[-1]['hourly']['temperature_2m'][-21]=None
        with self.assertRaises(p.PendingReference):
            self.parse()

    def test_units(self):
        self.sites[1]['hourly_units']['wind_speed_10m']='m/s'
        with self.assertRaises(ValueError):
            self.parse()

    def test_shift(self):
        self.sites[1]['hourly']['time'].reverse()
        with self.assertRaises(ValueError):
            self.parse()

    def test_duplicate(self):
        self.assertFalse(p.complete(self.rows[:-1]+self.rows[:1]))

    def test_weights(self):
        for r in self.rows:
            if r['date']==p.DAYS[0].isoformat():
                r['adjusted_eto']=14.
        out=p.compare(self.rows,dict.fromkeys(self.parse(),4.))
        self.assertAlmostEqual(out['equal_site_day_weights'][0]['change_mm_day'],2.)
        self.assertFalse(out['publication_allowed'] or out['automatic_approval'])

    def test_clock(self):
        with patch.object(p,'urlopen') as get,patch.object(p,'inventory',return_value=self.rows[:-1]):
            self.assertEqual(p.run(None,None,p.END-p.H),'WAIT target hours')
            self.assertEqual(p.run(None,None,p.END),'WAIT forecasts')
            get.assert_not_called()
