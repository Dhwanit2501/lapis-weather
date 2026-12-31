"""Offline fixtures shaped like Open-Meteo, USGS OGC, NRCS AWDB and CA CDEC."""
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops

import marine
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

    def test_four_weeks_replayed_but_last_week_chart_and_fixed_site_cache(self):
        # The old shower is outside every rain bar, but roots retain water.
        wet = hours([12]*672, [0]*384+[24]+[0]*287)
        self.get.return_value = wet
        data = tr.fetch(9,NOW)
        self.assertEqual(self.get.call_args.kwargs['past_hours'],671)
        self.assertEqual(data.rain,(0.,)*7)
        self.assertTrue(all(data.rain_complete))
        self.assertLess(data.wet,.01)
        self.assertGreater(data.soil,.25)
        self.assertEqual(tr.fetch(9,NOW),data)
        self.get.assert_called_once()
        self.assertEqual(list(self.cache.iterdir()),[self.cache/'9-hours.json'])
        self.get.side_effect = OSError('offline')
        with self.assertLogs('terrain'):
            missing = tr.fetch(9,NOW+timedelta(hours=25))
        self.assertIsNone(missing.history)
        self.assertEqual((missing.soil,missing.dry,missing.runoff),(0,0,0))

    def test_only_elapsed_model_hours_and_no_partial_day_claims(self):
        body = hours([11]*169,[0]*168+[100])
        cutoff = STAMP-3600
        estimate = tr._memory(tr._history(body,STAMP,cutoff),STAMP,None)
        self.assertEqual(estimate['history'],cutoff)
        self.assertEqual(estimate['wet'],0)
        self.assertEqual(estimate['rain'],(0,)*7)
        self.assertFalse(estimate['rain_complete'][-1])
        self.assertFalse(estimate['depth_known'])
        with patch.object(tr,'label') as label:
            tr.panel(tr.Terrain(11,NOW,**estimate),NOW)
            strings = [c.args[2] for c in label.call_args_list]
            self.assertIn('Snow —',strings)
            self.assertIn('Ground uncertain',strings)
            self.assertTrue(any('partial' in s for s in strings))
            self.assertFalse(any('0.00 in' in s for s in strings))

    def test_green_up_dry_spell_and_gaps(self):
        def after(count, initial=25, temp=14):
            body = hours([temp]*count,[initial]+[0]*(count-1))
            return tr._memory(tr._history(body,STAMP),STAMP,None)
        storm, day, lush, old = (after(n) for n in (1,24,96,336))
        self.assertLess(storm['soil'],day['soil'])
        self.assertLess(day['soil'],lush['soil'])
        self.assertGreater(lush['soil'],old['soil'])
        self.assertGreater(old['soil'],after(336,temp=28)['soil'])
        self.assertEqual(after(673)['soil'],0)  # outside the replay window
        week, fortnight, month = (after(n,0) for n in (168,336,672))
        self.assertEqual(week['dry'],0)
        self.assertLess(0,fortnight['dry'])
        self.assertLess(fortnight['dry'],month['dry'])
        for field in ('rain','temperature_2m','showers'):
            body = hours([12]*672,[0]*672)
            body['hourly']['showers'] = [0]*672
            body['hourly'][field][-12] = None
            result = tr._memory(tr._history(body,STAMP),STAMP,None)
            self.assertEqual(result['dry'],0)
            self.assertFalse(result['rain_complete'][-1])
            self.assertFalse(result['snow_complete'])
        # Dark live pasture and bright straw use the same hillside geometry.
        def hill(row):
            plate = Image.new('L',(400,240),127)
            tr.draw(plate,9,0,tr.Terrain(9,NOW,**row))
            return sum(plate.crop((12,125,72,133)).tobytes())
        self.assertLess(hill(lush),hill(week))
        self.assertGreater(hill(month),hill(week))

    def test_fallen_leaves_never_move_the_ground_contour(self):
        # With fully wet ground every contour sample glints. Drawing leaves
        # must not change the start coordinate used by subsequent samples.
        for index in sorted(tr._LEAF_BEDS):
            def glints(litter):
                return tr._cover(index,0,0,12,0,0,True,4,litter)[2]
            expected = glints(0)
            self.assertTrue(expected)
            for density in range(1,8):
                with self.subTest(index=index,density=density):
                    self.assertEqual(glints(density),expected)

    def test_snowmelt_contributes_to_runoff_and_widens_only_the_falls(self):
        # A snowfall eleven days ago survives the freeze, melts over the last
        # two days and feeds the veil without requiring or altering a gauge.
        def thaw(warm):
            temp = [-4]*216 + [warm]*48
            body = hours(temp,[0]*264,[12]+[0]*263)
            return tr.Terrain(11,NOW,**tr._memory(tr._history(body,STAMP),STAMP,None))
        frozen, melting = thaw(-2), thaw(10)
        self.assertEqual(frozen.depth,12)
        self.assertGreater(frozen.depth,melting.depth)
        self.assertGreater(melting.melt,.1)
        self.assertGreater(melting.runoff,frozen.runoff)
        self.assertEqual(melting.fresh,0)
        row = tr.Terrain(11,NOW,runoff=melting.runoff)
        self.assertIsNone(row.gauge)
        base = Image.new('L',(400,240),66)
        art = base.copy()
        tr.draw(art,11,1,row)
        change = ImageChops.difference(art,base).getbbox()
        self.assertIsNotNone(change)
        self.assertGreaterEqual(change[0],275)
        self.assertLess(change[3],150)
        other = base.copy()
        tr.draw(other,10,1,replace(row,index=10))
        self.assertEqual(other,base)

    def test_shade_and_wind_outlast_exposed_wetness(self):
        body = hours([14]*49,[12]+[0]*48)
        body['hourly']['wind_gusts_10m'] = [70]+[0]*48
        data = tr.Terrain(5,NOW,**tr._memory(tr._history(body,STAMP),STAMP,None))
        self.assertLess(data.wet,.04)
        self.assertGreater(data.shade,.2)
        self.assertGreater(data.litter,.3)
        self.assertGreater(data.runoff,.1)
        def render(row):
            plate = Image.new('L',(400,240),127)
            tr.draw(plate,row.index,0,row)
            return plate
        self.assertNotEqual(render(data),render(replace(data,shade=0)))
        self.assertNotEqual(render(data),render(replace(data,litter=0)))
        snow = replace(data,depth=7)
        self.assertEqual(render(snow),render(replace(snow,shade=0,litter=0)))
        self.get.assert_not_called()

    def test_ebb_requires_recent_observed_high_and_fresh_matching_gauge(self):
        base = Image.new('L',(400,240),100)
        high = marine.Level(STAMP-7200,6.1,'v')
        low = marine.Level(STAMP-360,2.3,'p')
        def coast(index,levels=(high,low)):
            return marine.Marine(index,NOW,marine._GAUGE.get(index,9414290),None,
                                 {high.stamp:8},(),levels,None,None,None)
        def trace(index,sample,when=NOW):
            plate = base.copy()
            tr.shoreline(plate,index,2,sample,when,False)
            return plate
        for index in marine.SCENES:
            bbox = ImageChops.difference(trace(index,coast(index)),base).getbbox()
            self.assertIsNotNone(bbox,index)
            self.assertGreater(bbox[1],135)
            self.assertLess(bbox[3],185)
        for levels in ((), (low,), (low,replace(high,stamp=STAMP)),
                       (replace(high,stamp=STAMP-22000),low),
                       (high,replace(low,stamp=STAMP+60)),
                       (replace(high,feet=3.9),low)):
            self.assertEqual(trace(3,coast(3,levels)),base)
        self.assertEqual(trace(3,coast(3),NOW+timedelta(minutes=25)),base)
        self.assertEqual(trace(3,replace(coast(3),station=9413450)),base)
        self.assertEqual(trace(3,coast(4)),base)
        self.assertEqual(trace(10,coast(10)),base)
        self.assertEqual(trace(3,None),base)
        self.get.assert_not_called()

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
