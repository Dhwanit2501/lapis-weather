"""Deterministic feed, freshness, and render checks (no external network)."""
from dataclasses import replace
from datetime import datetime, timedelta
import json
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from PIL import Image

import atmosphere as air
import california as ca


NOW = datetime(2026, 12, 22, 10, tzinfo=ca.SF)
STAMP = NOW.timestamp()
CLEAR = ca.Weather(54, 0, True, NOW, {}, visibility=20_000)


class Observations(unittest.TestCase):
    def test_fetch_visibility_and_ceiling(self):
        rows = [dict(icaoId='KHAF', obsTime=STAMP-40, visib='1 1/2', wxString='BR',
                     clouds=[{'cover': 'FEW', 'base': 100}, {'cover': 'SCT', 'base': 200},
                             {'cover': 'OVC', 'base': 700}, {'cover': 'BKN', 'base': 400}]),
                dict(icaoId='KHAF', obsTime=STAMP-100, visib='10+'),
                dict(icaoId='KSFO', obsTime=STAMP, visib='10+', clouds=[]),
                dict(icaoId='KOAK', obsTime=STAMP, visib=None, vertVis=100),
                dict(icaoId='KAPC', obsTime=STAMP-5400, visib='0'),
                dict(icaoId='KMRY', obsTime=STAMP+1, visib=0), None, {}]
        with patch('atmosphere.subprocess.run', return_value=CompletedProcess([], 0, json.dumps(rows))) as run, \
                patch('atmosphere.datetime', wraps=datetime) as dt:
            dt.now.return_value = NOW
            result = air.fetch_metar()
        self.assertLessEqual(run.call_args.kwargs['timeout'], 12)
        self.assertEqual(set(result), {'KHAF', 'KSFO', 'KOAK'})
        self.assertAlmostEqual(result['KHAF'].visibility, 2414.016)
        self.assertEqual(result['KHAF'].ceiling, 400)
        self.assertIsNone(result['KSFO'].ceiling)
        self.assertAlmostEqual(result['KSFO'].visibility, 16093.44)
        self.assertIsNone(result['KOAK'].visibility)
        self.assertEqual(result['KOAK'].ceiling, 100)

    def test_marine_city_and_mountain(self):
        coastal = {'KHAF': air.Observation(NOW, 450, 300, 'FG')}
        city = {'KSFO': air.Observation(NOW, 16000, 400)}
        w = air.enrich(CLEAR, 0, coastal, NOW)
        self.assertEqual((w.code, w.fog, CLEAR.fog), (0, 1., 0.))
        self.assertEqual(air.enrich(CLEAR, 15, coastal, NOW).fog, 0)
        self.assertGreater(air.enrich(CLEAR, 15, city, NOW).fog, 0)
        self.assertEqual(air.enrich(CLEAR, 10, city, NOW).fog, 0)
        self.assertEqual(air.enrich(CLEAR, 12, coastal, NOW).fog, 0)
        for wx in ('FU', 'HZ', 'RA', 'SN'):
            reports = {'KSFO': air.Observation(NOW, 1000, None, wx)}
            self.assertEqual(air.enrich(CLEAR, 15, reports, NOW).fog, 0)

    def test_offline_and_stale(self):
        self.assertIsNone(air.enrich(None, 0, {}, NOW))
        self.assertIsNone(air.enrich(CLEAR, 0, {}, NOW+timedelta(minutes=90)))
        for delta in (-1, 90):
            reports = {'KHAF': air.Observation(NOW-timedelta(minutes=delta), 50, 200)}
            self.assertEqual(air.enrich(CLEAR, 0, reports, NOW), CLEAR)
        def density(index=0, **changes):
            return air.enrich(replace(CLEAR, **changes), index, None, NOW).fog
        self.assertGreater(density(visibility=500), density(visibility=4000))
        self.assertGreater(density(code=45), .8)
        self.assertEqual(density(code=71, visibility=400), 0)
        self.assertEqual(density(aqi=170, visibility=400), 0)
        deck = dict(low_cloud=95, humidity=98, wind=18)
        self.assertGreater(density(**deck), density(15, **deck))

    def test_rolling_banks(self):
        def frame(t=0, weather=CLEAR):
            im = Image.new('L', (400, 240), 181)
            air.rolling_fog(im, 0, t, False, weather)
            return im
        self.assertEqual(frame().getextrema(), (181, 181))
        fog = replace(CLEAR, fog=.8, wind=12)
        scene = frame(1, fog)
        self.assertEqual(scene.crop((0, 180, 400, 240)).getextrema(), (181, 181))
        self.assertEqual(scene, frame(1, fog))
        self.assertNotEqual(scene, frame(5, fog))
        self.assertNotEqual(scene, frame(1, replace(fog, wind=-12)))


def forecasts():
    rows = [dict(location_id=i,
                 current=dict(time=STAMP-30, temperature_2m=51+i, weather_code=2, is_day=1,
                              relative_humidity_2m=72, cloud_cover_low=10, visibility=11000),
                 daily=dict(time=[STAMP], temperature_2m_max=[76], temperature_2m_min=[50]))
            for i in range(20)]
    rows[0].pop('location_id')  # omitted by Open-Meteo at zero
    return rows


class Landscapes(unittest.TestCase):
    def test_locations_batch_and_ttl(self):
        self.assertEqual(ca.BASE_STATIONS, (0, 10, 11))
        self.assertEqual(ca.LOCATIONS[0][1], 'SF')
        self.assertEqual(ca.landscape_station(0), 20)
        self.assertEqual({ca.landscape_station(i) for i in range(20)}, set(range(1, 21)))
        with patch('california._landscape_cache', {}), patch('california.datetime', wraps=datetime) as dt, \
                patch('california.subprocess.run') as run:
            dt.now.return_value = NOW
            rows = forecasts()
            run.return_value = CompletedProcess([], 0, json.dumps(rows))
            data = ca.fetch_landscapes()
            self.assertEqual(set(data), set(ca.LANDSCAPE_STATIONS))
            self.assertEqual((data[20].temperature, data[20].station, data[10].temperature), (51, 20, 61))
            self.assertEqual((data[20].humidity, data[20].low_cloud), (72, 10))
            query = parse_qs(urlsplit(run.call_args.args[0][-1]).query)
            for field, pos in (('latitude', 2), ('longitude', 3)):
                self.assertEqual(query[field][0].split(','),
                                 [str(ca.LOCATIONS[k][pos]) for k in ca.LANDSCAPE_STATIONS])
            data.clear()
            dt.now.return_value += timedelta(seconds=599)
            self.assertEqual(len(ca.fetch_landscapes()), 20)
            run.assert_called_once()
            dt.now.return_value += timedelta(seconds=1)
            rows[10]['current'] = None
            run.return_value = CompletedProcess([], 0, json.dumps(rows))
            refreshed = ca.fetch_landscapes()
            self.assertEqual(run.call_count, 2)
            self.assertEqual(refreshed[10].fetched, NOW)
            self.assertEqual(refreshed[11].fetched, dt.now.return_value)

    def test_ids_and_bad_rows(self):
        rows = forecasts()
        rows[5]['current']['time'] -= 5400
        rows[6]['current']['time'] += 3600
        rows[7]['current']['temperature_2m'] = None
        valid = ca._landscapes([rows[0], rows[9], None, *rows[5:8], rows[11]], NOW)
        self.assertEqual(set(valid), {20, 9, 11})
        self.assertEqual(valid[9].temperature, 60)
        with self.assertRaises(ValueError):
            ca._landscapes(rows[5:8], NOW)

    def test_panel(self):
        data = ca._landscapes(forecasts(), NOW)
        empty = air.panel(None, NOW)
        full = air.panel(data, NOW)
        self.assertEqual((full.mode, full.size), ('L', (400, 240)))
        self.assertNotEqual(full, empty)
        self.assertEqual(air.panel(data, NOW+timedelta(minutes=90)), empty)
        self.assertIsNone(full.crop((0, 185, 400, 215)).getbbox())
