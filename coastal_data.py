"""Tide predictions and scheduled (not tracked) ferry passages for the wallpaper.

Sources: NOAA CO-OPS; San Francisco Bay Ferry GTFS (ODC-By 1.0,
https://opendatacommons.org/licenses/by/1-0/); NPS Alcatraz Cruises GTFS.
Only fetch_coast does I/O. A worker can replace the entire snapshot at once.
"""
from bisect import bisect_right
import csv
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone
from io import BytesIO, TextIOWrapper
import json
import logging
import subprocess
from urllib.parse import urlencode
from zipfile import ZipFile
from zoneinfo import ZoneInfo


_SF = ZoneInfo('America/Los_Angeles')
_NOAA = 'https://api.tidesandcurrents.noaa.gov/api/prod/datagetter'
_FEEDS = {
    6: 'https://gtfs.sanfranciscobayferry.com/gtfs.zip',
    14: 'https://www.nps.gov/external-resources/gtfs/alca/alcatraz-cruises-ferry.zip',
}
# Nearby harmonic reference stations; no tides for Tahoe or the Palace lagoon.
_STATIONS = {0: 9414290, 3: 9414131, 4: 9415020, 6: 9414317, 12: 9413450,
             14: 9414290, 16: 9414290, 17: 9413450, 19: 9413450}
# Mean tide level and mean higher high water, feet above MLLW. From NOAA
# mdapi/prod/webapi/stations/{id}/datums.json?units=english (subtract MLLW).
_DATUMS = {
    9414290: (3.18, 5.84),  # San Francisco, Golden Gate
    9414131: (3.03, 5.60),  # Pillar Point Harbor
    9415020: (3.14, 5.76),  # Point Reyes
    9414317: (3.38, 6.26),  # Rincon Point
    9413450: (2.87, 5.34),  # Monterey Bay
}
_STEP = 6 * 60
_PASSAGE = 5 * 60


@dataclass(frozen=True)
class Coast:
    predictions: dict = field(default_factory=dict)  # station -> {UTC epoch: feet}
    departures: dict = field(default_factory=dict)   # scene -> sorted UTC epochs

    def _feet(self, index, when):
        samples = self.predictions.get(_STATIONS.get(index))
        if not samples:
            return None
        slot, delta = divmod(when.timestamp(), _STEP)
        start = slot * _STEP
        a = samples.get(start)
        if a is None or not delta:
            return a
        b = samples.get(start + _STEP)
        if b is not None:  # Never extrapolate, even across one missing sample.
            return a + (b - a) * delta / _STEP
        return None

    def tide(self, index, when):
        feet = self._feet(index, when)
        if feet is None:
            return None
        mean, high = _DATUMS[_STATIONS[index]]
        level = (feet - mean) / (high - mean if feet > mean else mean)
        return max(-1.0, min(1.0, level))

    def tide_label(self, index, when):
        feet = self._feet(index, when)
        return '' if feet is None else f'{feet:z.1f} ft'

    def ferry(self, index, when):
        """Animation progress during the first five minutes of a scheduled trip."""
        trips = self.departures.get(index, ())
        now = when.timestamp()
        pos = bisect_right(trips, now)
        if pos and now - trips[pos - 1] <= _PASSAGE:
            return (now - trips[pos - 1]) / _PASSAGE
        return None


def _get(url):
    return subprocess.run(
        ['curl', '-q', '-fsSL', '--proto', '=https', '--max-redirs', '3',
         '--connect-timeout', '3', '--max-time', '8', '--max-filesize', '2000000', url],
        check=True, capture_output=True, timeout=10).stdout


def _tides(station, day):
    # GMT avoids ambiguous hours around DST. Three UTC days include two SF days.
    query = urlencode(dict(product='predictions', application='BayAreaWeather',
                           station=station, datum='MLLW', time_zone='gmt',
                           units='english', interval=6, format='json',
                           begin_date=day.strftime('%Y%m%d'),
                           end_date=(day + timedelta(days=2)).strftime('%Y%m%d')))
    rows = json.loads(_get(_NOAA + '?' + query))['predictions']
    samples = {}
    for row in rows:
        try:
            stamp = datetime.fromisoformat(row['t']).replace(tzinfo=timezone.utc)
            height = float(row['v'])
        except (ValueError, TypeError, KeyError):
            continue
        if -10 < height < 20:  # Exclude missing-value sentinels and nonfinite data.
            samples[stamp.timestamp()] = height
    if not samples:
        raise ValueError('No tide predictions')
    return samples


def _rows(feed, name):
    with feed.open(name + '.txt') as f:
        return list(csv.DictReader(TextIOWrapper(f, encoding='utf-8-sig', newline='')))


def _services(day, calendar, exceptions):
    weekday = ('monday', 'tuesday', 'wednesday', 'thursday', 'friday',
               'saturday', 'sunday')[day.weekday()]
    key = day.strftime('%Y%m%d')
    active = {r['service_id'] for r in calendar if r[weekday] == '1'
              and r['start_date'] <= key <= r['end_date']}
    for row in exceptions:
        if row['date'] == key:
            if row['exception_type'] == '1':
                active.add(row['service_id'])
            else:
                active.discard(row['service_id'])
    return active


def _closed(day):
    # NPS GTFS can omit park closures: www.nps.gov/alca/planyourvisit/hours.htm
    return ((day.month, day.day) in ((12, 25), (1, 1)) or
            (day.month == 11 and day.weekday() == 3 and 22 <= day.day <= 28))


def _leg(index, origin, destination):
    if index == 14:
        return origin == 'Alcatraz Island' and destination == 'Pier 33'
    # Ferry Building departures headed under the western span, not northbound.
    return (origin.startswith('San Francisco Ferry Building') and
            destination in {'Harbor Bay Ferry Terminal', 'Oakland Ferry Terminal',
                            'Alameda Seaplane Lagoon Ferry Terminal',
                            'Main Street Alameda Ferry Terminal'})


def _departures(index, day):
    with ZipFile(BytesIO(_get(_FEEDS[index]))) as feed:
        if sum(info.file_size for info in feed.infolist()) > 8_000_000:
            raise ValueError('Oversized schedule')
        calendar = _rows(feed, 'calendar') if 'calendar.txt' in feed.namelist() else []
        exceptions = _rows(feed, 'calendar_dates') if 'calendar_dates.txt' in feed.namelist() else []
        bounds = _rows(feed, 'feed_info')[0] if 'feed_info.txt' in feed.namelist() else {}
        names = {r['stop_id']: r['stop_name'] for r in _rows(feed, 'stops')}
        services = {r['trip_id']: r['service_id'] for r in _rows(feed, 'trips')}
        stops = sorted(_rows(feed, 'stop_times'), key=lambda r: (r['trip_id'], int(r['stop_sequence'])))

    legs = []
    for a, b in zip(stops, stops[1:]):
        if (a['trip_id'] != b['trip_id'] or a.get('pickup_type') == '1'
                or a.get('timepoint') == '0' or not a['departure_time']):
            continue
        if not _leg(index, names[a['stop_id']], names[b['stop_id']]):
            continue
        h, m, s = map(int, a['departure_time'].split(':'))
        if 0 <= h < 48 and 0 <= m < 60 and 0 <= s < 60:
            legs.append((services[a['trip_id']], h * 3600 + m * 60 + s))

    times = set()
    for offset in (-1, 0, 1):  # Include 24:xx trips and the next morning.
        date = day + timedelta(days=offset)
        if index == 14 and _closed(date):
            continue
        if not (bounds.get('feed_start_date', '') <= date.strftime('%Y%m%d')
                <= (bounds.get('feed_end_date') or '99999999')):
            continue
        active = _services(date, calendar, exceptions)
        # GTFS seconds are measured from local noon minus 12h, including on DST days.
        start = datetime.combine(date, time(12), _SF).timestamp() - 43200
        times.update(start + sec for service, sec in legs if service in active)
    return tuple(sorted(times))


# These two GTFS feeds total ~35 KB. Keep just the parsed data in memory, one
# snapshot per source; retry failed refreshes on the next worker invocation.
_cache = {}


def _daily(source, day, reader):
    cached_day, data = _cache.get(source, (None, None))
    if cached_day != day:
        try:
            data = reader(source, day)
            _cache[source] = day, data
        except Exception as exc:
            # An unavailable/malformed provider must not discard other sources.
            # Cached entries use absolute times, so stale days cannot repeat.
            logging.getLogger(__name__).warning('Coast source %s: %s', source, exc)
    return data


def fetch_coast(when):
    """Get a render-ready snapshot. Call on the worker, not per frame."""
    day = when.astimezone(_SF).date()
    return Coast({s: _daily(s, day, _tides) or {} for s in _DATUMS},
                 {i: _daily(i, day, _departures) or () for i in _FEEDS})
