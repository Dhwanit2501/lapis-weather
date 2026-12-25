"""Marine integration fixtures. No network, hardware, or deployment needed."""
from dataclasses import replace
from datetime import datetime, timedelta
import json
from unittest import TestCase, main
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from PIL import Image, ImageChops

import coastal_data as coast
import marine


NOW = datetime(2026, 12, 21, 7, 7, tzinfo=coast._SF)
MIN = timedelta(minutes=1)
BUOY = b'''#YY MM DD hh mm WDIR WSPD GST WVHT DPD APD MWD WTMP
#yr mo dy hr mn degT m/s m/s m sec sec degT degC
2026 12 21 15 10 040 6 8 4 12 11 040 19
2026 12 21 15 00 270 9 MM MM MM MM MM MM
2026 12 21 14 50 999 NaN MM -1 11 8 190 16
2026 12 21 14 40 190 6 8 2.5 13 8 305 14
2026 12 21 14 10 290 3 4 1.5 12 8 200 12
'''


def fixture(url):
    query = parse_qs(urlparse(url).query)
    meta = {'id': query['station'][0]}
    if query['product'] == ['predictions']:
        if query['interval'] == ['hilo']:
            data = [{'t': '2026-12-21 15:07', 'type': 'H', 'v': '4.2'},
                    {'t': '2026-12-21 19:02', 'type': 'L', 'v': '-0.2'},
                    {'t': '2026-12-22 01:03', 'type': 'H', 'v': '5.6'}]
        else:
            data = [{'t': '2026-12-21 15:00', 'v': '2.0'},
                    {'t': '2026-12-21 15:06', 'v': '2.1'}]
        return json.dumps({'predictions': data})
    if query['product'] == ['water_level']:
        data = [{'t': '2026-12-21 14:54', 'v': '2.15', 'q': 'v', 'f': '0,0,0,0'},
                {'t': '2026-12-21 15:00', 'v': '2.30', 'q': 'p', 'f': '1,0,0,0'},
                {'t': '2026-12-21 15:06', 'v': '3.1', 'q': 'p', 'f': '0,0,1,0'},
                {'t': '2026-12-21 15:12', 'v': '3.2', 'q': 'p', 'f': '0,0,0,0'}]
    else:
        data = [{'t': '2026-12-21 14:54', 's': '12.1', 'd': '90', 'f': '0,0'},
                {'t': '2026-12-21 15:00', 's': '70.0', 'd': '90', 'f': '1,0'}]
    return json.dumps({'metadata': meta, 'data': data})


def captions(data, when=NOW):
    with patch.object(marine, 'label', wraps=marine.label) as label:
        marine.panel(data, when)
    return ' '.join(c.args[2] for c in label.call_args_list)


class MarineTests(TestCase):
    def setUp(self):
        self.enterContext(patch.object(marine, '_cache', {}))
        self.enterContext(patch.object(coast, '_cache', {}))
        self.get = self.enterContext(patch.object(coast, '_get', side_effect=fixture))
        self.buoy = self.enterContext(patch.object(marine, '_buoy_bytes', return_value=BUOY))

    def test_exact_comparison_and_turns(self):
        data = marine.fetch(3, NOW)
        for call in self.get.call_args_list:
            query = parse_qs(urlparse(call.args[0]).query)
            if query:
                self.assertEqual(query['station'], ['9414290'])  # not Pillar Point
                self.assertEqual(query['time_zone'], ['gmt'])
                self.assertEqual(query['units'], ['english'])
                self.assertEqual(query['datum'], ['MLLW'])
        self.assertEqual(len(data.levels), 2)
        self.assertEqual(data.observed(NOW).feet, 2.3)
        self.assertAlmostEqual(marine.tide(3, NOW, data), (2.30-3.18)/3.18)
        self.assertIn('Pred 2.00   Δ +0.30 ft', captions(data))
        self.assertIn('No matching prediction', captions(replace(data, predictions={})))
        self.assertEqual(data.next_turn('L', NOW)[1], -.2)
        self.assertEqual(data.next_turn('H', NOW)[1], 5.6)  # skip turn at now
        self.assertIsNone(data.next_turn('H', NOW + timedelta(days=1)))

    def test_reject_bad_quality_bad_numbers_or_wrong_station(self):
        row = {'t': '2026-12-21 15:00', 'v': '2.0', 'f': '0,0,0,0', 'q': 'v'}
        for overrides in ({'f': '1,0,0,0'}, {'q': 'x'}, {'v': 'nan'}, {'v': '999'},
                          {'v': None}, {'t': 'bad'}, {'q': 'p', 'f': '0,1,0,0'},
                          {'q': 'p', 'f': '1,0,0,1'}, {'t': '2026-12-21 15:05'}, {}):
            station = '9414290' if overrides else '9413450'
            body = {'metadata': {'id': station}, 'data': [row | overrides]}
            with self.subTest(overrides), patch.object(coast, '_get', return_value=json.dumps(body)):
                with self.assertRaises(ValueError):
                    marine._noaa(9414290, 'water_level', NOW.timestamp(), NOW.date())

    def test_repeated_pacific_hour_uses_seconds_not_wall_time(self):
        first = datetime(2026, 11, 1, 1, tzinfo=coast._SF)
        repeat = first.replace(fold=1)
        data = replace(marine.fetch(3, NOW),
                       levels=(marine.Level(first.timestamp(), 2.1, 'v'),),
                       predictions={first.timestamp(): 1.5, repeat.timestamp(): 3.1},
                       extremes=((repeat.timestamp(), 'H', 3.1),))
        self.assertIn('Δ +0.60 ft', captions(data, first))
        self.assertEqual(data.next_turn('H', first), (repeat.timestamp(), 3.1))
        self.assertIsNone(marine.tide(3, repeat, data))
        self.assertIn('Pred 01:00   3.10 ft', captions(data, repeat))

    def test_buoy_fields_age_separately(self):
        data = marine.fetch(3, NOW)
        self.assertEqual(data.buoy, 46026)
        self.buoy.assert_called_once_with(46026)
        self.assertAlmostEqual(data.wind.knots, 9 * 3600 / 1852)
        self.assertEqual(data.wind.direction, 270)
        self.assertAlmostEqual(data.wave.feet, 2.5 / .3048)
        self.assertEqual(data.wave.direction, 305)
        self.assertEqual(data.wave.period, 13)
        self.assertAlmostEqual(data.water.fahrenheit, 60.8)
        text = captions(data)
        for s in ('46026', 'W 17 kt   07:00', '60.8°F   06:50', '13 s NW   06:40'):
            self.assertIn(s, text)
        text = captions(data, NOW + 64*MIN)
        self.assertIn('Waves stale', text)
        self.assertIn('60.8°F', text)
        self.assertNotIn('60.8°F', captions(data, NOW + 74*MIN))

    def test_buoy_missing_period_or_direction(self):
        self.buoy.return_value = BUOY.replace(b'2.5 13 8 305', b'2.5 MM 8 MM')
        _, wave, _ = marine._ndbc(46026, NOW.timestamp())
        self.assertIsNone(wave.period)
        self.assertIsNone(wave.direction)
        self.buoy.return_value = BUOY.replace(b'm/s', b'kt')
        with self.assertRaises(ValueError):
            marine._ndbc(46026, NOW.timestamp())

    def test_shared_stations_and_noncoastal_guard(self):
        for i in (1, 5, 10, 11, 13):
            self.assertIsNone(marine.fetch(i, NOW))
        self.get.assert_not_called()
        gate = marine.fetch(0, NOW)
        self.assertEqual(gate.buoy, 46237)
        self.assertEqual(gate.wind.knots, 12.1)  # SF gauge, not mooring
        self.assertIsNone(gate.wind_at(NOW + 18*MIN))
        self.assertEqual(self.get.call_count, 4)
        for i in (6, 14, 16):
            data = marine.fetch(i, NOW + 4*MIN)
            self.assertIsNone(data.buoy)
            self.assertIsNone(data.wave)
            self.assertIsNone(marine.tide(i, NOW, gate))
        self.buoy.assert_called_once_with(46237)
        self.assertEqual(self.get.call_count, 4)
        marine.fetch(6, NOW + 5*MIN)
        self.assertEqual(self.get.call_count, 6)  # only wind and gauge refresh

    def test_partial_outage_and_cache_expiry(self):
        data = marine.fetch(4, NOW)
        self.get.side_effect = self.buoy.side_effect = TimeoutError
        with self.assertLogs('marine', 'WARNING'):
            cached = marine.fetch(4, NOW + 10*MIN)
        self.assertEqual(cached.observed(NOW + 10*MIN), data.observed(NOW))
        count = self.get.call_count
        marine.fetch(4, NOW + 11*MIN)
        self.assertEqual(self.get.call_count, count)
        self.assertIsNone(marine.tide(4, NOW + 23*MIN, cached))
        text = captions(cached, NOW + 23*MIN)
        self.assertIn('Gauge stale', text)
        self.assertNotIn('Δ', text)
        self.assertIn('Waves 8.2', text)
        with self.assertLogs(level='WARNING'):
            no_data = marine.fetch(12, NOW)
        self.assertIsNone(marine.tide(12, NOW, no_data))
        self.assertIn('Tide data unavailable', captions(no_data))

    def test_panel_area_water_mask_and_direction(self):
        data = marine.fetch(3, NOW)
        for panel in (marine.panel(None, NOW), marine.panel(data, NOW)):
            self.assertEqual((panel.mode, panel.size), ('L', (400, 240)))
            self.assertFalse(panel.crop((0, 185, 400, 240)).getbbox())
        base = Image.new('L', (400, 240), 128)
        def overlay(item, phase, now=NOW):
            im = base.copy()
            handled = marine.draw(im, 3, phase, item, top=141, when=now)
            return handled, ImageChops.difference(base, im)
        for item in (None, marine.fetch(4, NOW)):
            self.assertFalse(overlay(item, 0)[0])
        self.assertFalse(overlay(data, 0, NOW + 90*MIN)[0])
        handled, changes = overlay(data, 0)
        self.assertTrue(handled)
        self.assertGreaterEqual(changes.getbbox()[1], 141)
        # Just one visible whitecap; test displacement, not just appearance.
        for direction, sign in ((90, -1), (270, 1)):
            wind = marine.Wind(NOW.timestamp(), 5.9, direction)
            item = replace(data, wave=None, wind=wind)
            x0 = overlay(item, 0)[1].getbbox()[0]
            x1 = overlay(item, 1)[1].getbbox()[0]
            self.assertGreater(sign * (x1 - x0), 0)


if __name__ == '__main__':
    main()
