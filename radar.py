"""Bay Area • NWS KMUX super-resolution base reflectivity, oldest to newest.

The NWS RIDGE GIF already has labels, roads and alert polygons over the data.
Get the underlying timestamped, transparent WMS frames instead; no image OCR,
assumed scan cadence, or invented motion between observations.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache
from io import BytesIO
import logging
import subprocess
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from california import SF, UTC
from wallpaper import SIZE, font, label
import units


_URL = 'https://opengeo.ncep.noaa.gov/geoserver/kmux/ows?'
_LAYER = 'kmux_sr_bref'
_COUNT = 10
# North up. Longitude scaled by cos(37.6°), about 1 km per pixel.
_WEST, _SOUTH, _EAST, _NORTH = -123.74, 36.85, -120.90, 38.40
_MAP = (264, 182)
_SOURCE = tuple(n * 2 for n in _MAP)


@dataclass(frozen=True)
class Scan:
    time: datetime
    echoes: Image.Image


@dataclass(frozen=True)
class Radar:
    frames: tuple[Scan, ...]
    fetched: datetime


def _request(**params):
    url = _URL + urlencode(dict(service='WMS', **params))
    return subprocess.run(['curl', '-fsSL', '--connect-timeout', '3', '--max-time', '8',
                           '--max-filesize', '1500000', '-A', 'BayAreaWeather/1.0 (Lapis; https://pamir.ai)',
                           url], check=True, capture_output=True, timeout=10).stdout


def _times(xml):
    root = ET.fromstring(xml)
    for layer in root.findall('.//{*}Layer'):
        if layer.findtext('{*}Name') != _LAYER:
            continue
        times = layer.findtext("{*}Dimension[@name='time']") or ''
        stamps = {datetime.fromisoformat(s.strip()) for s in times.split(',') if s.strip()}
        if stamps and all(dt.tzinfo for dt in stamps):
            latest = max(stamps)
            return sorted(dt.astimezone(UTC) for dt in stamps
                          if latest - dt <= timedelta(hours=1))[-_COUNT:]
    raise ValueError('No timestamped KMUX reflectivity scans')


def _level(r, g, b):
    # NWS radar_reflectivity ramp is NOT ordered by luminance. Exclude the
    # gray/tan sub-zero clutter. Blue weak echoes can also be birds or dust.
    if r >= 215 or (r > 150 and g < 100) or (b > 205 and g < 100):
        return 4  # yellow/orange/red through pink
    if b < 20 and 90 <= g <= 210:
        return 3  # dark green through olive
    if g >= 173 and r <= 94:
        return 2  # cyan through green
    if b > r + 40 and b > g:
        return 1  # blue
    return 0


def _decode(raw):
    with Image.open(BytesIO(raw), formats=['PNG']) as im:
        if im.size != _SOURCE or im.mode != 'RGBA':
            raise ValueError('Unexpected KMUX image format')
        # Less than 256 distinct RGB triples on the WMS ramp. Classify once
        # per color, not once per full-resolution source pixel in Python.
        indexed = im.convert('RGB').quantize(dither=Image.Dither.NONE)
        p = indexed.getpalette()
        lut = [_level(*p[i:i+3]) for i in range(0, len(p), 3)]
        # Strip the palette explicitly. Pillow can retain it across point()
        # and restore P on reload, which is not a valid transparency mask.
        indices = Image.frombytes('L', indexed.size, indexed.tobytes())
        levels = indices.point(lut + [0] * (256 - len(lut)))
        levels.paste(0, mask=ImageChops.invert(im.getchannel('A')))
        # Preserve small cells and strong cores at the native map scale.
        return levels.filter(ImageFilter.MaxFilter(3)).resize(_MAP, Image.Resampling.NEAREST)


@lru_cache(maxsize=16)
def _scan(stamp):
    # Overlapping windows need only the newly published frames on refresh.
    raw = _request(version='1.1.1', request='GetMap', layers=_LAYER,
                   srs='EPSG:4326', bbox=f'{_WEST},{_SOUTH},{_EAST},{_NORTH}',
                   width=_SOURCE[0], height=_SOURCE[1], transparent='true', styles='',
                   format='image/png', time=stamp.strftime('%Y-%m-%dT%H:%M:%SZ'))
    return Scan(stamp, _decode(raw))


def fetch():
    """Synchronous worker entry point; raise on outage so callers can keep old data."""
    stamps = _times(_request(version='1.3.0', request='GetCapabilities'))
    frames = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(_scan, stamp) for stamp in stamps]
        for job in jobs:
            try:
                frames.append(job.result())
            except (OSError, ValueError, subprocess.SubprocessError) as exc:
                logging.getLogger(__name__).warning('KMUX scan unavailable: %s', exc)
    if not frames:
        raise ValueError('KMUX unavailable')
    return Radar(tuple(frames), datetime.now(SF))


def _xy(lon, lat):
    return (round((lon - _WEST) * _MAP[0] / (_EAST - _WEST)),
            round((_NORTH - lat) * _MAP[1] / (_NORTH - _SOUTH)))


# Simplified outer coast, Golden Gate, San Pablo and San Francisco bays.
_COAST = (
    (-123.18,38.48),(-123.08,38.36),(-123.03,38.31),(-123.05,38.29),
    (-122.98,38.29),(-122.96,38.24),(-122.91,38.19),(-122.96,38.23),
    (-122.97,38.16),(-122.98,38.10),(-123.02,38.00),(-122.96,37.99),
    (-122.94,38.04),(-122.86,38.03),(-122.82,38.00),(-122.79,37.99),
    (-122.74,37.93),(-122.69,37.91),(-122.64,37.89),(-122.62,37.87),
    (-122.54,37.82),(-122.48,37.83),(-122.52,37.88),(-122.47,37.87),
    (-122.50,37.95),(-122.44,37.96),(-122.48,38.02),(-122.49,38.10),
    (-122.39,38.13),(-122.29,38.14),(-122.26,38.08),(-122.31,38.05),
    (-122.37,38.02),(-122.42,37.94),(-122.35,37.91),(-122.31,37.83),
    (-122.32,37.79),(-122.22,37.74),(-122.14,37.62),(-122.08,37.51),
    (-121.99,37.47),(-121.96,37.42),(-122.08,37.44),(-122.20,37.51),
    (-122.26,37.57),(-122.37,37.62),(-122.38,37.74),(-122.39,37.79),
    (-122.42,37.81),(-122.51,37.78),(-122.50,37.69),(-122.48,37.62),
    (-122.52,37.54),(-122.47,37.49),(-122.45,37.38),(-122.41,37.32),
    (-122.41,37.24),(-122.34,37.18),(-122.27,37.12),(-122.22,37.06),
    (-122.16,37.00),(-122.07,36.95),(-121.97,36.98),(-121.90,36.97),
    (-121.82,36.91),(-121.79,36.85),(-121.78,36.79))
_DELTA = ((-122.26,38.08),(-122.20,38.05),(-122.13,38.04),(-122.07,38.08),
          (-122.00,38.04),(-121.94,38.05),(-121.88,38.04),(-121.82,38.02),
          (-121.73,38.04),(-121.67,38.09),(-121.58,38.10))
_CITIES = (
    ('Napa', -122.29, 38.30, 1), ('San Rafael', -122.53, 37.97, -1),
    ('SF', -122.42, 37.77, -1), ('Oakland', -122.27, 37.80, 1),
    ('Livermore', -121.77, 37.68, 1), ('San Jose', -121.89, 37.34, 1),
    ('Santa Cruz', -122.03, 36.97, -1),
)


@lru_cache(maxsize=1)
def _map():
    base = Image.new('L', _MAP)
    d = ImageDraw.Draw(base)
    # Short wavelets identify the Pacific, distinct from every radar texture.
    for y in range(8, _MAP[1], 12):
        for x in range(7 + (y // 12 % 2) * 10, 152, 20):
            d.line((x, y, x+2, y), 255)
    coast = [_xy(*p) for p in _COAST]
    d.polygon(coast + [(264,182), (264,0)], 0)
    return base, coast


@lru_cache(maxsize=1)
def _thresholds():
    # Screen-locked patterns: no shimmering between scans. From sparse
    # stipple to diagonal strokes, checkerboard and solid white cores.
    ranks = ((1,4,3,4), (4,3,4,2), (3,4,1,4), (4,2,4,3))
    return Image.frombytes('L', _MAP, bytes(ranks[y%4][x%4] - 1
                           for y in range(_MAP[1]) for x in range(_MAP[0])))


def _draw_map(layer, scan):
    base, coast = _map()
    tile = base.copy()
    if scan:
        wet = scan.echoes.point([0] + [255] * 255)
        tile.paste(ImageChops.subtract(scan.echoes, _thresholds()).point([0] + [255]*255), mask=wet)
    d = ImageDraw.Draw(tile)
    d.line(coast, 0, width=4)
    d.line(coast, 255, width=2)
    d.line([_xy(*p) for p in _DELTA], 255)
    for name, lon, lat, side in _CITIES:
        x, y = _xy(lon, lat)
        d.ellipse((x-4,y-4,x+4,y+4), 0)
        d.ellipse((x-2,y-2,x+2,y+2), 255)
        d.text((x+6*side,y), name, 255, font(14,650), anchor='lm' if side>0 else 'rm',
               stroke_width=2, stroke_fill=0)
    # The mountaintop radar itself, distinct from the solid city marks.
    x,y = _xy(-121.898,37.155)
    d.ellipse((x-6,y-6,x+6,y+6), 0)
    d.ellipse((x-4,y-4,x+4,y+4), outline=255)
    d.line((x,y,x+4,y-4),255)
    d.text((x+8,y), 'KMUX', 255, font(12,640), anchor='lm', stroke_width=2, stroke_fill=0)
    d.rectangle((9,5,27,36),0)
    d.text((18,13), 'N', 255, font(12,730), anchor='mm', stroke_width=2, stroke_fill=0)
    d.polygon([(18,19),(24,35),(18,32),(12,35)], fill=255, outline=0)
    d.rectangle((8,155,50,178), 0)
    label(d,(29,163),'20 mi',12,650,'mm')
    d.line((12,170,12,174,46,174,46,170),255)
    layer.paste(tile, (0,0))


def panel(data, when, t):
    """Independent monochrome L image. t is elapsed seconds. Footer starts at y=185."""
    layer = Image.new('L', SIZE)
    d = ImageDraw.Draw(layer)
    frames = data.frames if data else ()
    scan = None
    if frames:
        age = int((when.timestamp() - frames[-1].time.timestamp()) // 60)
        if -5 <= age < 90:
            # Each scan gets two 5 Hz ticks; pause an extra second at latest.
            index = min(len(frames)-1, (int(t*5) % (2*len(frames)+5)) // 2)
            scan = frames[index]
    _draw_map(layer, scan)
    d.line((265,4,265,180),255)
    label(d,(278,14),'Bay radar',22,720,'lm')
    label(d,(279,35),'NWS  /  KMUX',13,620,'lm')
    if not scan:
        label(d,(279,76),'No current',18,670,'lm')
        label(d,(279,97),'scans',18,670,'lm')
        label(d,(279,134),'Radar offline',15,560,'lm')
    else:
        local = scan.time.astimezone(SF)
        label(d,(278,58),units.clock(local),24,700,'lm')
        label(d,(279,81),local.strftime('%b %-d  ·  %Z'),14,570,'lm')
        n = len(frames)
        for i in range(n):
            x, x1 = 279 + 112*i//n, 279 + 112*(i+1)//n - 3
            d.rectangle((x,94,x1,100), fill=255 if i==index else None, outline=255)
        minutes = max(0, int((when.timestamp() - scan.time.timestamp()) // 60))
        status = f'Stale · {minutes}m' if age >= 20 else f'{minutes} min ago'
        label(d,(279,114),status,14,670,'lm')
        d.line((279,131,389,131),255)
        for level in range(1,5):
            swatch = _thresholds().crop((0,0,25,14)).point([255]*level + [0]*(256-level))
            layer.paste(swatch,(279+29*(level-1),141))
        label(d,(279,168),'Weak',13,620,'lm')
        label(d,(390,168),'Heavy',13,620,'rm')
    return layer.point([0]*110 + [255]*146)
