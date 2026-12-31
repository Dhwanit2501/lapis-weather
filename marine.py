"""Observed coastal conditions. Only fetch() performs I/O; draw before land/ink.

Use a reporting gauge, NOT a subordinate prediction site, for both members
of a measured/predicted pair. Offshore buoy conditions aren't surf forecasts.
All sample times are UTC epoch seconds. Times on the panel are Pacific.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import logging
from math import cos, radians, sin
import subprocess
from urllib.parse import urlencode

from PIL import Image, ImageDraw

import coastal_data as coast
from california import LOCATIONS, landscape_station
from wallpaper import SIZE, label
import units


# Pacifica and Bay Bridge have prediction sites but no active tide gauge there.
_NAMES = {9414290: 'SF', 9415020: 'Point Reyes', 9413450: 'Monterey'}
_GAUGE = {0: 9414290, 3: 9414290, 4: 9415020, 6: 9414290, 12: 9413450,
          14: 9414290, 16: 9414290, 17: 9413450, 19: 9413450}
# NDBC San Francisco Bar (mouth only), San Francisco, Bodega Bay, Monterey.
# The Bar buoy has no anemometer. Use the SF tide station wind there.
_BUOY = {0: 46237, 3: 46026, 4: 46013, 12: 46042, 17: 46042, 19: 46042}
SCENES = frozenset(_GAUGE)
_GAUGE_AGE = 30 * 60
_BUOY_AGE = 90 * 60


@dataclass(frozen=True)
class Level:
    stamp: float
    feet: float
    quality: str


@dataclass(frozen=True)
class Wind:
    stamp: float
    knots: float
    direction: float | None  # degrees FROM true north, clockwise


@dataclass(frozen=True)
class Wave:
    stamp: float
    feet: float             # significant height, not individual breakers
    period: float | None    # dominant period in seconds
    direction: float | None


@dataclass(frozen=True)
class Temperature:
    stamp: float
    fahrenheit: float


@dataclass(frozen=True)
class Marine:
    index: int
    fetched: datetime
    station: int
    buoy: int | None
    predictions: dict      # epoch -> feet above MLLW
    extremes: tuple         # (epoch, H/L, feet)
    levels: tuple           # quality-screened history, oldest first
    wind: Wind | None
    wave: Wave | None
    water: Temperature | None

    def observed(self, when):
        latest = self.levels[-1] if self.levels else None
        return _fresh(latest, when.timestamp(), _GAUGE_AGE)

    def wind_at(self, when):
        limit = _BUOY_AGE if self.buoy and self.index != 0 else _GAUGE_AGE
        return _fresh(self.wind, when.timestamp(), limit)

    def next_turn(self, kind, when):
        stamp = when.timestamp()
        return next(((t, v) for t, k, v in self.extremes
                     if k == kind and stamp < t <= stamp + 86400), None)


def _fresh(sample, now, limit):
    return sample if sample and 0 <= now - sample.stamp < limit else None


def _number(value, lo, hi):
    try:
        n = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    if not isinstance(value, bool) and lo <= n <= hi:
        return n


def _noaa(station, product, now, day):
    params = dict(station=station, product=product, time_zone='gmt', units='english',
                  format='json', application='BayAreaWeather')
    if product != 'wind':
        params['datum'] = 'MLLW'
    if product == 'predictions':
        params.update(interval='hilo', begin_date=day.strftime('%Y%m%d'),
                      end_date=(day + timedelta(days=2)).strftime('%Y%m%d'))
    else:
        params['range'] = 6 if product == 'water_level' else 1
    response = json.loads(coast._get(coast._NOAA + '?' + urlencode(params)))
    if product != 'predictions' or 'metadata' in response:
        if str(response['metadata']['id']) != str(station):
            raise ValueError('Wrong observation station')
    rows = response['predictions' if product == 'predictions' else 'data']
    records = {}
    for row in rows:
        try:
            t = datetime.strptime(row['t'], '%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc).timestamp()
        except (KeyError, TypeError, ValueError):
            continue
        if product == 'predictions':
            v = _number(row.get('v'), -9, 19)
            if v is not None and row.get('type') in ('H', 'L'):
                records[t] = (t, row['type'], v)
        elif t <= now and product == 'wind':
            speed = _number(row.get('s'), 0, 150)
            if row.get('f') == '0,0' and speed is not None:
                records[t] = Wind(t, speed, _number(row.get('d'), 0, 360))
        elif t <= now:
            v = _number(row.get('v'), -9, 19)
            q, flags = row.get('q'), row.get('f')
            # For preliminary data O is a count of excluded 1-second samples,
            # not a failure. For verified data the first flag means inferred.
            if q == 'p' and isinstance(flags, str):
                count, _, flags = flags.partition(',')
                clean = count.isdigit() and flags == '0,0,0'
            else:
                clean = q == 'v' and flags == '0,0,0,0'
            if clean and v is not None and not t % coast._STEP:
                records[t] = Level(t, v, q)
    if not records:
        raise ValueError('No usable ' + product)
    if product == 'wind':
        return records[max(records)]
    return tuple(records[t] for t in sorted(records))


def _buoy_bytes(station):
    # The 5-day files lag realtime2. Its newest rows come first; avoid
    # transferring 45 days of data on each refresh. Discard the partial line.
    url = f'https://www.ndbc.noaa.gov/data/realtime2/{station}.txt'
    result = subprocess.run(
        ['curl', '-q', '-fsSL', '--proto', '=https', '--max-redirs', '3',
         '--connect-timeout', '3', '--max-time', '8', '--max-filesize', '1000000',
         '--range', '0-8191', url], check=True, capture_output=True, timeout=10)
    return result.stdout.rpartition(b'\n')[0]


def _ndbc(station, now):
    rows = _buoy_bytes(station).decode('ascii').splitlines()
    # Wind is more frequent than wave measurements. Never splice a direction
    # or period from a different row onto a more recent wave height.
    fields = rows[0].split()
    units = dict(zip(fields, rows[1].split()))
    expected = {'WDIR': 'degT', 'WSPD': 'm/s', 'WVHT': 'm', 'DPD': 'sec', 'MWD': 'degT', 'WTMP': 'degC'}
    if fields[:5] != ['#YY', 'MM', 'DD', 'hh', 'mm'] or any(
            key in fields and units.get(key) != value for key, value in expected.items()):
        raise ValueError('Unknown buoy format')
    wind = wave = water = None
    for line in rows[2:]:
        cols = line.split()
        if len(cols) != len(fields):
            continue
        try:
            stamp = datetime(*map(int, cols[:5]), tzinfo=timezone.utc).timestamp()
        except (TypeError, ValueError, OverflowError):
            continue
        if not 0 <= now - stamp < _BUOY_AGE:
            continue
        row = dict(zip(fields, cols))
        speed = _number(row.get('WSPD'), 0, 75)
        if speed is not None and (wind is None or stamp > wind.stamp):
            wind = Wind(stamp, speed * 3600 / 1852, _number(row.get('WDIR'), 0, 360))
        height = _number(row.get('WVHT'), 0, 30)
        if height is not None and (wave is None or stamp > wave.stamp):
            wave = Wave(stamp, height / .3048, _number(row.get('DPD'), 1, 35),
                        _number(row.get('MWD'), 0, 360))
        celsius = _number(row.get('WTMP'), -2, 35)
        if celsius is not None and (water is None or stamp > water.stamp):
            water = Temperature(stamp, 32 + 1.8 * celsius)
    if not (wind or wave or water):
        raise ValueError('No recent buoy reports')
    return wind, wave, water


# Bounded by the fixed set of products and stations. Failed requests back off
# without renewing the measurement timestamps of the previous good result.
_cache = {}


def _cached(product, station, now, day):
    key = product, station
    start, end, result = _cache.get(key, (0, 0, None))
    if start <= now < end:
        return result
    try:
        if product == 'curve':
            # Share the wallpaper's daily NOAA six-minute prediction cache.
            result = coast._daily(station, day, coast._tides)
            if coast._cache.get(station, (None,))[0] != day:
                _cache[key] = now, now + 120, result
                return result  # a stale curve should not suppress today's refresh
        elif product == 'buoy':
            result = _ndbc(station, now)
        else:
            result = _noaa(station, product, now, day)
        if product in ('curve', 'predictions') and result:
            end = datetime.combine(day + timedelta(days=1), datetime.min.time(), coast._SF).timestamp()
        else:
            end = now + (600 if product == 'buoy' else 300)
    except Exception as exc:
        logging.getLogger(__name__).warning('Marine %s %s: %s', station, product, exc)
        end = now + 120
    _cache[key] = now, end, result
    return result


def fetch(index, when):
    """Synchronous worker entry point. Noncoastal scenes require no network."""
    if index not in SCENES:
        return None
    gauge = _GAUGE[index]
    buoy = _BUOY.get(index)
    now = when.timestamp()
    day = when.astimezone(coast._SF).date()
    # Bound worst-case latency to one curl timeout, not five sequential ones.
    sources = {'curve': gauge, 'predictions': gauge, 'water_level': gauge}
    if buoy:
        sources['buoy'] = buoy
    if not buoy or index == 0:
        sources['wind'] = gauge
    with ThreadPoolExecutor(max_workers=len(sources)) as pool:
        jobs = {p: pool.submit(_cached, p, s, now, day) for p, s in sources.items()}
    values = {p: job.result() for p, job in jobs.items()}
    wind, wave, water = values.get('buoy') or (None, None, None)
    return Marine(index, when, gauge, buoy, values['curve'] or {}, values['predictions'] or (),
                  values['water_level'] or (), values.get('wind', wind), wave, water)


def tide(index, when, data):
    """Observed, normalized exactly like Coast.tide(); None requests fallback."""
    if data is None or index != data.index or _GAUGE.get(index) != data.station:
        return None
    sample = data.observed(when)
    if sample is None:
        return None
    mean, high = coast._DATUMS[data.station]
    level = (sample.feet - mean) / (high - mean if sample.feet > mean else mean)
    return max(-1., min(1., level))


def draw(im, index, t, data, top=None, when=None):
    """Draw in-place after sea(), returning False to use ordinary weather waves.

    Pass top and when from living_bay.draw for exact waterline and expiry.
    """
    if data is None or index != data.index or index not in SCENES:
        return False
    if when is None:
        when = datetime.now(timezone.utc)
    now = when.timestamp()
    wind = data.wind_at(when)
    wave = _fresh(data.wave, now, _BUOY_AGE) if index in _BUOY else None
    if not wave and (not wind or (wind.direction is None and wind.knots > 5)):
        return False
    if top is None:
        from living_bay import SEA
        top = SEA[index] - round((tide(index, when, data) or 0) * 4)
    d = ImageDraw.Draw(im)
    if wave and wave.feet > 0:
        # A few long, broken crests separate swell from short wind chop.
        height = min(1., wave.feet / 14)
        phase = t * 6.283 / (wave.period or 10)
        east = -sin(radians(wave.direction)) if wave.direction is not None else 0
        for k in range(7+round(10*height)):
            depth = ((k * .383 + phase / 15) % 1)
            y = top + 5 + round(depth * (im.height - top - 4))
            x = round((k * 163 + east * phase * 19) % 494) - 47
            w = round((10 + height * 19) * (.55 + depth))
            a = round(1 + height * depth * 5)
            d.line((x-w,y, x-w//3,y-a, x+w//2,y-a+1, x+w,y), 15, 2)
            d.line((x-w//2,y-a, x,y-a-1, x+w//3,y-a), 255)
    if wind and wind.direction is not None:
        # Compass bearings are FROM: a westerly moves right, a northerly
        # toward the foreground. Keep this pass cheap on the 40 Hz display.
        east, south = -sin(radians(wind.direction)), cos(radians(wind.direction))
        rough = min(1., max(0., (wind.knots - 5) / 23))
        if index == 16:
            rough *= .55
        for k in range(round(54 * rough)):
            travel = t * (9 + k % 9) * (.65 + rough)
            depth = ((k * 47 + travel * south * .24) % 97) / 97
            y = top + 6 + round(depth * (im.height - top - 6))
            x = round((k * 139 + travel * east) % 440) - 20
            lift = .65 + .35 * sin(k * 2.27 + t * 2)
            w = round((4 + k % 6 + depth * 8) * lift)
            a = round(1 + rough * lift * (1 + depth * 4))
            tip = x + round(east * w * .44)
            d.line((x-w, y, tip, y-a, x+w, y), 10, 2)
            d.line((x-w//2, y-a//2-1, tip, y-a-1, x+w//2, y-a//2-1), 255)
    return True


# Fixed rock ledges and foundations in painting space, after the land mask.
# Raise the water against the structure rather than shifting the entire pier.
_EDGES={0:((82,157,12),(249,177,20)),6:((62,160,8),(143,163,11),(232,181,18)),
        16:((22,155,4),(78,155,4),(391,155,4))}
_REEFS={3:((46,154,11),(90,154,15),(179,171,14),(286,175,17)),
        4:((48,159,15),(86,174,12)),12:((146,169,17),(234,151,9),(255,174,13)),
        14:((63,148,23),(122,150,22),(180,151,26),(317,146,17)),
        17:((249,173,15),(291,171,21),(349,162,14))}


def shoreline(im,index,t,level,night):
    if index not in _EDGES and index not in _REEFS:
        return
    d=ImageDraw.Draw(im)
    for x,y,w in _EDGES.get(index,()):
        surface=y-round(3*level)
        if surface>y:
            d.rectangle((x-w,y,x+w,surface),14)
            d.line((x-w+1,y,x-w+1,surface),173)
        elif surface<y:
            d.rectangle((x-w,surface,x+w,y),60 if night else 179)
        for j in range(3):
            a=x-w-3+round(4*sin(t*1.7+x+j))
            d.line((a,surface+j*2,a+w+3+j*2,surface+j*2),242 if j!=1 else 32)
    for x,y,w in _REEFS.get(index,()):
        # Only expose new rock on the falling half; avoid a moving cliff face.
        h=max(0,round(-5*level))
        if h:
            d.polygon(((x-w,y-1),(x+w,y-1),(x+w-5,y+h),(x-2,y+h-1),(x-w+3,y+h)),19)
            d.line((x-w+1,y,x-w//2,y+h-1,x,y),159)
        crest=y+h-max(0,round(2*level))
        a=x+round(3*sin(t*1.9+x))
        d.line((a-w,crest+1,a,crest,a+w//2,crest+1),248)


def _clock(epoch):
    return datetime.fromtimestamp(epoch, coast._SF).strftime('%H:%M')


def _bearing(degrees):
    if degrees is None:
        return ''
    compass = ('N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE',
               'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW')
    return ' ' + compass[int((degrees + 11.25) / 22.5) % 16]


def _curve(d, data, now):
    # 240 pixels for 18 hours. White solid = observed; dashed = predicted.
    start, end = now - 21600, now + 43200
    predictions = sorted((t, v) for t, v in data.predictions.items() if start <= t <= end)
    levels = [(r.stamp, r.feet) for r in data.levels if start <= r.stamp <= now]
    values = [v for _, v in predictions + levels]
    if not values:
        label(d, (132, 88), 'Tide data unavailable', 14, 610, 'mm')
        return
    low = min(values)
    span = max(.5, max(values) - low)
    for x, caption in ((16, '−6 h'), (96, 'Now'), (176, '+6 h'), (256, '+12 h')):
        for y in range(67, 109, 3 if x == 96 else 6):
            d.point((x, y), 255)
        label(d, (x, 118), caption, 11, 620, 'lm' if x == 16 else 'rm' if x == 256 else 'mm')
    for samples, width in ((predictions, 1), (levels, 2)):
        prev = None
        for t, v in samples:
            x = 16 + round((t - start) / 270)
            y = 106 - round((v - low) * 37 / span)
            if prev and t - prev[0] == coast._STEP and (width == 2 or t // 360 % 4 < 2):
                d.line((prev[1], prev[2], x, y), 255, width)
            prev = t, x, y
    if levels:
        d.ellipse((x-3, y-3, x+3, y+3), 255, 0)


def panel(data, when):
    """400x240 luminance, ready for thresholding. Rows 185+ belong to navigation."""
    im = Image.new('L', SIZE)
    d = ImageDraw.Draw(im)
    if data is None:
        label(d, (16, 18), 'Marine', 22, 670, 'lm')
        label(d, (200, 96), 'Marine observations unavailable', 17, 580, 'mm')
        return im
    now = when.timestamp()
    title = LOCATIONS[landscape_station(data.index)][1]
    label(d, (16, 18), title, 21, 670, 'lm')
    name = _NAMES[data.station]
    label(d,(384,19),f'{name}  ·  {data.station}  ·  ft MLLW  ·  PT',12,620,'rm')
    d.line((16, 34, 383, 34), 255)
    obs = data.observed(when)
    if obs:
        quality = 'Obs (P)' if obs.quality == 'p' else 'Obs (V)'
        actual = f'{quality} {_clock(obs.stamp)}   {obs.feet:z.2f} ft'
        # Pair only exact UTC slots at this reporting gauge. Never subtract
        # today's current prediction, or a subordinate station's prediction.
        pred = data.predictions.get(obs.stamp)
        comparison = ('No matching prediction' if pred is None else
                      f'Pred {pred:z.2f}   Δ {obs.feet-pred:+z.2f} ft')
    else:
        actual = 'Gauge stale' if data.levels else 'No observation'
        slot = now // coast._STEP * coast._STEP
        pred = data.predictions.get(slot)
        comparison = 'No prediction' if pred is None else f'Pred {_clock(slot)}   {pred:z.2f} ft'
    d.ellipse((16, 46, 22, 52), 255 if obs else 0, 255)
    label(d, (28, 49), actual, 14, 650, 'lm')
    left = label(d, (384, 49), comparison, 14, 610, 'rm')[0]
    if pred is not None:
        for dx in (10, 16, 22):
            d.line((left-dx, 49, left-dx+3, 49), 255)
    _curve(d, data, now)
    # Keep the next-turn countdown legible without dropping either height.
    turns=[(turn[0],k) for k in ('H','L') if (turn:=data.next_turn(k,when))]
    caption='Next  ·  ft MLLW'
    if turns:
        at,k=min(turns)
        hours,minutes=divmod(max(1,int((at-now+59)//60)),60)
        caption=f'{"High" if k=="H" else "Low"} in {hours}h {minutes:02}m'
    label(d,(384,70),caption,12,620,'rm')
    for y, kind in ((91, 'H'), (112, 'L')):
        turn = data.next_turn(kind, when)
        label(d, (271, y), kind, 14, 700, 'lm')
        if turn:
            label(d, (288, y), _clock(turn[0]), 14, 600, 'lm')
            if datetime.fromtimestamp(turn[0], coast._SF).date() > when.astimezone(coast._SF).date():
                label(d, (333, y-3), '+1', 10, 620, 'lm')
            label(d, (384, y), f'{turn[1]:z.1f}', 14, 680, 'rm')
        else:
            label(d, (384, y), '—', 14, 580, 'rm')
    d.line((16, 131, 383, 131), 255)
    wind = data.wind_at(when)
    source = 'SF wind' if data.index == 0 else 'Wind'
    if wind:
        text = f'{source}{_bearing(wind.direction)} {wind.knots:.0f} kt   {_clock(wind.stamp)}'
    else:
        text = 'Wind stale' if data.wind else 'Wind unavailable'
    label(d, (16, 146), text, 14, 620, 'lm')
    if not data.buoy:
        label(d, (16, 169), 'Bay station  ·  Offshore waves not shown', 13, 570, 'lm')
        return im
    water = _fresh(data.water, now, _BUOY_AGE)
    if water:
        text = f'Water {units.convert(water.fahrenheit):.1f}°{units.symbol()}   {_clock(water.stamp)}'
    else:
        text = 'Water stale' if data.water else 'Water unavailable'
    label(d, (384, 146), text, 14, 620, 'rm')
    wave = _fresh(data.wave, now, _BUOY_AGE)
    label(d, (16, 169), f'NDBC {data.buoy}', 13, 650, 'lm')
    if wave:
        period = f' / {wave.period:.0f} s' if wave.period is not None else ''
        text = f'Waves {wave.feet:.1f} ft{period}{_bearing(wave.direction)}   {_clock(wave.stamp)}'
    else:
        text = 'Waves stale' if data.wave else 'Waves unavailable'
    label(d, (384, 169), text, 14, 620, 'rm')
    return im
