"""San Francisco solar clock and grayscale skies for the living landscapes."""
from datetime import datetime, timedelta
from functools import lru_cache
from math import acos, cos, hypot, pi, radians, sin, sqrt
from random import Random

from PIL import Image, ImageChops, ImageDraw

import celestial

_SIZE = (400, 240)
_MIN = timedelta(minutes=1)


@lru_cache(maxsize=4)
def _solar(day, tz):
    # NOAA fractional-year approximation at SF, including horizon refraction.
    noon = datetime(day.year, day.month, day.day, 12, tzinfo=tz)
    g = 2*pi*(day.timetuple().tm_yday - 1)/365
    eq = 229.18*(.000075 + .001868*cos(g) - .032077*sin(g)
                 - .014615*cos(2*g) - .040849*sin(2*g))
    dec = (.006918 - .399912*cos(g) + .070257*sin(g) - .006758*cos(2*g)
           + .000907*sin(2*g) - .002697*cos(3*g) + .00148*sin(3*g))
    lat = radians(37.775)
    arc = acos((cos(radians(90.833)) - sin(lat)*sin(dec))/(cos(lat)*cos(dec)))
    transit = noon + noon.utcoffset() + (4*122.419 - eq)*_MIN
    span = (720*arc/pi)*_MIN
    return transit - span, transit + span


def solar(when):
    """Approximate SF sunrise and sunset for an aware local datetime, offline."""
    return _solar(when.date(), when.tzinfo)


def _intervals(when, sunrise, sunset):
    if sunrise is None or sunset is None:
        rise, setting = solar(when)
        sunrise, sunset = sunrise or rise, sunset or setting
    midday = sunrise + (sunset - sunrise)/2
    return (('dawn', sunrise - 35*_MIN, sunrise + 45*_MIN),
            ('morning', sunrise + 45*_MIN, midday),
            ('afternoon', midday, sunset - 60*_MIN),
            ('sunset', sunset - 60*_MIN, sunset),
            ('twilight', sunset, sunset + 45*_MIN))


def phase(when, sunrise=None, sunset=None):
    """Local light period; use the day's SF ephemeris for missing events."""
    for name, start, end in _intervals(when, sunrise, sunset):
        if start <= when < end:
            return name
    return 'night'


def moon_fraction(when):
    """Synodic phase (not illuminated area), from geocentric elongation."""
    return celestial.ephemeris(int(when.timestamp()//60)).phase


# Keyframes: luminance at sky heights 0, 40, 85, 135, then halo strength.
# A fixed 4x4 screen follows a contrast pass in living_bay: <42 is black,
# >214 white. Reserve both ends for silhouettes and the celestial disks.
_NIGHT = (3, 13, 75, 190, 0)
_FIRST = (59, 108, 191, 227, 53)
_NOON = (129, 164, 208, 235, 19)
_LAST = (86, 129, 192, 233, 38)
_DUSK = (34, 65, 142, 211, 76)
_LIGHT = {'dawn': (_NIGHT, _FIRST), 'morning': (_FIRST, _NOON),
          'afternoon': (_NOON, _LAST), 'sunset': (_LAST, _DUSK),
          'twilight': (_DUSK, _NIGHT), 'night': (_NIGHT, _NIGHT)}

# Each opening has a different skyline below its nominal center. Keep the
# arc small in the canopy and cable car wires; let it fall farther over water.
# (horizontal excursion, distance down to the low sun, disk radius)
_ARCS = ((10, 34, 16), (6, 18, 15), (4, 38, 16), (5, 34, 16),
         (6, 25, 15), (4, 17, 13), (8, 36, 16), (6, 25, 15),
         (3, 14, 13), (6, 26, 15), (8, 30, 16), (9, 28, 16)) + ((7, 24, 15),)*8


@lru_cache(maxsize=32)
def _gradient(values):
    strip = Image.new('L', (1, 240), values[-1])
    for a, b, lo, hi in zip((0,40,85), (40,85,135), values, values[1:]):
        for y in range(a,b):
            strip.putpixel((0,y), round(lo + (hi-lo)*(y-a)/(b-a)))
    return strip.resize(_SIZE, Image.Resampling.NEAREST)


@lru_cache(maxsize=4)
def _glow(width, height):
    return Image.radial_gradient('L').point(
        lambda v: round(255*max(0, 1-v/175)**2)
    ).resize((width, height))


def _moon(draw, x, y, r, lunar):
    # The projected terminator is an ellipse. Waxing lights the right limb
    # in the northern hemisphere; waning reverses it.
    draw.ellipse((x-r,y-r,x+r,y+r), fill=9)
    side = 1 if lunar < .5 else -1
    terminator = cos(2*pi*lunar)
    for row in range(-r,r+1):
        limb = sqrt((r+.4)**2 - row**2)
        edge = round(limb*terminator)
        if edge < round(limb):
            draw.line((x+side*edge,y+row,x+side*round(limb),y+row),fill=255)


def _sun(draw, x, y, r, low):
    draw.ellipse((x-r,y-r,x+r,y+r), fill=255, outline=10)
    if low:
        # Narrow cuts at the lower limb evoke the oblique atmospheric light.
        for dy, length in ((r-7, r-1), (r-3, r-3)):
            draw.line((x-length,y+dy,x+length,y+dy), fill=41)
    else:
        for a in range(0,360,45):
            dx,dy = cos(radians(a)),sin(radians(a))
            draw.line([(round(x+dx*j),round(y+dy*j)) for j in (r+4,r+7)],fill=5)


_FEATURED = {hip for paths in celestial.FIGURES.values() for path in paths for hip in path}


def _stars(im, index, minute, station, sun_alt):
    draw = ImageDraw.Draw(im)
    points = {}
    for hip, pos, mag in celestial.stars(minute, station):
        x,y = celestial.project(index, pos)
        if not (1 <= x < 399 and 1 <= y < 98):
            continue
        if im.getpixel((x,y)) > 103 or sun_alt > -3-mag*1.7:
            continue
        points[hip] = (x,y,mag)
    # Just a few points of starlight along the familiar paths. No solid
    # lines across the sky, or chords between stars split by the horizon.
    if sun_alt < -10:
        for paths in celestial.FIGURES.values():
            for path in paths:
                for a,b in zip(path,path[1:]):
                    if a not in points or b not in points:
                        continue
                    x,y,_ = points[a]
                    u,v,_ = points[b]
                    length = hypot(u-x,v-y)
                    if length < 45:
                        for k in range(3,round(length)-2,3):
                            draw.point((round(x+(u-x)*k/length),round(y+(v-y)*k/length)),fill=131)
    for hip,(x,y,mag) in points.items():
        featured = hip in _FEATURED
        if mag < 1.4 or featured and mag < 3:
            tone = 239 if mag < 1.4 else 154
            draw.line((x-1,y,x+1,y),fill=tone)
            draw.line((x,y-1,x,y+1),fill=tone)
        draw.point((x,y),fill=255 if featured or mag < 3 else 201)
    # Planet light is steady, a little rounder than the pinprick stars.
    # Draw on the same plate, behind clouds, the lunar disk and silhouettes.
    for body in celestial.planets(minute, station):
        if not body.visible(sun_alt):
            continue
        x, y = celestial.project(index, body.position)
        if not (3 <= x < 397 and 3 <= y < 98) or im.getpixel((x,y)) > 125:
            continue
        if body.magnitude < -1.5:
            draw.line((x-2,y,x+2,y), fill=204)
            draw.line((x,y-2,x,y+2), fill=204)
        draw.rectangle((x-1,y-1,x+1,y+1), fill=227 if body.magnitude < 0 else 158)
        draw.ellipse((x-1,y-1,x+1,y+1), fill=255)


@lru_cache(maxsize=6)
def overhead(index, minute, station):
    """Extra 24 rows of catalog sky, padded horizontally for handheld pans."""
    strip=Image.new('L',(480,24),_NIGHT[0])
    d=ImageDraw.Draw(strip)
    altitude=celestial.ephemeris(minute,station).sun.alt
    for hip,pos,mag in celestial.stars(minute,station):
        x,y=celestial.project(index,pos)
        if not -24<=y<0 or altitude>-3-mag*1.7:
            continue
        x,y=x+40,y+24
        if mag<1.4 or hip in _FEATURED and mag<3:
            d.line((x-1,y,x+1,y),188)
            d.line((x,y-1,x,y+1),188)
        d.point((x,y),255 if hip in _FEATURED or mag<3 else 201)
    return strip


def _lunar_disk(im, center, arc, state):
    if not state.moon_up or state.lit < .007:
        return
    # The art has narrow openings between the two text panels. Compress
    # the lunar track into each opening, retaining E -> W and altitude.
    dx, drop, r = arc
    x,y = center
    az = radians(state.moon.az)
    x -= round((dx+11)*sin(az))
    y += round(drop*(1-sin(radians(max(0,state.moon.alt)))))
    r = min(15,r)
    # Move toward a smaller daytime disk through civil twilight, out of
    # the way of the large sun icon. Fade the unlit hemisphere into blue sky.
    daylight = min(1, max(0,(state.sun.alt+6)/6))
    if state.lit < .22*daylight:
        return
    r -= round((r-8)*daylight)
    x += round((-28 if state.phase < .5 else 28)*daylight)
    if daylight < 1 and state.lit > .04:
        strength = (1-daylight)*state.lit*(.08 if state.lunar else .32)
        halo = _glow(142,142).point(lambda v:v*strength)
        im.paste(ImageChops.add(im.crop((x-71,y-71,x+71,y+71)),halo),(x-71,y-71))
    pixels = im.load()
    # Illuminate the visible hemisphere from the local direction of the
    # Sun, including the parallactic tilt of a low crescent.
    c,s = cos(state.tilt),sin(state.tilt)
    z = 2*state.lit-1
    sideways = sqrt(max(0,1-z*z))
    shadow = state.lunar
    for j in range(-r,r+1):
        for i in range(-r,r+1):
            depth = (r+.4)**2-i*i-j*j
            if depth < 0:
                continue
            value = round(9+(pixels[x+i,y+j]-9)*daylight)
            if sideways*(i*c+j*s)+z*sqrt(depth) > 0:
                value = 255
                if shadow:
                    edge = hypot(i/r-shadow.x,j/r-shadow.y)-shadow.radius
                    value = round(max(88,min(255,150+edge*230)))
            pixels[x+i,y+j] = value


def _eclipsed_sun(im, x, y, r, shadow):
    pixels = im.load()
    for j in range(-r,r+1):
        for i in range(-r,r+1):
            if i*i+j*j <= r*r:
                covered = hypot(i/r-shadow.x,j/r-shadow.y) <= shadow.radius
                pixels[x+i,y+j] = 9 if covered else 255


@lru_cache(maxsize=24)
def _plate(index, center, period, step, clouded, lunar, minute=None, station=0):
    p = step/100
    start, end = _LIGHT[period]
    *levels, strength = (round(a+(b-a)*p) for a,b in zip(start,end))
    im = _gradient(tuple(levels)).copy()
    if clouded:
        return im
    state = celestial.ephemeris(minute,station) if minute is not None else None
    if state and state.solar:
        factor = 1 - .65*min(1,state.solar.magnitude)**2
        im = im.point(lambda v:v*factor)
    x, y = center
    dx, drop, r = _ARCS[index]
    low = {'dawn': 1-.75*p, 'morning': .25*(1-p), 'afternoon': .25*p,
           'sunset': .25+.75*p, 'twilight': 1, 'night': 0}[period]
    if period == 'night':
        strength = round(82*sin(pi*lunar)**2)
    else:
        x += round(dx*low*(-1 if period in ('dawn','morning') else 1))
        y += round(drop*low)
    if strength:
        w,h = (142,142) if period == 'night' else (288,162)
        halo = Image.new('L', _SIZE)
        halo.paste(_glow(w,h).point(lambda v: v*strength/255), (x-w//2,y-h//2))
        im = ImageChops.add(im,halo)
    draw = ImageDraw.Draw(im)
    if state:
        if period in ('night','twilight','dawn'):
            _stars(im,index,minute,station,state.sun.alt)
        if not state.solar:
            _lunar_disk(im,center,_ARCS[index],state)
    elif period in ('night', 'twilight', 'dawn'):
        rng = Random(448 + index)
        for i in range(85):
            sx, sy = rng.randrange(400), rng.randrange(2,97)
            if im.getpixel((sx,sy)) > 87 or (sx-x)**2 + (sy-y)**2 < (r+5)**2:
                continue
            draw.point((sx,sy),fill=255)
            if i % 13 == 0:
                draw.line((sx-1,sy,sx+1,sy),fill=227)
                draw.line((sx,sy-1,sx,sy+1),fill=227)
    if period == 'night':
        if not state:
            _moon(draw,x,y,min(15,r),lunar)
    elif period != 'twilight':
        # Reveal the limb at sunrise and let it sink away at sunset, even
        # where the landscape does not reach the safe area for the disk.
        visible = {'dawn': (p-.4)*5, 'sunset': (1-p)*5}.get(period, 1)
        if visible > 0:
            horizon = y-r + round((2*r+1)*visible)
            below = (x-r,horizon,x+r+1,y+r+1)
            if visible < 1:
                haze = im.crop(below)
            if state and state.solar:
                _eclipsed_sun(im,x,y,r,state.solar)
            else:
                _sun(draw,x,y,r,period in ('dawn','sunset'))
            if visible < 1:
                im.paste(haze,below)
    return im


def _meteor(im, t, center):
    # Travel through the open space between the moon and the clock masks.
    age = (t+109) % 163
    if age >= 1:
        return
    direction = 1 if center[0] > 218 else -1
    x = center[0] - direction*round(94 - age*74)
    y = round(6+age*30)
    draw = ImageDraw.Draw(im)
    for k in range(min(29,round(age*74))):
        v = round(255*(1-k/29)*min(1,(1-age)*6))
        pos = (x-direction*k,y-round(k*.4))
        if 0 <= pos[0] < 400 and 0 <= pos[1] < 240 and v > im.getpixel(pos):
            draw.point(pos,fill=v)


def _shower(im, index, t, state):
    _, radiant, rate = state.shower
    rate *= 1-.65*state.lit if state.moon_up else 1
    cycle, age = divmod(t, max(5, 520/max(.1,rate)))
    if age >= .85:
        return
    rng = Random(int(cycle)+index*10009)
    rx,ry = celestial.project(index,radiant)
    x,y = rng.randrange(45,355), rng.randrange(14,68)
    length = max(1,hypot(x-rx,y-ry))
    for k in range(32):
        dist = age*89-k-21
        point = round(x+(x-rx)*dist/length), round(y+(y-ry)*dist/length)
        if 0 <= point[0] < 400 and 0 <= point[1] < 95:
            v = round((255-k*7)*min(1,age*8,(.85-age)*6))
            if v > im.getpixel(point):
                im.putpixel(point,v)


def sky(index, center, when, sunrise, sunset, period, clouded, t, demo=False, station=0):
    """Return a fresh L plate, safe to mutate beneath clouds and foregrounds."""
    step = 0
    if not demo:
        when = when.replace(second=0, microsecond=0)
    minute = None if demo or clouded else int(when.timestamp()//60)
    lunar = .5 if demo and period == 'night' else 0
    if period != 'night':
        for name,start,end in _intervals(when, sunrise, sunset):
            if name == period:
                if demo or not start <= when < end:
                    step = round(min(1, max(0,t/10))*100) if demo else 60
                else:
                    step = round(100*(when-start)/(end-start))
                break
    im = _plate(index, tuple(center), period, step, clouded, lunar, minute, station).copy()
    if period == 'night' and not clouded:
        _meteor(im,t,center)
        if not demo:
            state = celestial.ephemeris(minute,station)
            if state.shower:
                _shower(im,index,t,state)
    return im
