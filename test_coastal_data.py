"""Offline tests. No app, display or network access required."""
from datetime import datetime, timedelta
from io import BytesIO
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse
from zipfile import ZipFile
from zoneinfo import ZoneInfo

import coastal_data as coast

SF = ZoneInfo('America/Los_Angeles')
MONDAY = datetime(2026, 12, 21, 7, 5, tzinfo=SF)


def schedule():
    # Minimal GTFS fixture: weekday service swapped for a special trip Tuesday.
    data = BytesIO()
    with ZipFile(data, 'w') as z:
        z.writestr('feed_info.txt', 'feed_start_date,feed_end_date\n20261221,20270101\n')
        z.writestr('calendar.txt', '''service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date
normal,1,1,1,1,1,0,0,20261201,20270131
''')
        z.writestr('calendar_dates.txt', '''service_id,date,exception_type
normal,20261222,2
special,20261222,1
''')
        z.writestr('stops.txt', '''stop_id,stop_name
sf,San Francisco Ferry Building Gate G
oak,Oakland Ferry Terminal
north,Richmond Ferry Terminal
island,Alcatraz Island
pier,Pier 33
''')
        z.writestr('trips.txt', '''trip_id,service_id
o,normal
n,normal
a,normal
s,special
''')
        z.writestr('stop_times.txt', '''trip_id,stop_id,stop_sequence,departure_time
o,oak,2,07:30:00
a,island,1,09:40:00
o,sf,1,07:05:00
a,pier,2,09:55:00
n,sf,1,10:00:00
n,north,2,10:35:00
s,sf,1,24:10:00
s,oak,2,24:35:00
''')
    return data.getvalue()


class CoastTests(unittest.TestCase):
    def setUp(self):
        cache = patch.object(coast, '_cache', {})
        cache.start()
        self.addCleanup(cache.stop)

    def test_interpolation_and_limits(self):
        raw = b'''{"predictions":[
            {"t":"2026-12-21 15:00","v":"2.0"},
            {"t":"2026-12-21 15:06","v":"4.4"},
            {"t":"2026-12-21 15:12","v":"NaN"},
            {"t":"2026-12-21 15:18","v":"-1.0"},
            {"t":"2026-12-21 15:24","v":"6.3"},
            {"t":"2026-12-21 15:30","v":null}]}'''
        with patch.object(coast, '_get', return_value=raw) as get:
            samples = coast._tides(9414290, MONDAY.date())
        params = parse_qs(urlparse(get.call_args.args[0]).query)
        self.assertEqual(params['time_zone'], ['gmt'])
        self.assertEqual(params['datum'], ['MLLW'])
        self.assertEqual(params['units'], ['english'])
        data = coast.Coast({9414290: samples})
        def at(m):
            return MONDAY.replace(minute=m)
        self.assertEqual(data.tide_label(0, at(3)), '3.2 ft')
        self.assertLess(data.tide(16, at(0)), 0)
        self.assertGreater(data.tide(14, MONDAY), 0)
        self.assertEqual(data.tide(0, at(18)), -1)
        self.assertEqual(data.tide(0, at(24)), 1)
        for minute in (7, 12, 17, 25):
            self.assertIsNone(data.tide(0, at(minute)))
            self.assertEqual(data.tide_label(0, at(minute)), '')
        for index in (1, 6, 10, 13, 20):
            self.assertIsNone(data.tide(index, MONDAY))
            self.assertEqual(data.tide_label(index, MONDAY), '')

    def test_dst_repeated_hour(self):
        early = datetime(2026, 11, 1, 1, tzinfo=SF)
        late = early.replace(fold=1)
        data = coast.Coast({9414290: {early.timestamp(): 1, late.timestamp(): 4}})
        self.assertEqual(data.tide_label(0, early), '1.0 ft')
        self.assertEqual(data.tide_label(0, late), '4.0 ft')

    @patch.object(coast, '_get', return_value=schedule())
    def test_only_scheduled_passages(self, get):
        day = MONDAY.date()
        data = coast.Coast(departures={i: coast._departures(i, day) for i in (6, 14)})
        for i, start in ((6, MONDAY), (14, MONDAY.replace(hour=9, minute=40))):
            for seconds, phase in ((-1, None), (0, 0), (150, .5), (300, 1), (301, None)):
                self.assertEqual(data.ferry(i, start + timedelta(seconds=seconds)), phase)
            self.assertIsNone(data.ferry(i, start + timedelta(days=1)))  # removed
            self.assertIsNone(data.ferry(i, start - timedelta(days=1)))
        self.assertIsNone(data.ferry(6, MONDAY.replace(hour=10, minute=0)))  # northbound
        self.assertIsNone(data.ferry(14, MONDAY.replace(hour=9, minute=55)))  # arrival
        self.assertIsNone(data.ferry(0, MONDAY))
        special = MONDAY.replace(day=23, hour=0, minute=10)
        self.assertEqual(data.ferry(6, special), 0)  # Tuesday 24:10
        self.assertIn(special.timestamp(), coast._departures(6, special.date()))
        self.assertFalse(coast._departures(6, day.replace(day=18)))  # pre-feed Friday
        sunday = MONDAY.replace(day=27)
        self.assertNotIn(sunday.timestamp(), coast._departures(6, sunday.date()))
        self.assertFalse(coast._departures(6, day.replace(year=2027, month=1)))
        christmas = MONDAY.replace(day=25, hour=9, minute=40)
        self.assertNotIn(christmas.timestamp(), coast._departures(14, christmas.date()))

    def test_independent_sources(self):
        def respond(url):
            if url == coast._FEEDS[14]:
                return schedule()
            return b'{"error":{"message":"Unavailable"}}'
        with self.assertLogs(coast.__name__, level='WARNING'):
            with patch.object(coast, '_get', side_effect=respond):
                data = coast.fetch_coast(MONDAY)
        self.assertEqual(data.ferry(14, MONDAY.replace(hour=9, minute=40)), 0)
        self.assertIsNone(data.ferry(6, MONDAY))
        self.assertEqual(data.tide_label(0, MONDAY), '')

    def test_daily_cache_and_partial_outage(self):
        raw = b'{"predictions":[{"t":"2026-12-22 15:00","v":"2.7"}]}'
        def respond(url):
            return schedule() if url.endswith('.zip') else raw
        with patch.object(coast, '_get', side_effect=respond) as get:
            data = coast.fetch_coast(MONDAY)
            self.assertEqual(data.ferry(6, MONDAY), 0)
            n = get.call_count
            coast.fetch_coast(MONDAY + timedelta(hours=6))
            self.assertEqual(get.call_count, n)
        with self.assertLogs(coast.__name__, level='WARNING'):
            with patch.object(coast, '_get', side_effect=TimeoutError):
                tuesday = MONDAY.replace(day=22, minute=0)
                data = coast.fetch_coast(tuesday)
                self.assertEqual(data.tide_label(0, tuesday), '2.7 ft')
                self.assertIsNone(data.tide(0, tuesday + timedelta(days=1)))
            with patch.object(coast, '_get', return_value=b'bad response'):
                data = coast.fetch_coast(MONDAY.replace(day=30))
                self.assertIsNone(data.ferry(6, MONDAY.replace(day=30)))
                self.assertIsNone(data.tide(0, MONDAY.replace(day=30)))


if __name__ == '__main__':
    unittest.main()
