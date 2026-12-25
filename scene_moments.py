"""Small passing scenes for the 400 × 240 landscape plates, before screening."""
from functools import lru_cache
from math import cos, floor, pi, sin
from random import Random

from PIL import Image, ImageDraw, ImageFilter

from wildlife import deer, whale


@lru_cache(maxsize=32)
def _schedule(seed, cycle):
    r = Random(seed + cycle * 1009)
    return r.random(), r.random(), r.choice((-1, 1)), r.random()


def _pass(t, seed, period, duration, offset, *, every=1):
    # Stateless so resuming a hidden wallpaper never replays missed events.
    cycle = floor((t + offset) / period)
    if every > 1 and cycle % every != 1:
        return
    delay, speed, direction, v = _schedule(seed, cycle)
    length = duration * (.9 + .2 * speed)
    start = (period - length) * delay if cycle else 0
    u = ((t + offset) % period - start) / length
    if 0 <= u <= 1:
        return u if direction > 0 else 1-u, direction, v


def _vessel(im, t, night, lake, quiet=False):
    event = (_pass(t, 51, 51, 32, 9) if lake else
             _pass(t, 72, 68, 43, 21, every=3 if quiet else 1))
    if not event:
        return
    p, sign, v = event
    x = round(58 + 282*p if lake else -38 + 476*p)
    y = round((155 if lake else 166) + 5*v + .65*sin(2*t))
    ink, rim = (255, 0) if night else (0, 255)
    d = ImageDraw.Draw(im)

    def pt(a, b):
        return x + sign*a, y + b

    def stripe(a, b, h, color=ink):
        d.line([pt(a,h), pt(b,h)], color)

    w = 11 if lake else 21
    # White water at the bow and a broken, narrowing reflection.
    stripe(-w-8, w+3, 1, rim)
    for j in range(4):
        k = round(2*sin(2*t + j*4))
        stripe(-w-13+k, -w-6+k, j, rim if j%2 else ink)
        stripe(-w//2+k+j, w//2+k-j, 2+j*2, ink if j%2==0 else 145)
    d.polygon([pt(-w,-3),pt(w,-4),pt(w-4,0),pt(3-w,0)], ink)
    if lake:
        # Two close-hauled sails, separated by a sliver of sky.
        lean = round(1.4*sin(t*.9))
        for a, b, h in [(-10,-1,-25),(1,9,-21)]:
            d.polygon([pt(a,-6),pt(b,-6),pt(lean,h)], 255, 0)
        d.line([pt(0,-4),pt(lean,-26)], 0)
    else:
        # A container ship: stacked boxes, aft wheelhouse and signal mast.
        for j in range(4):
            a = -6+j*6
            h = -9 if j==3 or (j==1 and v<.5) else -11
            d.rectangle((x+sign*(a+2)-2, y+h, x+sign*(a+2)+2, y-4), ink)
            stripe(a, a+4, -7, rim)
        d.rectangle((x-13*sign-3, y-13, x-13*sign+3, y-4), ink)
        stripe(-17,-8,-14)
        stripe(-15,-10,-12,rim)
        d.line([pt(-13,-14),pt(-13,-17)], ink)
        stripe(-18,15,-2,rim)
        if night:
            stripe(-13,-12,-18)
            stripe(18,19,-5)


def _ferry(im, t, night, progress):
    # Two passenger decks and a sloping wheelhouse, seen broadside. The
    # schedule owns progress; the animation clock only rocks the hull and wake.
    x = round(17 + 366*progress)
    y = 172 + round(.7*sin(2*t))
    d = ImageDraw.Draw(im)
    for j in range(4):
        shift = round(2*sin(t*3+j*2))
        d.line((x-31-j*3+shift,y+j,x-14+shift,y+j),255 if j%2 else 0)
        d.line((x-14+shift+j*2,y+1+2*j,x+15+shift-j*2,y+1+2*j),
               255 if j%2==0 or night else 35)
    d.polygon([(x-16,y-4),(x+17,y-5),(x+13,y),(x-14,y)],0,255 if night else 0)
    d.polygon([(x-13,y-5),(x-11,y-9),(x+7,y-9),(x+10,y-5)],255,0)
    d.line((x-10,y-7,x+7,y-7),0)
    for u in (-6,-1,4):
        d.point((x+u,y-7),255)
    d.rectangle((x-2,y-12,x+6,y-9),255,0)
    d.line((x-5,y-12,x-5,y-10),0)
    d.line((x-12,y-3,x+11,y-3),255)
    if night:
        d.point((x-5,y-13),255)
        d.point((x+14,y-6),255)


def _plane(im, t, night, kind, quiet):
    event = _pass(t, 45, 48, 21, 8, every=4 if quiet else 1)
    if not event:
        return
    p, sign, v = event
    x = round(-24 + 448*p)
    y = round(18 + v*8 - (p-.5)*sign*13)
    d = ImageDraw.Draw(im)
    color = 255 if night else 0
    # Swept wings and a raised tail, climbing away above the skyline.
    outline = [(-14,-6),(-11,-6),(-7,-2),(-1,-2),(-6,-9),(-3,-9),
               (5,-2),(11,-2),(15,0),(11,1),(5,1),(-4,7),(-7,7),
               (-2,1),(-11,1),(-15,0),(-12,-1)]
    pts = [(x+a*sign,y+b) for a,b in outline]
    if night or kind not in ('sun','unknown'):
        d.line(pts + [pts[0]], 255-color, 3)
    d.polygon(pts, color)
    if (t % 1.75) < .17:
        d.point((x-14*sign,y-7),255)


def _eagle(im, t):
    event = _pass(t, 147, 55, 25, 10)
    if not event:
        return
    p, sign, v = event
    x = round(28+344*p)
    y = round(93 - (32-8*v)*sin(pi*p) + 4*sin(3*pi*p))
    # Bank in the updraft; only beat the wings briefly between long glides.
    bank = 5*sin(3*pi*p+v)
    lift = 3 + 1.5*cos(t*1.3) + 7*sin(9*t)*max(0,cos(t*.84))**6
    d = ImageDraw.Draw(im)
    for s in (-1,1):
        h = lift + s*bank
        wing = [(0,-1),(6,-4),(11,-3),(17,-2),(14,0),(17,0),
                (13,2),(15,2),(10,3),(6,1),(0,3)]
        d.polygon([(x+a*s, y+b-round(h*(a/17)**2)) for a,b in wing], 0)
    d.polygon([(x-2,y),(x+sign,y-3),(x+3*sign,y-2),(x+1,y),
               (x+3,y+6),(x-3,y+6)], 0)


@lru_cache(maxsize=2)
def _bank(lake):
    # A soft overlapping bank with a flatter underside at the waterline.
    w, h = (130, 30) if lake else (246, 52)
    mask = Image.new('L', (w,h))
    d = ImageDraw.Draw(mask)
    r = Random(274)
    for i in range(24):
        x = w*(.16 + i*.029)
        y = h*r.uniform(.48,.7)
        a = w*r.uniform(.045,.14)
        b = h*r.uniform(.08,.26)
        d.ellipse((x-a,y-b,x+a,y+b), 178)
    return mask.filter(ImageFilter.GaussianBlur(h*.086))


def _mist(im, t, night, kind, lake):
    period = 53 if kind=='fog' else 88
    event = _pass(t, 132, period, 40, 14 if lake else 10)
    if not event:
        return
    p, _, v = event
    x = round(54 + 165*p if lake else -218 + 590*p)
    y = round((101 if lake else 107) + v*7 + 2*sin(8*p))
    strength = min(1, 5*p, 5*(1-p))
    if lake:
        strength *= .77
    mask = _bank(lake)
    if strength < 1:
        mask = mask.point(lambda z: z*strength)
    im.paste(151 if night else 246, (x,y), mask)


@lru_cache(maxsize=1)
def _shafts():
    mask = Image.new('L', (147,143))
    d = ImageDraw.Draw(mask)
    for x, w, bright in [(99,4,115),(111,12,102),(134,4,87)]:
        d.polygon([(x,6),(x+w,6),(x+w-83,134),(x-93,134)], bright)
    return mask.filter(ImageFilter.GaussianBlur(2.7))


def _woods(im, t, night, kind):
    if kind not in ('storm','rain','snow'):
        # Follow the slant of the cuts in redwood_art. The canopy sways slowly.
        light = .78 + .15*sin(.54*t) + .07*sin(1.3*t)
        if night or kind in ('cloud','fog'):
            light *= .61
        mask = _shafts().point(lambda z: z*light)
        im.paste(255, (round(125+8*sin(.32*t)+3*cos(.85*t)),0), mask)
    d = ImageDraw.Draw(im)
    for j in range(3):
        event = _pass(t, 36+j, 17+2*j, 10, 2+5*j)
        if not event:
            continue
        p, direction, v = event
        age = p if direction == 1 else 1-p
        a = age*19 + v*6
        scale = min(1, age*12, (1-age)*12)
        x = round(137+45*j + v*26 + 12*sin(a) + direction*22*age)
        y = round(17 + age*156 + 3*sin(2*a))
        dx, dy = round(5*scale*cos(a)), round(4*scale*sin(a))
        if not (dx or dy):
            continue
        # Turn from a broad blade to an edge, with a fine rim against bark.
        spread = .42 + .28*sin(a*1.7)
        u, w = round(spread*dy), round(spread*dx)
        d.polygon([(x-dx,y-dy),(x+u,y-w),(x+dx,y+dy),
                   (x-u,y+w)], 0, 255)
        d.line((x-dx,y-dy,x+dx,y+dy),0)


def behind(im, index, t, night, kind, *, when=None, traffic=True, wildlife=True, ferry=None):
    """Move through open sky or water; the landscape supplies occlusion."""
    if wildlife and index == 11 and not night and kind not in ('storm','snow'):
        _eagle(im,t)
    if not traffic:
        return
    # Thin whole crossings, not individual frames. Scheduled ferries remain
    # independent of this approximation, including evening sailings.
    quiet = night or (when is not None and (when.hour < 6 or when.hour >= 21))
    if index == 0:
        _vessel(im,t,night,False,quiet)
    elif index == 9:
        _plane(im,t,night,kind,quiet)
    elif index == 10 and not quiet and kind not in ('storm','snow'):
        _vessel(im,t,night,True)
    elif index in (6,14) and type(ferry) in (int,float) and 0 <= ferry <= 1:
        _ferry(im,t,night,ferry)


def front(im, index, t, night, kind, *, when=None, traffic=True, wildlife=True):
    """Local atmosphere and near-shore/foreground wildlife, below UI and weather."""
    if index in (0,10):
        _mist(im,t,night,kind,index==10)
    elif index == 5:
        _woods(im,t,night,kind)
    elif wildlife and index in (3,11) and not night and kind != 'storm':
        # Mule deer are most active near first and last light. Vary the
        # interval, never the animal's walking speed, with the local hour.
        if index == 11:
            edge = when is not None and when.hour in (5,6,7,8,16,17,18,19,20)
            event = _pass(t, 177, 94 if edge else 181, 14, -18)
        else:
            event = _pass(t, 197, 131, 8, -6)
        if event:
            p, direction, variation = event
            age = p if direction > 0 else 1-p
            draw = deer if index == 11 else whale
            draw(im,age,direction,variation)
