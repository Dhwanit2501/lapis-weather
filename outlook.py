"""Seven-day Pacific forecast and NWS bulletins. Only fetch() uses the network."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime
import json
import logging
from math import ceil, isfinite
import subprocess
from urllib.parse import urlencode

from PIL import Image, ImageDraw, ImageOps

from california import LOCATIONS, SF, conditions, station_zone
from wallpaper import SIZE, font, icon, label
import units


@dataclass(frozen=True)
class Day:
    date: date
    kind: str
    high: int | None
    low: int | None
    chance: int | None
    rise: datetime | None
    setting: datetime | None


@dataclass(frozen=True)
class Notice:
    headline: str
    event: str
    severity: str
    onset: datetime | None
    end: datetime | None
    advice: str


@dataclass(frozen=True)
class Outlook:
    days: tuple[Day, ...] = ()
    uv: int | None = None
    aqi: int | None = None
    rain: str = 'Rain unavailable'
    periods: tuple = ()
    notices: tuple[Notice, ...] | None = None  # None = feed offline, () = all clear

    @property
    def alerts(self):
        return tuple(n.headline for n in self.notices or ())


def _request(url):
    try:
        response = subprocess.run(
            ['curl', '-fsSL', '--connect-timeout', '3', '--max-time', '8',
             '-A', 'BayAreaWeather/1.0 (Lapis; https://pamir.ai)', url],
            check=True, capture_output=True, timeout=10)
        return json.loads(response.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        logging.getLogger(__name__).warning('Outlook: %s: %s', url.partition('?')[0], type(exc).__name__)
        return None


def _local(value, zone=SF):
    try:
        if isinstance(value, str):
            dt = datetime.fromisoformat(value)
            return dt.astimezone(zone) if dt.tzinfo else dt.replace(tzinfo=zone)
        return datetime.fromtimestamp(value, zone)
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def _number(value):
    return type(value) is int or (type(value) is float and isfinite(value))


def _rounded(value):
    return round(value) if _number(value) else None


def _row(series, i, key):
    values = series.get(key)
    return values[i] if isinstance(values, list) and i < len(values) else None


def _days(daily, zone=SF):
    for i in range(7):
        rise = _local(_row(daily, i, 'sunrise'), zone)
        day = rise or _local(_row(daily, i, 'time'), zone)
        if day:
            yield Day(day.date(), conditions(_row(daily, i, 'weather_code'), True)[1],
                      _rounded(_row(daily, i, 'temperature_2m_max')),
                      _rounded(_row(daily, i, 'temperature_2m_min')),
                      _rounded(_row(daily, i, 'precipitation_probability_max')),
                      rise, _local(_row(daily, i, 'sunset'), zone))


# Include the current slot, two hours ahead and enough margin for a
# quarter-hour boundary and a refresh delayed by up to 30 minutes.
_FORECAST_SLOTS = 13


def _periods(series):
    for i in range(_FORECAST_SLOTS):
        end = _local(_row(series, i, 'time'))
        amount = _row(series, i, 'precipitation')
        snow = _row(series, i, 'snowfall')
        if end and _number(amount) and amount >= 0:
            yield end.timestamp(), amount, _number(snow) and snow > 0


def _rain(periods, when):
    # Open-Meteo accumulations cover the *preceding* 15 minutes. Include
    # intervals overlapping the coming hour, not the one that just ended.
    now = covered = when.timestamp()
    for end, amount, snow in periods:
        start = end - 900
        if end <= now or start >= now + 3600:
            continue
        if amount > 0 or snow:
            kind = 'Snow' if snow else 'Rain'
            minutes = ceil((start - now) / 60)
            return f'{kind} in ~{minutes} min' if minutes > 0 else f'{kind} now'
        if start <= covered:
            covered = end
    return 'Dry next hour' if covered >= now + 3600 else 'Rain unavailable'


def _clean(value):
    return ' '.join(value.split()) if isinstance(value, str) else ''


def _notices(feed, when):
    if not isinstance(feed, dict) or not isinstance(feed.get('features'), list):
        return None
    notices = []
    for feature in feed['features']:
        p = feature.get('properties') if isinstance(feature, dict) else None
        if not isinstance(p, dict) or p.get('status', 'Actual') != 'Actual' or p.get('messageType') == 'Cancel':
            continue
        expires, end = _local(p.get('expires')), _local(p.get('ends'))
        if any(dt and dt.timestamp() <= when.timestamp() for dt in (expires, end)):
            continue
        event = _clean(p.get('event'))
        headline = _clean(p.get('headline')) or event
        if headline:
            notices.append(Notice(headline, event or headline, _clean(p.get('severity')),
                                  _local(p.get('onset')), end or expires,
                                  _clean(p.get('instruction')) or _clean(p.get('description'))))
    severity = {'Extreme': 0, 'Severe': 1, 'Moderate': 2, 'Minor': 3}
    return tuple(sorted(notices, key=lambda n: severity.get(n.severity, 4)))


def _section(feed, key):
    part = feed.get(key) if isinstance(feed, dict) else None
    return part if isinstance(part, dict) else {}


def fetch(station=0):
    """One bounded refresh for the caller's ten-minute background worker."""
    _, _, lat, lon = LOCATIONS[station]
    zone = station_zone(station)
    query = dict(latitude=lat, longitude=lon, timezone=zone.key, timeformat='unixtime')
    forecast = dict(query, current='uv_index', temperature_unit='fahrenheit', forecast_days=7,
                    daily='weather_code,temperature_2m_max,temperature_2m_min,'
                          'precipitation_probability_max,sunrise,sunset',
                    minutely_15='precipitation,snowfall', forecast_minutely_15=_FORECAST_SLOTS)
    urls = ('https://api.open-meteo.com/v1/forecast?' + urlencode(forecast),
            'https://air-quality-api.open-meteo.com/v1/air-quality?' + urlencode(dict(query, current='us_aqi')),
            f'https://api.weather.gov/alerts/active?point={lat},{lon}')
    with ThreadPoolExecutor(max_workers=3) as pool:
        us = getattr(station,'country','US') == 'US'
        weather, air, *notices = pool.map(_request, urls if us else urls[:2])
        nws = notices[0] if notices else None
    now = datetime.now(zone)
    periods = tuple(_periods(_section(weather, 'minutely_15')))
    return Outlook(tuple(_days(_section(weather, 'daily'), zone)),
                   _rounded(_section(weather, 'current').get('uv_index')),
                   _rounded(_section(air, 'current').get('us_aqi')),
                   _rain(periods, now), periods, _notices(nws, now))


def _sun(days, when):
    for day in days:
        for name, event in (('Sunrise', day.rise), ('Sunset', day.setting)):
            if event and event.timestamp() > when.timestamp():
                minutes = ceil((event.timestamp() - when.timestamp()) / 60)
                h, m = divmod(minutes, 60)
                left = f'{h}h {m:02}m' if h else f'{m}m'
                return f'{name} {units.clock(event)} in {left}'
    return 'Sun times unavailable'


def _fit(value, width, size, weight=600):
    face = font(size, weight)
    if face.getlength(value) <= width:
        return value
    value = value[:width // 3]
    while value and face.getlength(value + '…') > width:
        value = value[:-1]
    return value.rstrip() + '…'


def _page(location, right):
    layer = Image.new('L', SIZE)
    d = ImageDraw.Draw(layer)
    d.ellipse((15, 10, 30, 25), fill=255)
    d.polygon([(16, 21), (29, 21), (22, 30)], fill=255)
    d.ellipse((20, 15, 25, 20), fill=0)
    label(d, (39, 20), _fit(location, 186, 22, 660), 22, 660, 'lm')
    label(d, (386, 20), right, 16, 600, 'rm')
    for y in (36, 185):
        d.line((14, y, 386, y), fill=255)
    return layer, d


def _finish(layer, d, back, warning=False):
    label(d, (14, 200), back, 14, 600, 'lm')
    if warning:
        d.rounded_rectangle((145, 190, 279, 210), 6, fill=255)
        d.text((212, 200), 'Swipe for alerts', 0, font(14, 680), anchor='mm')
    label(d, (386, 200), 'Tap close', 14, 600, 'rm')
    return layer.point([0] * 110 + [255] * 146, '1')


def _value(n, suffix=''):
    return '—' if n is None else f'{n}{suffix}'


def _degrees(value):
    return '—' if value is None else units.degrees(value)


def _week(layer, d, days, today):
    if not days:
        label(d, (200, 86), '7-day forecast unavailable', 19, 600, 'mm')
    for i, day in enumerate(days):
        x = 38 + i * 54
        if i:
            for y in range(45, 130, 4):
                d.point((x-27, y), 255)
        if day.date == today:
            d.rounded_rectangle((x-23, 41, x+23, 57), 5, fill=255)
            d.text((x, 49), 'Today', 0, font(13, 670), anchor='mm')
        else:
            label(d, (x, 49), day.date.strftime('%a'), 14, 610, 'mm')
        layer.paste(ImageOps.invert(icon(day.kind)), (x-15, 57))
        label(d, (x, 93), _degrees(day.high), 20, 660, 'mm')
        label(d, (x, 111), _degrees(day.low), 15, 560, 'mm')
        label(d, (x, 127), _value(day.chance, '%'), 13, 570, 'mm')


def render(data, when, location, tide='', room=''):
    """Return an independent frame, leaving the system's bottom strip empty."""
    data = data or Outlook()
    rain = _rain(data.periods, when) if data.periods else data.rain
    layer, d = _page(location, rain)
    _week(layer, d, data.days, when.date())
    d.line((14, 138, 386, 138), fill=255)
    label(d, (14, 150), _sun(data.days, when), 14, 600, 'lm')
    label(d, (386, 150), f'UV {_value(data.uv)}    AQI {_value(data.aqi)}', 14, 650, 'rm')
    info = '   ·   '.join(filter(None, (tide, room)))
    if not info:
        info = 'NWS unavailable' if data.notices is None else 'No active NWS alerts'
        if data.alerts:
            info = f'NWS: {data.notices[0].event}'
    label(d, (200, 172), _fit(info, 374, 14), 14, 600, 'mm')
    return _finish(layer, d, 'Swipe for hourly', bool(data.alerts))


def _timing(notice, when):
    info = [notice.severity] if notice.severity else []
    if notice.onset and notice.onset.timestamp() > when.timestamp():
        onset = notice.onset.astimezone(when.tzinfo)
        info.append(f'From {onset:%a} {units.clock(onset)}')
    if notice.end:
        end = notice.end.astimezone(when.tzinfo)
        info.append(f'Until {end:%a} {units.clock(end)}')
    return '  ·  '.join(info) or 'National Weather Service'


def alerts(data, when, location):
    """Show the most severe active bulletins first, including local event times."""
    notices = data.notices if data else None
    count = len(notices or ())
    layer, d = _page(location, f'NWS alerts  ·  {count}' if count else 'NWS alerts')
    if not notices:
        message = 'Alerts unavailable' if notices is None else 'No active alerts'
        label(d, (200, 106), message, 21, 600, 'mm')
    for i, n in enumerate((notices or ())[:3]):
        y = 50 + i * 41 if count > 3 else 54 + i * 49
        label(d, (14, y), _fit(n.event, 372, 18, 670), 18, 670, 'lm')
        label(d, (14, y+20), _fit(_timing(n, when), 372, 14), 14, 600, 'lm')
    if count == 1:
        words = (notices[0].advice or notices[0].headline).split()
        for y in range(96, 173, 19):
            if not words:
                break
            line = words.pop(0)
            while words and font(15, 550).getlength(line + ' ' + words[0]) <= 370:
                line += ' ' + words.pop(0)
            if y == 172 and words:
                line += '…'
            label(d, (14, y), _fit(line, 372, 15, 550), 15, 550, 'lm')
    elif count == 2:
        label(d, (14, 161), 'Full bulletins at weather.gov', 15, 550, 'lm')
    elif count > 3:
        label(d, (386, 173), f'+{count-3} more at weather.gov', 13, 600, 'rm')
    return _finish(layer, d, 'Swipe for outlook')
