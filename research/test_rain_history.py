from rain_history import daily,datetime,timedelta
from unittest import TestCase

class Day(TestCase):
    def setUp(self):
        self.start=datetime(2026,12,1)
        times=[(self.start+timedelta(hours=h)).strftime('%Y-%m-%dT%H:%M') for h in range(48)]
        self.r=dict(latitude=2,longitude=-59,utc_offset_seconds=0,
            hourly_units={'precipitation':'mm'},hourly={'time':times,'precipitation':[0]*48})

    def total(self):
        return daily(self.r,(2,-59),self.start)

    def test_boundaries(self):
        rain=self.r['hourly']['precipitation']
        rain[4],rain[5],rain[28],rain[29]=100,1,2,100
        self.assertEqual(self.total(),3)

    def test_invalid(self):
        for v in (None,-1,False,float('nan')):
            self.r['hourly']['precipitation'][28]=v
            with self.assertRaises(ValueError):
                self.total()

    def test_duplicate_hour(self):
        self.r['hourly']['time'][8]=self.r['hourly']['time'][9]
        with self.assertRaises(ValueError):
            self.total()
