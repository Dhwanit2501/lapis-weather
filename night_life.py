"""After dark on the California plates, in luminance before camera and screen.

The local clock supplies occupancy and observing conditions. Only t (elapsed
seconds) moves things: no per-frame state, catch-up loops or wall-clock jitter.
"""
from functools import lru_cache
from math import cos, hypot, pi, radians, sin, sqrt
from random import Random

from PIL import Image, ImageChops, ImageDraw

import celestial


# The existing engravings switch off groups at whole-hour boundaries. Recover
# just their switchable panes so we can instead stagger individual households.
# Keep clear of street lamps, the cable car and the swinging lanterns.
_DISTRICTS = (0, 1, 2, 6, 7, 8, 9, 14, 15, 16, 18, 19)
_SHOPS = (15, 16, 19)


def _panes(index):
    if index == 0:
        mask = Image.new('L', (400, 240))
        for j in range(46):
            mask.putpixel((105+j*31 % 125, 142+j*11 % 9), 255)
        return mask
    if index in (1, 2, 6):
        from daily_motion import _windows
        mask = _windows(index, 11).copy()
        if index == 2:  # ripples on the far side of Sutro
            mask.paste(0, (270, 0, 400, 134))
        return mask
    if index == 7:
        from lombard_art import _plate
        on, off = (_plate(True, level, True)[0] for level in (0, 11))
    elif index == 8:
        from cable_car_art import _plate
        on, off = (_plate(True, True, level, True)[0] for level in (0, 11))
    elif index == 9:
        from twin_peaks_art import _view
        on, off = (_view(True, level)[0] for level in (0, 11))
    elif index in (14, 16):
        from waterfront_art import _plate
        on, off = (_plate(index, dark, False).getchannel('L') for dark in (True, False))
    elif index == 15:
        from city_art import _plate
        on, off = (_plate(index, dark, False) for dark in (True, False))
    else:
        from getaway_art import _plate
        on, off = (_plate(index, dark, False) for dark in (True, False))
    cutoff = 60 if index == 19 else 190
    mask = ImageChops.subtract(on, off).point(lambda p: 255 if p >= cutoff else 0)
    d = ImageDraw.Draw(mask)
    if index == 8:
        d.rectangle((51, 0, 286, 239), 0)
    elif index == 14:  # not the lighthouse
        d.rectangle((0, 0, 399, 79), 0)
    elif index == 15:
        d.rectangle((46, 0, 380, 239), 0)
        d.rectangle((0, 65, 399, 123), 0)
        d.rectangle((0, 0, 399, 51), 0)
    elif index == 16:
        d.rectangle((0, 0, 399, 117), 0)
        d.rectangle((0, 124, 399, 239), 0)
    elif index == 19:  # midway concession stands, either side of the wheel
        d.rectangle((0, 0, 399, 135), 0)
        d.rectangle((0, 143, 399, 239), 0)
        d.rectangle((157, 136, 296, 142), 0)
    return mask


@lru_cache(maxsize=len(_DISTRICTS))
def _rooms(index):
    # Connect panes across a one-dot sash, never paint the sash itself.
    mask = _panes(index)
    raw = mask.tobytes()
    pixels = set()
    i = raw.find(255)
    while i >= 0:
        pixels.add((i % 400, i // 400))
        i = raw.find(255, i+1)
    rng = Random(4381 + index)
    rooms = []
    for origin in sorted(pixels):
        if origin not in pixels:
            continue
        pixels.remove(origin)
        group = [origin]
        for x, y in group:
            for step in (-2, -1, 1, 2):
                for p in ((x+step, y), (x, y+step)):
                    if p in pixels:
                        pixels.remove(p)
                        group.append(p)
        rooms.append((tuple(group), rng.random(), rng.uniform(0, 2*pi), rng.uniform(.038, .104)))
    return mask, tuple(rooms)


def _unit(v):
    return min(1., max(0., v))


@lru_cache(maxsize=4)
def _window_layer(index, tick, hour, dawn):
    # Rooms change slowly enough to share a plate for a fifth of a second.
    # Keep only a few recent ticks, including the next prepared frame.
    t = tick / 5
    if hour < 12:
        hour += 24
    # Shops close earlier. First kitchens start up both by the workday clock
    # and by the light in the east (considerably later in winter).
    shops = index in _SHOPS
    evening = 1 - _unit((hour - (20 if shops else 21)) / 4)
    morning = max(dawn, _unit((hour-28.5)/2.7))
    level = .11 + max(.79*evening, (.42 if shops else .67)*morning)
    mask, rooms = _rooms(index)
    layer = Image.new('L', mask.size)
    px = layer.load()
    for group, rank, phase, speed in rooms:
        # Two slow beats create irregular stays and absences, with most
        # rooms steady. Fade through halftones rather than flash on/off.
        change = .13*sin(t*speed+phase) + .065*cos(t*.029-phase)
        light = _unit(.5 + (level + change - rank)*42)
        tone = round(22 + 230*light)
        for p in group:
            px[p] = tone
    return layer, mask


@lru_cache(maxsize=20)
def _cover(index):
    """Ink that must stay in front of distant lights and reflections."""
    from living_bay import plate
    mask = plate(index, 0., True, 'moon', traffic=False, wildlife=False)[1].copy()
    if index == 0:
        from bridge_art import shore
        mask = ImageChops.lighter(mask, ImageChops.invert(shore()))
    elif index == 18:  # include full travel of the balloon
        mask.paste(255, (161, 9, 219, 87))
    elif index == 19:
        ImageDraw.Draw(mask).ellipse((169, 37, 283, 151), 255)
    return mask


# Clear water below the paths of the freighter, ferry, swans and sea lions.
# The plate mask further clips to piers, Fannette Island and intricate cliffs.
_WATER = {0: 178, 3: 157, 4: 158, 6: 181, 10: 133, 12: 142, 13: 177,
          14: 159, 16: 183, 17: 149, 19: 164}


def _moon_path(im, index, t, state, clarity, wind):
    from living_bay import CELESTIAL
    from sky_time import _ARCS
    if not state.moon_up or state.lit < .05:
        return
    # Complement sea()'s bright central ribbon with slower broken facets on
    # its shoulders, spreading toward the viewer. Match the compressed disk.
    elevation = max(0., sin(radians(state.moon.alt)))
    light = clarity * sqrt(state.lit) * (.42 + .58*sqrt(elevation))
    if state.lunar:
        light *= 1 - .9*_unit(state.lunar.magnitude)
    cx = CELESTIAL[index][0] - round((_ARCS[index][0]+11)*sin(radians(state.moon.az)))
    top = _WATER[index]
    area = (cx-80, top, cx+80, 240)
    patch = Image.new('L', (160, 240-top))
    d = ImageDraw.Draw(patch)
    rough = _unit(wind / 36)
    for j in range(74):
        depth = (j*.618) % 1
        a = j*3.72 + t*(1.12 + j%5*.17)
        glint = .5 + .5*sin(a)
        y = round(depth*(239-top) + depth*sin(a*.72))
        width = (9 + 39*depth)*(1 + .28*rough)
        x = 80 + round(width*(.81*sin(2.17*j) + .24*cos(a*.72)))
        length = round((1 + depth*7)*glint)
        value = round((92+162*glint) * light * (1-.39*depth**3))
        if value > 54:
            d.line((x-length, y, x+length, y), value)
    patch = ImageChops.subtract(patch, _cover(index).crop(area))
    im.paste(ImageChops.lighter(im.crop(area), patch), area)


@lru_cache(maxsize=32)
def _slot(index, cycle):
    rng = Random(index*4711 + int(cycle)*1091)
    return rng.random(), rng.random(), rng.choice((-1, 1)), rng.random()


def _aircraft(im, index, t, when, dawn, clarity):
    # Thin whole crossings in the small hours; never multiply a monotonic
    # clock by a changing traffic density or the aircraft would jump.
    cycle, age = divmod(t, 86)
    chance, delay, sign, height = _slot(index, cycle)
    busy = max(dawn, .24 if when.hour < 5 or when.hour >= 23 else .93)
    if index in (3, 4, 10, 11, 12, 17, 18, 19):
        busy *= .48
    age -= 38*delay
    if chance > busy or not 0 <= age < 46:
        return
    u = age / 46
    x = round(200 + sign*(u-.5)*412)
    y = round(14 + 26*height + 13*u)
    # A steady landing light, a much fainter tail and a paired wing strobe.
    blink = age % 1.57
    points = [(0, 0, 253), (-1, 0, 207), (-6, -1, 173)]
    if blink < .13 or .26 < blink < .39:
        points += [(-3, -1, 255), (-3, 1, 255), (-4, 1, 214)]
    ink, px = _cover(index).load(), im.load()
    for dx, dy, v in points:
        p = x+sign*dx, y+dy
        if 0 <= p[0] < 400 and not ink[p]:
            px[p] = max(px[p], round(v*clarity))


def _shower(im, index, t, state, clarity):
    # sky_time already draws sporadic meteors and individual shower members.
    # A rare, closely spaced group near a strong maximum shares one radiant.
    _, radiant, rate = state.shower
    if state.moon_up:
        rate *= 1 - .7*state.lit
    cycle, age = divmod(t, 97)
    chance, delay, _, height = _slot(index+30, cycle)
    age -= 91*delay
    if chance > min(.9, rate/105) or not 0 < age < 2.4:
        return
    rx, ry = celestial.project(index, radiant)
    ink, px = _cover(index).load(), im.load()
    for j, start in enumerate((0, .45, 1.47)):
        u = (age-start) / .85
        if not 0 < u < 1:
            continue
        x, y = 130 + (height*134 + j*71) % 144, 12 + (height*61 + j*23) % 33
        length = max(1., hypot(x-rx, y-ry))
        for k in range(30):
            s = (u*73 - 24 - k) / length
            p = round(x + s*(x-rx)), round(y + s*(y-ry))
            if 0 <= p[1] < 82 and not ink[p]:
                v = round((255-7*k)*clarity*min(1, u*7, (1-u)*4))
                px[p] = max(px[p], v)


_CLEARINGS = {5: (186, 145), 10: (265, 186), 11: (222, 157), 18: (188, 153)}


def _fireflies(im, index, t):
    cycle, age = divmod(t, 128)
    _, delay, sign, place = _slot(index+60, cycle)
    age -= 104*delay
    if not 0 < age < 22:
        return
    cx, cy = _CLEARINGS[index]
    px = im.load()
    for j in range(8):
        a = age*(.78+.08*j) + j*2.9
        glow = max(0, cos(2.1*a))**3 * min(1, age/2, (22-age)/3)
        if glow < .23:
            continue
        x = cx + round((place-.5)*47 + 41*sin(j*5) + 9*sin(a*.45) + sign*age)
        y = cy + round(13*cos(3*j) + 5*sin(a) - age*.55)
        for dx, dy, v in ((0,0,255), (1,0,206), (-1,0,152), (0,-1,155), (0,1,155)):
            p = x+dx, y+dy
            px[p] = max(px[p], round(v*glow))


def _first_flight(im, index, t):
    # A loose company lifts off together against the brightening eastern sky.
    cycle, age = divmod(t, 64)
    _, delay, sign, height = _slot(index+90, cycle)
    age -= delay*34
    if not 0 < age < 29:
        return
    ink = _cover(index).load()
    d = ImageDraw.Draw(im)
    for j in range(5):
        x = round(200 + sign*(17*age - 216 - 14*j))
        y = round(91 - 1.35*age - height*11 + (j % 3)*4 + 2*sin(age*.9+j))
        if not 5 <= x < 395 or ink[x, y] or ink[x-4, y] or ink[x+4, y]:
            continue
        wing = round(2.2*sin(age*8-j) * max(0., cos(age*1.7+j*.3)))
        d.line(((x-4,y-wing), (x-1,y), (x,y+1), (x+1,y), (x+4,y-wing)), 0)


def draw(im, index, t, when, weather, kind, options, station=0):
    """Enrich a composed 400×240 L scene in place, before the camera pass."""
    if not 0 <= index < 20:
        return
    state = celestial.ephemeris(int(when.timestamp()//60), station)
    altitude = state.sun.alt
    if altitude >= 0:
        return
    dark = _unit(-altitude / 5)
    dawn = _unit((altitude + 19) / 16) if state.sun.az < 180 else 0.
    if index in _DISTRICTS and not (index == 8 and when.hour >= 6 and options.traffic):
        layer, mask = _window_layer(index, int(t*5), when.hour + when.minute/60, dawn)
        if dark < 1:
            mask = mask.point(lambda v: v*dark)
        im.paste(layer, mask=mask)
    if kind not in ('moon', 'partly', 'unknown', 'sun'):
        return
    fog = getattr(weather, 'fog', 0.) or 0.
    visibility = getattr(weather, 'visibility', None)
    clarity = (1-_unit(fog)) * (.83 if kind == 'partly' else 1.)
    if visibility is not None:
        clarity *= _unit(visibility/6500)
    if clarity < .45:
        return
    wind = max(abs(getattr(weather, 'wind', None) or 0), getattr(weather, 'speed', None) or 0)
    if options.traffic and index not in (5, 9):
        _aircraft(im, index, t, when, dawn, clarity)
    if options.effects:
        if index in _WATER:
            _moon_path(im, index, t, state, clarity*dark, wind)
        if options.seasonal and state.shower and index != 5:
            _shower(im, index, t, state, clarity)
    if options.wildlife:
        if dawn > .55 and index in (0, 3, 4, 6, 10, 11, 12, 14, 16, 17, 18):
            _first_flight(im, index, t)
        temperature = getattr(weather, 'temperature', None)
        if (options.seasonal and index in _CLEARINGS and 5 <= when.month <= 9
                and 18 <= when.hour < 24 and wind < 16
                and (temperature is None or temperature >= 58)):
            _fireflies(im, index, t)
