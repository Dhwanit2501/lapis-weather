import json
import subprocess
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from california import LOCATIONS, SF
import outlook


NOW = datetime(2026, 12, 21, 16, tzinfo=SF)


def weather():
    t = NOW.timestamp()
    return {'current': {'uv_index': 3.7},
            'daily': {'time': [t + i*86400 for i in range(7)],
                      'sunrise': [t - 9*3600, t + 15*3600], 'sunset': [t + 3600],
                      'temperature_2m_max': [62.8], 'temperature_2m_min': [41, None],
                      'weather_code': [61, 73], 'precipitation_probability_max': [75]},
            'minutely_15': {'time': [t + i*900 for i in range(8)],
                            'precipitation': [1, 0, 0, 0.5, 0, 0, 0, 0]}}


def notices():
    return {'features': [{'properties': p} for p in (
        dict(event='Advisory', severity='Minor'),
        dict(headline='Test', status='Test'), dict(event='Old', expires=NOW.isoformat()),
        dict(headline='Warning issued', event='Warning', severity='Severe',
             onset=(NOW+timedelta(hours=1)).isoformat(), instruction='Avoid low ground.'))]}


class OutlookTests(unittest.TestCase):
    def test_fetch(self):
        for station, (_, _, lat, lon) in LOCATIONS.items():
            def run(args, timeout, **kwargs):
                self.assertEqual(args[0], 'curl')
                self.assertIn('--max-time', args)
                self.assertLessEqual(timeout, 12)
                url = urlsplit(args[-1])
                query = parse_qs(url.query)
                if url.hostname == 'api.weather.gov':
                    self.assertEqual(query['point'], [f'{lat},{lon}'])
                    result = notices()
                else:
                    self.assertEqual((query['latitude'], query['longitude']), ([str(lat)], [str(lon)]))
                    if url.path.endswith('forecast'):
                        self.assertEqual(query['forecast_days'], ['7'])
                        self.assertIn('precipitation', query['minutely_15'][0])
                        result = weather()
                    else:
                        result = {'current': {'us_aqi': 34.8}}
                return subprocess.CompletedProcess(args, 0, json.dumps(result))

            with patch('outlook.subprocess.run', run), patch('outlook.datetime', wraps=datetime) as dt:
                dt.now.return_value = NOW
                data = outlook.fetch(station)
            self.assertEqual((data.uv, data.aqi, data.rain), (4, 35, 'Rain in ~30 min'))
            self.assertEqual(len(data.days), 7)
            self.assertEqual((data.days[0].high, data.days[1].kind), (63, 'snow'))
            self.assertIsNone(data.days[1].low)
            self.assertEqual(data.alerts, ('Warning issued', 'Advisory'))
            self.assertIn('Sunset 5:00 PM in 1h 00m', outlook._sun(data.days, NOW))
            self.assertIn('Sunrise 7:00 AM in 14h', outlook._sun(data.days, NOW+timedelta(hours=1)))

    def test_independent_failures(self):
        def run(args, **kwargs):
            if 'api.open-meteo.com/v1/forecast' in args[-1]:
                raise subprocess.TimeoutExpired(args, 8)
            body = 'invalid' if 'air-quality' in args[-1] else '{"features": []}'
            return subprocess.CompletedProcess(args, 0, body)

        with self.assertLogs('outlook', level='WARNING'), patch('outlook.subprocess.run', run):
            data = outlook.fetch()
        self.assertEqual((data.days, data.aqi, data.notices, data.rain), ((), None, (), 'Rain unavailable'))
        with patch('outlook._request', side_effect=lambda url: weather() if 'forecast' in url else None):
            data = outlook.fetch()
        self.assertEqual(len(data.days), 7)
        self.assertIsNone(data.notices)
        self.assertEqual(data.alerts, ())

    def test_two_hour_hint_coverage_after_delayed_refresh(self):
        n=outlook._FORECAST_SLOTS
        stamps=[NOW.timestamp()+900*i for i in range(n)]
        rain=[0]*n
        rain[11]=1
        periods=tuple(outlook._periods(dict(time=stamps,precipitation=rain)))
        self.assertTrue(any(amount and end-900==NOW.timestamp()+9000 for end,amount,_ in periods))
        self.assertEqual(outlook._rain(periods,NOW),'Dry next hour')

    def test_rain_intervals(self):
        series = weather()['minutely_15']
        series['precipitation'] = [1, 0, 0, 0, 0, 1, 0, 0]
        periods = tuple(outlook._periods(series))
        self.assertEqual(outlook._rain(periods, NOW), 'Dry next hour')
        self.assertEqual(outlook._rain(periods, NOW+timedelta(minutes=7)), 'Rain in ~53 min')
        self.assertEqual(outlook._rain(periods, NOW+timedelta(hours=1)), 'Rain now')
        self.assertEqual(outlook._rain(periods[:4], NOW), 'Rain unavailable')
        series['snowfall'] = [0, 0.1]
        self.assertEqual(outlook._rain(outlook._periods(series), NOW), 'Snow now')

    def test_pages(self):
        data = outlook.Outlook(days=tuple(outlook._days(weather()['daily'])),
                               notices=outlook._notices(notices(), NOW))
        for source in (None, outlook.Outlook(notices=()), data):
            for page in (outlook.render, outlook.alerts):
                frame = page(source, NOW, 'San Francisco')
                self.assertEqual((frame.size, frame.mode), ((400, 240), '1'))
                self.assertLessEqual(frame.getbbox()[3], 215)
                frame.paste(0, (0, 0, 400, 240))
                self.assertIsNotNone(page(source, NOW, 'San Francisco').getbbox())
        plain = outlook.render(data, NOW, 'Yosemite')
        extras = outlook.render(data, NOW, 'Yosemite', 'Tide 5 ft', 'Room 67°F')
        self.assertNotEqual(plain.tobytes(), extras.tobytes())


if __name__ == '__main__':
    unittest.main()
