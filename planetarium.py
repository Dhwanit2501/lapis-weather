"""Offline Pacific almanac. Return a fresh grayscale layer for the shared footer."""
from datetime import datetime, timedelta
from math import cos, sin, sqrt

from PIL import Image, ImageDraw

import celestial
from california import LOCATIONS, station_zone
from wallpaper import SIZE, font, label
import units


def _time(moment):
    if moment is None:
        return '—'
    # Round in elapsed seconds, not local time across DST changes.
    seconds = int(moment.timestamp()+30)//60*60
    stamp = datetime.fromtimestamp(seconds, moment.tzinfo)
    if stamp.date() != moment.date():
        stamp = moment
    return units.clock(stamp)


def _phase(state):
    if state.lit < .01:
        return 'New moon'
    if state.lit > .99:
        return 'Full moon'
    waxing = state.phase < .5
    if abs(state.lit-.5) < .04:
        return 'First quarter' if waxing else 'Last quarter'
    return ('Waxing' if waxing else 'Waning') + (' crescent' if state.lit < .5 else ' gibbous')


def _moon(d, x, y, state):
    # Project the solar direction onto a sphere, as in the scenes. A fine
    # outline keeps the night limb legible on the monochrome display.
    z = 2*state.lit - 1
    r = 20
    side = sqrt(max(0, 1-z*z))
    u, v = side*cos(state.tilt), side*sin(state.tilt)
    for j in range(-r, r+1):
        for i in range(-r, r+1):
            depth = (r+.4)**2 - i*i - j*j
            if depth >= 0 and i*u+j*v+z*sqrt(depth) > 0:
                d.point((x+i, y+j), 255)
    d.ellipse((x-r, y-r, x+r, y+r), outline=255)


def _glyph(d, x, y, name):
    # Distinguishable miniature silhouettes, not to scale.
    r = {'Mercury': 4, 'Venus': 6, 'Mars': 5, 'Jupiter': 8, 'Saturn': 6}[name]
    d.ellipse((x-r, y-r, x+r, y+r), 255)
    if name == 'Mercury':
        d.point([(x-1,y+1), (x+1,y-2), (x-2,y-2)], 0)
    elif name == 'Venus':
        d.ellipse((x-3, y-5, x+5, y+4), 0)
    elif name == 'Mars':
        d.line((x-3, y, x-1, y+1, x+3, y-1), 0, 2)
    elif name == 'Jupiter':
        for dy in (-5, -2, 2, 5):
            d.line((x-8, y+dy, x+8, y+dy), 0)
        d.ellipse((x+1, y, x+5, y+3), 0)
    else:
        d.line((x-10, y+5, x+10, y-3), 0, 3)
        d.line((x-10, y+4, x+10, y-4), 255, 2)


def _planets(d, minute, station):
    for i, body in enumerate(celestial.planets(minute, station)[:5]):
        y = 48 + i*19
        _glyph(d, 26, y, body.name)
        label(d, (44, y), body.name, 15, 610, 'lm')
        az, alt = body.position
        if alt < 0:
            label(d, (185, y), 'Below', 13, 520, 'rm')
        else:
            direction = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')[int((az+22.5)//45) % 8]
            label(d, (156, y), f'{alt:.0f}°', 15, 665, 'rm')
            label(d, (185, y), direction, 13, 600, 'rm')


def render(when, station=0):
    """Geometric positions now; daily Moon events; dark core and meteor outlook."""
    local = when.astimezone(station_zone(station))
    day = local.date()
    minute = int(local.timestamp()//60)
    sky = celestial.ephemeris(minute, station)
    moon = celestial.moon_times(day, station)
    im = Image.new('L', SIZE)
    d = ImageDraw.Draw(im)
    label(d, (16, 20), 'Planetarium', 22, 670, 'lm')
    heading = f'{LOCATIONS[station][1]}  ·  {day:%b %-d}  ·  {units.clock(local)}'
    size = 14 if font(14, 610).getlength(heading) < 229 else 13
    label(d, (384, 21), heading, size, 610, 'rm')
    for y in (35, 136):
        d.line((16, y, 383, y), 255)
    for y in range(42, 132, 4):
        d.point((198, y), 255)
    _planets(d, minute, station)
    _moon(d, 232, 63, sky)
    label(d, (261, 53), f'{sky.lit:.0%} lit', 20, 670, 'lm')
    label(d, (261, 75), _phase(sky), 14, 580, 'lm')
    for y, title, event in ((100, 'Moonrise', moon.rise), (122, 'Moonset', moon.set)):
        label(d, (212, y), title, 15, 560, 'lm')
        label(d, (384, y), _time(event), 16, 665, 'rm')

    peak = celestial.meteor_calendar(day,local.tzinfo)[0]
    label(d, (16, 148), f'Meteor peak  ·  {peak.peak:%b %-d}', 13, 560, 'lm')
    name = peak.name.replace('Southern Delta', 'S. Delta')
    label(d, (16, 167), name, 17, 665, 'lm')
    # After midnight, retain any remaining portion of the previous night.
    window = celestial.core_window(day-timedelta(days=1), station) if local.hour < 12 else None
    if window is None or local.timestamp() >= window.end.timestamp():
        window = celestial.core_window(day, station)
    core = 'Milky Way core  ·  10°+'
    if window:
        core += f'  {window.start:%a}'
    label(d, (212, 148), core, 13, 560, 'lm')
    span = f'{_time(window.start)} – {_time(window.end)}' if window else 'No dark window'
    label(d, (212, 167), span, 16, 665, 'lm')
    return im
