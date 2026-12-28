"""Clock-driven photo animations and matching 8-pixel weather effects."""
from functools import lru_cache
import math
from random import Random
from rainfall import Drop, RainSample, field as rain_field

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ANIMATED = frozenset(('partly', 'cloud', 'fog', 'rain', 'storm', 'snow'))
# Time in cycle and normalized horizontal position of a single strike.
STRIKES = ((1.6, .417), (7.5, .34), (16.7, .50), (24.1, .39))


def strike_at(t):
    for start, x in STRIKES:
        age = (t - start) % 33.0
        if age < .52:
            return age, x
    return None


def make_drops():
    # Each impact lights its own LED with a short, fading splash. The same
    # event drives the trajectory of one of the larger on-screen droplets.
    rng = Random(725)
    return tuple((i * .31 + rng.uniform(0, .11), rng.randrange(8), rng.randint(9, 39))
                 for i in range(40))


DROPS = make_drops()
PERIOD = .31 * len(DROPS)


# Base and pulse colors. Only a real storm bolt gets the amber overlay.
_RAIN_COLORS = {
    'dawn': ((2, 9, 27), (6, 80, 132)),
    'morning': ((0, 7, 24), (3, 82, 143)),
    'afternoon': ((0, 5, 21), (0, 75, 150)),
    'sunset': ((12, 6, 24), (9, 62, 135)),
    'twilight': ((7, 4, 27), (5, 55, 126)),
    'night': ((5, 3, 25), (3, 43, 111)),
}


def _pulse(age, tail):
    if not 0 < age < .15 + tail:
        return 0.
    u = age / .15 if age < .15 else (.15 + tail - age) / tail
    return u*u*(3 - 2*u)


def rain_lights(t, storm=False, sample=None, period=None):
    base, color = _RAIN_COLORS.get(period, _RAIN_COLORS['afternoon'])
    if storm:
        base, color = (6, 3, 23), (0, 75, 150)
    if isinstance(sample, RainSample):
        sample = rain_field(t, sample)
    if sample is not None:
        drops, gain = sample.drops, sample.gain
    else:
        # Legacy photo mode still has its own fixed screen trajectories.
        drops = (Drop((t-at)%PERIOD, pos*50+offset, 1, False) for at,pos,offset in DROPS)
        gain = 1.
    glow = [0.] * 8
    for age, x, size, splash in drops:
        if not 0 <= age < .83:
            continue
        pos = x//50
        peak = min(1., gain * (.57, 1., 1.18)[size]) * (.48 if storm else 1.)
        strength = peak * _pulse(age, (.27, .45, .67)[size])
        glow[pos] = max(glow[pos], strength)
        if splash:
            # A tiny, delayed spray. Never travel more than one LED or add
            # overlapping peaks together: rain must not look like lightning.
            mist = .13 * peak * _pulse(age-.075, .22)
            for i in (pos-1, pos+1):
                if 0 <= i < 8:
                    glow[i] = max(glow[i], mist)
    pixels = [[b + round(c*w) for b,c in zip(base,color)] for w in glow]
    if storm and (strike := strike_at(t)):
        age, x = strike
        # Blend out the blue rain under the bolt so the golden flash stays warm.
        amber = (255, 158 if age < .16 else 85, 3)
        for i in range(8):
            distance = abs(i - x*7)
            strength = max(0, 1 - distance/3.4) * math.exp(-max(0, age-.13)*9)
            pixels[i] = [round(base * (1-strength) + light * strength)
                         for base, light in zip(pixels[i], amber)]
    return pixels


@lru_cache(maxsize=12)
def cloud_sprite(width, seed, fog):
    rng = Random(seed)
    height = max(12, round(width*(.085 if fog else .26)))
    mask = Image.new('L', (width, height))
    draw = ImageDraw.Draw(mask)
    # A continuous bank with low wisp-like edges and a taller central crown.
    for i in range(15):
        f = i / 14
        x = int(width*(.07+.86*f))
        amplitude = math.sin(math.pi*f) ** .7
        rx = int(width*rng.uniform(.05,.12) * (.7+.4*amplitude))
        ry = int(height*(.07+amplitude*rng.uniform(.15, .35)))
        y = int(height*(.76-amplitude*rng.uniform(.08,.24)))
        draw.ellipse((x-rx,y-ry,x+rx,y+ry), fill=255)
    soft = mask.filter(ImageFilter.GaussianBlur(3.0 if fog else .8))
    light = Image.new('L', mask.size)
    d = ImageDraw.Draw(light)
    for y in range(height):
        d.line((0,y,width,y),fill=round(246 - 134*(y/height)**2))
    return light, soft


def clouds(frame, t, kind):
    fog = kind == 'fog'
    if fog:
        banks = ((236,72,5,59),(246,102,7,277),(275,135,4,130))
    elif kind == 'partly':
        banks = ((91,73,8,114),(62,41,5,216))
    else:
        banks = ((106,30,7,171),(137,77,10,234),(87,80,6,17),(101,6,5,332))
    for n, (width, top, speed, offset) in enumerate(banks):
        x = round((t*speed+offset+width) % (400+width)) - width
        if x >= 400 or x+width <= 0:
            continue
        sprite, mask = cloud_sprite(width, n+12, fog)
        # A fine stipple inside the sprite, with a thin shaded underside.
        if not fog:
            contour = mask.filter(ImageFilter.MaxFilter(3)).point(lambda p: 255 if p>108 else 0)
            frame.paste(32, (x, top), contour)
        frame.paste(sprite, (x, top), mask)


def stipple(size):
    # A fixed one-pixel screen. Unlike diffusion, moving objects never shift
    # the arrangement of dots elsewhere in the photograph.
    order = (0,8,2,10, 12,4,14,6, 3,11,1,9, 15,7,13,5)
    w, h = size
    rows = [bytes(8+16*k for k in order[i:i+4]) * (w//4) for i in range(0,16,4)]
    return Image.frombytes('L', size, b''.join(rows) * (h//4))


SCREEN = stipple((400,240))


def monochrome(gray):
    return ImageChops.subtract(gray, SCREEN).point([0]+[255]*255, mode='1')


@lru_cache(maxsize=1)
def particles():
    rng = Random(1044)
    return tuple((rng.randrange(415), rng.random(), rng.randrange(3), rng.random()*6.28)
                 for _ in range(50))


def rain(draw, t, storm):
    for start_x, offset, depth, _ in particles()[:44 if storm else 35]:
        y = int((offset*246+t*(97+depth*48))%246)-15
        x = int((start_x-y*(.20 if storm else .12))%414)-7
        length = 7 + depth*4
        dx = 2 + int(storm) + depth
        draw.line((x,y,x-dx,y+length), fill=0, width=3)
        draw.line((x,y,x-dx,y+length), fill=255, width=1)
        if depth == 2:
            draw.ellipse((x-dx-2,y+length-2,x-dx+2,y+length+2),fill=255,outline=0)
    for at, pos, shift in DROPS:
        until = (at-t) % PERIOD
        x = pos*50+shift
        if until < 1.42:
            y = round(204-until*152)
            x += round(until*(27 if storm else 14))
            # Glass bead, white highlight, and a tapered rain trail.
            draw.line((x+1,y-10,x,y-2),fill=0,width=3)
            draw.line((x+1,y-10,x,y-2),fill=255)
            draw.ellipse((x-4,y-5,x+4,y+5),fill=0,outline=255,width=1)
            draw.line((x-1,y-2,x-1,y),fill=255)
            draw.point((x+1,y+2),fill=255)
        elif until > PERIOD-.24:
            radius = round(3 + (PERIOD-until)*35)
            draw.ellipse((x-radius,203,x+radius,207),outline=255)


def bolt(draw, age, pos):
    rng = Random(round(pos*100))
    x = int(400*pos)
    path = [(x,39)]
    for i in range(10):
        x += rng.choice((-16,-12,9,7))
        path.append((x,path[-1][1]+rng.randrange(8,15)))
    for i in (3,6):
        x,y = path[i]
        branch = [(x,y),(x+14,y+4),(x+10,y+10),(x+31,y+19),(x+36,y+29)]
        if age < .26:
            draw.line(branch, fill=0, width=3)
            draw.line(branch, fill=255, width=1)
    width = 4 if age < .15 else (2 if age < .35 else 1)
    draw.line(path, fill=0, width=width+2, joint='curve')
    draw.line(path, fill=255, width=width, joint='curve')


def animate(base, kind, t, protected=None):
    if kind in ('partly', 'cloud', 'fog', 'storm'):
        sky = base.copy()
        clouds(sky, t, kind)
        if protected is not None:
            sky.paste(base, mask=protected)
        frame = monochrome(sky)
    else:
        frame = monochrome(base)
    draw = ImageDraw.Draw(frame)
    if kind in ('rain','storm'):
        rain(draw, t, kind == 'storm')
        if kind == 'storm' and (strike := strike_at(t)):
            bolt(draw, *strike)
    elif kind == 'snow':
        for x, offset, depth, sway in particles():
            y = int((offset*234 + t*(15+depth*9))%234)-6
            x += int(math.sin(t*.85+sway)*10)
            r = depth + 1
            draw.ellipse((x-r,y-r,x+r,y+r),fill=255,outline=0)
    return frame
