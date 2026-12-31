"""Live sky accents. Only fetch() does I/O; call it on the atlas worker.

The ISS track is a short-arc approximation for a 400px panorama, not an
observing timetable. All angles on the public interface are in degrees.
"""
from datetime import datetime, timezone
from functools import lru_cache
from itertools import combinations
import json
from math import acos, cos, degrees, hypot, radians, sin, sqrt, tau
from random import Random
import subprocess
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import celestial as c


_URL = 'https://celestrak.org/NORAD/elements/gp.php?CATNR=25544&FORMAT=JSON'
_STATIONS = 'https://celestrak.org/NORAD/elements/gp.php?GROUP=stations&FORMAT=JSON'
_EARTH = 6378.137


class Orbit(NamedTuple):
    epoch: datetime
    motion: float  # rev/day
    eccentricity: float
    inclination: float
    node: float
    perigee: float
    anomaly: float
    drift: float  # GP first derivative field (half the rate), rev/day²

    def fresh(self, when):
        return -7200 <= when.timestamp() - self.epoch.timestamp() < 86400


def parse(rows, when):
    """Validate CelesTrak's single-object GP JSON (UTC even without a Z)."""
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        raise ValueError('Expected one ISS orbit')
    row = rows[0]
    if row.get('NORAD_CAT_ID') not in (25544, '25544'):
        raise ValueError('Not ISS')
    try:
        if 'T' not in row['EPOCH']:
            raise ValueError('Missing epoch time')
        epoch = datetime.fromisoformat(row['EPOCH'])
        if epoch.tzinfo is None:
            epoch = epoch.replace(tzinfo=timezone.utc)
        orbit = Orbit(epoch, *(float(row[k]) for k in (
            'MEAN_MOTION', 'ECCENTRICITY', 'INCLINATION', 'RA_OF_ASC_NODE',
            'ARG_OF_PERICENTER', 'MEAN_ANOMALY', 'MEAN_MOTION_DOT')))
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError('Malformed ISS orbit') from exc
    if not (15 < orbit.motion < 16 and 0 <= orbit.eccentricity < .01
            and 51 < orbit.inclination < 52 and abs(orbit.drift) < .01
            and all(0 <= v < 360 for v in (orbit.node, orbit.perigee, orbit.anomaly))
            and orbit.fresh(when)):
        raise ValueError('Stale or invalid ISS orbit')
    return orbit


def _request(url):
    response = subprocess.run(['curl', '-q', '-fsS', '--connect-timeout', '4',
                               '--max-time', '9', '--max-filesize', '131072',
                               '-A', 'BayAreaWeather/1.0', url],
                              capture_output=True, timeout=11, check=True)
    return json.loads(response.stdout)


def fetch():
    """Blocking worker only. Raise on failure; keep the last *fresh* orbit."""
    try:
        return parse(_request(_URL), datetime.now(timezone.utc))
    except (ValueError, OSError, subprocess.SubprocessError):
        # Independently cached GP group. Never assume the ISS is row zero.
        group = _request(_STATIONS)
        if not isinstance(group, list):
            raise ValueError('Expected station elements')
        rows = [r for r in group if isinstance(r, dict) and r.get('NORAD_CAT_ID') in (25544, '25544')]
        return parse(rows, datetime.now(timezone.utc))


def _eci(orbit, days):
    # GP already includes secular mean-anomaly motion. Add the dominant J2
    # node regression (~5°/day) and apsidal advance, not a second mean rate.
    n = orbit.motion*tau
    e, i = orbit.eccentricity, radians(orbit.inclination)
    a = (398600.44*(86400/n)**2)**(1/3)
    j = .75*.00108263*n*(_EARTH/(a*(1-e*e)))**2*days
    node = radians(orbit.node) - 2*j*cos(i)
    arg = radians(orbit.perigee) + j*(5*cos(i)**2-1)
    mean = radians(orbit.anomaly) + (n + tau*orbit.drift*days)*days
    E = mean + e*sin(mean)
    E += (mean - E + e*sin(E))/(1-e*cos(E))
    x, y = a*(cos(E)-e), a*sqrt(1-e*e)*sin(E)
    u, v = x*cos(arg)-y*sin(arg), x*sin(arg)+y*cos(arg)
    return u*cos(node)-v*cos(i)*sin(node), u*sin(node)+v*cos(i)*cos(node), v*sin(i)


def iss(when, station, orbit):
    """Return a potentially visible ISS position now, else None. No I/O."""
    if not orbit or not orbit.fresh(when):
        return None
    minute = when.timestamp()/60
    _, phi, lst = c._observer(minute, station)
    xyz = _eci(orbit, (when.timestamp()-orbit.epoch.timestamp())/86400)
    east, north, up = c._horizontal(*xyz, phi, lst)
    # Observer on WGS84, not at Earth's centre. Coordinates remain in the
    # local ENU basis for the illumination test, but relative to geocentre.
    r = _EARTH/sqrt(1-.00669438*sin(phi)**2)
    pos = c._position(east, north+r*.00669438*cos(phi)*sin(phi), up-r*(1-.00669438*sin(phi)**2))
    if pos.alt < 10:
        return None
    sun = c.ephemeris(int(minute), station).sun
    if sun.alt > -6:
        return None
    az, alt = radians(sun.az), radians(sun.alt)
    along = (east*sin(az)+north*cos(az))*cos(alt) + up*sin(alt)
    # Earth's night-side shadow; allow for atmosphere and solar half-angle.
    if along < 0 and sum(x*x for x in xyz)-along**2 < (_EARTH+40-.00465*along)**2:
        return None
    return pos


def _unit(n):
    return max(0., min(1., n))


@lru_cache(maxsize=12)
def conjunctions(minute, station=0):
    """Close apparent pairs above the horizon, nearest first (not RA crossings)."""
    state = c.ephemeris(minute, station)
    bodies = [(p.name, p.position) for p in c.planets(minute, station) if p.visible(state.sun.alt)]
    if state.moon.alt >= 3 and state.lit >= .007:
        bodies.append(('Moon', state.moon))
    pairs = []
    for (a, p), (b, q) in combinations(bodies, 2):
        u, v = radians(p.alt), radians(q.alt)
        dot = sin(u)*sin(v) + cos(u)*cos(v)*cos(radians(p.az-q.az))
        angle = degrees(acos(max(-1., min(1., dot))))
        if angle <= 3:
            pairs.append((angle, a, b))
    return tuple(sorted(pairs))


def _glints(im, index, minute, station):
    # The Moon is intentionally displaced into a safe opening. Never link it
    # to a planet by a fictitious chord, or split a sub-pixel conjunction.
    pairs = conjunctions(minute, station)
    if not pairs:
        return
    px = im.load()
    done = set()
    for planet in c.planets(minute, station):
        if not any(planet.name in pair[1:] for pair in pairs):
            continue
        x, y = c.project(index, planet.position)
        if not (6 <= x < 394 and 6 <= y < 98 and px[x,y] == 255):
            continue
        if any(hypot(x-a,y-b) < 3 for a,b in done):
            continue
        done.add((x,y))
        for sign in (-1, 1):
            for k, tone in enumerate((215, 179, 134, 87), 2):
                px[x,y+sign*k] = max(px[x,y+sign*k], tone)
                px[x+sign*k,y] = max(px[x+sign*k,y], tone-25)


@lru_cache(maxsize=1)
def _clouds():
    # ICRS unit vectors of Galactic l=0 and l=90 (IAU Galactic rotation).
    # Luminous knots favour Sagittarius and Scutum, with a broken
    # dust lane between them. Keep the grain fixed to the sky, not the lens.
    a = (-.054876, -.873437, -.483835)
    b = (.494109, -.444830, .746982)
    pole = (-.867666, -.198076, .455984)
    rng = Random(8191)
    clouds = []
    for k in range(1700):
        lon = radians(rng.gauss(1, 17) if k < 370 else rng.uniform(-180, 180))
        lat = radians(rng.gauss(0, 4.8 if k < 370 else 3.8))
        if abs(lat-.023*sin(8*lon)) < .023 and rng.random() < .85:
            continue
        xyz = tuple(cos(lat)*(x*cos(lon)+y*sin(lon))+z*sin(lat) for x,y,z in zip(a,b,pole))
        clouds.append((xyz, rng.choice((1, 1, 2, 3)), rng.randrange(62, 133)))
    return tuple(clouds)


@lru_cache(maxsize=6)
def _band(index, minute, station, partly):
    state = c.ephemeris(minute, station)
    core = c.milky_way(minute, station)
    clarity = _unit((-state.sun.alt-17)/3)*_unit((core.alt-8)/5)
    clarity *= .48 if partly else 1.
    clarity *= 1-_unit(_moonlight(state)*1.6)
    if clarity < .12:
        return None
    project = c._j2000(*c._observer(minute, station))
    haze = Image.new('L', (400, 100))
    ink = ImageDraw.Draw(haze)
    for xyz, radius, tone in _clouds():
        pos = project(*xyz)
        if pos.alt < 3:
            continue
        x, y = c.project(index, pos)
        if -4 < x < 404 and -4 < y < 99:
            r = radius
            ink.ellipse((x-r,y-r,x+r,y+r), fill=round(tone*_unit((99-y)/21)))
    mist = haze.filter(ImageFilter.GaussianBlur(3))
    return ImageChops.add(mist, haze, scale=2.25/clarity)


def _moonlight(state):
    if not state.moon_up:
        return 0.
    shadow = _unit(state.lunar.magnitude) if state.lunar else 0.
    return state.lit*(.58+.42*sin(radians(max(0,state.moon.alt))))*(1-shadow)


@lru_cache(maxsize=16)
def _distance(minute):
    return c._orbit(minute/1440-10957.5)[4]


def _lunar(im, index, center, state, minute):
    # Match sky_time's fully nocturnal disk, including its compressed track.
    # Only enlarge *existing* pixels, by at most the perigee diameter ratio.
    if not state.moon_up or state.lit < .007 or state.sun.alt > -6:
        return None
    from sky_time import _ARCS, _glow
    if center is None:
        from living_bay import CELESTIAL
        center = CELESTIAL[index]
    width, drop, r = _ARCS[index]
    r = min(15, r)
    x = center[0] - round((width+11)*sin(radians(state.moon.az)))
    y = center[1] + round(drop*(1-sin(radians(max(0,state.moon.alt)))))
    if not state.lunar and im.getpixel((x,y)) not in (9,255):
        return None  # no disk on this plate
    radius = max(r, round(r*384400/_distance(minute)))
    disk = im.crop((x-r,y-r,x+r+1,y+r+1))
    if radius > r:
        disk = disk.resize((2*radius+1,)*2, Image.Resampling.NEAREST)
    if state.lunar:
        # Drain residual glare *around* the shadowed Moon, preserving the
        # ephemeris-based umbral edge and all existing stars.
        box = x-54,y-54,x+54,y+54
        glow = _glow(108,108).point(lambda v: v*.16*_unit(state.lunar.magnitude))
        patch = im.crop(box)
        patch.paste(ImageChops.subtract(patch,glow), mask=patch.point(lambda p: 255 if p < 125 else 0))
        im.paste(patch, box)
    # Restore once at the end, so a dark crescent can't show the band or ISS.
    return disk, (x-radius,y-radius), _mask(radius)


@lru_cache(maxsize=8)
def _wake(index, state, start, samples):
    from sky_time import _shower
    path = Image.new('L', (400, 96))
    for sample in samples:
        _shower(path, index, start+sample, state)
    return path.filter(ImageFilter.GaussianBlur(.56))


def _train(im, index, t, state, partly):
    # sky_time already owns the stream and its seasonally varying radiant
    # and rate. Give only strong maxima a short, fading ionisation wake;
    # sample the *same* streak, never schedule another set of meteors.
    if not state.shower:
        return
    rate = state.shower[2]
    strength = _unit((rate-26)/70)*(1-_moonlight(state))*(.5 if partly else 1.)
    if strength < .12:
        return
    rate *= 1-.65*state.lit if state.moon_up else 1
    age = t % max(5, 520/max(.1,rate))
    if not .35 < age < 1.75:
        return
    samples = tuple(s for s in (.27, .50, .72) if s < age)
    glow = _wake(index, state, round(t-age, 5), samples)
    gain = strength*min(1, 1.75-age)
    im.paste(ImageChops.lighter(im.crop((0,0,400,96)), glow.point(lambda v: v*gain)), (0,0))


def _solar(im, magnitude):
    # A low, brighter horizon relative to the darkening zenith during deep
    # partial/total phases. Keep sky_time's original occultation untouched.
    if magnitude < .35:
        return
    gain = _unit((magnitude-.35)/.65)
    strip = Image.new('L',(1,130))
    strip.putdata([round(50*gain*(1-y/130)**2) for y in range(130)])
    sky = im.crop((0,0,400,130))
    shade = ImageChops.subtract(sky,strip.resize(sky.size))
    im.paste(shade,(0,0),sky.point(lambda v: 255 if 9 < v < 255 else 0))


def draw(im, index, when, t, night, kind, station, orbit, *, center=None):
    """Mutate the live L sky immediately after sky_time.sky, before clouds.

    Pass the full aware wall instant (including seconds), not the clock label.
    center may override the default opening for a custom travel scene.
    """
    if kind not in ('sun', 'moon', 'partly', 'unknown'):
        return
    minute = int(when.timestamp()//60)
    state = c.ephemeris(minute, station)
    if state.solar:
        _solar(im, state.solar.magnitude)
        return
    if not night or state.sun.alt > -3:
        return
    partly = kind == 'partly'
    moon = _lunar(im, index, center, state, minute)
    band = _band(index, minute, station, partly)
    if band:
        sky = im.crop((0,0,*band.size))
        im.paste(ImageChops.add(sky, band), (0,0), sky.point(lambda v: 255 if v < 125 else 0))
    _train(im, index, t, state, partly)
    _glints(im, index, minute, station)
    pos = iss(when, station, orbit)
    if pos:
        x, y = c.project(index, pos)
        if 1 <= x < 399 and 1 <= y < 98:
            px = im.load()
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                px[x+dx,y+dy] = max(px[x+dx,y+dy], 188)
            px[x,y] = 255
    if moon:
        im.paste(*moon)


@lru_cache(maxsize=8)
def _mask(r):
    # Include the exact limb pixels selected in sky_time._lunar_disk.
    mask = Image.new('L', (2*r+1,)*2)
    mask.putdata([255 if x*x+y*y <= (r+.4)**2 else 0
                  for y in range(-r,r+1) for x in range(-r,r+1)])
    return mask
