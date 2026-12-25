import json
import subprocess
import unittest
from dataclasses import replace
from datetime import datetime, timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import celestial
import golden_window as gw
import sky_outlook as so
from california import LOCATIONS, SF


NOW = datetime(2026, 8, 12, 12, tzinfo=SF)
T = int(NOW.timestamp())
H = so.HOUR


def feeds(now=NOW, **overrides):
    t = int(now.timestamp())
    times = [t+i*H for i in range(54)]
    defaults = dict(temperature_2m=65, wind_speed_10m=5, wind_gusts_10m=9, cloud_cover=5,
                    cloud_cover_low=0, cloud_cover_mid=0, cloud_cover_high=5, weather_code=1,
                    precipitation_probability=0, precipitation=0, visibility=30000,
                    relative_humidity_2m=60, us_aqi=32, pm2_5=3.2, pm10=14, ozone=65)
    defaults.update(overrides)
    hourly, air = {'time': times}, {'time': times}
    for key, v in defaults.items():
        rows = air if key in ('us_aqi', 'pm2_5', 'pm10', 'ozone') else hourly
        rows[key] = [v]*len(times)
    daily = {'sunrise': [t+i*H for i in (-6, 18, 42)],
             'sunset': [t+i*H+900 for i in (8, 32, 56)]}
    return {'hourly': hourly, 'daily': daily}, {'hourly': air}


def fixture(now=NOW, **kwargs):
    return so._parse(*feeds(now, **kwargs), 10, now)


class Sources(unittest.TestCase):
    def test_station_and_golden_adapter(self):
        requests = []
        def run(args, timeout, **kwargs):
            self.assertEqual(args[0], 'curl')
            self.assertLessEqual(timeout, 12)
            self.assertIn('--max-time', args)
            url = urlsplit(args[-1])
            requests.append(url.hostname)
            q = parse_qs(url.query)
            self.assertEqual((q['latitude'][0], q['longitude'][0]), tuple(map(str, LOCATIONS[20][2:])))
            self.assertEqual(q['timezone'], [SF.key])
            self.assertEqual(q['timeformat'], ['unixtime'])
            if url.hostname == 'api.open-meteo.com':
                self.assertEqual(q['wind_speed_unit'], ['mph'])
                self.assertEqual(q['temperature_unit'], ['fahrenheit'])
                self.assertIn('cloud_cover_high', q['hourly'][0])
                self.assertIn('visibility', q['hourly'][0])
                self.assertGreaterEqual(int(q['forecast_days'][0]), 4)
                feed = feeds()[0]
            else:
                self.assertEqual(set(q['hourly'][0].split(',')), {'us_aqi','pm2_5','pm10','ozone'})
                feed = feeds()[1]
            return subprocess.CompletedProcess(args, 0, json.dumps(feed))

        with patch('outlook.subprocess.run', run):
            data = so.fetch(20, NOW)
            self.assertTrue(data)
            self.assertEqual((data.station, data.fetched), (20, NOW))
            self.assertEqual(so.golden(data), gw._parse(*feeds(), 20))
            self.assertIsNone(so.golden(None))
            self.assertTrue(gw._plan(so.golden(data), T, gw.PHOTO, ())[0])
            self.assertIn('65°F', gw.arrival(so.golden(data), NOW))
        self.assertCountEqual(requests, ['api.open-meteo.com','air-quality-api.open-meteo.com'])

    def test_gaps_and_independent_sources(self):
        weather, air = feeds()
        weather['hourly']['time'][1] = None
        weather['hourly']['precipitation_probability'][3] = 80
        weather['hourly']['cloud_cover_high'][2] = 37
        air['hourly']['time'] = [T+2*H, T]
        air['hourly']['us_aqi'] = [68, 44]
        air['hourly']['pm2_5'] = [4.7, -1]
        air['hourly']['ozone'] = [True]
        air['hourly']['pm10'] = [float('inf')]
        data = so._parse(weather, air, 11, NOW)
        self.assertEqual(data.sky[0].high, 37)
        self.assertEqual(data.sky[0].weather.start, T+2*H)
        self.assertEqual(data.sky[0].weather.chance, 80)
        self.assertEqual(data.sky[0].weather.aqi, 68)
        self.assertEqual(data.air, (so.Air(T, 44, None, None, None),
                                    so.Air(T+2*H, 68, 4.7, None, None)))
        for bad in (None, [], {}, {'hourly': {'time': [False, 1e100, 'x', None, {}]}}):
            self.assertFalse(so._parse(bad, bad, 11, NOW))
            air_only = so._parse(bad, air, 11, NOW)
            self.assertTrue(air_only)
            self.assertFalse(so.golden(air_only))
            self.assertFalse(so.viewing(air_only, NOW))
            self.assertTrue(so.viewing(so._parse(weather, bad, 11, NOW), NOW))


class Forecasts(unittest.TestCase):
    def test_color_and_led_window(self):
        now = NOW+timedelta(hours=8)
        bright = replace(fixture(cloud_cover_high=50, cloud_cover=50), fetched=now)
        events = so.lights(bright, now)
        self.assertEqual([e.name for e in events], ['Sunset', 'Sunrise', 'Sunset', 'Sunrise'])
        self.assertEqual(events[0].event, T+8*H+900)
        self.assertEqual(events[0].start, now.timestamp())
        self.assertEqual(so.sunset_score(bright, now), events[0].score)
        self.assertGreaterEqual(events[0].score, 75)
        for minute in (34, 35, 36):
            later = now+timedelta(minutes=minute)
            self.assertEqual(so.sunset_score(bright, later) is None, minute >= 35)
        self.assertIsNone(so.sunset_score(None, now))
        self.assertIsNone(so.sunset_score(replace(bright, fetched=NOW), now))
        self.assertIsNone(so.sunset_score(bright, now+timedelta(hours=1)))
        for bad in (dict(visibility=500), dict(cloud_cover_low=95), dict(weather_code=45),
                    dict(precipitation_probability=70), dict(us_aqi=170)):
            self.assertLess(so.lights(fixture(**bad), NOW)[0].score, 40)
        self.assertIsNone(so.lights(fixture(cloud_cover_mid=None), NOW)[0].score)
        self.assertFalse(so.lights(None, NOW))

    def test_photo_checks_both_hours_not_just_event(self):
        weather, air = feeds(cloud_cover_high=50, cloud_cover=50)
        weather['hourly']['wind_gusts_10m'][8] = 42  # previous hour ends at 8 PM
        lights = so.lights(so._parse(weather, air, 0, NOW), NOW)
        self.assertEqual(lights[0].score, 100)
        self.assertEqual(lights[0].caution, 'Strong winds')
        self.assertFalse(lights[1].caution)
        weather['hourly']['time'][7] = None
        lights = so.lights(so._parse(weather, air, 0, NOW), NOW)
        self.assertEqual(lights[0].caution, 'Missing forecast')

    def test_air_picks_and_unknowns(self):
        weather, air = feeds()
        air['hourly']['us_aqi'][:14] = [None, 110, 35, 10]+[22]*10
        data = so._parse(weather, air, 0, NOW)
        for activity in (gw.AIR, gw.WALK):
            aqi, window = so._air_pick(data, T, activity)
            self.assertEqual((aqi, window.start), (10, T+3*H))
            for bad in (dict(us_aqi=None), dict(us_aqi=51), dict(wind_speed_10m=31),
                        dict(precipitation=.5), dict(temperature_2m=100)):
                self.assertIsNone(so._air_pick(fixture(**bad), T, activity))
        self.assertEqual(so._category(50), 'Good')
        self.assertEqual(so._category(250), 'Very unhealthy')

    def test_stars_require_darkness_and_local_weather(self):
        ranked = so.viewing(fixture(), NOW)
        self.assertTrue(ranked)
        self.assertGreaterEqual(ranked[0].score, 90)
        self.assertTrue(any('seek dark skies' in so._milky(v) for v in ranked))
        for v in ranked:
            self.assertLessEqual(v.end, T+so.DAY)
            self.assertGreaterEqual(v.start, T)
            self.assertLessEqual(v.bodies.sun.alt, -12)
            self.assertEqual(v.core, celestial.milky_way((v.start+v.end)/120, 10))
        for bad in (dict(cloud_cover=98), dict(visibility=500), dict(weather_code=45),
                    dict(us_aqi=150), dict(precipitation=2), dict(wind_gusts_10m=40)):
            self.assertLess(so.viewing(fixture(**bad), NOW)[0].score, 20)
        self.assertFalse(so.viewing(fixture(visibility=None), NOW))
        moon = ranked[0].bodies._replace(lit=1, moon_up=True, moon=celestial.Position(90, 60))
        with patch('celestial.ephemeris', return_value=moon):
            bright = so.viewing(fixture(), NOW)[0]
            self.assertLess(bright.score, ranked[0].score)
            self.assertNotIn('seek dark skies', so._milky(bright))

    def test_elapsed_hours_across_dst(self):
        for month, day in ((3, 8), (11, 1)):
            now = datetime(2026, month, day, tzinfo=SF)
            data = fixture(now)
            ranked = so.viewing(data, now)
            first = [v for v in ranked if v.start == now.timestamp()+H][0]
            self.assertEqual(first.end-first.start, H)
            self.assertIn('PST', so._interval(first, now.timestamp()))
            self.assertIn('PDT', so._interval(first, now.timestamp()))

    def test_panels_offline_and_complete(self):
        for page, key in enumerate(so.PAGES):
            for data in (None, fixture(), fixture(visibility=None, us_aqi=301),
                         so._parse(None, feeds()[1], 10, NOW)):
                im = so.render(data, NOW, "Fisherman's Wharf", page)
                self.assertEqual((im.size, im.mode), ((400, 240), '1'))
                self.assertLessEqual(im.getbbox()[3], 185)
                self.assertEqual(im.tobytes(), so.render(data, NOW, "Fisherman's Wharf", key).tobytes())
                im.paste(0, (0, 0, 400, 240))
                self.assertTrue(so.render(data, NOW, 'Lake Tahoe', page).getbbox())


if __name__ == '__main__':
    unittest.main()
