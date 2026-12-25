"""Offline fixtures shaped like Open-Meteo, USGS OGC, NRCS AWDB and CA CDEC."""
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops

import terrain as tr
from california import LOCATIONS, SF, UTC, Weather, landscape_station


NOW = datetime(2026, 12, 22, 14, tzinfo=SF)
STAMP = int(NOW.timestamp())


def hours(temp, rain=(), fall=(), depth=()):
    times = [STAMP-i*3600 for i in reversed(range(len(temp)))]
    return {'hourly':dict(time=times, temperature_2m=temp, rain=rain,
                          snowfall=fall, snow_depth=depth)}


def feature(offset, value, index=10, unit=None):
    site, code, actual, *_ = tr._GAUGES[index]
    when = NOW.astimezone(UTC)+timedelta(hours=offset)
    return dict(properties=dict(monitoring_location_id=site, parameter_code=code,
                                unit_of_measure=unit or actual, value=value, time=when.isoformat()))


def snotel(value):
    attrs = dict(elementCode='SNWD', storedUnitCode='in')
    values = [{'date':'2026-12-22 13:00','value':value},
              {'date':'2026-12-22 14:00','value':None},
              {'date':'2026-12-22 15:00','value':500}]
    return [dict(stationTriplet='473:CA:SNTL', data=[dict(stationElement=attrs,values=values)])]


class TerrainTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name)
        self.enterContext(patch.object(tr,'CACHE',self.cache))
        self.get = self.enterContext(patch.object(tr,'_get'))

    def test_all_sites_and_persistent_cache(self):
        self.get.return_value = hours([6]*168, [0]*120+[.1]*48)
        for i in range(20):
            if i in tr._GAUGES:
                continue
            row = tr.fetch(i,NOW)
            kw = self.get.call_args.kwargs
            self.assertEqual((kw['latitude'],kw['longitude']),LOCATIONS[landscape_station(i)][2:])
            self.assertAlmostEqual(sum(row.rain),4.8)
            self.assertEqual(row.history,STAMP)
        self.assertEqual(len(list(self.cache.glob('*.json'))),18)
        self.get.reset_mock()
        self.assertEqual(tr.fetch(19,NOW),row)
        self.get.assert_not_called()
        self.get.side_effect = OSError('offline')
        with self.assertLogs('terrain'):
            old = tr.fetch(19,NOW+timedelta(hours=5))
            self.assertEqual(old.history,STAMP)
            self.assertLess(old.wet,row.wet)
            self.assertIsNone(tr.fetch(19,NOW+timedelta(hours=26)).history)
            (self.cache/'1-hours.json').write_text('broken')
            self.assertIsNone(tr.fetch(1,NOW).history)

    def test_tahoe_measurement_precedes_model_and_cache_expires_independently(self):
        usgs = {'features':[feature(1,8), feature(-24,6.5), feature(0,'6.40'),
                            feature(0,None),feature(0,9,11),feature(0,3,unit='m')]}
        self.get.side_effect = [hours([-8]*2, depth=[.9,.9]), usgs, snotel(12)]
        result = tr.fetch(10,NOW)
        self.assertEqual(result.gauge.value,6.4)
        self.assertAlmostEqual(result.gauge.change,-.1)
        self.assertEqual(result.depth,12*2.54)
        self.assertEqual(result.snow.stamp,STAMP-3600)
        self.get.side_effect = OSError('offline')
        with self.assertLogs('terrain'):
            cold = tr.fetch(10,NOW+timedelta(hours=7))
        self.assertEqual(cold.snow,result.snow)
        self.assertIsNone(cold.gauge)
        self.assertEqual(cold.depth,result.depth)

    def test_measured_zero_and_partial_failure(self):
        self.get.side_effect = [hours([-1,-1],depth=[.4,.4]), {}, snotel(0)]
        with self.assertLogs('terrain'):
            result = tr.fetch(10,NOW)
        self.assertEqual(result.depth,0)
        self.assertEqual(result.snow.value,0)
        self.assertIsNone(result.gauge)

    def test_yosemite_rim_not_valley(self):
        gin = dict(stationId='GIN', SENSOR_NUM=18, units='INCHES', date='2026-12-22 9:00',value=24)
        self.get.side_effect = [hours([3], depth=[.07]), {'features':[feature(-1,'35.8',11)]},
                                [gin,dict(gin, date='2026-12-22 14:00',value=-9999)]]
        result = tr.fetch(11,NOW)
        self.assertAlmostEqual(result.depth,7)
        self.assertEqual(result.snow.value,24*2.54)
        self.assertEqual(result.gauge.value,35.8)

    def test_frost_accumulation_thaw_then_drying(self):
        def memory(temps,rain,fall):
            rows = tr._history(hours(temps,rain,fall),STAMP)
            return tr._memory(rows,STAMP,None)
        cold = memory([-3]*5,[0]*5,[1,2,1,0,0])
        self.assertEqual(cold['depth'],4)
        self.assertGreater(cold['frost'],.5)
        warm = memory([-3]*5+[12]*10,[0]*15,[1,2,1,0,0])
        self.assertLess(warm['depth'],4)
        self.assertGreater(warm['melt'],.2)
        self.assertLess(warm['frost'],cold['frost'])
        wet = memory([8],[4],[])
        dry = memory([8]*12,[4]+[0]*11,[])
        self.assertLess(dry['wet'],wet['wet'])
        self.assertLess(dry['drip'],dry['wet'])
        self.assertGreater(dry['wet'],0)
        after = memory([13]*72,[22]+[0]*71,[])
        self.assertLess(after['wet'],.01)
        self.assertGreater(after['soil'],.25)

    def test_future_hours_invalid_values_and_duplicates(self):
        body = hours([10,11,12],[2,2,float('nan')],[1,1,50])
        h = body['hourly']
        h['time'] = [STAMP,STAMP,STAMP+3600]
        h['showers'] = [0,.5,0]
        row = tr._memory(tr._history(body,STAMP),STAMP,None)
        self.assertEqual(row['fresh'],1)
        self.assertEqual(row['rain'][-1],2.5)
        self.assertIsNone(tr._number(float('inf'),0,100))

    def test_all_plates_and_footer(self):
        base = Image.new('L',(400,240),55)
        for i in range(20):
            row = tr.Terrain(i,NOW,STAMP,(1.,)*7,wet=.8,drip=.8)
            art = base.copy()
            tr.draw(art,i,.55,row)
            changed = ImageChops.difference(art,base).getbbox()
            self.assertIsNotNone(changed,i)
            self.assertGreater(changed[1],40)
            self.assertEqual(art.mode,'L')
            panel = tr.panel(row,NOW)
            self.assertEqual((panel.mode,panel.size),('L',(400,240)))
            self.assertIsNone(panel.crop((0,185,400,215)).getbbox())
        self.assertIsNotNone(tr.panel(None,NOW).getbbox())
        clean = base.copy()
        tr.draw(clean,5,0,None)
        tr.draw(clean,5,0,row)
        self.assertEqual(clean,base)
        self.get.assert_not_called()

    def test_stable_strokes_and_animation(self):
        def art(row,t=0,weather=None):
            im = Image.new('L',(400,240))
            tr.draw(im,row.index,t,row,weather)
            return im
        trees = tr.Terrain(5,NOW,drip=1.)
        self.assertEqual(art(trees),art(trees))
        self.assertNotEqual(art(trees),art(trees,.67))
        spring = replace(trees,drip=0,fetched=NOW.replace(month=4))
        self.assertNotEqual(art(spring),art(replace(spring,fetched=NOW.replace(month=10))))
        dry = tr.Terrain(18,NOW)
        home = Weather(51,61,True,NOW,{},wet=1.)
        self.assertEqual(art(dry),art(dry,weather=home))
        self.assertNotEqual(art(dry),art(dry,weather=replace(home,station=18)))
        for i in (10,11):
            calm = tr.Terrain(i,NOW,gauge=tr.Reading(STAMP,3))
            full = replace(calm,gauge=tr.Reading(STAMP,9 if i==10 else 3000))
            self.assertNotEqual(art(calm),art(full))
            self.assertNotEqual(art(full),art(full,1.5))
            self.assertNotEqual(art(full),art(replace(full,depth=38)))
            self.assertNotEqual(art(full),art(replace(full,snow=tr.Reading(STAMP,52))))
            self.assertIsNotNone(tr.panel(full,NOW).getbbox())
