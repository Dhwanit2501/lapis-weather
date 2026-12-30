"""Golden Window: weather-based suggestions for the coming 24 elapsed hours."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from math import ceil
from urllib.parse import urlencode

from PIL import Image, ImageDraw

import ambient
from california import LOCATIONS, SF, conditions, station_zone
from outlook import _fit, _number, _request, _row, _section
from wallpaper import SIZE, font, label
import units
from weather_panels import _finish

ACTIVITIES = ('Walks', 'Cycling', 'Car wash', 'Photography', 'Open windows', 'Beach weather')
WALK, BIKE, WASH, PHOTO, AIR, BEACH = range(6)
HOUR = 3600
DAY = 24 * HOUR


@dataclass(frozen=True)
class Hour:
    start: int  # Unix seconds, inclusive
    temp: float | None
    wind: float | None
    gust: float | None
    cloud: float | None
    code: int | None
    chance: float | None
    precip: float | None
    aqi: float | None


@dataclass(frozen=True)
class Snapshot:
    hours: tuple[Hour, ...] = ()
    sun: tuple[tuple[int, int], ...] = ()
    station: int = 0

    def __bool__(self):
        # Let the refresh loop keep a recent snapshot and retry on weather outages.
        return any(h.temp is not None for h in self.hours)


def _value(series, i, key, low=0, high=100):
    v = _row(series, i, key)
    if _number(v) and low <= v <= high:
        return v


def _stamp(series, i, key='time'):
    # Validate Unix seconds separately from meteorological quantities.
    t = _row(series, i, key)
    if type(t) in (int, float) and 0 < t <= 32503680000 and t == int(t):
        return int(t)


def _index(series):
    times = series.get('time')
    if not isinstance(times, list):
        return {}
    return {t: i for i in range(len(times)) if (t := _stamp(series, i))}


def _parse(weather, air, station=0):
    h, a = _section(weather, 'hourly'), _section(air, 'hourly')
    daily = _section(weather, 'daily')
    sun = []
    for i in range(4):
        rise, setting = _stamp(daily, i, 'sunrise'), _stamp(daily, i, 'sunset')
        if rise and setting and rise < setting < rise + DAY:
            sun.append((rise, setting))
    rows, air_rows = _index(h), _index(a)
    hours = []
    for t, i in sorted(rows.items()):
        # Open-Meteo labels precipitation, probability and maximum gusts
        # with the END of their hour. Never bridge gaps by list position.
        j = rows.get(t + HOUR)
        if j is None:
            continue
        code = _value(h, j, 'weather_code')
        if code is not None and code < 50:
            # Cloud and fog codes are instantaneous, unlike wet codes.
            start_code = _value(h, i, 'weather_code')
            if start_code is not None and start_code < 50:
                code = start_code
        hours.append(Hour(t, _value(h, i, 'temperature_2m', -150, 150),
                          _value(h, i, 'wind_speed_10m', 0, 300),
                          _value(h, j, 'wind_gusts_10m', 0, 300),
                          _value(h, i, 'cloud_cover'), code,
                          _value(h, j, 'precipitation_probability'),
                          _value(h, j, 'precipitation', 0, 1000),
                          _value(a, air_rows[t], 'us_aqi', 0, 1000) if t in air_rows else None))
    return Snapshot(tuple(hours), tuple(sun), station)


def fetch(station=0):
    """Fetch independent, bounded weather and US AQI feeds in the caller's worker."""
    _, _, lat, lon = LOCATIONS[station]
    query = dict(latitude=lat, longitude=lon, timezone=station_zone(station).key, timeformat='unixtime')
    # Four local days cover late starts, DST and a full day *after* a wash.
    weather = dict(query, hourly='temperature_2m,precipitation_probability,precipitation,'
                   'weather_code,wind_speed_10m,wind_gusts_10m,cloud_cover',
                   temperature_unit='fahrenheit', wind_speed_unit='mph',
                   daily='sunrise,sunset', forecast_days=4)
    urls = ('https://api.open-meteo.com/v1/forecast?' + urlencode(weather),
            'https://air-quality-api.open-meteo.com/v1/air-quality?' +
            urlencode(dict(query, hourly='us_aqi', forecast_days=3)))
    with ThreadPoolExecutor(max_workers=2) as pool:
        return _parse(*pool.map(_request, urls), station=station)


def arrival(data, when):
    """Short forecast for the hour containing the planned arrival; never extrapolate."""
    if not data or not when:
        return ''
    t = when.timestamp()
    h = next((h for h in data.hours if h.start <= t < h.start + HOUR), None)
    if not h or h.temp is None:
        return ''
    name, kind = conditions(h.code, False)
    if kind == 'unknown' and h.chance is None:
        return ''
    parts = [units.degrees(h.temp, unit=True)]
    if kind != 'unknown':
        parts.append({'partly': 'Clouds', 'storm': 'Storms'}.get(kind, name))
    if h.chance is not None:
        precip = 'snow' if kind == 'snow' else 'rain'
        parts.append(f'{round(h.chance)}% {precip}')
    return ' · '.join(parts)


# Comfort guidelines, not safety thresholds. °F, sustained mph, gust mph, rain %.
_LIMITS = ((42, 84, 19, 30, 30), (46, 83, 13, 22, 20), (45, 85, 15, 25, 20),
           (25, 95, 18, 30, 30), (55, 75, 14, 22, 20), (65, 88, 15, 24, 20))


@dataclass(frozen=True)
class Window:
    start: float
    end: float
    score: float
    detail: str


def _periods(data, now, activity):
    """Consider daylight hours, except ventilation; photography follows the sun."""
    stop = now + DAY
    if activity == PHOTO:
        for rise, setting in data.sun:
            for start, event in ((rise, 'Sunrise'), (setting - HOUR, 'Sunset')):
                yield max(now, start), min(stop, start + HOUR), event
        return
    spans = ((now, stop),) if activity == AIR else data.sun
    offset = data.hours[0].start % HOUR if data.hours else 0
    for rise, setting in spans:
        start, end = max(now, rise), min(stop, setting)
        while start < end:
            edge = min(end, ((start-offset) // HOUR + 1) * HOUR + offset)
            yield start, edge, ''
            start = edge


def hour_key(rows, stamp):
    # Half- and quarter-hour zones may use a grid offset from UTC hours.
    offset = next(iter(rows), 0) % HOUR
    return int((stamp-offset)//HOUR)*HOUR + offset


def _cover(hours, start, end):
    return [hours.get(t) for t in range(hour_key(hours,start), ceil(end), HOUR)]


def _assess(hours, start, end, activity, event):
    """Return a feasible window or the reason to skip it. Scores are internal."""
    rows = _cover(hours, start, end)
    if not rows or any(h is None or None in (h.temp, h.wind, h.chance, h.code, h.precip)
                       for h in rows):
        return 'Hourly forecast incomplete'
    low, high, wind, gust, rain = _LIMITS[activity]
    chance = max(h.chance for h in rows)
    breeze = max(h.wind for h in rows)
    temp = rows[0].temp
    if any(h.code >= 50 or h.precip > 0 for h in rows) or chance > rain:
        return 'Wet forecast or high rain chance'
    if any(h.code in (45, 48) for h in rows) and activity != WALK:
        return 'Fog in the forecast'
    if breeze > wind or any(h.gust is not None and h.gust > gust for h in rows):
        return 'Wind or gusts too strong'
    if any(not low <= h.temp <= high for h in rows):
        return f'Outside the {round(units.convert(low))}–{units.degrees(high, unit=True)} comfort range'
    aqi = rows[0].aqi
    if activity == AIR and aqi is None:
        return 'Outdoor AQI unavailable'
    if any(h.aqi is not None and h.aqi > (50 if activity == AIR else 100) for h in rows):
        return 'Outdoor AQI above 50' if activity == AIR else 'Elevated outdoor AQI'
    score = -abs(temp - (low+high)/2) - breeze - chance
    detail = f'{units.degrees(temp, unit=True)}  ·  Wind {round(breeze)} mph  ·  {round(chance)}% rain'
    if activity == PHOTO:
        if any(h.cloud is None for h in rows):
            return 'Cloud forecast unavailable'
        cloud = max(h.cloud for h in rows)
        if cloud > 80:
            return 'Heavy cloud near sunrise or sunset'
        score -= abs(cloud - 30) / 2
        detail = f'{event} light  ·  {round(cloud)}% cloud  ·  {round(chance)}% rain'
    elif activity == WASH:
        after = _cover(hours, end, end + DAY)
        if any(not h or None in (h.chance, h.precip, h.code) for h in after):
            return 'Need a full 24h rain forecast after washing'
        peak = max(h.chance for h in after)
        if peak > rain or any(h.precip > 0 or h.code >= 50 for h in after):
            return 'Rain or snow risk within 24h after washing'
        score -= peak
        detail = f'{units.degrees(temp, unit=True)}  ·  Next 24h: {round(peak)}% peak hourly rain risk'
    elif activity == AIR:
        score -= aqi / 2
        detail = f'Outside {units.degrees(temp, unit=True)}  ·  AQI {round(aqi)}  ·  {round(chance)}% rain'
    elif aqi is None:
        detail += '  ·  AQI n/a'
    else:
        detail += f'  ·  AQI {round(aqi)}'
    return Window(start, end, score, detail)


def _coastal(notices, now):
    for n in notices or ():
        if n.end and n.end.timestamp() <= now:
            continue
        if n.onset and n.onset.timestamp() >= now + DAY:
            continue
        title = (n.event + ' ' + n.headline).lower()
        if any(word in title for word in ('coastal', 'beach', 'rip current', 'surf', 'tsunami',
                                          'wave', 'marine', 'storm surge', 'hurricane', 'tropical storm')):
            return n.event or n.headline


def _plan(data, now, activity, notices):
    if activity == BEACH:
        alert = _coastal(notices, now)
        if alert:
            return [], 'NWS: ' + alert
    if not data or not data.hours:
        return [], 'Hourly forecast unavailable'
    hours = {h.start: h for h in data.hours}
    picks, skipped = [], Counter()
    for start, end, event in _periods(data, now, activity):
        if end - start < 30 * 60:
            continue
        result = _assess(hours, start, end, activity, event)
        if isinstance(result, Window):
            picks.append(result)
        else:
            skipped[result] += 1
    if picks:
        # Prefer the earlier option when differences are below forecast resolution.
        return sorted(picks, key=lambda w: -round(w.score)), ''
    return [], skipped.most_common(1)[0][0] if skipped else 'Sun times unavailable'


def _clock(t, zone=SF):
    dt = datetime.fromtimestamp(t, zone)
    return units.clock(dt) if dt.minute else units.hour(dt.hour)


def _time(w, now, zone=SF):
    dt = datetime.fromtimestamp(w.start, zone)
    start = 'Now' if w.start == now else _clock(w.start, zone)
    end = datetime.fromtimestamp(w.end, zone)
    if dt.utcoffset() != end.utcoffset():
        return f'{dt:%a %-d} · {start} {dt.tzname()} – {_clock(w.end, zone)} {end.tzname()}'
    return f'{dt:%a %-d}  ·  {start} – {_clock(w.end, zone)}'


def _timeline(d, picks, now, zone=SF):
    # One tick per elapsed hour. Hollow bars are other acceptable times.
    def x(t):
        return 20 + round((t-now) * 15 / HOUR)
    label(d, (15, 158), 'Now', 13, 600, 'lm')
    label(d, (385, 158), '+24h', 13, 600, 'rm')
    for i in range(1, 24):
        t = (round(now / HOUR) + i) * HOUR
        px = x(t)
        if i % 6 == 0:
            d.line((px, 128, px, 143), 255)
            label(d, (px, 158), _clock(t, zone), 13, 600, 'mm')
        else:
            d.line((px, 134, px, 137), 255)
    for i, w in enumerate(picks):
        y = 125 if i == 0 else 131
        d.rounded_rectangle((x(w.start)+1, y, x(w.end)-1, 142), 2, outline=255,
                            fill=255 if i == 0 else 0)


def _line(d, y, text, size=16):
    if font(size, 600).getlength(text) > 370:
        size -= 2
    label(d, (16, y), _fit(text, 370, size), size, 600, 'lm')


def render(data, when, location, activity, notices=None):
    """Render an independent one-bit frame; notices=None means NWS is offline."""
    now = when.timestamp()
    picks, reason = _plan(data, now, activity, notices)
    layer = Image.new('L', SIZE)
    d = ImageDraw.Draw(layer)
    d.arc((18, 17, 34, 33), 180, 360, 255, 2)
    for ray in ((26, 10, 26, 14), (15, 14, 18, 17), (37, 14, 34, 17),
                (13, 25, 39, 25), (19, 30, 33, 30)):
        d.line(ray, 255, 2)
    label(d, (47, 21), 'Golden Window', 22, 660, 'lm')
    label(d, (385, 22), _fit(location, 156, 15, 610), 15, 610, 'rm')
    for y in (40, 179):
        d.line((15, y, 385, y), 255)
    name = ACTIVITIES[activity]
    right = 30 + round(font(16, 660).getlength(name))
    d.rounded_rectangle((15, 49, right, 73), 7, fill=255)
    d.text((22, 61), name, 0, font(16, 660), anchor='lm')
    heading = 'No window in 24h'
    if picks:
        heading = _time(picks[0], now, when.tzinfo)
    elif any(word in reason for word in ('unavailable', 'incomplete', 'Need a full')):
        heading = 'Missing forecast'
    elif reason.startswith('NWS:'):
        heading = 'Coastal alert'
    size = 20
    while size > 14 and font(size, 660).getlength(heading) > 375-right:
        size -= 1
    label(d, (385, 61), heading, size, 660, 'rm')
    _line(d, 89, picks[0].detail if picks else reason)
    if activity == BEACH:
        note = ('NWS offline' if notices is None else 'Check local alerts') + '  ·  Weather only, not surf safety'
    elif activity == AIR:
        room = ambient.read_room(when) if data and data.station == 0 else ''
        note = f'{room} now  ·  Compare again before opening' if room else 'Outdoor conditions only  ·  Check indoor air'
    elif len(picks) > 1:
        note = 'Also try  ' + _time(picks[1], now, when.tzinfo)
    elif picks:
        note = 'Only match in the available forecast'
    else:
        note = 'Check again with the next forecast'
    _line(d, 111, note, 15)
    _timeline(d, picks, now, when.tzinfo)
    for x, width, key, hint in ((15, 25, '↔', 'Activity'), (155, 22, '↓', 'Leave by'), (303, 34, 'Tap', 'Close')):
        d.rounded_rectangle((x, 188, x+width, 208), 6, outline=255)
        label(d, (x+width//2, 198), key, 13 if key == 'Tap' else 16, 680, 'mm')
        label(d, (x+width+7, 198), hint, 15, 570, 'lm')
    return _finish(layer)
