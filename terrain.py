"""Field notes and relief for the living landscapes. Only fetch() does I/O.

Depths in cm, liquid in mm, temperatures in °C. Open-Meteo hourly data
are model estimates, including snow_depth. SNWD observations are point
measurements, not a valley-wide depth or a water equivalent. USGS readings
are provisional; use the river as a seasonal runoff cue, not a measurement
of Bridalveil Fall. Tahoe gage height is NOT elevation above sea level.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json
import logging
from math import exp, log1p, sin, tau
from pathlib import Path
from random import Random
import subprocess
from tempfile import NamedTemporaryFile
from urllib.parse import urlencode

from PIL import Image, ImageDraw

from california import LOCATIONS, SF, UTC, landscape_station
from wallpaper import SIZE, label


CACHE = Path.home()/'.cache'/'bay-area-weather'/'terrain'
_LOG = logging.getLogger(__name__)
_HOUR = 3600
_HISTORY_HOURS = 28 * 24  # Replayed from a single fixed-site model response.
_PST = timezone(timedelta(hours=-8))  # Both snow archives use standard time.
_GAUGES = {10: ('USGS-10337000', '00065', 'ft', -10, 20),  # Tahoe City
           11: ('USGS-11264500', '00060', 'ft^3/s', 0, 100000)}  # Happy Isles


@dataclass(frozen=True)
class Reading:
    stamp: int
    value: float
    change: float | None = None  # difference from a day earlier if available


@dataclass(frozen=True)
class Terrain:
    index: int
    fetched: datetime
    history: int | None = None  # last modeled hour, not the cache read time
    rain: tuple = ()  # seven 24h bins, oldest first; missing bins are None
    fresh: float = 0.  # snowfall in the last 24h
    depth: float = 0.  # ground cover at the landscape (not the high country)
    wet: float = 0.  # exposed surfaces
    soil: float = 0.  # sustained root moisture; grass greens after a delay
    drip: float = 0.
    frost: float = 0.
    melt: float = 0.
    snow: Reading | None = None  # nearby measured depth
    gauge: Reading | None = None
    litter: float = 0.  # deposited by gusts; visual cue, not a leaf count
    dew: float = 0.
    dry: float = 0.  # straw on hills after sustained dry weather
    shade: float = 0.  # puddles in sheltered hollows
    runoff: float = 0.  # regional cue from rain and snowmelt, not discharge
    rain_complete: tuple = ()  # full coverage of each of the seven rain bins
    snow_complete: bool = True
    depth_known: bool = True


def _unit(v):
    return min(1., max(0., v))


def _number(value, low, high):
    if isinstance(value, bool):
        return None
    try:
        n = float(value)
        if low <= n <= high:
            return n
    except (TypeError, ValueError, OverflowError):
        pass
    return None


def _get(endpoint, **params):
    url = endpoint + '?' + urlencode(params)
    result = subprocess.run(['curl', '-q', '-fsSL', '--proto', '=https',
                             '--connect-timeout', '3', '--max-time', '7',
                             '--max-filesize', '200000', url],
                            capture_output=True, check=True, timeout=9)
    return json.loads(result.stdout)


def _source(index, name, now, ttl, max_age, request, parse):
    """One bounded atomic file per site and source. Never re-date old data."""
    path = CACHE / f'{index}-{name}.json'
    old = None
    try:
        cached = json.loads(path.read_text())
        age = now - cached['at']
        if 0 <= age <= max_age:
            old = parse(cached['body'], cached['at'])
            if age < ttl:
                return old
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError):
        pass
    try:
        body = request()
        result = parse(body, now)
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
            OverflowError, subprocess.SubprocessError) as exc:
        _LOG.warning('Landscape %s %s: %s', index, name, exc)
        return old
    try:
        CACHE.mkdir(exist_ok=True, parents=True)
        with NamedTemporaryFile('w', dir=CACHE, delete=False) as f:
            tmp = Path(f.name)
            try:
                json.dump(dict(at=now, body=body), f, separators=(',', ':'))
                f.flush()
                tmp.replace(path)
            finally:
                tmp.unlink(missing_ok=True)
    except OSError as exc:
        _LOG.warning('Cannot persist %s: %s', path, exc)
    return result


def _history(body, now, cutoff=None):
    # Never let a later forecast hour (or the repeated local DST hour) leak in.
    h = body['hourly']
    rows = {}
    for i, stamp in enumerate(h['time']):
        if (not isinstance(stamp, (int, float)) or not 0 <= now-stamp < _HISTORY_HOURS*_HOUR
                or (cutoff is not None and stamp > cutoff)):
            continue
        def field(key, low, high):
            series = h.get(key) or ()
            return _number(series[i], low, high) if i < len(series) else None
        temp = field('temperature_2m', -70, 65)
        if temp is not None:
            rain, showers = field('rain', 0, 500), field('showers', 0, 500)
            # Some models report rain alone. A gap in an explicitly supplied
            # showers series, however, is not evidence of a dry hour.
            liquid = None
            if rain is not None and (showers is not None or 'showers' not in h):
                liquid = rain+(showers or 0)
            rows[stamp] = (temp, liquid, field('snowfall', 0, 200),
                           field('snow_depth', 0, 20), field('wind_gusts_10m', 0, 400),
                           field('dew_point_2m', -90, 50))
    if not rows or now-max(rows) > 24*_HOUR:
        raise ValueError('No recent hourly history')
    return sorted(rows.items())


def _memory(rows, now, measured):
    """Replay, never append. Long cues are separate from the seven-day chart."""
    rain = [None]*7
    coverage = [0]*7
    snow_hours = dry_hours = 0
    wet = shade = roots = soil = runoff = drip = frost = fresh = depth = melt = 0.
    previous = rows[0][0] - _HOUR
    if measured and measured.stamp <= previous:
        depth = measured.value
    litter = dew = 0.
    for stamp, (temp, liquid, flakes, model, gust, point) in rows:
        age = (now-stamp)/_HOUR
        if gust is not None:
            # Gusts can hit in daylight too. Debris lasts several quiet days.
            litter = max(litter, _unit((gust-30)/40)*exp(-age/84))
        if (age < 3 and point is not None and 0 < temp < 14
                and datetime.fromtimestamp(stamp,SF).hour < 10):
            dew = max(dew, _unit(1-(temp-point)/2)*exp(-age/1.45))
        dt = (stamp-previous)/_HOUR
        if dt != 1:
            # A gap is neither a dry spell nor a run of degree-hours at the
            # next temperature. Re-anchor the pack from actual depth below.
            dry_hours = 0
            if not measured or measured.stamp > previous:
                depth = 0.
        step = min(1.,dt)
        if measured and previous < measured.stamp < stamp:
            depth = measured.value
            step = min(step,(stamp-measured.stamp)/_HOUR)
        previous = stamp
        day = int(age//24)
        if day < 7 and liquid is not None:
            rain[6-day] = (rain[6-day] or 0) + liquid
            coverage[6-day] += 1
        if not day and flakes is not None:
            fresh += flakes
            snow_hours += 1
        depth += flakes or 0.
        # Model depths in m, observational depths and snowfall in cm. Honor
        # a measured zero just like any other observation, never as missing.
        warm = max(temp,0.)
        thaw = min(depth, .022*warm*step)
        depth -= thaw
        if measured and stamp == measured.stamp:
            depth = measured.value
        elif model is not None and (not measured or stamp < measured.stamp):
            depth = model * 100
        melt = _unit(melt*exp(-dt/3) + thaw*1.5)
        moisture = (liquid or 0) + thaw
        wet = _unit(wet*exp(-dt*(.027 + .004*warm)) + moisture*.25)
        shade = _unit(shade*exp(-dt*(.011 + .0013*warm)) + moisture*.20)
        drip = _unit(drip*exp(-dt/2.3) + moisture*.65)
        frost = _unit(frost*exp(-dt*(.08+.15*warm)) + max(-temp, 0)*step*.11)
        # Seepage feeds the falls for days. Grass responds more slowly to
        # stored water, then fades over weeks, faster in hot weather. Never
        # turn missing precipitation into a long, rain-free run.
        runoff = _unit(runoff*exp(-dt/84) + moisture/26)
        soil *= exp(-(dt-step)/240)
        soil += (roots-soil)*(1-exp(-step/60))
        roots = _unit(roots*exp(-dt*(.0024+.00012*warm)) + moisture/25)
        if liquid is None or flakes or depth or thaw:
            dry_hours = 0
        elif liquid:
            # A trace shower should not erase three weeks of dry hillside.
            dry_hours = max(0.,dry_hours - liquid*36)
        else:
            dry_hours += 1
    if measured and measured.stamp >= previous:
        depth = measured.value
    age = (now-previous)/_HOUR
    return dict(history=previous, rain=tuple(rain), fresh=fresh, depth=depth,
                rain_complete=tuple(n == 24 for n in coverage), snow_complete=snow_hours == 24,
                depth_known=measured is not None or model is not None or depth > 0,
                litter=litter, dew=dew, dry=_unit((dry_hours-7*24)/(21*24)),
                wet=wet*exp(-age/14), shade=shade*exp(-age/40), soil=soil*exp(-age/240),
                runoff=runoff*exp(-age/84), drip=drip*exp(-age/2.3),
                frost=frost*exp(-age/5), melt=melt*exp(-age/3))


def _latest(samples, now, hours, cutoff):
    useful = {s: v for s, v in samples if s <= cutoff and v is not None}
    if not useful or now-max(useful) > hours*_HOUR:
        raise ValueError('No recent observations')
    stamp = max(useful)
    earlier = useful.get(stamp-86400)
    return Reading(stamp, useful[stamp], None if earlier is None else useful[stamp]-earlier)


def _gauge(index, now):
    site, parameter, unit, low, high = _GAUGES[index]
    def parse(body, cutoff):
        readings = []
        for feature in body['features']:
            p = feature['properties']
            if (p.get('monitoring_location_id'), p.get('parameter_code'), p.get('unit_of_measure')) != (site, parameter, unit):
                continue
            try:
                at = datetime.fromisoformat(p['time'])
                if at.tzinfo:
                    readings.append((int(at.timestamp()), _number(p.get('value'), low, high)))
            except (ValueError, TypeError, KeyError):
                continue
        return _latest(readings, now, 6, cutoff)
    window = '/'.join(datetime.fromtimestamp(now-h*_HOUR, UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
                      for h in (30, 0))
    return _source(index, 'usgs', now, 900, 6*_HOUR, lambda: _get(
        'https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items',
        monitoring_location_id=site, parameter_code=parameter,
        datetime=window, limit=150, f='json'), parse)


def _snow(index, now):
    today = datetime.fromtimestamp(now, _PST).date()
    start, end = today-timedelta(days=2), today+timedelta(days=1)
    def request():
        if index == 10:  # Fallen Leaf, 6,250 ft, near Emerald Bay
            return _get('https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data',
                        stationTriplets='473:CA:SNTL', elements='SNWD', duration='HOURLY',
                        beginDate=start, endDate=end)
        # Gin Flat at 7,050 ft is representative of the rim, NOT the valley.
        return _get('https://cdec.water.ca.gov/dynamicapp/req/JSONDataServlet',
                    Stations='GIN', SensorNums=18, dur_code='H', Start=start, End=end)
    def parse(body, cutoff):
        if index == 10:
            rows = (v for station in body if station['stationTriplet']=='473:CA:SNTL'
                    for group in station['data'] if group['stationElement']['elementCode']=='SNWD'
                    and group['stationElement']['storedUnitCode']=='in' for v in group['values'])
        else:
            rows = (v for v in body if v.get('stationId')=='GIN' and v.get('SENSOR_NUM')==18
                    and v.get('units')=='INCHES')
        readings = []
        for v in rows:
            inches = _number(v.get('value'), 0, 500)
            if inches is not None:
                at = datetime.strptime(v['date'], '%Y-%m-%d %H:%M').replace(tzinfo=_PST)
                readings.append((int(at.timestamp()), inches*2.54))
        return _latest(readings, now, 12, cutoff)
    return _source(index, 'snow', now, 1800, 12*_HOUR, request, parse)


def fetch(index, when):
    """Synchronous snapshot for asyncio.to_thread. Independent sources may fail."""
    if not 0 <= index < len(_BENCHES):
        raise ValueError('Not a fixed California landscape')
    now = int(when.timestamp())
    _, _, lat, lon = LOCATIONS[landscape_station(index)]
    rows = _source(index, 'hours', now, _HOUR, 24*_HOUR, lambda: _get(
        'https://api.open-meteo.com/v1/forecast', latitude=lat, longitude=lon,
        hourly='temperature_2m,rain,showers,snow_depth,snowfall,wind_gusts_10m,dew_point_2m',
        past_hours=_HISTORY_HOURS-1, forecast_hours=1, timeformat='unixtime'),
        lambda body, cutoff: _history(body, now, cutoff))
    gauge = _gauge(index, now) if index in _GAUGES else None
    snow = _snow(index, now) if index in _GAUGES else None
    ground = snow if index == 10 else None
    memory = _memory(rows, now, ground) if rows else dict(depth=ground.value if ground else 0.)
    result = Terrain(index, when.astimezone(SF), snow=snow, gauge=gauge, **memory)
    if index in _GAUGES:
        # Warm the ink/mask on the worker instead of scanning boughs on frame 1.
        _relief(result, None)
    return result


# Screen-space ledges, eaves, hill contours and shoreline rocks. Keep ripples
# and ice off open water and leave the moving cable car and road traffic clear.
_BENCHES = (
    ((0,157),(35,171),(92,197),(124,218)),
    ((0,190),(88,186),(209,180),(318,175),(399,168)),
    ((0,178),(88,162),(129,161),(170,150)),
    ((131,135),(151,128),(178,120),(215,108),(270,95)),
    ((185,148),(252,145),(300,141),(356,127),(399,104)),
    ((0,163),(58,158),(94,170),(131,181),(185,190)),
    ((231,232),(267,216),(312,204),(361,189),(399,178)),
    ((10,222),(36,192),(59,171),(76,161)),
    ((0,177),(54,191),(123,213),(196,238)),
    ((198,180),(257,156),(300,143),(375,119)),
    ((0,154),(42,171),(87,182),(132,193),(216,211),(291,187),(370,164),(399,151)),
    ((0,159),(48,166),(126,188),(201,199),(273,187),(346,173),(399,158)),
    ((0,128),(43,117),(83,101),(114,127)),
    ((0,138),(78,134),(144,138),(252,136),(337,135),(399,140)),
    ((90,143),(114,134),(170,122),(218,115)),
    ((60,215),(111,197),(148,183),(180,170)),
    ((285,129),(309,128),(347,128),(386,129)),
    ((140,141),(173,126),(210,120),(242,126)),
    ((0,195),(59,163),(96,145),(119,131)),
    ((0,142),(80,142),(190,142),(301,142),(399,142)),
)
# Branch tips or eave corners: (x, top, ground). Foreground drops fall
# farther, with wider splashes. No extra rain particles in the sky.
_TIPS = {
    0: ((340,153,169),(361,144,160)), 1: ((29,128,184),(364,117,167)),
    2: ((37,127,170),(359,118,162)), 3: ((238,57,78),(273,72,88)),
    4: ((156,110,133),(285,101,137)), 5: ((70,46,157),(124,79,148),
        (171,48,158),(259,83,147),(323,52,166),(371,89,172)),
    6: ((318,198,208),(378,177,189)), 7: ((41,119,181),(353,148,198)),
    8: ((17,110,142),(340,100,145)), 9: ((59,146,170),(84,146,171)),
    10: ((43,72,157),(77,119,163),(319,114,160),(356,82,148)),
    11: ((18,103,156),(67,137,170),(338,154,178),(364,121,163)),
    12: ((119,98,128),(273,97,130)), 13: ((40,96,139),(382,106,142)),
    14: ((78,114,141),(270,117,141)), 15: ((55,109,175),(332,111,167)),
    16: ((312,108,129),(390,108,130)), 17: ((168,78,126),(232,77,118),(273,85,116)),
    18: ((65,111,148),(359,102,151)), 19: ((14,99,139),(371,99,138)),
}
_GARDENS = {1,2,5,7,9,11,13,18}
_LEAF_BEDS = _GARDENS | {0,3,4,8,10,12,15,17}

# Sheltered edges of paving, the redwood walk and mountain forest floors.
# Keep out of the open water and away from the centre of each road.
_HOLLOWS = {1: ((32,185,16),(358,169,10)), 2: ((144,187,8),),
            5: ((93,179,18),(147,165,11),(179,152,8)),
            7: ((82,203,13),(298,178,11)), 8: ((36,193,16),(362,201,19)),
            9: ((124,179,9),), 10: ((68,188,12),(344,180,8)),
            11: ((93,185,13),(321,182,14)), 15: ((100,190,18),(310,191,13)),
            18: ((136,186,13),(157,154,7))}


def _pasture(layer, index, green, straw, night):
    # Reuse the engraved hill boundaries, not the seasonal planting layer:
    # landscape memory can be on even when the calendar effects are off.
    from seasonal_landscape import _SLOPES
    if index not in _SLOPES:
        return
    d = ImageDraw.Draw(layer)
    tone = (188 if night else 252) if straw > green else 8
    strength = abs(straw-green)
    for polygon in _SLOPES[index]:
        d.polygon(polygon,(tone,12*strength))
    # Short broken cuts catch the light on straw. Vary density, never move
    # stalks around between refreshes or on a switch from green to gold.
    r = Random(index+218)
    pixels = layer.load()
    for y in range(54,220,3):
        for x in range(r.randrange(6),398,6):
            if r.randrange(20) < strength and pixels[x,y][1]:
                d.line((x,y,x+2,y-1),(tone,190))


@lru_cache(maxsize=12)
def _cover(index, pack, rim, wet, frost, season, night, grass, litter, straw=0):
    """Build a fixed engraving once per weather step; only sparks move."""
    r = Random(831+index)
    layer = Image.new('LA', SIZE)
    d = ImageDraw.Draw(layer)
    ice = 205 if night else 251
    glints = []
    path = _BENCHES[index]
    if not pack and (grass or straw):
        _pasture(layer,index,grass,straw,night)
    # Broken contour hatching. Dark soil in rain, rimmed in silver. Snow
    # spreads out from the same pockets, building rounded, shaded shelves.
    for (a,b),(c,e) in zip(path,path[1:]):
        for x in range(a,c,3):
            y = round(b+(e-b)*(x-a)/(c-a))+r.randrange(0,4)
            w, h, rank = r.randint(4,11), r.randint(1,3), r.randrange(12)
            if index in _GAUGES:
                # Broken drifts on the forest floor, not an unbroken white rim.
                y += round(4*sin(.12*x) + 2*sin(.42*x)) + r.randrange(0,7)
                rank += round(3*(1+sin(x*.073)))
            v = round((e-b)*w/(c-a))
            if rank < wet:
                d.line((x,y+2,x+w,y+v+2),(5,164),3)
                d.line((x,y,x+w-2,y+v),(195,135))
            if rank < pack:
                h += pack//4
                d.polygon([(x-2,y),(x+w//2,y-h+v//2),(x+w,y+v-1),
                           (x+w+2,y+v),(x+w-1,y+v+2),(x+1,y+2)],(ice,240))
                d.line((x,y+1,x+w,y+v+1),(120,188))
            elif rank < frost:
                d.line((x,y,x+3,y-1),(ice,230))
                d.point((x+1,y-3),(ice,176))
            if rank < max(wet,pack,frost):
                glints.append((x,y-1))
            if pack:
                continue
            # Grass can stay green well after exposed surfaces dry.
            if rank < grass:
                bend = 2 if x%3 else -2
                d.line((x-2,y-2,x,y,x+bend,y-2-grass),(166,178))
            if index in _LEAF_BEDS and rank < litter:
                # Angular leaf, dark midrib, short fallen twig in dense drifts.
                leaf_y = y+4+x%4
                d.polygon([(x,leaf_y),(x+2,leaf_y-2),(x+6,leaf_y-1),(x+4,leaf_y+2)],
                          (185 if night else 245,238))
                d.line((x-1,leaf_y+1,x+3,leaf_y),(12,224))
                if rank+3 < litter:
                    d.line((x-1,leaf_y+3,x+7,leaf_y+4,x+9,leaf_y+3),(35,232))
            if season and index in _GARDENS and rank < 3:
                d.line((x,y,x+2,y-5),(188,210))
                if season == 1:
                    d.ellipse((x,y-7,x+3,y-4),(245,248))
                    d.point((x+2,y-5),(0,255))
                else:
                    d.polygon([(x-2,y-3),(x,y-5),(x+5,y-4),(x+3,y-2)],(208,206))

    if index in _GAUGES and (pack or rim or frost):
        # Trace the carved boughs and ridge lines in the original engraving.
        # Near needles carry broader, brighter strokes than distant cornices.
        if index == 10:
            from tahoe_art import tahoe
            base, mask = tahoe(0,False,False)
        else:
            from yosemite_art import yosemite
            base, mask = yosemite(0,False,False)
        pixels, land = base.load(), mask.load()
        for x in range(1,399,2):
            for y in range(4,190):
                high = y < 105 and (66<x<335 if index==10 else 25<x<379)
                if not land[x,y] or (not high and pixels[x,y]>65):
                    continue
                if high:
                    if not rim or land[x,y-1]:
                        continue
                    amount = rim
                else:
                    if not (x<102 or x>301 or index==11 and 140<y<154):
                        continue
                    if land[x,y-1] and pixels[x,y-1]<118:
                        continue
                    amount = max(pack, frost//3)
                if r.randrange(14) >= amount:
                    continue
                w = 1 + (amount//4 if not high else 1)
                d.line((x-1,y,x+w,y),(ice,205 if high else 241))
                if amount>=7 and (x<60 or x>342):
                    d.line((x,y+1,x+w-1,y+1),(156,199))
                if x%9 == 1:
                    glints.append((x,y))
    bounds = layer.getbbox()
    if bounds:
        return bounds, layer.crop(bounds).split(), tuple(glints)
    return None, None, ()


def _shaded_pools(d,index,t,shade):
    # As the water recedes the outlying pockets vanish first. A reflected
    # branch and a single moving sliver of sky, no perpetual rain impacts.
    for j,(x,y,r) in enumerate(_HOLLOWS.get(index,())):
        w = round(r*_unit(shade*1.4-.08*j))
        if w < 3:
            continue
        h = 1+w//9
        d.polygon(((x-w,y),(x-2,y-h),(x+w,y-1),(x+w//2,y+h),(x-w//2,y+h)),18)
        d.line((x-w+1,y,x-2,y-h,x+w//2,y-h+1),188)
        a = x + round(w*.32*sin(.81*t+x))
        d.line((a-w//3,y+1,a+w//3,y+1),248)
        d.line((x-2,y+h,x,y,x+3,y-1),0)


def _swell(d,t,runoff):
    # Widen the veil, never the measured river, after a storm or thaw.
    # Match the lip and the curving plume in yosemite_art.yosemite().
    strength = round(10*runoff)
    wind = 4+2*sin(1.7*t)
    for j in range(strength):
        for side in (-1,1):
            points = []
            for y in range(93,145,5):
                p = (y-93)/51
                edge = 2+.30*j+(5+j)*p*p+p*sin(4*t-14*p+j)
                x = 310-3*sin(tau*p/2)-wind*p*p + side*edge
                points.append((round(x),y))
            d.line(points,248 if j%3!=2 else 159)
    for j in range(3*strength):
        p = (t*(.8+runoff)+.618*j)%1
        x = round(310-wind+(11+strength)*sin(j*2.3)*p)
        y = round(144+j%4-12*sin(tau*p/2))
        d.line((x,y,x+1,y),249 if j%3 else 85)


def _water(d,index,t,gauge):
    if index == 10:
        # Fannette Island's foreshore emerges at lower Tahoe City stages.
        low = _unit((9-gauge.value)/7)
        y = 159+round(5*low)
        d.polygon([(110,158),(138,y),(185,y),(209,158),(186,157),(147,158)],55)
        for j in range(12):
            x = 116+(j*31)%79 + round(2*sin(t*1.3+j))
            v = y+j%3-(x<135 or x>186)
            d.line((x,v,x+4+j%7,v),239 if j%3 else 10)
    else:
        # The Merced doubles back at the foot of Half Dome. Flow drives the
        # width and speed of its bright channels, not the entire valley floor.
        flow = _unit(log1p(gauge.value/100)/4)
        river = [(229,151),(199,155),(228,158),(178,163),(230,169)]
        d.line(river,216,1+round(flow*4))
        for i, ((x,y),(u,v)) in enumerate(zip(river,river[1:])):
            for j in range(3):
                p = (t*(.16+.47*flow)+.38*j+.19*i)%1
                a,b = round(x+(u-x)*p),round(y+(v-y)*p)
                d.line((a-2,b+j-1,a+2,b+j-1),255 if j else 58)
        # Strong regional runoff also deepens the existing Bridalveil spray;
        # do not equate discharge on the Merced to the waterfall's own flow.
        for j in range(round(17*flow)):
            p = (t*(.8+flow)+j*.618)%1
            y = round(95+45*p**1.6)
            x = round(310-3*sin(tau*p/2)-5*p*p + sin(4*j)*(2+8*p*p)*flow)
            d.line((x,y,x-1,y+1+round(3*p)),239)
            if p>.72:
                d.point((x+round(7*sin(j)),144-round(8*sin((p-.72)*10))),211)


def _relief(data, weather):
    night = not getattr(weather,'is_day', 7 <= data.fetched.hour < 18)
    wet = max(data.wet,data.dew*.45,getattr(weather,'wet',0.) or 0.)
    pack = round(12*_unit((data.depth/38)**.55))
    high = data.snow.value if data.snow else data.depth
    rim = round(12*_unit((high/45)**.55))
    month = data.fetched.month
    season = 1 if month in (3,4,5) else 2 if month in (9,10,11) else 0
    grass = straw = 0
    if data.index in _GARDENS or data.index in (0,3,4,12,14,17):
        grass = round(data.soil*7)
        straw = round(8*data.dry*(1-data.soil))
    return pack, season, _cover(data.index, pack, rim, round(12*wet),
                                round(data.frost*10), season, night, grass, round(data.litter*7), straw)


def draw_drips(d, index, t, drip):
    # At fixed intervals a bead grows, accelerates and lands. As the surface
    # dries, skip events rather than speeding the clock up or running backward.
    for j,(x,y,foot) in enumerate(_TIPS[index]):
        cycle, age = divmod(t+2.21*j, 2.32+.32*j)
        if ((cycle*.618+j*.37)%1) > .10+.90*drip:
            continue
        near = foot>155
        if age<.84:
            p = max(0., (age-.34)*2)
            drop = y + round((foot-y)*p*p)
            d.line((x+1,drop-1,x+1,drop+2),7)
            d.line((x,drop-round(4*p),x,drop+1),255)
            if near:
                d.point((x-1,drop+1),248)
        elif age<1.4:
            w = 1+round((age-.84)*(13 if near else 8))
            d.arc((x-w,foot-1,x+w,foot+1),10,172,225)


def draw(im, index, t, data, weather=None):
    """In place on a native L frame before camera, shading, ink and type."""
    if data is None or data.index != index:
        return
    # Home weather may have been selected while looking at the mountains.
    if getattr(weather,'station',None) != landscape_station(index):
        weather = None
    pack, season, (box, layer, glints) = _relief(data, weather)
    if box:
        im.paste(layer[0], box, layer[1])
    d = ImageDraw.Draw(im)
    if not pack and data.frost < .25 and data.shade > .08:
        _shaded_pools(d,index,t,data.shade)
    if data.gauge and index in _GAUGES:
        _water(d,index,t,data.gauge)
    if index == 11 and data.runoff > .05:
        _swell(d,t,data.runoff)
    for n in range(min(4,len(glints))):
        cycle, age = divmod(t+n*.83,3.1)
        if age < .89:
            x,y = glints[(int(cycle)*13+n*29)%len(glints)]
            w = round((1+pack/8)*sin(age*3.5))
            d.line((x-w,y,x+w,y),255)
            if w>1:
                d.line((x,y-1,x,y+1),255)
    drip = max(data.drip,data.melt)
    if drip>.04 and data.frost<.65:
        draw_drips(d,index,t,drip)
    breeze = getattr(weather,'wind',None) or 0.
    for j,(x,y,foot) in enumerate(_TIPS[index]):
        if season and index in _GARDENS and not pack:
            p = ((t+j*5.31)/(12+j))%1
            if p<.5:
                f = 2*p
                a = f*tau*2+j
                x += round(13*sin(a)+f*min(42,max(-42,breeze*2)))
                y += round((foot-y)*f-3*sin(2*a))
                w = 2+round(sin(1.3*a))+(foot>155)
                d.line((x-w,y-1,x+w,y+1),0,3)
                d.line((x-w,y-1,x+w,y+1),247 if season==1 else 189)
                d.point((x,y+2),245)


def shoreline(im,index,t,marine,when,night):
    """After marine.shoreline: broken high-water stains on the ebb.

    Reuse only the gauge's quality-screened six-hour window; no predictions,
    inferred turns or history saved across snapshots. A fresh reading at the
    right station is required to know whether the stain is above the water.
    """
    if marine is None:
        return
    from marine import tide, SCENES, _EDGES, _REEFS
    from coastal_data import _DATUMS
    if index not in SCENES:
        return
    current = tide(index,when,marine)
    if current is None or current > .8:
        return
    now = when.timestamp()
    mean, high = _DATUMS[marine.station]
    latest = marine.levels[-1]
    peak = max((s for s in marine.levels if 0 <= now-s.stamp < 6*_HOUR),
               key=lambda s:s.feet)
    if peak.feet < mean+.7*(high-mean) or peak.feet - latest.feet < .65:
        return
    # The height of the trace stays fixed as the exposed band dries.
    height = _unit((peak.feet-mean)/(high-mean))
    damp = _unit((peak.feet-latest.feet)/2)*(1-(now-peak.stamp)/(6*_HOUR))
    edges = _EDGES.get(index) or _REEFS.get(index)
    if index == 19:  # Lower braces of the Santa Cruz boardwalk.
        edges = ((x,156,5) for x in range(19,400,42))
    d = ImageDraw.Draw(im)
    for x,y,w in edges or ():
        top = y-round((3 if index in _EDGES else 2)*height)-1
        for j,a in enumerate(range(x-w,x+w-2,4)):
            if (a*.618)%1 > damp:
                continue
            b = top+j%2
            d.line((a,b,a+3,b+1),12,2)
            d.line((a+1,b-1,a+3,b),168 if night else 229)
            if sin(.92*t+a) > .88:
                d.point((a,b+1),250)


def _state(data):
    if data.depth>0:
        if data.melt>.12:
            return 'Snow melting'
        return 'Fresh snow' if data.fresh>.2 else 'Snow cover'
    if data.frost>.16:
        return 'Frost likely'
    if data.drip>.12:
        return 'Dripping wet'
    if data.dew>.3:
        return 'Dew likely'
    if data.wet>.05:
        return 'Drying out'
    if data.shade>.18 and data.index in _HOLLOWS:
        return 'Shaded puddles'
    if data.dry>.25 and data.soil<.22:
        return 'Long dry spell'
    if data.soil>.22:
        return 'Moist soil'
    complete = not data.rain_complete or data.rain_complete[-1]
    return 'Dry ground' if complete and data.rain and data.rain[-1] is not None else 'Ground uncertain'


def panel(data, when):
    """Field notes. Rows from y=185 onward belong to navigation."""
    im = Image.new('L', SIZE)
    d = ImageDraw.Draw(im)
    title = LOCATIONS[landscape_station(data.index)][0] if data else 'Landscape'
    label(d,(16,25),title,23,670,'lm')
    label(d,(384,25),'Field notes',16,560,'rm')
    d.line((16,43,383,43),255)
    if data is None:
        label(d,(200,106),'Gathering observations…',19,570,'mm')
        return im
    index = data.index
    now = when.timestamp()
    def time(stamp):
        return datetime.fromtimestamp(stamp,SF).strftime('%H:%M')
    valid = data.history and 0 <= now-data.history <= 24*_HOUR
    if valid:
        label(d,(16,65),_state(data),19,640,'lm')
        source = 'Open-Meteo' if now-data.history < 2*_HOUR else 'Cached model'
        label(d,(384,65),source+'  ·  '+time(data.history),14,550,'rm')
        # A bar is one rolling 24-hour interval, not a calendar day. Gaps
        # are open circles, so partial data don't masquerade as a dry week.
        values = [v for v in data.rain if v is not None]
        total = sum(values)/25.4
        for j, rain in enumerate(data.rain):
            x = 16+j*13
            if rain is None or (data.rain_complete and not data.rain_complete[j] and not rain):
                d.ellipse((x+2,97,x+6,101),outline=255)
            else:
                h = round(18*rain/max(1,*values))
                d.rectangle((x,101-h,x+8,101),255)
        full = len(values)==7 and all(data.rain_complete)
        period = '7d' if full else 'partial'
        amount = f'{total:.2f} in' if full or total else '—'
        label(d,(113,94),f'Rain · {period}  {amount}',15 if full else 14,600,'lm')
        if index == 10:
            new = f'{data.fresh/2.54:.1f} in new' if data.snow_complete else 'New —'
            label(d,(384,94),new+' · 24h',14,580,'rm')
        elif data.depth>0 or index==11:
            snow = f'~{data.depth/2.54:.1f} in snow' if data.depth_known else 'Snow —'
            label(d,(384,94),snow,14,580,'rm')
    else:
        label(d,(16,78),'Recent weather unavailable',17,590,'lm')
    d.line((16,115,383,115),255)
    if index in _GAUGES:
        lake = index==10
        gauge, snow = data.gauge, data.snow
        station = 'Tahoe City' if lake else 'Merced · Happy Isles'
        value = 'Unavailable'
        if gauge and 0 <= now-gauge.stamp <= 6*_HOUR:
            station += '  '+time(gauge.stamp)
            value = f'{gauge.value:.2f} ft stage' if lake else f'{gauge.value:,.1f} cfs'
            if gauge.change is not None:
                value = ('↑ ' if gauge.change>0 else '↓ ' if gauge.change<0 else '→ ') + value
        label(d,(16,135),'USGS · '+station,14,580,'lm')
        label(d,(384,135),value,16,660,'rm')
        site = 'SNOTEL · Fallen Leaf' if lake else 'CDEC · Gin Flat rim'
        depth = 'Unavailable'
        if snow and 0 <= now-snow.stamp <= 12*_HOUR:
            depth = f'{snow.value/2.54:.0f} in snow'
            site += '  '+time(snow.stamp)
        label(d,(16,165),site,14,580,'lm')
        label(d,(384,165),depth,16,660,'rm')
    elif valid:
        label(d,(16,135),'Last 24 hours',15,600,'lm')
        rain = data.rain[-1] if data.rain else None
        complete = not data.rain_complete or data.rain_complete[-1]
        amount = f'{rain/25.4:.2f} in' if complete and rain is not None else '—'
        label(d,(384,135),amount+' rain',16,650,'rm')
        label(d,(16,165),'Estimated surface wetness',15,580,'lm')
        if not complete and not data.wet:
            label(d,(384,165),'—',16,650,'rm')
            return im
        for j in range(15):
            x = 238+j*10
            d.rectangle((x,160,x+6,170),outline=255,fill=255 if j<round(15*data.wet) else 0)
    return im
