"""Offline sky for the California scenes. Angles in degrees except internally.

Positions and contacts are display approximations, not observing predictions.
UTC drives Earth rotation; ephemerides use a modern TT-UTC approximation.
"""
from datetime import datetime, time, timedelta
from functools import lru_cache
from math import acos, asin, atan2, cos, degrees, hypot, log10, radians, sin, sqrt
from typing import NamedTuple

from california import LOCATIONS, SF, station_zone


class Position(NamedTuple):
    az: float  # clockwise from north
    alt: float  # geometric topocentric altitude


class Shadow(NamedTuple):
    # Offsets and radius in units of the occulted disk radius, right/down.
    x: float
    y: float
    radius: float

    @property
    def magnitude(self):
        return (1 + self.radius - hypot(self.x, self.y))/2


class Sky(NamedTuple):
    sun: Position
    moon: Position
    phase: float
    lit: float
    tilt: float  # direction toward the sun in the lunar tangent plane, radians
    moon_up: bool
    solar: Shadow | None
    lunar: Shadow | None
    shower: tuple | None


def _orbit(days):
    # Mean elements and principal planetary corrections (Meeus ch. 25, 47).
    t = (days + 69/86400)/36525
    d, m, n, f, l = (radians(a % 360) for a in (
        297.8501921 + 445267.1114034*t - .0018819*t*t,
        357.5291092 + 35999.0502909*t - .0001536*t*t,
        134.9633964 + 477198.8675055*t + .0087414*t*t,
        93.2720950 + 483202.0175233*t - .0036539*t*t,
        218.3164477 + 481267.8812342*t - .0015786*t*t))
    center = radians((1.914602-.004817*t)*sin(m) + .019993*sin(2*m) + .000289*sin(3*m))
    sun = radians((280.46646 + 36000.76983*t + .0003032*t*t) % 360 - .00569) + center
    au = 149597871*.99972/(1 + .01671*cos(m+center))
    a1, a2, a3 = map(radians, (119.75+131.849*t, 53.09+479264.29*t, 313.45+481266.484*t))
    lon = 3958*sin(a1) + 1962*sin(l-f) + 318*sin(a2)
    lat = (-2235*sin(l) + 382*sin(a3) + 175*sin(a1-f) + 175*sin(a1+f)
           + 127*sin(l-n) - 115*sin(l+n))
    e = 1 - .002516*t - .0000074*t*t
    distance = 385000.56
    for i,j,k,h,dl,dr in _LONGITUDE:
        a = i*d + j*m + k*n + h*f
        lon += dl*e**abs(j)*sin(a)
        distance += dr*.001*e**abs(j)*cos(a)
    for i,j,k,h,db in _LATITUDE:
        lat += db*e**abs(j)*sin(i*d + j*m + k*n + h*f)
    return sun, au, l+radians(lon/1e6), radians(lat/1e6), distance


def _observer(minute, station):
    days = minute/1440 - 10957.5  # J2000 noon relative to Unix epoch
    _, _, lat, lon = LOCATIONS[station]
    lst = radians((280.46061837 + days*360.98564736629 + lon) % 360)
    return days, radians(lat), lst


def _horizontal(x, y, z, phi, lst):
    # Equatorial Cartesian -> local east, north, zenith.
    meridian = x*cos(lst) + y*sin(lst)
    return (y*cos(lst)-x*sin(lst), z*cos(phi)-meridian*sin(phi),
            meridian*cos(phi)+z*sin(phi))


def _position(e, n, u):
    return Position(degrees(atan2(e,n)) % 360, degrees(atan2(u,hypot(e,n))))


def _offset(target, other):
    # Project onto the tangent plane at target; screen y increases downward.
    delta = radians(other.az-target.az)
    a, b = radians(target.alt), radians(other.alt)
    return sin(delta)*cos(b), sin(a)*cos(b)*cos(delta)-cos(a)*sin(b)


def _shadow(target, other, size, radius):
    x,y = _offset(target, other)
    if hypot(x,y) < size + radius:
        return Shadow(x/size, y/size, radius/size)


@lru_cache(maxsize=12)
def ephemeris(minute, station=0):
    """Local circumstances at a Unix minute; no global eclipse-date shortcuts."""
    days, phi, lst = _observer(minute, station)
    sun, au, lon, lat, km = _orbit(days)
    ob = radians(23.43929 - .013004*days/36525)
    # Geodetic observer on the oblate Earth. Parallax is nearly a degree at
    # moonrise and can put a station outside an otherwise nearby eclipse.
    r = 6378.137/sqrt(1-.00669438*sin(phi)**2)
    north = -r*.00669438*cos(phi)*sin(phi)
    up = r*(1-.00669438*sin(phi)**2)

    def local(l, b, distance):
        x,y,z = cos(l)*cos(b), sin(l)*cos(b), sin(b)
        east,n,u = _horizontal(x, y*cos(ob)-z*sin(ob), y*sin(ob)+z*cos(ob), phi, lst)
        top = east*distance, n*distance-north, u*distance-up
        return _position(*top), hypot(*top)

    s, sd = local(sun, 0, au)
    m, md = local(lon, lat, km)
    mr, sr = 1737.4/md, 695700/sd
    moon_up = m.alt > -.5667-degrees(mr)
    phase = (degrees(lon-sun)/360) % 1
    elong = cos(lon-sun)*cos(lat)
    lit = (1 - (elong-km/au)/sqrt(1-2*elong*km/au+(km/au)**2))/2
    x,y = _offset(m,s)
    solar = lunar = None
    if elong > .99 and moon_up and s.alt > -.5667-degrees(sr):
        solar = _shadow(s,m,sr,mr)
    if elong < -.99 and moon_up:
        # Cross-section of Earth's umbra at lunar distance, allowing for
        # atmospheric enlargement. Project both centres with lunar parallax.
        axis, _ = local(sun+radians(180), 0, km)
        umbra = 6371*1.012 - (695700-6371)*km/au
        lunar = _shadow(m,axis,mr,umbra/md)
    shower = _shower(_solar_j2000(sun, days), phi, lst) if s.alt < -9 else None
    return Sky(s,m,phase,lit,atan2(y,x),moon_up,solar,lunar,shower)


# Approximate annual maxima from IMO Meteor Shower Calendar 2027, table 5.
# https://www.imo.net/files/data/calendar/cal2027.pdf . Solar longitude
# rather than civil date keeps the peak continuous through leap years. Peak
# longitude, characteristic width (degrees), radiant RA/Dec and nominal ZHR.
_SHOWERS = (
    ('Quadrantids', 283.15, 2, 230, 49, 80),
    ('Lyrids', 32.32, 3, 271, 34, 18),
    ('Eta Aquariids', 45.5, 8, 338, -1, 50),
    ('Southern Delta Aquariids', 128, 9, 340, -16, 25),
    ('Perseids', 140, 8, 48, 58, 110),
    ('Orionids', 208, 7, 95, 16, 20),
    ('Leonids', 235.27, 4, 152, 22, 15),
    ('Geminids', 262.2, 5, 112, 33, 150),
    ('Ursids', 270.7, 3, 217, 76, 10),
)


def _solar_j2000(sun, days):
    # IMO solar longitudes use J2000, whereas _orbit returns ecliptic of date.
    return (degrees(sun) - 1.397*days/36525) % 360


def _shower(sun, phi, lst):
    best = None
    for name, peak, width, ra, dec, rate in _SHOWERS:
        distance = abs((sun-peak+180)%360-180)/width
        if distance >= 1:
            continue
        a,b = radians(ra), radians(dec)
        p = _position(*_horizontal(cos(a)*cos(b),sin(a)*cos(b),sin(b),phi,lst))
        activity = rate*(1-distance)**2*sin(radians(p.alt))
        if activity > 0 and (best is None or activity > best[2]):
            best = name, p, activity
    return best


class MeteorPeak(NamedTuple):
    name: str
    peak: datetime
    zhr: int  # ideal rate, NOT a prediction of meteors visible from this site


@lru_cache(maxsize=4)
def _annual_peaks(year):
    origin = datetime(year, 1, 1, tzinfo=SF).timestamp()/86400 - 10957.5
    events = []
    for name, peak, _, _, _, rate in _SHOWERS:
        days = origin
        # First advance by the mean motion, then correct for orbital eccentricity.
        for i in range(4):
            delta = (peak - _solar_j2000(_orbit(days)[0], days)) % 360
            if i and delta > 180:
                delta -= 360
            days += delta*365.2422/360
        moment = datetime.fromtimestamp(round((days+10957.5)*1440)*60, SF)
        events.append(MeteorPeak(name, moment, rate))
    return tuple(events)


def meteor_calendar(day, zone=SF):
    """One cycle of nominal meteor maxima beginning on a local date.

    Peak times can vary by hours or more. Display the local date, not a
    purported precise minute, and check the radiant separately via Sky.shower.
    """
    events = _annual_peaks(day.year) + _annual_peaks(day.year+1)
    local = (e._replace(peak=e.peak.astimezone(zone)) for e in events)
    return tuple(e for e in local if e.peak.date() >= day)[:len(_SHOWERS)]


class MoonTimes(NamedTuple):
    rise: datetime | None
    set: datetime | None


class CoreWindow(NamedTuple):
    start: datetime
    end: datetime


def _crossings(day, start_hour, above, zone=SF):
    # Both bodies stay above/below the selected cutoffs for hours at these
    # latitudes. Search elapsed hours (even on 23/25-hour Pacific days),
    # then bisect each transition to a second. Do not compare wall clocks.
    start = datetime.combine(day, time(start_hour), zone)
    a = int(start.timestamp())
    end = int((start+timedelta(days=1)).timestamp())
    state = above(a/60)
    if state != above((a-1)/60):
        yield state, a
    for b in range(a+3600, end+3600, 3600):
        b = min(b,end)
        if above(b/60) != state:
            hi = b
            while hi-a > 1:
                mid = (a+hi)//2
                if above(mid/60) == state:
                    a = mid
                else:
                    hi = mid
            state = not state
            if hi < end:
                yield state, hi
        a = b


@lru_cache(maxsize=64)
def moon_times(day, station=0):
    """First rise and set on this local date; standard flat-horizon refraction."""
    rise = setting = None
    zone = station_zone(station)
    for up, seconds in _crossings(day, 0, lambda m: ephemeris(m, station).moon_up, zone):
        if up and rise is None:
            rise = datetime.fromtimestamp(seconds, zone)
        if not up and setting is None:
            setting = datetime.fromtimestamp(seconds, zone)
    return MoonTimes(rise, setting)


def milky_way(minute, station=0):
    """Geometric bearing and altitude of Sagittarius A* (J2000, ICRS)."""
    project_star = _j2000(*_observer(minute, station))
    a, b = radians(266.41684), radians(-29.00781)
    return project_star(cos(a)*cos(b), sin(a)*cos(b), sin(b))


@lru_cache(maxsize=64)
def core_window(day, station=0):
    """Local night beginning on day: core above 10° with Sun below −18°.

    Pure geometry, not a guarantee of dark skies. Intersect the intervals
    instead of sampling the combined predicate: the overlap can be very short.
    """
    zone = station_zone(station)
    edges = list(_crossings(day, 12, lambda m: ephemeris(m, station).sun.alt > -18, zone))
    # At high latitudes there may be no astronomical twilight crossings.
    if len(edges) != 2 or edges[0][0] or not edges[1][0]:
        return None
    dusk, dawn = (t for _, t in edges)
    start = dusk if milky_way(dusk/60, station).alt >= 10 else None
    for rising, t in _crossings(day, 12, lambda m: milky_way(m, station).alt >= 10, zone):
        if dusk < t < dawn:
            if rising:
                start = t
            else:
                dawn = t
                break
    if start is not None:
        return CoreWindow(datetime.fromtimestamp(start, zone), datetime.fromtimestamp(dawn, zone))


# Approximate view bearings for the illustrations, not surveyed camera poses.
_BEARINGS = (330, 75, 250, 270, 300, 0, 60, 75, 5, 70,
             45, 85, 235, 175, 350, 180, 355, 315, 165, 225)


def project(index, position):
    """Wide cylindrical camera tilted up 40°. Rotate *before* unrolling so
    stars near the zenith don't get stretched into horizontal streaks.
    """
    az = radians(position.az-_BEARINGS[index])
    alt = radians(position.alt)
    pitch = radians(40)
    right = sin(az)*cos(alt)
    front = cos(az)*cos(alt)
    up = sin(alt)*cos(pitch)-front*sin(pitch)
    depth = sin(alt)*sin(pitch)+front*cos(pitch)
    return round(200+109*atan2(right,depth)), round(47-101*asin(max(-1,min(1,up))))


def _j2000(days, phi, lst):
    # First-order J2000 precession (Meeus ch. 21). Fold the final rotation
    # about the polar axis into local sidereal time.
    z = radians(.640616*days/36525)
    theta = radians(.556753*days/36525)
    ct, st = cos(theta), sin(theta)
    cz, sz = cos(z), sin(z)

    def project_star(x, y, w):
        x, y = x*cz-y*sz, x*sz+y*cz
        return _position(*_horizontal(x*ct-w*st, y, w*ct+x*st, phi, lst-z))

    return project_star


@lru_cache(maxsize=6)
def stars(minute, station=0):
    project_star = _j2000(*_observer(minute, station))
    visible = []
    for hip, ra, dec, mag in _STARS:
        a, b = radians(ra), radians(dec)
        p = project_star(cos(a)*cos(b), sin(a)*cos(b), sin(b))
        if p.alt > 0:
            visible.append((hip,p,mag))
    return tuple(visible)


# JPL Solar System Dynamics, Approximate Positions of the Planets, table 1
# (https://ssd.jpl.nasa.gov/planets/approx_pos.html). J2000 elements and
# rates per Julian century, 1800–2050. a (AU), e, i, L, perihelion, node (°).
_ELEMENTS = {
    'Mercury': ((.38709927, .20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593),
                (.00000037, .00001906, -.00594749, 149472.67411175, .16047689, -.12534081)),
    'Venus': ((.72333566, .00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255),
              (.00000390, -.00004107, -.00078890, 58517.81538729, .00268329, -.27769418)),
    'Earth': ((1.00000261, .01671123, -.00001531, 100.46457166, 102.93768193, 0),
              (.00000562, -.00004392, -.01294668, 35999.37244981, .32327364, 0)),
    'Mars': ((1.52371034, .09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891),
             (.00001847, .00007882, -.00813131, 19140.30268499, .44441088, -.29257343)),
    'Jupiter': ((5.20288700, .04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909),
                (-.00011607, -.00013253, -.00183714, 3034.74612775, .21252668, .20469106)),
    'Saturn': ((9.53667594, .05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448),
               (-.00125060, -.00050991, .00193609, 1222.49362201, -.41897216, -.28867794)),
    'Uranus': ((19.18916464, .04725744, .77263783, 313.23810451, 170.95427630, 74.01692503),
               (-.00196176, -.00004397, -.00242939, 428.48202785, .40805281, .04240589)),
    'Neptune': ((30.06992276, .00859048, 1.77004347, -55.12002969, 44.96476227, 131.78422574),
                (.00026291, .00005105, .00035372, 218.45945325, -.32241464, -.00508664)),
}


def _heliocentric(name, t):
    a, e, inc, lon, peri, node = (v+t*dv for v, dv in zip(*_ELEMENTS[name]))
    mean = radians((lon-peri) % 360)
    ecc = mean
    for _ in range(4):
        ecc -= (ecc - e*sin(ecc) - mean)/(1 - e*cos(ecc))
    x, y = a*(cos(ecc)-e), a*sqrt(1-e*e)*sin(ecc)
    arg, inc, node = map(radians, (peri-node, inc, node))
    u, v = x*cos(arg)-y*sin(arg), x*sin(arg)+y*cos(arg)
    return (u*cos(node)-v*cos(inc)*sin(node), u*sin(node)+v*cos(inc)*cos(node), v*sin(inc))


# Approximate visual magnitudes (Meeus ch. 41). For the artwork only;
# no Saturn ring model, opposition surge or extreme crescent corrections.
_MAGNITUDES = {
    'Mercury': (-.42, .038, -.000273, .000002),
    'Venus': (-4.40, .0009, .000239, -.00000065),
    'Mars': (-1.52, .016, 0, 0),
    'Jupiter': (-9.40, .005, 0, 0),
    'Saturn': (-8.88, .044, 0, 0),
    'Uranus': (-7.19, 0, 0, 0),
    'Neptune': (-6.87, 0, 0, 0),
}


class Planet(NamedTuple):
    name: str
    position: Position
    magnitude: float

    def visible(self, sun_alt):
        """Conservative clear-sky naked-eye hint for the illustrated scenes."""
        return (self.position.alt >= 3 and self.magnitude < 4 and
                sun_alt < min(-3, -6-1.5*self.magnitude))


@lru_cache(maxsize=16)
def planets(minute, station=0):
    """All seven other planets, even in daylight and below the horizon."""
    days, phi, lst = _observer(minute, station)
    project_star = _j2000(days, phi, lst)
    t = (days + 69/86400)/36525
    earth = _heliocentric('Earth', t)  # Earth-Moon barycentre suffices here
    ob = radians(23.43928)
    result = []
    for name, (v, k, q, h) in _MAGNITUDES.items():
        # One light-time iteration, leaving Earth at observation time.
        delay = 0
        for _ in range(2):
            body = _heliocentric(name, t-delay)
            x, y, z = (p-e for p, e in zip(body, earth))
            dist = hypot(x, y, z)
            delay = dist/(173.14463*36525)
        p = project_star(x, y*cos(ob)-z*sin(ob), y*sin(ob)+z*cos(ob))
        r = hypot(*body)
        alpha = degrees(acos(max(-1, min(1, (r*r+dist*dist-hypot(*earth)**2)/(2*r*dist)))))
        mag = v + 5*log10(r*dist) + alpha*(k + alpha*(q + alpha*h))
        result.append(Planet(name, p, mag))
    return tuple(result)


# Meeus, Astronomical Algorithms, tables 47.A/B. Multiples of D, M, M′, F,
# then longitude (microdegrees) and range (metres), or latitude (microdegrees).
_LONGITUDE = (
    (0, 0, 1, 0, 6288774, -20905355), (2, 0, -1, 0, 1274027, -3699111),
    (2, 0, 0, 0, 658314, -2955968), (0, 0, 2, 0, 213618, -569925),
    (0, 1, 0, 0, -185116, 48888), (0, 0, 0, 2, -114332, -3149),
    (2, 0, -2, 0, 58793, 246158), (2, -1, -1, 0, 57066, -152138),
    (2, 0, 1, 0, 53322, -170733), (2, -1, 0, 0, 45758, -204586),
    (0, 1, -1, 0, -40923, -129620), (1, 0, 0, 0, -34720, 108743),
    (0, 1, 1, 0, -30383, 104755), (2, 0, 0, -2, 15327, 10321),
    (0, 0, 1, 2, -12528, 0), (0, 0, 1, -2, 10980, 79661),
    (4, 0, -1, 0, 10675, -34782), (0, 0, 3, 0, 10034, -23210),
    (4, 0, -2, 0, 8548, -21636), (2, 1, -1, 0, -7888, 24208),
    (2, 1, 0, 0, -6766, 30824), (1, 0, -1, 0, -5163, -8379),
    (1, 1, 0, 0, 4987, -16675), (2, -1, 1, 0, 4036, -12831),
    (2, 0, 2, 0, 3994, -10445), (4, 0, 0, 0, 3861, -11650),
    (2, 0, -3, 0, 3665, 14403), (0, 1, -2, 0, -2689, -7003),
    (2, 0, -1, 2, -2602, 0), (2, -1, -2, 0, 2390, 10056),
    (1, 0, 1, 0, -2348, 6322), (2, -2, 0, 0, 2236, -9884),
    (0, 1, 2, 0, -2120, 5751), (0, 2, 0, 0, -2069, 0),
    (2, -2, -1, 0, 2048, -4950), (2, 0, 1, -2, -1773, 4130),
    (2, 0, 0, 2, -1595, 0), (4, -1, -1, 0, 1215, -3958),
    (0, 0, 2, 2, -1110, 0), (3, 0, -1, 0, -892, 3258),
    (2, 1, 1, 0, -810, 2616), (4, -1, -2, 0, 759, -1897),
    (0, 2, -1, 0, -713, -2117), (2, 2, -1, 0, -700, 2354),
    (2, 1, -2, 0, 691, 0), (2, -1, 0, -2, 596, 0),
    (4, 0, 1, 0, 549, -1423), (0, 0, 4, 0, 537, -1117),
    (4, -1, 0, 0, 520, -1571), (1, 0, -2, 0, -487, -1739),
    (2, 1, 0, -2, -399, 0), (0, 0, 2, -2, -381, -4421),
    (1, 1, 1, 0, 351, 0), (3, 0, -2, 0, -340, 0),
    (4, 0, -3, 0, 330, 0), (2, -1, 2, 0, 327, 0),
    (0, 2, 1, 0, -323, 1165), (1, 1, -1, 0, 299, 0),
    (2, 0, 3, 0, 294, 0), (2, 0, -1, -2, 0, 8752),
)

_LATITUDE = (
    (0, 0, 0, 1, 5128122), (0, 0, 1, 1, 280602),
    (0, 0, 1, -1, 277693), (2, 0, 0, -1, 173237),
    (2, 0, -1, 1, 55413), (2, 0, -1, -1, 46271),
    (2, 0, 0, 1, 32573), (0, 0, 2, 1, 17198),
    (2, 0, 1, -1, 9266), (0, 0, 2, -1, 8822),
    (2, -1, 0, -1, 8216), (2, 0, -2, -1, 4324),
    (2, 0, 1, 1, 4200), (2, 1, 0, -1, -3359),
    (2, -1, -1, 1, 2463), (2, -1, 0, 1, 2211),
    (2, -1, -1, -1, 2065), (0, 1, -1, -1, -1870),
    (4, 0, -1, -1, 1828), (0, 1, 0, 1, -1794),
    (0, 0, 0, 3, -1749), (0, 1, -1, 1, -1565),
    (1, 0, 0, 1, -1491), (0, 1, 1, 1, -1475),
    (0, 1, 1, -1, -1410), (0, 1, 0, -1, -1344),
    (1, 0, 0, -1, -1335), (0, 0, 3, 1, 1107),
    (4, 0, 0, -1, 1021), (4, 0, -1, 1, 833),
    (0, 0, 1, -3, 777), (4, 0, -2, 1, 671),
    (2, 0, 0, -3, 607), (2, 0, 2, -1, 596),
    (2, -1, 1, -1, 491), (2, 0, -2, 1, -451),
    (0, 0, 3, -1, 439), (2, 0, 2, 1, 422),
    (2, 0, -3, -1, 421), (2, 1, -1, 1, -366),
    (2, 1, 0, 1, -351), (4, 0, 0, 1, 331),
    (2, -1, 1, 1, 315), (2, -2, 0, -1, 302),
    (0, 0, 1, 3, -283), (2, 1, 1, -1, -229),
    (1, 1, 0, -1, 223), (1, 1, 0, 1, 223),
    (0, 1, -2, -1, -220), (2, 1, -1, -1, -220),
    (1, 0, 1, 1, -185), (2, -1, -2, -1, 181),
    (0, 1, 2, 1, -177), (4, 0, -2, -1, 176),
    (4, -1, -1, -1, 166), (1, 0, 1, -1, -164),
    (4, 0, 1, -1, 132), (1, 0, -1, -1, -119),
    (4, -1, 0, -1, 115), (2, -2, 0, 1, 107),
)

# HIP identifiers; each path traces part of a familiar asterism.
FIGURES = {
    'Orion': ((27989, 25336, 25930, 24436), (27989, 26727, 27366), (25930, 26311, 26727)),
    'Big Dipper': ((67301, 65378, 62956, 59774, 58001, 53910, 54061, 59774),),
    'Little Dipper': ((11767, 85822, 82080, 77055, 79822, 75097, 72607, 77055),),
    'Cassiopeia': ((746, 3179, 4427, 6686, 8886),),
    'Northern Cross': ((102098, 100453, 95947), (97165, 100453, 102488)),
    'Leo': ((49669, 49583, 50583, 54872, 57632, 54879, 49669), (50583, 50335, 48455, 47908)),
    'Pegasus and Andromeda': ((677, 1067, 113963, 113881, 677, 3092, 5447, 9640),),
    'Scorpius': ((78401, 78265, 80763, 82396, 82514, 82729, 84143, 86228, 85927),),
    'Gemini': ((30343, 32246, 34693, 36850, 37826, 35550, 34088, 31681, 32362),),
    'Sagittarius': ((90185, 88635, 89931, 90496, 92041, 92855, 93864, 93506, 90185),
                    (89931, 92041, 93506)),
    'Taurus': ((25428, 20889, 20455, 20205, 20894, 21421, 26451),),
}

# XHIP (Anderson & Francis 2012, VizieR V/137D via d3-celestial stars.6).
# HIP, J2000 RA and Dec in degrees, visual magnitude. V <= 3.7 plus figure
# stars; omit stars permanently below the horizon in San Francisco.
_STARS = (
    (677, 2.1, 29.09, 2.07), (746, 2.29, 59.15, 2.28), (1067, 3.31, 15.18, 2.83),
    (1562, 4.86, -8.82, 3.56), (2081, 6.57, -42.31, 2.4), (2920, 9.24, 53.9, 3.69),
    (3092, 9.83, 30.86, 3.27), (3179, 10.13, 56.54, 2.24), (3419, 10.9, -17.99, 2.04),
    (3821, 12.28, 57.82, 3.46), (4427, 14.18, 60.72, 2.15), (5165, 16.52, -46.72, 3.32),
    (5364, 17.15, -10.18, 3.46), (5447, 17.43, 35.62, 2.07), (6537, 21.01, -8.18, 3.6),
    (6686, 21.45, 60.24, 2.66), (6867, 22.09, -43.32, 3.41), (7097, 22.87, 15.35, 3.62),
    (7607, 24.5, 48.63, 3.59), (8102, 26.02, -15.94, 3.49), (8796, 28.27, 29.58, 3.42),
    (8886, 28.6, 63.67, 3.35), (8903, 28.66, 20.81, 2.64), (9007, 28.99, -51.61, 3.69),
    (9640, 30.97, 42.33, 2.1), (9884, 31.79, 23.46, 2.01), (10064, 32.39, 34.99, 3),
    (10602, 34.13, -51.51, 3.56), (11767, 37.95, 89.26, 1.97), (12706, 40.83, 3.24, 3.47),
    (13209, 42.5, 27.26, 3.61), (13847, 44.57, -40.3, 2.88), (14135, 45.57, 4.09, 2.54),
    (14328, 46.2, 53.51, 2.91), (14354, 46.29, 38.84, 3.32), (14576, 47.04, 40.96, 2.09),
    (15474, 49.88, -21.76, 3.7), (15863, 51.08, 49.86, 1.79), (15900, 51.2, 9.03, 3.61),
    (17358, 55.73, 47.79, 3.01), (17378, 55.81, -9.76, 3.52), (17702, 56.87, 24.11, 2.85),
    (17847, 57.29, 24.05, 3.62), (18246, 58.53, 31.88, 2.84), (18532, 59.46, 40.01, 2.9),
    (18543, 59.51, -13.51, 2.97), (18724, 60.17, 12.49, 3.41), (20042, 64.47, -33.8, 3.55),
    (20205, 64.95, 15.63, 3.65), (20455, 65.73, 17.54, 3.77), (20889, 67.15, 19.18, 3.53),
    (20894, 67.17, 15.87, 3.4), (21421, 68.98, 16.51, 0.87), (22449, 72.46, 6.96, 3.19),
    (22549, 72.8, 5.61, 3.68), (23015, 74.25, 33.17, 2.69), (23416, 75.49, 43.82, 3.03),
    (23453, 75.62, 41.08, 3.69), (23685, 76.37, -22.37, 3.19), (23767, 76.63, 41.23, 3.18),
    (23875, 76.96, -5.09, 2.78), (24305, 78.23, -16.21, 3.29), (24436, 78.63, -8.2, 0.18),
    (24608, 79.17, 46, 0.08), (24674, 79.4, -6.84, 3.59), (25281, 81.12, -2.4, 3.35),
    (25336, 81.28, 6.35, 1.64), (25428, 81.57, 28.61, 1.65), (25606, 82.06, -20.76, 2.81),
    (25930, 83, -0.3, 2.25), (25985, 83.18, -17.82, 2.58), (26207, 83.78, 9.93, 3.39),
    (26241, 83.86, -5.91, 2.75), (26311, 84.05, -1.2, 1.69), (26451, 84.41, 21.14, 2.97),
    (26634, 84.91, -34.07, 2.65), (26727, 85.19, -1.94, 1.74), (27072, 86.12, -22.45, 3.59),
    (27288, 86.74, -14.82, 3.55), (27366, 86.94, -9.67, 2.07), (27628, 87.74, -35.77, 3.12),
    (27989, 88.79, 7.41, 0.45), (28360, 89.88, 44.95, 1.9), (28380, 89.93, 37.21, 2.65),
    (29655, 93.72, 22.51, 3.31), (30122, 95.08, -30.06, 3.02), (30324, 95.67, -17.96, 1.98),
    (30343, 95.74, 22.51, 2.87), (30438, 95.99, -52.7, -0.62), (31681, 99.43, 16.4, 1.93),
    (31685, 99.44, -43.2, 3.17), (32246, 100.98, 25.13, 3.06), (32349, 101.29, -16.72, -1.44),
    (32362, 101.32, 12.9, 3.35), (32759, 102.46, -32.51, 3.5), (32768, 102.48, -50.61, 2.94),
    (33018, 103.2, 33.96, 3.6), (33579, 104.66, -28.97, 1.5), (33856, 105.43, -27.93, 3.49),
    (33977, 105.76, -23.83, 3.02), (34088, 106.03, 20.57, 4.01), (34444, 107.1, -26.39, 1.83),
    (34693, 107.78, 30.25, 4.41), (35264, 109.29, -37.1, 2.71), (35350, 109.52, 16.54, 3.58),
    (35550, 110.03, 21.98, 3.5), (35904, 111.02, -29.3, 2.45), (36188, 111.79, 8.29, 2.89),
    (36377, 112.31, -43.3, 3.25), (36850, 113.65, 31.89, 1.58), (37279, 114.83, 5.22, 0.4),
    (37740, 116.11, 24.4, 3.57), (37819, 116.31, -37.97, 3.62), (37826, 116.33, 28.03, 1.16),
    (38170, 117.32, -24.86, 3.34), (38827, 119.19, -52.98, 3.46), (39429, 120.9, -40, 2.21),
    (39757, 121.89, -24.3, 2.83), (39953, 122.38, -47.34, 1.75), (40526, 124.13, 9.19, 3.53),
    (41704, 127.57, 60.72, 3.35), (42536, 130.07, -52.92, 3.6), (42828, 130.9, -33.19, 3.68),
    (43109, 131.69, 6.42, 3.38), (43813, 133.85, 5.95, 3.11), (44127, 134.8, 48.04, 3.12),
    (44471, 135.91, 47.16, 3.57), (44816, 137, -43.43, 2.23), (45860, 140.26, 34.39, 3.14),
    (46390, 141.9, -8.66, 1.99), (46651, 142.68, -40.47, 3.6), (46733, 142.88, 63.06, 3.65),
    (46853, 143.21, 51.68, 3.17), (47508, 145.29, 9.89, 3.52), (47908, 146.46, 23.77, 2.97),
    (48455, 148.19, 26.01, 3.88), (49583, 151.83, 16.76, 3.48), (49669, 152.09, 11.97, 1.36),
    (49841, 152.65, -12.35, 3.61), (50335, 154.17, 23.42, 3.43), (50372, 154.27, 42.91, 3.45),
    (50583, 154.99, 19.84, 2.01), (50801, 155.58, 41.5, 3.06), (52727, 161.69, -49.42, 2.69),
    (52943, 162.41, -16.19, 3.11), (53910, 165.46, 56.38, 2.34), (54061, 165.93, 61.75, 1.81),
    (54539, 167.42, 44.5, 3), (54872, 168.53, 20.52, 2.56), (54879, 168.56, 15.43, 3.33),
    (55219, 169.62, 33.09, 3.49), (55282, 169.84, -14.78, 3.56), (56343, 173.25, -31.86, 3.54),
    (57399, 176.51, 47.78, 3.69), (57632, 177.26, 14.57, 2.14), (57757, 177.67, 1.76, 3.59),
    (58001, 178.46, 53.69, 2.41), (59196, 182.09, -50.72, 2.58), (59316, 182.53, -22.62, 3.02),
    (59774, 183.86, 57.03, 3.32), (59803, 183.95, -17.54, 2.58), (60965, 187.47, -16.52, 2.94),
    (61359, 188.6, -23.4, 2.65), (61932, 190.38, -48.96, 2.2), (61941, 190.42, -1.45, 2.74),
    (62956, 193.51, 55.96, 1.76), (63090, 193.9, 3.4, 3.39), (63125, 194.01, 38.32, 2.89),
    (63608, 195.54, 10.96, 2.85), (64962, 199.73, -23.17, 2.99), (65109, 200.15, -36.71, 2.75),
    (65378, 200.98, 54.93, 2.23), (65474, 201.3, -11.16, 0.98), (66249, 203.67, -0.6, 3.38),
    (67301, 206.89, 49.31, 1.85), (67464, 207.38, -41.69, 3.41), (67472, 207.4, -42.47, 3.47),
    (67927, 208.67, 18.4, 2.68), (68002, 208.88, -47.29, 2.55), (68756, 211.1, 64.38, 3.67),
    (68895, 211.59, -26.68, 3.25), (68933, 211.67, -36.37, 2.06), (69673, 213.92, 19.18, -0.05),
    (69996, 214.85, -46.06, 3.55), (71053, 217.96, 30.37, 3.57), (71075, 218.02, 38.31, 3.04),
    (71352, 218.88, -42.16, 2.33), (71860, 220.48, -47.39, 2.3), (72105, 221.25, 27.07, 2.35),
    (72607, 222.68, 74.16, 2.07), (72622, 222.72, -16.04, 2.75), (73273, 224.63, -43.13, 2.68),
    (73334, 224.79, -42.1, 3.13), (73555, 225.49, 40.39, 3.49), (73714, 226.02, -25.28, 3.25),
    (74395, 228.07, -52.1, 3.41), (74666, 228.88, 33.31, 3.46), (74785, 229.25, -9.38, 2.61),
    (75097, 230.18, 71.83, 3), (75141, 230.34, -40.65, 3.22), (75177, 230.45, -36.26, 3.57),
    (75264, 230.67, -44.69, 3.37), (75458, 231.23, 58.97, 3.29), (75695, 231.96, 29.11, 3.66),
    (76267, 233.67, 26.71, 2.22), (76297, 233.79, -41.17, 2.8), (76470, 234.26, -28.14, 3.6),
    (76600, 234.66, -29.78, 3.66), (77055, 236.01, 77.79, 4.29), (77070, 236.07, 6.43, 2.63),
    (77233, 236.55, 15.42, 3.65), (77516, 237.41, -3.43, 3.54), (78265, 239.71, -26.11, 2.89),
    (78384, 240.03, -38.4, 3.42), (78401, 240.08, -22.62, 2.29), (78820, 241.36, -19.81, 2.56),
    (79593, 243.59, -3.69, 2.73), (79822, 244.38, 75.76, 4.95), (79882, 244.58, -4.69, 3.23),
    (80112, 245.3, -25.59, 2.9), (80331, 246, 61.51, 2.73), (80763, 247.35, -26.43, 1.06),
    (80816, 247.56, 21.49, 2.78), (81266, 248.97, -28.22, 2.82), (81377, 249.29, -10.57, 2.54),
    (81693, 250.32, 31.6, 2.81), (81833, 250.72, 38.92, 3.48), (82080, 251.49, 82.04, 4.21),
    (82396, 252.54, -34.29, 2.29), (82514, 252.97, -38.05, 3), (82545, 253.08, -38.02, 3.56),
    (82729, 253.65, -42.36, 3.62), (83000, 254.42, 9.38, 3.19), (83895, 257.2, 65.71, 3.17),
    (84012, 257.59, -15.72, 2.43), (84143, 258.04, -43.24, 3.32), (84345, 258.66, 14.39, 2.78),
    (84379, 258.76, 24.84, 3.12), (84380, 258.76, 36.81, 3.16), (84970, 260.5, -25, 3.27),
    (85670, 262.61, 52.3, 2.79), (85696, 262.69, -37.3, 2.7), (85792, 262.96, -49.88, 2.84),
    (85822, 263.05, 86.59, 4.35), (85927, 263.4, -37.1, 1.62), (86032, 263.73, 12.56, 2.08),
    (86228, 264.33, -43, 1.86), (86263, 264.4, -15.4, 3.54), (86670, 265.62, -39.03, 2.39),
    (86742, 265.87, 4.57, 2.76), (86974, 266.61, 27.72, 3.42), (87073, 266.9, -40.13, 2.99),
    (87261, 267.46, -37.04, 3.19), (87833, 269.15, 51.49, 2.24), (87933, 269.44, 29.25, 3.7),
    (88048, 269.76, -9.77, 3.32), (88635, 271.45, -30.42, 2.98), (88714, 271.66, -50.09, 3.65),
    (89642, 274.41, -36.76, 3.1), (89931, 275.25, -29.83, 2.72), (89937, 275.26, 72.73, 3.55),
    (89962, 275.33, -2.9, 3.23), (90185, 276.04, -34.38, 1.79), (90422, 276.74, -45.97, 3.49),
    (90496, 276.99, -25.42, 2.82), (91262, 279.23, 38.78, 0.03), (92041, 281.41, -26.99, 3.17),
    (92420, 282.52, 33.36, 3.52), (92855, 283.82, -26.3, 2.05), (93085, 284.43, -21.11, 3.52),
    (93194, 284.74, 32.69, 3.25), (93506, 285.65, -29.88, 2.6), (93747, 286.35, 13.86, 2.99),
    (93805, 286.56, -4.88, 3.43), (93864, 286.74, -27.67, 3.32), (94141, 287.44, -21.02, 2.88),
    (94376, 288.14, 67.66, 3.07), (95501, 291.37, 3.11, 3.36), (95947, 292.68, 27.96, 3.05),
    (97165, 296.24, 45.13, 2.86), (97278, 296.56, 10.61, 2.72), (97365, 296.85, 18.53, 3.68),
    (97649, 297.7, 8.87, 0.76), (98337, 299.69, 19.49, 3.51), (99473, 302.83, -0.82, 3.24),
    (100064, 304.51, -12.54, 3.58), (100345, 305.25, -14.78, 3.05), (100453, 305.56, 40.26, 2.23),
    (101769, 309.39, 14.6, 3.64), (101772, 309.39, -47.29, 3.11), (102098, 310.36, 45.28, 1.25),
    (102422, 311.32, 61.84, 3.41), (102488, 311.55, 33.97, 2.48), (104732, 318.23, 30.23, 3.21),
    (105199, 319.64, 62.59, 2.45), (106032, 322.17, 70.56, 3.23), (106278, 322.89, -5.57, 2.9),
    (106985, 325.02, -16.66, 3.69), (107315, 326.05, 9.88, 2.38), (107556, 326.76, -16.13, 2.85),
    (108085, 328.48, -37.36, 3), (109074, 331.45, -0.32, 2.95), (109268, 332.06, -46.96, 1.73),
    (109427, 332.55, 6.2, 3.52), (109492, 332.71, 58.2, 3.39), (110960, 337.21, -0.02, 3.65),
    (112029, 340.37, 10.83, 3.41), (112122, 340.67, -46.88, 2.07), (112158, 340.75, 30.22, 2.93),
    (112623, 342.14, -51.32, 3.49), (112724, 342.42, 66.2, 3.5), (112748, 342.5, 24.6, 3.51),
    (113136, 343.66, -15.82, 3.27), (113368, 344.41, -29.62, 1.17), (113726, 345.48, 42.33, 3.62),
    (113881, 345.94, 28.08, 2.44), (113963, 346.19, 15.21, 2.49), (114341, 347.36, -21.17, 3.68),
    (114971, 349.29, 3.28, 3.7), (116727, 354.84, 77.63, 3.21),
)
