import json
import subprocess
import unittest
from dataclasses import replace
from datetime import datetime, timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from california import LOCATIONS, SF
import golden_window as gw
from outlook import Notice


NOW = datetime(2026, 6, 30, 6, tzinfo=SF)
T = int(NOW.timestamp())
H = gw.HOUR


def fixture(start=T, count=50, **changes):
    hour = replace(gw.Hour(start, 68, 6, 10, 30, 2, 10, 0, 40), **changes)
    return gw.Snapshot(tuple(replace(hour, start=start+i*H) for i in range(count)),
                       ((start, start+14*H), (start+24*H, start+38*H)))


def plan(activity, data=None, now=T, notices=()):
    return gw._plan(fixture() if data is None else data, now, activity, notices)


def feeds():
    return ({'hourly': {'time': [T, T+H, T+2*H, T+4*H], 'temperature_2m': [64, 32],
                        'wind_speed_10m': [4, 8], 'wind_gusts_10m': [32, 9, 17],
                        'weather_code': [2, 3, 73], 'cloud_cover': [35, 100],
                        'precipitation_probability': [85, 10, 80], 'precipitation': [1, 0, 2]},
             'daily': {'sunrise': [float(T)], 'sunset': [T+14*H]}},
            {'hourly': {'time': [T-H, T+H, T], 'us_aqi': [90, 66, 42]}})


class Sources(unittest.TestCase):
    def test_bounded_sources_units_alignment(self):
        for station, (_, _, lat, lon) in LOCATIONS.items():
            seen = set()

            def run(args, timeout, **kwargs):
                url = urlsplit(args[-1])
                query = parse_qs(url.query)
                self.assertEqual(args[0], 'curl')
                self.assertIn('--max-time', args)
                self.assertIn('--connect-timeout', args)
                self.assertLessEqual(timeout, 12)
                self.assertEqual((query['latitude'], query['longitude']), ([str(lat)], [str(lon)]))
                self.assertEqual(query['timezone'], [SF.key])
                self.assertEqual(query['timeformat'], ['unixtime'])
                weather, air = feeds()
                seen.add(url.hostname)
                if url.hostname == 'api.open-meteo.com':
                    self.assertGreaterEqual(int(query['forecast_days'][0]), 3)
                    self.assertEqual(query['temperature_unit'], ['fahrenheit'])
                    self.assertEqual(query['wind_speed_unit'], ['mph'])
                    self.assertIn('precipitation_probability', query['hourly'][0])
                    feed = weather
                else:
                    self.assertEqual(query['hourly'], ['us_aqi'])
                    feed = air
                return subprocess.CompletedProcess(args, 0, json.dumps(feed))

            with patch('outlook.subprocess.run', run):
                data = gw.fetch(station)
            self.assertEqual(seen, {'api.open-meteo.com', 'air-quality-api.open-meteo.com'})
            self.assertTrue(data)
            self.assertEqual(data.station, station)
            self.assertEqual(data.sun, ((T, T+14*H),))
            self.assertEqual(len(data.hours), 2)  # No interval bridging a missing hour
            self.assertEqual(data.hours[0], gw.Hour(T, 64, 4, 9, 35, 2, 10, 0, 42))
            self.assertEqual(data.hours[1].aqi, 66)
            self.assertEqual(gw.arrival(data, NOW+timedelta(minutes=59)), '64°F · Clouds · 10% rain')
            self.assertEqual(gw.arrival(data, NOW+timedelta(hours=1)), '32°F · Snow · 80% snow')
            self.assertEqual(gw.arrival(data, NOW+timedelta(hours=2)), '')
            self.assertEqual(gw.arrival(None, NOW), '')

    def test_failures_independent_and_malformed(self):
        def run(args, **kwargs):
            if 'air-quality' in args[-1]:
                raise subprocess.TimeoutExpired(args, 8)
            return subprocess.CompletedProcess(args, 0, json.dumps(feeds()[0]))

        with self.assertLogs('outlook', level='WARNING'), patch('outlook.subprocess.run', run):
            data = gw.fetch()
        self.assertTrue(plan(gw.WALK, data)[0])
        self.assertFalse(plan(gw.AIR, data)[0])
        self.assertIsNone(data.hours[0].aqi)
        with patch('golden_window._request', side_effect=lambda u: feeds()[1] if 'air-quality' in u else None):
            self.assertFalse(gw.fetch())
        for bad in (None, [], {}, {'hourly': {'time': [True, {}, None, 1e100, float('nan')]}}):
            self.assertFalse(gw._parse(bad, bad))
        weather, air = feeds()
        weather['hourly']['temperature_2m'] = [True, float('inf')]
        self.assertFalse(gw._parse(weather, air))


class Suggestions(unittest.TestCase):
    def test_time_and_conditions(self):
        self.assertEqual(len(gw.ACTIVITIES), 6)
        for activity in range(6):
            picks, _ = plan(activity, now=T+900)
            self.assertTrue(picks)
            for p in picks:
                self.assertGreaterEqual(p.start, T+900)
                self.assertLessEqual(p.end, T+900+gw.DAY)
                self.assertGreaterEqual(p.end-p.start, 1800)
            for bad in (dict(chance=90), dict(code=95), dict(precip=1), dict(temp=110),
                        dict(gust=35), dict(aqi=155), dict(chance=None)):
                self.assertFalse(plan(activity, fixture(**bad))[0])
        self.assertTrue(plan(gw.WALK, fixture(wind=16))[0])
        self.assertFalse(plan(gw.BIKE, fixture(wind=16))[0])

    def test_wash_needs_following_day_even_after_last_candidate(self):
        data = fixture(count=25)
        picks, _ = plan(gw.WASH, data)
        self.assertEqual(len(picks), 1)
        self.assertIn('peak hourly', picks[0].detail)
        for changes in (dict(chance=None), dict(chance=60), dict(precip=0.1), dict(code=71)):
            wet = replace(data, hours=data.hours[:-1]+(replace(data.hours[-1], **changes),))
            self.assertFalse(plan(gw.WASH, wet)[0])
        self.assertFalse(plan(gw.WASH, replace(data, hours=data.hours[:12]+data.hours[13:]))[0])
        # Late in the 24h horizon: rain in the final hour after the wash matters.
        late = replace(fixture(), sun=((T+23*H, T+30*H),))
        self.assertTrue(plan(gw.WASH, late)[0])
        wet = replace(late, hours=late.hours[:47]+(replace(late.hours[47], chance=60),)+late.hours[48:])
        self.assertFalse(plan(gw.WASH, wet)[0])

    def test_photo_matches_both_sun_events_and_checks_overlap(self):
        data = replace(fixture(), sun=((T+1500, T+14*H+900),))
        picks, _ = plan(gw.PHOTO, data)
        self.assertEqual([(p.start, p.end) for p in picks],
                         [(T+1500, T+H+1500), (T+13*H+900, T+14*H+900)])
        cloudy = replace(data, hours=(data.hours[0], replace(data.hours[1], cloud=95))+data.hours[2:])
        self.assertEqual(plan(gw.PHOTO, cloudy)[0], picks[1:])
        self.assertFalse(plan(gw.PHOTO, replace(data, sun=()))[0])

    def test_ventilation_air_and_indoor_sensor(self):
        for bad in (dict(aqi=None), dict(aqi=60), dict(temp=80), dict(wind=17)):
            self.assertFalse(plan(gw.AIR, fixture(**bad))[0])
        with patch('ambient.read_room', return_value='Room 74°F'):
            indoor = gw.render(fixture(), NOW, 'SF', gw.AIR)
        with patch('ambient.read_room', return_value=''):
            outdoor = gw.render(fixture(), NOW, 'SF', gw.AIR)
        self.assertNotEqual(indoor.tobytes(), outdoor.tobytes())

    def test_beach_notices(self):
        alert = Notice('NWS', 'High Surf Advisory', 'Moderate', None, None, '')
        for event in ('High Surf Advisory', 'Coastal Flood Watch', 'Beach Hazards Statement',
                      'Rip Current Statement', 'Tsunami Warning'):
            picks, reason = plan(gw.BEACH, notices=(replace(alert, event=event),))
            self.assertFalse(picks)
            self.assertIn(event, reason)
        self.assertTrue(plan(gw.BEACH, notices=(replace(alert, end=NOW),))[0])
        self.assertTrue(plan(gw.BEACH, notices=(replace(alert, onset=NOW+timedelta(days=2)),))[0])
        self.assertFalse(plan(gw.BEACH, fixture(temp=55))[0])

    def test_dst_uses_elapsed_hours_and_distinct_arrivals(self):
        for month, day in ((3, 8), (11, 1)):
            t = int(datetime(2026, month, day, tzinfo=SF).timestamp())
            data = fixture(t)
            picks, _ = plan(gw.AIR, data, now=t)
            self.assertEqual(len(picks), 24)
            self.assertEqual(picks[-1].end, t+24*H)
            self.assertIn('PST', gw._time(picks[1], t))
            self.assertIn('PDT', gw._time(picks[1], t))
        data = replace(data, hours=data.hours[:2]+(replace(data.hours[2], temp=60),))
        self.assertIn('68°F', gw.arrival(data, datetime.fromtimestamp(t+H, SF)))
        self.assertIn('60°F', gw.arrival(data, datetime.fromtimestamp(t+2*H, SF)))

    def test_panels(self):
        for i in range(6):
            for data in (None, gw.Snapshot(), fixture()):
                im = gw.render(data, NOW, 'San Francisco', i)
                self.assertEqual((im.size, im.mode), ((400, 240), '1'))
                self.assertLessEqual(im.getbbox()[3], 215)
                im.paste(0, (0, 0, 400, 240))
                self.assertIsNotNone(gw.render(data, NOW, 'San Francisco', i).getbbox())


if __name__ == '__main__':
    unittest.main()
