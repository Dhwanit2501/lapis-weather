"""Local light, air and night forecasts. Only fetch() does I/O.

Intervals are expressed in elapsed Unix seconds. Times shown on the pages are
Pacific. Scores are planning heuristics, not probabilities or safety ratings.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlencode

from PIL import Image, ImageDraw, ImageOps

import celestial
import golden_window as gw
from california import LOCATIONS, SF, station_zone
from golden_window import HOUR, DAY
from outlook import _fit, _request, _section
from wallpaper import SIZE, font, icon, label
from weather_panels import _finish

SUN, AIR, STARS = range(3)
PAGES = ('sun', 'air', 'stars')


@dataclass(frozen=True)
class Air:
    start: int
    aqi: float | None
    pm25: float | None
    pm10: float | None
    ozone: float | None


@dataclass(frozen=True)
class SkyHour:
    weather: gw.Hour
    low: float | None
    mid: float | None
    high: float | None
    humidity: float | None
    visibility: float | None  # metres


@dataclass(frozen=True)
class Snapshot:
    station: int = 0
    fetched: datetime | None = None
    window: gw.Snapshot = gw.Snapshot()
    sky: tuple[SkyHour, ...] = ()
    air: tuple[Air, ...] = ()

    def __bool__(self):
        return bool(self.window or self.air or any(s.weather.cloud is not None for s in self.sky))


def golden(data):
    """Return the existing Golden Window/arrival interface without another fetch."""
    return data.window if data is not None else None


def _parse(weather, air, station, when):
    # Keep weather and air independently usable. The shared parser also handles
    # Open-Meteo's end-of-interval precipitation and gust timestamps.
    window = gw._parse(weather, air, station)
    w, a = _section(weather, 'hourly'), _section(air, 'hourly')
    rows = gw._index(w)
    sky = []
    for h in window.hours:
        i = rows[h.start]
        sky.append(SkyHour(h, gw._value(w, i, 'cloud_cover_low'),
                           gw._value(w, i, 'cloud_cover_mid'), gw._value(w, i, 'cloud_cover_high'),
                           gw._value(w, i, 'relative_humidity_2m'), gw._value(w, i, 'visibility', 0, 200000)))
    pollution = []
    for t, i in sorted(gw._index(a).items()):
        row = Air(t, gw._value(a, i, 'us_aqi', 0, 1000), gw._value(a, i, 'pm2_5', 0, 10000),
                  gw._value(a, i, 'pm10', 0, 10000), gw._value(a, i, 'ozone', 0, 10000))
        if any(v is not None for v in (row.aqi, row.pm25, row.pm10, row.ozone)):
            pollution.append(row)
    return Snapshot(station, when, window, tuple(sky), tuple(pollution))


def fetch(station, when):
    """Synchronous two-feed refresh, for the caller's worker thread."""
    _, _, lat, lon = LOCATIONS[station]
    query = dict(latitude=lat, longitude=lon, timezone=station_zone(station).key, timeformat='unixtime')
    weather = dict(query, forecast_days=4, daily='sunrise,sunset', temperature_unit='fahrenheit',
                   wind_speed_unit='mph', hourly='temperature_2m,precipitation_probability,precipitation,'
                   'weather_code,wind_speed_10m,wind_gusts_10m,cloud_cover,cloud_cover_low,'
                   'cloud_cover_mid,cloud_cover_high,relative_humidity_2m,visibility')
    air = dict(query, forecast_days=3, hourly='us_aqi,pm2_5,pm10,ozone')
    urls = ('https://api.open-meteo.com/v1/forecast?' + urlencode(weather),
            'https://air-quality-api.open-meteo.com/v1/air-quality?' + urlencode(air))
    with ThreadPoolExecutor(max_workers=2) as pool:
        return _parse(*pool.map(_request, urls), station, when)


@dataclass(frozen=True)
class Light:
    name: str
    event: int
    start: float
    end: int
    sky: SkyHour | None
    score: int | None
    caution: str


def _score(value):
    return round(max(0, min(100, value)))


def _obscuration(s):
    h = s.weather
    if h.code in (45, 48) or s.visibility < 1500:
        return 'Fog or low visibility'
    if h.code >= 50 or h.precip > 0 or h.chance > 40:
        return 'Wet weather likely'
    if h.aqi is not None and h.aqi > 100:
        return 'Elevated AQI'
    return ''


def _complete(s):
    if s is None:
        return False
    h = s.weather
    return None not in (h.cloud, h.code, h.chance, h.precip, s.visibility)


def _clarity(s):
    # A visible horizon matters more than a high cloud deck in a marine layer.
    haze = max(0, 1 - s.visibility / 16000)
    humid = max(0, (s.humidity or 0) - 80)
    smoke = max(0, (s.weather.aqi or 0) - 45)
    return haze * 30 + humid * .6 + smoke * .3


def _colour(s):
    if not _complete(s) or None in (s.low, s.mid, s.high):
        return None
    if _obscuration(s):
        return 0
    # Scattered elevated clouds pick up colour; a solid deck loses contrast.
    canvas = max(s.high, .8 * s.mid)
    return _score(100 - abs(50 - canvas)*.85 - s.low*.75 - _clarity(s)
                  - max(0, s.weather.cloud - 80) - s.weather.chance*.35)


def _photo_caution(rows, start, end):
    # Score sky color at the event, but never recommend a session spanning
    # a gap, wet weather or a gusty adjacent hour.
    for t in range(gw.hour_key(rows,start), end, HOUR):
        s = rows.get(t)
        if not _complete(s) or s.weather.wind is None:
            return 'Missing forecast'
        if reason := _obscuration(s):
            return reason
        if s.weather.wind > 18 or (s.weather.gust or 0) > 30:
            return 'Strong winds'
    return ''


def lights(data, when):
    """Next four sunrise/sunset colour estimates, including afterglow in progress."""
    if data is None:
        return ()
    now = when.timestamp()
    rows = {s.weather.start: s for s in data.sky}
    result = []
    for rise, setting in sorted(data.window.sun):
        for name, event, lead in (('Sunrise', rise, 20), ('Sunset', setting, 35)):
            start = max(now, event - lead*60)
            end = event + (55-lead)*60
            if end <= now or event > now + 3*DAY:
                continue
            sky = rows.get(gw.hour_key(rows,event))
            result.append(Light(name, event, start, end, sky, _colour(sky),
                                _photo_caution(rows, start, end)))
    return tuple(result[:4])


def sunset_score(data, when):
    """Current sunset score for optional LED accents (−35 to +20 minutes)."""
    now = when.timestamp()
    if data is None or (data.fetched and not 0 <= now - data.fetched.timestamp() < 5400):
        return None
    for _, event in data.window.sun:
        if event - 35*60 <= now < event + 20*60:
            return _colour(next((s for s in data.sky if s.weather.start <= event < s.weather.start+HOUR), None))
    return None


def _air_pick(data, now, activity):
    # Same dry/comfortable windows as Golden Window. Require good outdoor air
    # for both airing out and exercise; never treat unknown AQI as clean.
    if not data or not data.window:
        return None
    picks, _ = gw._plan(data.window, now, activity, ())
    aqi = {a.start: a.aqi for a in data.air}
    ranked = [(aqi[t], p) for p in picks if (t := gw.hour_key(aqi,p.start)) in aqi
              and aqi[t] is not None and aqi[t] <= 50]
    if ranked:
        # Golden Window already ranks picks by comfort, including AQI for
        # ventilation. For exercise, put the cleanest qualifying air first.
        return ranked[0] if activity == gw.AIR else min(ranked, key=lambda pair: pair[0])


@dataclass(frozen=True)
class Viewing:
    start: float
    end: float
    sky: SkyHour
    bodies: celestial.Sky
    core: celestial.Position
    score: int


def viewing(data, when):
    """Rank remaining dark hours by local conditions; never bridge a forecast gap."""
    if not data:
        return ()
    now = when.timestamp()
    result = []
    for s in data.sky:
        h = s.weather
        start, end = max(h.start, now), min(h.start+HOUR, now+DAY)
        if end-start < 1800 or not _complete(s):
            continue
        # Require the whole window to be after nautical twilight. Dark-sky
        # targets additionally need astronomical night and little moonlight.
        minute = (start + end) / 120
        bodies = celestial.ephemeris(minute, data.station)
        if bodies.sun.alt > -12 or any(celestial.ephemeris(t/60, data.station).sun.alt > -12
                                       for t in (start, end)):
            continue
        core = celestial.milky_way(minute, data.station)
        moonlight = bodies.lit * (18 + .35*max(0, bodies.moon.alt)) if bodies.moon_up else 0
        twilight = max(0, bodies.sun.alt+18)*4
        wind = max(0, (h.wind or 0)-10)
        score = 100 - h.cloud - _clarity(s) - moonlight - twilight - wind - h.chance*.5
        if _obscuration(s) or (h.gust or 0) > 35 or (h.wind or 0) > 25:
            score = 0
        else:
            # Prefer active radiants or the Galactic centre when skies otherwise tie.
            if bodies.shower:
                score += min(5, bodies.shower[2]/10)
            if core.alt >= 10 and bodies.sun.alt < -18 and moonlight < 10:
                score += 3
        result.append(Viewing(start, end, s, bodies, core, _score(score)))
    return tuple(sorted(result, key=lambda v: (-v.score, v.start)))


def _interval(p, now, zone=SF):
    start, end = datetime.fromtimestamp(p.start, zone), datetime.fromtimestamp(p.end, zone)
    at = 'Now' if p.start == now else gw._clock(p.start,zone)
    if start.utcoffset() != end.utcoffset():
        return f'{start:%a} {at} {start:%Z}–{gw._clock(p.end,zone)} {end:%Z}'
    return f'{start:%a}  {at}–{gw._clock(p.end,zone)}'


def _value(v, unit=''):
    return '—' if v is None else f'{round(v)}{unit}'


def _line(d, y, text, size=16, weight=600, x=14, width=372):
    while size > 13 and font(size, weight).getlength(text) > width:
        size -= 1
    label(d, (x, y), _fit(text, width, size, weight), size, weight, 'lm')


def _tag(d, x, y, width, text):
    d.rounded_rectangle((x, y-10, x+width, y+10), 5, fill=255)
    d.text((x+width//2, y), text, 0, font(14, 670), anchor='mm')


def _unavailable(d, what):
    label(d, (200, 94), what + ' unavailable', 20, 650, 'mm')
    label(d, (200, 122), 'Check again after the next refresh', 15, 560, 'mm')


def _sun(d, data, when):
    events = lights(data, when)
    if not events:
        return _unavailable(d, 'Sun forecast')
    rated = [e for e in events if e.score is not None]
    best = max((e for e in rated if not e.caution and e.score >= 40),
               key=lambda e: e.score, default=None)
    if best is None:
        best = max(rated, key=lambda e: e.score, default=None)
    for i, e in enumerate(events):
        x = 60 + 93*i
        title = f'{datetime.fromtimestamp(e.event,when.tzinfo):%a} {e.name.lower()}'
        if e is best:
            _tag(d, x-45, 50, 90, title)
        else:
            label(d, (x, 50), title, 14, 600, 'mm')
        label(d, (x, 73), gw._clock(e.event,when.tzinfo), 18, 660, 'mm')
        label(d, (x+39, 94), _value(e.score), 15, 650, 'rm')
        if e.score is not None:
            d.rounded_rectangle((x-41, 90, x+7, 98), 3, outline=255)
            if e.score:
                d.rounded_rectangle((x-41, 90, x-41+round(.48*e.score), 98), 3, fill=255)
    d.line((14, 108, 386, 108), 255)
    if not best:
        _line(d, 130, 'Color forecast unavailable', 19)
        return _line(d, 158, 'Missing local cloud or visibility data')
    s = best.sky
    wind = s.weather.wind
    caution = best.caution or ('Muted color' if best.score < 40 else '')
    _tag(d, 14, 126, 98, 'Best photo' if not caution else 'Poor odds')
    detail = caution or _interval(best, when.timestamp(),when.tzinfo)
    _line(d, 126, detail, 19, 660, 124, 262)
    _line(d, 150, f'Clouds   {s.low:.0f}% low   ·   {s.mid:.0f}% mid   ·   {s.high:.0f}% high')
    _line(d, 172, f'Visibility {s.visibility/1609:.0f} mi   ·   Wind {_value(wind, " mph")}   ·   AQI {_value(s.weather.aqi)}', 15)


def _category(aqi):
    if aqi is None:
        return ''
    for threshold, name in ((50, 'Good'), (100, 'Moderate'), (150, 'Sensitive risk'),
                            (200, 'Unhealthy'), (300, 'Very unhealthy')):
        if aqi <= threshold:
            return name
    return 'Hazardous'


def _spark(d, y, series):
    vals = [v for v in series if v is not None]
    if not vals:
        return
    low, high = min(vals), max(vals)
    prev = None
    for i, v in enumerate(series):
        if v is None:
            prev = None
            continue
        # Independent scale per pollutant. Gaps are breaks, not interpolations.
        point = 290 + i*4, y - round(6*(2*v-low-high)/max(2, high-low))
        d.line((prev or point, point), 255, 2)
        d.point(point, 255)
        prev = point


def _air(d, data, when):
    now = when.timestamp()
    by_time = {a.start: a for a in data.air} if data else {}
    start = gw.hour_key(by_time,now)
    rows = [by_time.get(start + i*HOUR) for i in range(25)]
    if not any(rows):
        return _unavailable(d, 'Air forecast')
    label(d, (14, 47), 'Forecast', 14, 600, 'lm')
    times = ((126, 0), (170, 6), (214, 12), (258, 24))
    for x, i in times:
        label(d, (x, 47), f'+{i}h' if i else 'Now', 14, 600, 'mm')
    label(d, (338, 47), '24h trend', 14, 600, 'mm')
    for j, (name, key) in enumerate((('US AQI', 'aqi'), ('PM2.5', 'pm25'), ('PM10', 'pm10'), ('Ozone', 'ozone'))):
        y = 67 + 19*j
        values = [getattr(a, key, None) for a in rows]
        label(d, (14, y), name, 15, 660, 'lm')
        if j:
            label(d, (68, y), 'µg/m³', 11, 560, 'lm')
        for x, i in times:
            v = values[i]
            value = f'{v:.1f}' if v is not None and v < 10 and j else _value(v)
            label(d, (x, y), value, 15 if len(value) < 5 else 13, 670 if not i else 560, 'mm')
        _spark(d, y, values)
    d.line((14, 136, 386, 136), 255)
    for y, title, activity in ((151, 'Ventilate', gw.AIR), (173, 'Exercise', gw.WALK)):
        label(d, (14, y), title, 16, 660, 'lm')
        pick = _air_pick(data, now, activity)
        if pick:
            aqi, p = pick
            value = _interval(p, now,when.tzinfo) + f'  ·  AQI {aqi:.0f}'
        elif not data.window or not any(a and a.aqi is not None for a in rows):
            value = 'Need weather and AQI'
        elif not any(a and a.aqi is not None and a.aqi <= 50 for a in rows):
            value = 'No AQI ≤50 in next 24h'
        else:
            value = 'No weather + AQI match in 24h'
        _line(d, y, value, 16, 600, 103, 283)


def _milky(v):
    if v.core.alt < 0:
        return 'below horizon'
    if v.core.alt < 10:
        return 'low on horizon'
    if v.score < 65 or v.bodies.sun.alt > -18 or (v.bodies.moon_up and v.bodies.lit > .25):
        return 'poor contrast'
    direction = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')[int((v.core.az+22.5)//45) % 8]
    return f'{v.core.alt:.0f}° {direction} · seek dark skies'


def _stars(d, data, when):
    now = when.timestamp()
    ranked = viewing(data, when)
    peak = celestial.meteor_calendar(when.date(),when.tzinfo)[0]
    _line(d, 143, f'Meteor peak   {peak.name}  ~ {peak.peak:%b %-d}', 15)
    if not ranked:
        label(d, (200, 75), 'Night forecast unavailable', 19, 650, 'mm')
        return label(d, (200, 102), 'Need local cloud and visibility data', 15, 560, 'mm')
    best = ranked[0]
    s, bodies = best.sky, best.bodies
    _tag(d, 14, 53, 75, f'{best.score}/100')
    detail = ('Best  ' if best.score >= 45 else 'Poor  ·  ') + _interval(best, now,when.tzinfo)
    _line(d, 53, detail, 19, 660, 101, 285)
    conditions = _obscuration(s) or f'{s.visibility/1609:.0f} mi visibility'
    _line(d, 79, f'{s.weather.cloud:.0f}% cloud   ·   {conditions}   ·   Wind {_value(s.weather.wind, " mph")}')
    altitude = f'{bodies.moon.alt:.0f}° up' if bodies.moon_up else 'below horizon'
    _line(d, 101, f'Moon   {bodies.lit:.0%} lit  ·  {altitude}  ·  AQI {_value(s.weather.aqi)}')
    _line(d, 122, f'Milky Way core   {_milky(best)}')
    # Blank daylight, a short dash for poor forecasts, then taller dark-hour bars.
    label(d, (14, 170), 'Now', 13, 600, 'lm')
    label(d, (386, 170), '+24h', 13, 600, 'rm')
    for i in range(25):
        x = 57+12*i
        d.line((x, 177, x, 178 if i % 6 else 181), 255)
    for v in ranked:
        x = 57 + round(12*(v.start-now)/HOUR)
        top = 173 - round(v.score*.15)
        d.rectangle((x, top, x+8, 174), fill=255 if v is best else 0, outline=255)


def render(data, when, location, page):
    """Independent monochrome frame. Rows 185 onward are reserved for the host."""
    if isinstance(page, str):
        page = PAGES.index(page)
    layer = Image.new('L', SIZE)
    d = ImageDraw.Draw(layer)
    title = ('Color forecast /100', 'Air quality', 'Stargazing')[page]
    if page == AIR:
        for x, y, end in ((16, 14, 34), (13, 19, 37), (18, 24, 32)):
            d.line((x, y, end, y), 255, 2)
        if data:
            aqi = next((a.aqi for a in data.air if a.start <= when.timestamp() < a.start+HOUR), None)
            if category := _category(aqi):
                title += '  ·  ' + category
    else:
        layer.paste(ImageOps.invert(icon('sun' if page == SUN else 'moon')), (10, 3))
    name = _fit(location, 155, 15, 610)
    label(d, (386, 18), name, 15, 610, 'rm')
    _line(d, 18, title, 21, 660, 44, 330-round(font(15, 610).getlength(name)))
    d.line((14, 34, 386, 34), 255)
    (_sun, _air, _stars)[page](d, data, when)
    return _finish(layer)


