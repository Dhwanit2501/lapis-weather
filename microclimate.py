"""Local weather passes, in luminance before the landscape's one-bit screen."""
from functools import lru_cache
from math import sin
from random import Random

from PIL import Image, ImageChops, ImageDraw


def _unit(x):
    return min(1., max(0., x))


def _breeze(weather):
    east = getattr(weather, 'wind', None) or 0
    return max(abs(east), getattr(weather, 'speed', None) or 0), -1 if east < 0 else 1


def water(im, index, t, night, kind, weather, top):
    """Lay wind waves over the sea; the land plate will cut out the coast."""
    speed, sign = _breeze(weather)
    rough = _unit((speed - 10) / 38)
    if index in (10, 13, 16):  # Lake, lagoon, sheltered marina
        rough *= .58
    if not rough:
        return
    d = ImageDraw.Draw(im)
    h = im.height - top
    for k in range(round(rough * 92)):
        depth = ((k * 47 + 11) % 97) / 97
        phase = k * 2.71 + t * (1.6 + k % 5 * .26)
        lift = .62 + .38 * sin(phase)
        y = round(top + 4 + depth * (h - 7) + lift * depth * 3)
        u = (k * 137 + t * (7 + 17 * depth + k % 7) * (.55 + rough)) % 460
        x = round(u - 30 if sign > 0 else 430 - u)
        w = round((5 + k % 7 + depth * 10) * (.6 + lift * .5)) * sign
        a = round(1 + rough * lift * (1 + depth * 5))
        tip = x + w // 4
        ridge = [(x-w,y), (x-w//3,y-a//2), (tip,y-a), (x+w//2,y-1), (x+w,y)]
        d.line(ridge, 6 if night else 22, 2 if a >= 3 else 1)
        d.line((x-w//3, y-a//2-1, tip, y-a-1, tip+w//4, y-a), 255)
        if a >= 3:
            d.line((x-w//2, y+2, x+w//3, y+2), 162 if night else 12)
            d.point((tip+sign*3, y-a-2), 255)


# Windbreaks and individual crowns: left, top, right, anchor, maximum bend.
# Keep masonry, bridge cables, rails and the foot of each trunk still.
_GROVES = {
    1: ((0, 96, 46, 161, 5), (339, 80, 400, 144, 6)),
    2: ((0, 73, 73, 146, 6), (334, 85, 400, 143, 5)),
    3: ((191, 37, 289, 72, 4),),
    5: ((0, 0, 192, 120, 3), (249, 0, 400, 127, 3)),
    7: ((74, 92, 105, 152, 4), (263, 54, 288, 105, 3), (348, 113, 383, 178, 4)),
    10: ((0, 0, 62, 144, 8), (62, 69, 117, 162, 4),
         (288, 72, 339, 164, 4), (339, 0, 400, 146, 8)),
    11: ((0, 58, 35, 145, 4), (337, 85, 400, 152, 4)),
    13: ((0, 48, 82, 119, 6), (355, 60, 400, 121, 5)),
    17: ((126, 39, 298, 112, 7),),
    18: ((39, 82, 81, 126, 3), (178, 83, 205, 129, 3)),
    19: ((355, 70, 400, 115, 5),),
}


def _sway(im, index, t, speed, sign):
    power = _unit((speed - 18) / 30)
    for x, y, right, root, amplitude in _GROVES.get(index, ()):
        # A common traveling gust, plus a smaller local spring-back. Warp
        # two halves together so the outer edges don't tear or leave holes.
        phase = t * 1.65 - sign * x * .016
        sway = .47 + .41*sin(phase) + .19*sin(phase*1.73 + y) + .09*sin(t*4 + x)
        dx = round(sign * amplitude * power * sway)
        if not dx:
            continue
        w, h = right-x, root-y
        m = w//2
        mesh = [((0,0,m,h), (x,y, x,root, x+m,root, x+m-dx,y)),
                ((m,0,w,h), (x+m-dx,y, x+m,root, right,root, right,y))]
        im.paste(im.transform((w,h), Image.Transform.MESH, mesh), (x,y))


# Height of the reflected skyline and puddle centers / radii in screen space.
_STREETS = {
    1: (172, ((70,183,32,2), (189,177,28,2), (319,170,23,2))),
    2: (164, ((163,180,9,2), (199,169,11,2))),
    7: (144, ((141,142,13,3), (269,167,17,4), (118,196,26,5),
              (198,216,39,6), (286,232,31,6))),
    8: (157, ((44,159,23,4), (336,179,26,4), (94,202,42,7),
              (222,215,37,6), (354,232,48,8), (13,235,34,5))),
    9: (151, ((144,176,11,3), (182,167,9,2))),
    15: (166, ((183,179,16,3), (261,188,23,5), (135,207,33,5),
               (310,220,31,7), (204,232,44,7), (55,231,23,4))),
}


@lru_cache(maxsize=6)
def _asphalt(index):
    mask = Image.new('L', (400,240))
    d = ImageDraw.Draw(mask)
    if index == 1:
        d.polygon([(0,182),(399,164),(399,165),(0,188)], 255)
    elif index == 2:
        d.polygon([(129,192),(170,171),(220,165),(226,168),(184,177),(150,192)], 255)
    elif index == 7:
        from lombard_art import _road, _TURNS
        for i in range(len(_TURNS)-1):
            for k in range(61):
                x,y,w,h = _road(i, k/60)
                d.ellipse((x-w+1,y-h+1,x+w-1,y+h-1),255)
    elif index == 8:
        d.polygon([(0,133),(60,133),(399,157),(399,239),(0,239)], 255)
    elif index == 9:
        from twin_peaks_art import ROAD
        for j in range(1,5):
            d.line(ROAD[j:j+2],255,13-2*j)
    else:
        d.polygon([(0,220),(137,173),(288,173),(399,220),(399,239),(0,239)],255)
    return mask


@lru_cache(maxsize=8)
def _glaze(index, level):
    rng = Random(197 + index)
    mask = _asphalt(index)
    box = mask.getbbox()
    x0,y0,x1,y1 = box
    size = x1-x0, y1-y0
    # Mirror the actual scene in broken horizontal strips. Fixed irregular
    # refraction keeps the cobbles still between individual raindrop impacts.
    horizon, puddles = _STREETS[index]
    mesh = []
    alpha = Image.new('L', size, 94)
    d = ImageDraw.Draw(alpha)
    for y in range(0,size[1],2):
        v = 2*horizon-y0-y + rng.randint(-2,2)
        u = x0 + rng.randint(-2,2)
        mesh.append(((0,y,size[0],y+2), (u,v,u,v-2,u+size[0],v-2,u+size[0],v)))
        for _ in range(3):
            a = rng.randrange(size[0])
            d.line((a,y,a+rng.randrange(4,26),y),rng.choice((40,145)))
    for x,y,w,h in puddles:
        w = max(2,round(w*(.28+.72*level/16)))
        h = max(1,round(h*(.45+.55*level/16)))
        x -= x0
        y -= y0
        for k in range(-h,h+1):
            extent = round(w * (1-(k/h)**2)**.5)
            d.line((x-extent-rng.randrange(6),y+k,x+extent+rng.randrange(8),y+k),
                   rng.randint(143,214))
    return box, mesh, ImageChops.multiply(mask.crop(box), alpha.point(lambda p: p*level/16))


def _streets(im, index, t, night, wet, rate):
    box, mesh, sheen = _glaze(index, round(16*wet))
    road = im.crop(box)
    if index == 8:
        # The moving cable car (and the rails) must occlude the reflections.
        asphalt = 48 if night else 184
        clear = road.point(lambda p: 255 if asphalt*.78 <= p <= asphalt else 0)
        sheen = ImageChops.multiply(sheen, clear)
    elif index == 7:
        # Black outlines around moving cars separate them from pale bricks.
        clear = road.point([0]*90 + [255]*166)
        clear = ImageChops.darker(clear, ImageChops.offset(clear, 0, 2))
        sheen = ImageChops.multiply(sheen, clear)
    glass = im.transform(road.size, Image.Transform.MESH, mesh)
    glass = glass.point(lambda p: (19 + p*.83) if night else (19 + p*.72))
    d = ImageDraw.Draw(glass)
    # Residual drips after a shower are much less frequent than rainfall.
    # Keep impact positions stable as the modeled rate varies. More slots
    # fill during a burst; each wave still has its own 790 ms lifetime.
    fraction = .06+.14*wet if not rate else .34+.66*rate/(rate+2)
    for k,(x,y,w,h) in enumerate(_STREETS[index][1]):
        x -= box[0]
        y -= box[1]
        d.line((x-w//2,y+h-1,x+w//3,y+h-1),241)
        cycle, age = divmod(t + k*.59, .91)
        if age >= .79 or (cycle*.618+k*.29)%1 > fraction:
            continue
        x += round(w*.49*sin(cycle*91+k))
        r = round(1 + min(14,w*.65)*age)
        b = min(h,1+r//4)
        # Bend just a few reflected scan lines at the wave front. The
        # asphalt mask still protects vehicles and rails from the distortion.
        left, right = max(0,x-r), min(glass.width,x+r+1)
        if right-left > 3 and 1 <= y < glass.height-1:
            dy = 1 if age < .38 else -1
            glass.paste(glass.crop((left,y+dy,right,y+dy+1)),(left,y))
        d.ellipse((x-r,y-b,x+r,y+b),outline=6)
        d.arc((x-r,y-b-1,x+r,y+b-1),5,176,fill=255)
        if r >= 5:
            d.arc((x-r+2,y-b,x+r-2,y+b),205,347,fill=255)
    im.paste(glass,box,sheen)


@lru_cache(maxsize=12)
def _veil(fog, haze):
    # Visibility suppresses distant contrast first; smog reaches farther up
    # into the sky than a damp marine layer. No moving grain over the scene.
    rows = []
    for y in range(240):
        bank = _unit(1 - ((y-104)/129)**2)**1.6
        air = _unit((198-y)/113)
        transmission = (1-fog/100*bank) * (1-haze/100*air)
        rows.append(round(255*(1-transmission)))
    return Image.frombytes('L',(1,240),bytes(rows)).resize((400,240),Image.Resampling.NEAREST)


@lru_cache(maxsize=1)
def _crystals():
    rng = Random(702)
    return Image.frombytes('L', (400,140), rng.randbytes(400*140))


def foreground(im, index, t, night, kind, weather, particles=0., *, depth=False):
    """Finish the exposed landscape, leaving the subsequent type pass clear."""
    if weather is None:
        return
    speed, sign = _breeze(weather)
    if speed > 18:
        _sway(im, index, t, speed, sign)
    if index in _STREETS:
        rate = max(0, getattr(weather, 'rain', None) or 0)
        wet = _unit(getattr(weather, 'wet', None) or 0)
        if rate or kind in ('rain','storm'):
            rate = rate or (6 if kind == 'storm' else 1)
            wet = max(wet, _unit(.16 + .08*rate**.5))
        if wet > .04:
            _streets(im, index, t, night, wet, rate)
    temperature = getattr(weather, 'temperature', None)
    if temperature is not None and temperature <= 32:
        # A broken rime on upward-facing edges, not falling snow.
        above = im.crop((0,99,400,239))
        edge = ImageChops.subtract(above,im.crop((0,100,400,240)))
        density = 69 + round(70*_unit((32-temperature)/16))
        ice = _crystals().point(lambda p: 255 if p<density else 0)
        im.paste(241,(0,100),ImageChops.multiply(ice,edge))
    visibility = getattr(weather, 'visibility', None)
    fog = 0 if visibility is None else round((24 if depth else 80)*(1-_unit(visibility/10000)**.44))
    haze = round(43*_unit(((getattr(weather, 'aqi', None) or 0)-50)/160))
    haze=max(haze,round(38*_unit(particles)))
    if fog or haze:
        im.paste(104 if night else 192, (0,0), _veil(fog,haze))
