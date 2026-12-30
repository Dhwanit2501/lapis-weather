"""Nearby METAR evidence, moving marine layers, and a landscape comparison."""
from dataclasses import dataclass, replace
from datetime import datetime
from fractions import Fraction
from functools import lru_cache
import json
from math import isfinite, sin, tau
from random import Random
import subprocess
from urllib.parse import urlencode

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from california import SF, LOCATIONS, conditions
from wallpaper import SIZE, icon, label
import units


@dataclass(frozen=True)
class Observation:
    observed: datetime
    visibility: float | None  # metres, not METAR statute miles
    ceiling: float | None     # lowest broken/overcast layer, feet AGL
    phenomena: str = ''


# Observation sites are proxies, not the locations of the illustrated landmarks.
# Half Moon Bay is on the ocean side of the peninsula; the Oakland and SFO
# airports sample the more sheltered bay. Keep inland reports out of the coast.
_OCEAN = (0, 2, 3, 4, 5, 9, 12, 13, 14, 17, 19)
_NEARBY = {
    4: ('KDVO',), 5: ('KDVO', 'KSFO'),
    10: ('KTVL',), 11: (), 12: ('KMRY',), 17: ('KMRY',),
    18: ('KAPC',), 19: ('KWVI', 'KMRY'),
}
_COAST = ('KHAF', 'KSFO')
_CITY = ('KSFO', 'KOAK')
_AIRPORTS = sorted(set(_COAST + _CITY).union(*_NEARBY.values()))


def _visibility(raw):
    # Aviation Weather Center returns both numbers and strings such as "10+".
    try:
        token = str(raw).strip().removesuffix('SM').strip('PM+')
        if not token or len(token) > 12 or any(c not in '0123456789 ./' for c in token):
            return None
        miles = sum(Fraction(s) for s in token.split())
        if 0 <= miles <= 100:
            return float(miles) * 1609.344
    except (ValueError, ZeroDivisionError, OverflowError):
        pass
    return None


def parse_metar(rows, when):
    """Keep only each station's latest fresh observation (not issuance time)."""
    if not isinstance(rows, list):
        raise ValueError('Expected METAR observations')
    reports = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        key, stamp = row.get('icaoId'), row.get('obsTime')
        if key not in _AIRPORTS or not isinstance(stamp, (int, float)):
            continue
        if not 0 <= when.timestamp() - stamp < 5400:
            continue
        if key in reports and reports[key].observed.timestamp() >= stamp:
            continue
        layers = row.get('clouds') if isinstance(row.get('clouds'), list) else []
        bases = [c.get('base') for c in layers if isinstance(c, dict)
                 and c.get('cover') in ('BKN', 'OVC', 'VV')]
        bases.append(row.get('vertVis'))
        ceiling = min((v for v in bases if type(v) in (int, float) and 0 <= v < 60000),
                      default=None)
        reports[key] = Observation(datetime.fromtimestamp(stamp, SF),
                                   _visibility(row.get('visib')), ceiling,
                                   str(row.get('wxString') or ''))
    return reports


def _nws_report(code,when):
    """Back up an Aviation Weather outage with NWS airport observations."""
    from outlook import _request
    data=_request(f'https://api.weather.gov/stations/{code}/observations/latest')
    p=data.get('properties') if isinstance(data,dict) else None
    if not isinstance(p,dict) or p.get('stationId')!=code:
        return None
    try:
        at=datetime.fromisoformat(p.get('timestamp'))
        if not at.tzinfo or not 0<=when.timestamp()-at.timestamp()<5400:
            return None
    except (ValueError,TypeError,OSError,OverflowError):
        return None
    def meters(item):
        if (isinstance(item,dict) and item.get('unitCode')=='wmoUnit:m'
                and item.get('qualityControl') not in ('X','Q','Z')):
            v=item.get('value')
            if type(v) in (int,float) and 0<=v<100000:
                return v
        return None
    visibility=meters(p.get('visibility'))
    clouds=p.get('cloudLayers') or ()
    bases=[meters(c.get('base')) for c in clouds if isinstance(c,dict)
           and c.get('amount') in ('BKN','OVC','VV')]
    ceiling=min((v/.3048 for v in bases if v is not None and v<18000),default=None)
    phenomena=' '.join(str(v.get('rawString') or '') for v in p.get('presentWeather') or ()
                       if isinstance(v,dict))
    return Observation(at.astimezone(SF),visibility,ceiling,phenomena)


def fetch_metar():
    """Prefer one batch. If unavailable, try a bounded, staggered NWS fallback."""
    try:
        reports=_batch()
        if reports:
            return reports
    except (OSError,subprocess.SubprocessError,ValueError):
        pass
    from concurrent.futures import ThreadPoolExecutor
    import logging
    when=datetime.now(SF)
    with ThreadPoolExecutor(max_workers=3) as pool:
        observations=pool.map(lambda code:_nws_report(code,when),_AIRPORTS)
    result={k:v for k,v in zip(_AIRPORTS,observations) if v is not None}
    if not result:
        raise ValueError('Airport observations unavailable')
    logging.getLogger(__name__).info('Using NWS airport fallback: %d stations',len(result))
    return result


def _batch():
    url = 'https://aviationweather.gov/api/data/metar?' + urlencode({
        'ids': ','.join(_AIRPORTS), 'format': 'json'})
    reply = subprocess.run(['curl', '-q', '-fsSL', '--connect-timeout', '4', '--max-time', '10',
                            '--retry', '1', '--retry-max-time', '10', '--max-filesize', '200000',
                            '-A', 'BayAreaWeather/1.0', url],
                           capture_output=True, timeout=12, check=True)
    return parse_metar(json.loads(reply.stdout), datetime.now(SF))


def _unit(x):
    return min(1., max(0., x))


def _obscured(visibility):
    if visibility is None or not isfinite(visibility) or visibility < 0:
        return 0.
    return _unit(1 - visibility / 8000)


def _score(report):
    wx = report.phenomena
    if 'FG' in wx:
        return 1.
    if any(reason in wx for reason in ('FU', 'HZ', 'DU', 'SN', 'RA', 'TS')):
        return 0.  # smoke, haze and precipitation are not marine fog
    low = 0 if report.ceiling is None else _unit(1 - report.ceiling / 1800)
    mist = max(.52 if 'BR' in wx else 0, _obscured(report.visibility))
    return _unit(max(mist, .74 * low) + .24 * min(mist, low))


def enrich(weather, index, reports, when):
    """Estimate visual fog density without changing the official weather reading."""
    if weather is None or not 0 <= when.timestamp() - weather.fetched.timestamp() < 5400:
        return None
    ocean = index in _OCEAN
    airports = _NEARBY.get(index, _COAST if ocean else _CITY)
    observed = 0.
    for rank, airport in enumerate(airports):
        report = (reports or {}).get(airport)
        if report:
            age = when.timestamp() - report.observed.timestamp()
            if 0 <= age < 5400:
                observed = max(observed, _score(report) * (1 - .42*rank) * _unit((5400-age)/1800))
    # A moist low deck can form a visible bank with good surface visibility.
    # Onshore flow reinforces it at the Pacific edge, less so on the bay side.
    deck = _unit(((weather.low_cloud or 0) - 55)/45) * _unit(((weather.humidity or 0) - 78)/20)
    marine = .37 + .22 * _unit((weather.wind or 0)/20) if ocean else .19
    strength = max(_obscured(weather.visibility), deck * marine,
                   observed * (1 if ocean else .76))
    if weather.code in (45, 48):
        strength = max(strength, .88)
    elif weather.code >= 51 or (weather.rain or 0) > 0:
        strength = 0.  # let precipitation drive visibility on wet frames
    elif (weather.aqi or 0) > 100 and not observed:
        strength = deck * marine
    strength = round(strength, 2)
    return replace(weather, fog=strength) if weather.fog != strength else weather


@lru_cache(maxsize=3)
def _bank(layer):
    # Paint soft, overlapping billows on one periodic strip, with overscan
    # for blur on both sides of the seam. The drift is a crop, not new noise.
    rng = Random(952 + layer)
    w, h, pad = 768, 84, 110
    matte = Image.new('L', (w + 2*pad, h))
    draw = ImageDraw.Draw(matte)
    for i in range(125):
        x = rng.randrange(w)
        angle = x*tau/w
        y = 43 + 10*sin(3*angle + layer) + 5*sin(7*angle) + rng.uniform(-6, 6)
        r = rng.randint(12, 22) if i < 32 else rng.randint(4, 13)
        rx = rng.uniform(1.6, 3.8)*r
        ink = rng.randint(145, 250)
        for center in (pad+x-w, pad+x, pad+x+w):
            draw.ellipse((center-rx, y-r, center+rx, y+r), fill=ink)
    matte = matte.filter(ImageFilter.GaussianBlur(2.5))
    tile = Image.new('L', (w+400, h))
    tile.paste(matte.crop((pad, 0, pad+w, h)))
    tile.paste(matte.crop((pad, 0, pad+400, h)), (w, 0))
    return tile


@lru_cache(maxsize=8)
def _opacity(strength):
    return [round(p*strength) for p in range(256)]


def rolling_fog(im, index, t, night, weather):
    """Draw in place on the sky/sea, before pasting the opaque landmark."""
    strength = getattr(weather, 'fog', 0.)
    if not strength:
        return
    east = weather.wind or 0
    drift = (1 if east >= 0 else -1) * (1 + min(abs(east), 40)/16)
    # The upper bank rises as the layer thickens. Leave the mountain tops,
    # high rooftops and hilltop viewpoints room above the inversion.
    base = 95 if index in (2, 7, 8, 9, 10, 11, 15) else 121
    colors = (118, 168, 87) if night else (91, 249, 132)
    for i, tone in enumerate(colors):
        tile = _bank(i)
        x = round(index*91 - drift*t*(2.1 + 1.7*i)) % (tile.width-400)
        y = round(base - 42 - (2-i)*(7+13*strength) + 3*sin(i+t*.23))
        mask = tile.crop((x, 0, x+400, tile.height)).point(_opacity(strength))
        im.paste(tone, (0, y), mask)


def crossing(im,index,t,night,weather):
    """A thinner near bank crosses silhouettes; spare the tops of high hills."""
    amount=getattr(weather,'fog',0.)
    if amount<.12 or index not in (0,2,3,4,6,9,12,14,16,17,19):
        return
    offset=round(index*79-t*(2.6+max(-10,min(30,weather.wind or 0))*.13))%768
    y=73 if index in (2,9) else round(77-30*amount+3*sin(t*.36))
    strip=_bank(1).crop((offset,0,offset+400,84))
    im.paste(135 if night else 217,(0,y),strip.point(_opacity(round(.78*amount,2))))


# Adjacent strips for San Francisco and outlying landscapes; the common scale
# allows a quick comparison even when most locations show the same conditions.
_COLUMNS = ((20, 13, 14, 16, 7, 8, 15, 6, 1, 2),
            (9, 3, 4, 5, 18, 19, 17, 12, 10, 11))


def panel(data, when):
    """Compare current temperatures and conditions; keep the footer free."""
    im = Image.new('L', SIZE)
    d = ImageDraw.Draw(im)
    label(d, (16, 20), 'Microclimates', 22, 670, 'lm')
    valid = {k: w for k, w in (data or {}).items() if w and k in LOCATIONS and k != 0
             and 0 <= when.timestamp() - w.fetched.timestamp() < 5400}
    d.line((16, 35, 383, 35), 255)
    d.line((16, 181, 383, 181), 255)
    if not valid:
        label(d, (200, 109), 'Local forecasts unavailable', 19, 580, 'mm')
        return im
    temps = [w.temperature for w in valid.values()]
    low, high = min(temps), max(temps)
    label(d, (384, 21), f'{units.degrees(low)} – {units.degrees(high)} {units.symbol()}', 16, 610, 'rm')
    for col, stations in enumerate(_COLUMNS):
        x = 16 + 192*col
        for row, station in enumerate(stations):
            y = 45 + row*14
            label(d, (x, y), LOCATIONS[station][1], 13, 560, 'lm')
            w = valid.get(station)
            if not w:
                label(d, (x+136, y), '—', 13, 650, 'rm')
                continue
            kind = conditions(w.code, w.is_day)[1]
            glyph = ImageOps.invert(icon(kind)).resize((15, 15), Image.Resampling.LANCZOS)
            im.paste(glyph, (x+86, y-7))
            label(d, (x+136, y), units.degrees(w.temperature), 13, 690, 'rm')
            extent = 3 + round(30*(w.temperature-low)/max(1, high-low))
            d.rectangle((x+143, y-2, x+143+extent, y+1), fill=255)
    return im
