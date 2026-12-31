"""Fifteen ink postcards of Argentina, engraved once across the whole panorama.

World coordinates match the other artists: the resting frame is [0,400) and
the plate continues to -144 and 544. The wallpaper crops its middle; panorama
borrows both ends, so ridges, streets and shorelines cross the join unbroken.
The caller supplies the sky, precipitation, HUD and the panel's screen.
"""
from functools import lru_cache
from math import cos, exp, hypot, pi, sin
from random import Random

from PIL import Image, ImageDraw, ImageOps

import argentina_life
from global_art import _curve, _paste
from travel_art import _CLEAR, _split
from west_art import _rough
from world_more import _ripples


SCENES = (('obelisco', 'Obelisco'), ('colon', 'Teatro Colón'),
          ('puertomadero', 'Puerto Madero'), ('iguazu', 'Cataratas del Iguazú'),
          ('mendoza', 'Viñedos de Mendoza'), ('lanin', 'Volcán Lanín'),
          ('aconcagua', 'Aconcagua'), ('laslenas', 'Las Leñas'),
          ('cardones', 'Los Cardones, Salta'), ('peritomoreno', 'Glaciar Perito Moreno'),
          ('ushuaia', 'Faro de Ushuaia'), ('valdes', 'Península Valdés'),
          ('ischigualasto', 'Valle de la Luna'), ('bariloche', 'Bariloche'),
          ('ibera', 'Esteros del Iberá'))

WING, JOIN = 144, 22       # the overscan and overlap used by panorama
WEST, EAST = -WING, 400+WING
WIDTH = EAST-WEST


class World:
    """An ImageDraw in world coordinates, optionally seen from the east.

    The existing artists only need a drawing context, so palms, groves and
    façades can be planted anywhere on the long plate without a second copy.
    """
    def __init__(self, d, origin=WING, flip=False):
        self.d, self.origin, self.flip = d, origin, flip

    def _path(self, xy):
        xy = list(xy)
        pairs = xy if isinstance(xy[0], (tuple, list)) else zip(xy[::2], xy[1::2])
        if self.flip:
            return [(self.origin-x, y) for x, y in pairs]
        return [(self.origin+x, y) for x, y in pairs]

    def _box(self, xy):
        (a, b), (c, e) = self._path(xy)
        return min(a, c), b, max(a, c), e

    def _angles(self, start, end):
        return (180-end, 180-start) if self.flip else (start, end)

    def line(self, xy, *a, **k):
        self.d.line(self._path(xy), *a, **k)

    def polygon(self, xy, *a, **k):
        self.d.polygon(self._path(xy), *a, **k)

    def point(self, xy, *a, **k):
        self.d.point(self._path(xy), *a, **k)

    def rectangle(self, xy, *a, **k):
        self.d.rectangle(self._box(xy), *a, **k)

    def rounded_rectangle(self, xy, *a, **k):
        self.d.rounded_rectangle(self._box(xy), *a, **k)

    def ellipse(self, xy, *a, **k):
        self.d.ellipse(self._box(xy), *a, **k)

    def arc(self, xy, start, end, *a, **k):
        self.d.arc(self._box(xy), *self._angles(start, end), *a, **k)

    def pieslice(self, xy, start, end, *a, **k):
        self.d.pieslice(self._box(xy), *self._angles(start, end), *a, **k)


def _fill(d, edge, tone, floor=240):
    d.polygon(list(edge)+[(edge[-1][0], floor), (edge[0][0], floor)], tone)


def _arch(d, x, y, w, base, fill):
    """A plain round arch, as the Italian builders left them."""
    d.ellipse((x-w, y, x+w, y+2*w), fill)
    d.rectangle((x-w, y+w, x+w, base), fill)


def _massif(d, r, ridge, floor, night, snow=.45, reach=1.):
    """A few legible peaks: one bright face, one dark face, one snowline."""
    lit, cap, dark = (104, 208, 22) if night else (196, 255, 72)
    _fill(d, ridge, lit, floor)
    last = len(ridge)-1
    for i, (x, y) in enumerate(ridge):
        if (i and ridge[i-1][1] <= y) or (i < last and ridge[i+1][1] < y):
            continue
        a = b = i
        while a and ridge[a-1][1] > ridge[a][1]:
            a -= 1
        while b < last and ridge[b+1][1] >= ridge[b][1]:
            b += 1
        h = floor-y
        spine = [(x+dx*h, y+dy*h) for dx, dy in ((0, 0), (-.05, .2), (.08, .38), (.02, .6), (.13, .8), (.1, 1))]
        end = max(ridge[b][0]-(.42*(floor-ridge[b][1]) if b < last else 0), spine[-1][0])
        d.polygon(ridge[i:b+1]+[(end, floor)]+spine[::-1], dark)
        if snow:
            # A jagged snowline on the lit side, and two gullies in shadow.
            west = ridge[a:i+1]
            q = snow*h
            low = [(u, min(floor, v+max(3, q*(1 if j % 2 else .62)*(v < y+q*1.4)))) for j, (u, v) in enumerate(_rough(r, west, 9, 0))]
            stop = [p for p in spine if p[1] < y+q]
            d.polygon(west+stop[1:]+low[::-1], cap)
            for k in (.25, .5):
                u, v = x+(ridge[b][0]-x)*k, y+(ridge[b][1]-y)*k
                d.polygon([(u-3, v+1), (u+4, v+3), (u+2, v+q*.55)], cap)
    d.line(ridge, 225 if night else 0, 2)
    return ridge


def _lake(im, r, y, night):
    # Same broken reflections as the original travel plates, at full width.
    h = 240-y
    mirror = ImageOps.flip(im.crop((0, y-h, WIDTH, y)))
    sky = 60 if night else 204
    mirror = mirror.point([round(.56*(sky if v == _CLEAR else v)+.44*sky) for v in range(256)])
    d = ImageDraw.Draw(im)
    for row in range(h):
        spread = 1+row//8
        shift = r.randint(-spread, spread)
        j = max(0, min(h-1, row+r.randint(-spread, spread)))
        im.paste(sky, (0, y+row, WIDTH, y+row+1))
        im.paste(mirror.crop((0, j, WIDTH, j+1)), (shift, y+row))
        for _ in range(9):
            a = r.randrange(WIDTH)
            d.line((a, y+row, a+r.randint(1, 4+spread), y+row),
                   r.choice((sky, sky, 0 if night else 109, 94 if night else 255)))


def _apartments(d, r, x, w, y, base, night):
    """Plain Buenos Aires blocks: one slate mansard and generous windows."""
    d.rectangle((x, y, x+w, base), 58 if night else r.choice((222, 255)), 0)
    d.polygon([(x-1, y), (x+5, y-12), (x+w-5, y-12), (x+w+1, y)], 0)
    d.line((x+5, y-12, x+w-5, y-12), 200 if night else 0)
    n = max(2, (w-4)//12)
    for i in range(n):
        a = x+(i+.5)*w/n
        for b in range(y+7, base-10, 16):
            d.rectangle((a-2, b, a+2, b+8), 255 if night and r.randrange(5) < 3 else 0)


def _obelisk(d, r, night):
    for x, w, y in ((-150, 50, 55), (-96, 46, 70), (-46, 46, 62), (4, 42, 82), (50, 38, 94), (92, 34, 108),
                    (304, 34, 108), (342, 38, 94), (384, 44, 80), (432, 46, 62), (482, 62, 72)):
        _apartments(d, r, x, w, y, 154, night)
    # The monument stands alone against open sky.
    stone, shade = (255, 92) if night else (255, 96)
    d.polygon([(192, 159), (203, 29), (215, 7), (227, 29), (238, 159)], 0)
    d.polygon([(195, 158), (205, 30), (218, 30), (222, 158)], stone)
    d.polygon([(222, 158), (218, 30), (225, 30), (235, 158)], shade)
    d.polygon([(205, 27), (215, 10), (218, 27)], stone)
    d.polygon([(218, 27), (215, 10), (225, 27)], shade)
    d.rectangle((210, 36, 213, 40), 0)
    d.rectangle((186, 157, 244, 162), 0)
    d.rectangle((WEST, 159, EAST, 240), 72 if night else 226)
    d.rectangle((WEST, 181, EAST, 205), 24 if night else 104)
    for x in range(WEST, EAST, 32):
        d.line((x, 193, x+15, 193), 255, 2)
    for y in (180, 206):
        d.line((WEST, y, EAST, y), 255, 2)


def _jacaranda(d, r, x, y, h, night):
    # One rounded crown with a few leaf highlights, never a tangle.
    w = max(2, h//16)
    d.line((x, y, x, y-h//2), 0, 2*w+1)
    for s in (-1, 1):
        d.line((x, y-h//3, x+s*h//5, y-h*3//5), 0, w+1)
    for a, b, q in ((-.24, .62, .2), (.24, .62, .2), (-.12, .8, .2), (.14, .82, .18), (0, .64, .22)):
        d.ellipse((x+a*h-q*h, y-b*h-q*h*.8, x+a*h+q*h, y-b*h+q*h*.8), 0)
    for a, b in ((-.3, .72), (-.13, .92), (.06, .78), (.2, .92), (.27, .7), (-.1, .66)):
        d.arc((x+a*h-5, y-b*h-3, x+a*h+6, y-b*h+6), 190, 300, 150 if night else 236)


def _plaza(d, r, night):
    # The clipped initials keep a pale backing after dark.
    for x in (173, 227):
        d.rectangle((x, 140, x+30, 176), 214 if night else 255)
    d.line((181, 145, 181, 172), 0, 7)
    for y in (145, 158, 171):
        d.line((181, y, 193, y), 0, 5)
    for y in (145, 159):
        d.arc((184, y-2, 200, y+15), 270, 90, 0, 5)
    d.line([(232, 174), (242, 143), (252, 174)], 0, 6)
    d.line((236, 165, 248, 165), 0, 4)
    for x, h in ((-112, 78), (-40, 74), (36, 68), (112, 50), (318, 50), (378, 66), (450, 74), (520, 78)):
        _jacaranda(d, r, x, 179, h, night)


def _opera(d, r, night):
    stone = 128 if night else 255
    for x, w, y in ((-150, 54, 82), (-90, 50, 96), (-34, 48, 88), (416, 48, 90), (470, 74, 82)):
        _apartments(d, r, x, w, y, 160, night)
    # Stage house, pediment and two generous arcades. Nothing smaller.
    d.polygon([(158, 54), (172, 38), (258, 38), (272, 54)], 0)
    d.line((172, 38, 258, 38), 200 if night else 0)
    d.rectangle((126, 74, 304, 106), stone, 0)
    d.polygon([(118, 75), (215, 48), (312, 75)], 0)
    d.polygon([(136, 72), (215, 51), (294, 72)], stone)
    d.polygon([(166, 70), (215, 57), (264, 70)], 0)
    d.rectangle((38, 104, 392, 162), stone, 0)
    glow = 255 if night else 0
    for x in range(143, 290, 24):
        _arch(d, x, 81, 7, 103, 0)
        if night:
            _arch(d, x, 85, 4, 103, glow)
    for x in range(53, 380, 27):
        _arch(d, x, 108, 7, 129, 0)
        _arch(d, x, 137, 8, 161, 0)
        if night:
            _arch(d, x, 112, 4, 129, glow)
            _arch(d, x, 141, 5, 161, glow)
    for x in range(66, 380, 27):
        d.line((x, 107, x, 129), 0, 2)
    for y, a, b in ((103, 34, 396), (131, 34, 396), (73, 118, 312)):
        d.rectangle((a, y, b, y+3), 0)
        d.line((a, y+1, b, y+1), 255)
    d.rectangle((WEST, 162, EAST, 240), 72 if night else 232)
    for y in (166, 171):
        d.line((26, y, 404, y), 0 if not night else 170)
    d.rectangle((WEST, 178, EAST, 203), 24 if night else 104)
    for x in range(WEST, EAST, 32):
        d.line((x, 190, x+15, 190), 255, 2)


def _lavalle(d, r, night):
    for x, h in ((-112, 92), (-38, 84), (20, 78), (412, 80), (478, 88), (536, 94)):
        _jacaranda(d, r, x, 178, h, night)


def _docks(d, r, night):
    # Three glass towers to the east; long brick docks to the west.
    for x, w, y in ((318, 25, 72), (355, 27, 46), (396, 26, 66), (440, 28, 40), (490, 30, 62)):
        d.rectangle((x, y, x+w, 150), 0)
        d.rectangle((x+1, y+1, x+w*2//3, 149), 44 if night else 214)
        for b in range(y+7, 146, 9):
            d.line((x+2, b, x+w*2//3-1, b), 0, 2)
            if night:
                a = x+3+r.randrange(w//2)
                d.line((a, b+4, a+5, b+4), 255, 2)
    for x in range(-144, 150, 74):
        d.rectangle((x, 112, x+68, 150), 62 if night else 176, 0)
        d.polygon([(x-2, 112), (x+8, 99), (x+60, 99), (x+70, 112)], 0)
        for a in range(x+9, x+66, 13):
            for b in (118, 134):
                d.rectangle((a-3, b, a+3, b+9), 255 if night and r.randrange(3) else 0)
    d.rectangle((WEST, 148, EAST, 153), 0)


def _woman_bridge(d, r, night):
    white = 245 if night else 255

    def deck(x):
        return round(148-10*exp(-((x-222)/120)**2))
    base, tip = (232, 143), (161, 24)
    for i in range(10):
        p = .22+i*.075
        a, b = base[0]+(tip[0]-base[0])*p, base[1]+(tip[1]-base[1])*p
        x = 250+i*10
        d.line((a, b, x, deck(x)), 200 if night else 0)
    d.polygon([(217, 147), (tip[0]-2, tip[1]), (tip[0]+2, tip[1]), (249, 147)], 0)
    d.polygon([(220, 146), (tip[0], tip[1]+2), (236, 146)], white)
    path = [(x, deck(x)) for x in range(WEST, EAST+1, 4)]
    d.polygon(path+[(x, y+9) for x, y in path[::-1]], 0)
    d.line(path, white, 4)
    for x, w in ((60, 9), (232, 15), (385, 9)):
        d.polygon([(x-w, 155), (x+w, 155), (x+w-3, 178), (x-w+3, 178)], 0)
        d.line((x-w+3, 157, x-w+5, 176), 210, 2)


def _curtain(d, r, box, night):
    left, right, top, foot = box
    lip = [(x, top+3*sin(x*.35)) for x in range(left, right+1, 4)]
    d.polygon(lip+[(right+5, foot), (left-5, foot)], 220 if night else 255)
    mid = (left+right)/2
    for x in range(left+6, right-3, 9):
        # Dark folds start at the lip and fan apart; never all the way down.
        y = top+r.randint(3, 12)
        d.line((x, y, x+(x-mid)*.09, y+(foot-top)*r.uniform(.3, .7)), 0, 1)


def _cataract(d, r, night):
    rock = 44 if night else 104
    d.rectangle((WEST, 80, EAST, 172), rock)
    # Forest follows the cliff top and opens around the Devil's Throat.
    for x in range(WEST, EAST+12, 11):
        if abs(x-208) > 78:
            y = 72-r.randrange(7)
            d.ellipse((x-12, y-5, x+12, y+13), 0)
            d.arc((x-9, y-3, x+8, y+9), 200, 290, 110 if night else 200)
    for box in argentina_life.FALLS:
        left, right, top, foot = box
        d.polygon([(left-4, top-2), (right+4, top-2), (right+9, foot+4), (left-9, foot+4)], 0)
        _curtain(d, r, box, night)
    # Ledges: short dark cracks and a few ferns between the curtains.
    for a, b in zip(argentina_life.FALLS, argentina_life.FALLS[1:]):
        x = (a[1]+b[0])//2
        for y in (108, 128, 147):
            d.line((x-5, y, x+5, y-2), 0, 2)
    d.rectangle((WEST, 169, EAST, 240), 66 if night else 178)
    for i in range(36):
        x, y = r.randrange(WEST, EAST), 184+r.randrange(52)
        d.line((x, y, x+r.randint(8, 24), y), 0 if i % 2 else 255)


def _jungle(d, r, night):
    # Two palms and low canopy make a frame, clear of every torrent's foot.
    for x, y, h in ((-101, 232, 116), (13, 232, 121), (407, 232, 126), (514, 232, 112)):
        _pindo(d, r, x, y, h, night)
    for x in range(WEST, EAST+12, 13):
        edge = min(abs(x-90), abs(x-320)) if x < 90 or x > 320 else 0
        h = min(34, edge*.45)
        if h > 4:
            d.ellipse((x-15, 218-h, x+15, 250), 0)
            d.arc((x-12, 221-h, x+10, 244), 200, 290, 130 if night else 210)


def _pindo(d, r, x, y, h, night):
    lean = r.randint(-9, 9)
    d.line(_curve((x, y), (x+lean//3, y-h//2), (x+lean, y-h)), 0, 5)
    d.line([(a-1, b) for a, b in _curve((x, y), (x+lean//3, y-h//2), (x+lean, y-h))], 150)
    a, b = x+lean, y-h
    for i in range(11):
        u = i*2*pi/11
        n = h*.31
        stem = _curve((a, b), (a+n*.7*cos(u), b-n*(.45-.2*sin(u))), (a+n*cos(u), b+n*(.32+.45*sin(u))))
        for j, (p, q) in enumerate(stem[3::2]):
            d.line((p, q, p+3*cos(u), q+7), 0, 2)
        d.line(stem, 0, 2)
        if i % 2:
            d.line(stem[:15], 150 if night else 208)


def _cordon(d, r, night):
    _massif(d, r, [(WEST, 84), (-92, 58), (-38, 86), (22, 62), (92, 88), (178, 34), (207, 58), (244, 27), (318, 84),
                   (366, 60), (424, 86), (482, 58), (EAST, 80)], 122, night, .55)
    d.rectangle((WEST, 119, EAST, 240), 70 if night else 226)
    for x in (*range(WEST, 66, 14), *range(326, EAST+4, 14)):
        h = r.randint(23, 32)
        d.ellipse((x-4, 130-h, x+4, 131), 0)
    # Winery reduced to roof, bell gable and five open arches.
    wall = 190 if night else 255
    d.rectangle((179, 109, 301, 132), wall, 0)
    d.polygon([(171, 110), (185, 97), (295, 97), (309, 110)], 0)
    d.polygon([(224, 111), (224, 91), (240, 79), (256, 91), (256, 111)], wall, 0)
    _arch(d, 240, 88, 5, 103, 0)
    for x in range(192, 291, 24):
        _arch(d, x, 113, 7, 131, 0)


def _vine(i, y):
    """World x of trellis i, projected toward the winery door."""
    return 240+i*(12+(y-131)*1.02)


def _vineyard(d, r, night):
    d.rectangle((WEST, 132, EAST, 240), 100 if night else 250)
    for i in range(-24, 20):
        slope = hypot(1, i*1.02)
        y = 134.
        while y < 250:
            w = (1.5+(y-131)*.2)*min(1, 2.1/slope)
            x = _vine(i, y)
            if WEST-20 < x < EAST+20:
                d.ellipse((x-w, y-w*.8, x+w, y+w*.55), 0)
                if w > 3 and r.random() < .55:
                    d.arc((x-w*.6, y-w*.6, x+w*.5, y+w*.4), 200, 290, 170 if night else 230)
            y += max(.4, w*.7/slope)


def _malbec(d, r, night):
    # One unmistakable hanging bunch, with two leaves and lots of clear air.
    for x in (352, 474):
        d.line([(x-26, 85), (x, 96), (x+EAST-474 if x > 400 else x+92, 88)], 0, 5)
        d.line((x, 95, x, 112), 0, 4)
        for s in (-1, 1):
            a, b = x+s*17, 100
            leaf = [(a, b-13), (a+5*s, b-5), (a+16*s, b-6), (a+11*s, b+3), (a+15*s, b+12), (a+3*s, b+9),
                    (a-6*s, b+14), (a-6*s, b+4), (a-13*s, b-1), (a-5*s, b-5)]
            d.polygon(leaf, 0, 255)
            d.line((a-9*s, b+1, a+10*s, b+1), 255)
        for j, n in enumerate((4, 5, 4, 3, 2, 1)):
            for i in range(n):
                a, b = x+(i-(n-1)/2)*11, 116+j*10
                d.ellipse((a-7, b-7, a+7, b+7), 0, 255)
                d.line((a-3, b-3, a-1, b-4), 255, 2)


def _lanin(d, r, night):
    _massif(d, r, [(WEST, 112), (-85, 84), (-20, 108), (40, 94), (100, 116), (330, 116), (390, 92), (446, 110), (505, 86), (EAST, 106)], 138, night, 0)
    # A single cone, a scalloped ice cap and one simple shadowed flank.
    snow, rock, shade = (218, 88, 26) if night else (255, 178, 74)
    west = [(214-round(170*(j/20)**1.3), 22+round(116*j/20)) for j in range(21)]
    east = [(220+round(170*(j/20)**1.3), 22+round(116*j/20)) for j in range(21)]
    d.polygon(west[::-1]+east, rock)
    d.polygon(east+[(231, 138), (236, 105), (224, 76), (229, 52), (220, 35)], shade)
    hem = [(151, 82), (163, 97), (172, 86), (184, 109), (194, 91), (206, 115), (217, 95), (225, 104), (224, 76), (229, 52), (220, 35)]
    d.polygon(west[:12][::-1]+east[:1]+hem[::-1], snow)
    for a, b, q in ((236, 43, 42), (252, 57, 38), (270, 71, 27)):
        d.polygon([(a-4, b), (a+5, b+4), (a+8, b+q)], snow)
    d.line(west[::-1]+east, 230 if night else 0, 2)
    d.rectangle((WEST, 134, EAST, 139), 0)


def _pehuen(d, r, x, y, h, night):
    """Araucaria: a bare trunk and one flat umbrella of upturned arms."""
    w = max(2, h//24)
    d.polygon([(x-w-1, y), (x-w+1, y-h), (x+w-1, y-h), (x+w+1, y)], 0)
    for j in range(4):
        b = y-h*(.68+.095*j)
        reach = h*(.36-.065*j)
        for s in (-1, 1):
            arm = _curve((x, b), (x+s*reach*.75, b+h*.07), (x+s*reach, b-h*.07))
            d.line(arm, 0, max(4, h//17))
            d.line([(u, v-1) for u, v in arm[4:]], 235 if night else 220, 1+night)


def _huechulafquen(d, r, night):
    bank = [(WEST, 180), (-60, 188), (30, 196), (96, 222), (330, 222), (376, 198), (450, 186), (EAST, 180)]
    _fill(d, bank, 0)
    for x, y, h in ((-104, 188, 121), (-22, 197, 98), (54, 211, 130), (372, 205, 128), (444, 191, 96), (518, 187, 122)):
        _pehuen(d, r, x, y, h, night)


def _south_wall(d, r, night):
    _massif(d, r, [(WEST, 112), (-88, 82), (-20, 110), (48, 90), (104, 116), (326, 116), (376, 86), (430, 110), (492, 80), (EAST, 108)], 146, night, .3)
    # Broad south wall with its two summits, then three bold glacier bands.
    _massif(d, r, [(58, 146), (112, 98), (143, 72), (163, 44), (184, 33), (203, 31), (230, 17), (258, 43), (282, 72), (322, 100), (374, 146)], 150, night, .62)
    for path in ([(130, 91), (156, 82), (180, 90), (212, 79)], [(106, 116), (142, 106), (178, 117), (220, 106)]):
        d.line(path, 0, 3)
    d.rectangle((WEST, 147, EAST, 150), 0)
    # A clear gravel shore keeps the pack animals out of the lagoon.
    d.rectangle((WEST, 150, EAST, 172), 110 if night else 244)
    d.line((WEST, 171, EAST, 171), 0, 2)


def _horcones(d, r, night):
    for edge in ([(WEST, 186), (-40, 194), (34, 210), (96, 240)], [(318, 240), (370, 211), (456, 193), (EAST, 186)]):
        _fill(d, edge, 0)
        d.line(edge, 150 if night else 90, 2)


def _valle(d, r, night):
    snow = 206 if night else 255
    _massif(d, r, [(WEST, 80), (-92, 46), (-34, 88), (24, 54), (84, 90), (152, 46), (176, 62), (218, 24), (284, 82),
                   (340, 44), (402, 84), (462, 42), (EAST, 78)], 142, night, .5)
    slope = [(WEST, 126), (-20, 130), (90, 124), (190, 112), (300, 98), (420, 84), (EAST, 78)]
    _fill(d, slope, snow)
    d.line(slope, 0)
    for x, y, n in ((30, 158, 80), (95, 174, 92), (240, 143, 70), (322, 128, 72), (-90, 150, 70), (440, 120, 70)):
        d.line((x, y, x+n, y-n*.13), 130 if night else 190)


def _village(d, r, night):
    # One roomy mountain refuge and two sturdy towers carry the whole scene.
    for x, y, w in ((58, 170, 38), (-78, 172, 40), (470, 146, 40)):
        d.rectangle((x-w, y-28, x+w, y), 74 if night else 190, 0)
        d.polygon([(x-w-9, y-26), (x, y-59), (x+w+9, y-26)], 0)
        d.polygon([(x-w-9, y-29), (x, y-65), (x+w+9, y-29), (x+w+2, y-29), (x, y-55), (x-w-2, y-29)], 255, 0)
        for a in (-24, 0, 24):
            d.rectangle((x+a-6, y-20, x+a+6, y-9), 255 if night else 0, 0)
    for x, foot in ((181, 146), (330, 120), (-10, 150), (500, 100)):
        top = argentina_life.haul(x)
        d.line((x, top-6, x, foot), 0, 5)
        d.line((x-12, top-1, x+12, top-7), 0, 4)
        d.line((x-1, top-3, x-1, foot), 230)
    d.line([(x, argentina_life.haul(x)) for x in range(WEST, EAST+1, 8)], 0 if not night else 190, 2)


def _calchaqui(d, r, night):
    # Two quiet mountain layers and an empty road to one vanishing point.
    _fill(d, [(WEST, 80), (-70, 62), (12, 82), (92, 65), (178, 84), (270, 68), (350, 85), (440, 64), (EAST, 80)], 62 if night else 196)
    near = [(WEST, 108), (-80, 96), (20, 108), (110, 101), (204, 116), (306, 102), (404, 110), (490, 97), (EAST, 108)]
    _fill(d, near, 34 if night else 112)
    d.line(near, 130 if night else 0)
    d.rectangle((WEST, 128, EAST, 240), 96 if night else 250)
    d.polygon([(202, 128), (206, 128), (258, 240), (110, 240)], 16 if night else 96)
    d.line((202, 128, 110, 240), 255, 2)
    d.line((206, 128, 258, 240), 255, 2)
    for y in (142, 158, 180, 211):
        n = (y-126)*.3
        d.line((204-(y-128)*.18, y, 204-(y+n-128)*.18, y+n), 255, 1+(y-128)//24)
    for x, h in ((-96, 24), (-20, 20), (92, 19), (138, 14), (254, 15), (390, 23), (470, 20)):
        _cardon(d, r, x, 137, h, night)


def _cardon(d, r, x, y, h, night):
    """A Trichocereus: fluted column, candelabra elbows and a halo of spines."""
    w = max(1, h//11)
    limbs = [[(x, y), (x, y-h)]]
    if h > 13:
        for s, a, b in ((-1, .36, .78), (1, .48, .91), (-1, .60, .92), (1, .29, .60))[:2+(h > 60)+(h > 85)]:
            n = s*h*(.16+.10*(a < .4))
            limbs.append([(x, y-h*a), (x+n*.7, y-h*(a+.02)), (x+n, y-h*(a+.09)), (x+n, y-h*b)])
    for i, path in reversed(list(enumerate(limbs))):
        k = w if i == 0 else max(1, round(w*.72))
        d.line(path, 0, 2*k+1, joint='curve') if h > 40 else d.line(path, 0, 2*k+1)
        a, b = path[-1]
        d.ellipse((a-k, b-k, a+k, b+k), 0)
        if h > 40:
            for j, tone in ((-.6, 226), (-.1, 150), (.45, 92)):
                q = round(j*k)
                d.line([(u+q, v) for u, v in path], tone if not night else tone*9//10, 1+(k > 5 and j < -.5))
            for v in range(round(b), round(path[-2][1]), 5):
                d.line((a-k-2, v, a-k, v+1), 0)
                d.line((a+k, v+1, a+k+2, v), 0)
        if h > 60:
            for j in range(-k+1, k, 3):
                d.ellipse((a+j-1, b-k-2, a+j+2, b-k+1), 230, 0)


def _quebrada(d, r, night):
    for x, y, h in ((-104, 210, 132), (-26, 196, 82), (56, 204, 96), (300, 208, 146), (368, 192, 80), (452, 210, 130), (522, 194, 86)):
        _cardon(d, r, x, y, h, night)
        d.ellipse((x-h//7, y-2, x+h//3, y+3), 0)


def _icefield(d, r, night):
    _massif(d, r, [(WEST, 72), (-88, 28), (-20, 68), (62, 34), (134, 72), (262, 74), (338, 30), (392, 62), (458, 24), (EAST, 66)], 104, night, .45)
    ice = 196 if night else 255
    _fill(d, [(WEST, 92), (-20, 86), (110, 73), (205, 69), (300, 76), (420, 88), (EAST, 93)], ice, 150)
    d.line([(WEST, 92), (-20, 86), (110, 73), (205, 69), (300, 76), (420, 88), (EAST, 93)], 0)
    # Ranks of small seracs grow toward one continuous, broken front.
    for y, step, h in ((84, 13, 3), (92, 19, 6)):
        rank = []
        for x in range(WEST, EAST+step, step):
            u = y+((x-205)/340)**2*9
            rank += [(x, u), (x+step*.35, u-h-r.randrange(3))]
        d.line(rank, 60 if night else 110)
    crest, x = [(WEST, 104)], WEST
    while x < EAST:
        w, y = r.randint(9, 21), r.randint(98, 110)
        crest += [(x+w*.3, y-r.randint(2, 7)), (x+w*.7, y+r.randint(0, 4)), (x+w, y+r.randint(3, 9))]
        x += w
    d.polygon(crest+[(EAST, 152), (WEST, 152)], 232 if night else 255)
    d.line(crest, 0, 2)
    x = WEST+5
    while x < EAST:
        # Crevasses: tapering black wedges of very different lengths.
        w, n = r.randint(3, 8), r.choice((14, 20, 27, 38, 46))
        top = r.randint(106, 112)
        lean = r.randint(-4, 4)
        d.polygon([(x, top), (x+w, top-2), (x+w*.6+lean, top+n*.55), (x+w*.4+lean, min(151, top+n))], 0)
        if r.random() < .45:
            d.polygon([(x+w, top), (x+w+11, top+7), (x+w+9, 151), (x+w*.7+lean, 151)], 120 if night else 206)
        x += r.randint(17, 34)
    d.line((WEST, 152, EAST, 152), 0, 3)


def _mirador(d, r, night):
    # Only the wings contain the southern beech on the viewing peninsula.
    _fill(d, [(388, 240), (418, 209), (470, 190), (EAST, 178)], 0)
    for x, y, h in ((448, 199, 86), (516, 186, 102)):
        _jacaranda(d, r, x, y, h, night)


def _beagle(d, r, night):
    _massif(d, r, [(WEST, 100), (-88, 58), (-24, 104), (40, 66), (100, 106), (150, 78), (190, 104), (262, 96), (322, 54), (384, 102), (448, 58), (EAST, 100)], 134, night, .5)
    d.rectangle((WEST, 128, EAST, 135), 0)


def _seal(d, x, y, s, night, up=True):
    """Resting sea lion with a raised neck, or a long low back."""
    rim = 150 if night else 226
    if up:
        d.polygon([(x-13*s, y), (x-6*s, y-5*s), (x+2*s, y-7*s), (x+5*s, y-14*s), (x+8*s, y-16*s), (x+13*s, y-14*s),
                   (x+9*s, y-12*s), (x+9*s, y-4*s), (x+13*s, y)], 0)
        d.line((x-6*s, y-5*s, x+2*s, y-7*s, x+5*s, y-14*s), rim)
    else:
        d.polygon([(x-14*s, y), (x-9*s, y-4*s), (x, y-6*s), (x+8*s, y-5*s), (x+13*s, y-2*s), (x+13*s, y)], 0)
        d.line((x-9*s, y-4*s, x, y-6*s, x+8*s, y-5*s), rim)


def _eclaireurs(d, r, night):
    stone = 226 if night else 255
    rock = [(82, 188), (98, 176), (130, 172), (153, 160), (180, 153), (242, 153), (268, 163), (302, 170), (330, 179), (342, 188)]
    d.polygon(rock, 0)
    for path in ([(104, 180), (132, 176), (154, 166)], [(168, 176), (190, 162), (216, 164)], [(250, 164), (268, 170), (299, 176)]):
        d.line(path, 120 if night else 170, 2)
    # Three equal bands and an oversized lantern make the subject immediate.
    x = 211
    d.polygon([(x-20, 156), (x-12, 70), (x+12, 70), (x+20, 156)], 0, stone if night else 0)
    d.polygon([(x-14, 98), (x+14, 98), (x+17, 127), (x-17, 127)], stone)
    d.polygon([(x+7, 98), (x+14, 98), (x+17, 127), (x+9, 127)], 130)
    for a, b, c, e in ((-10, 73, -12, 96), (-16, 129, -18, 153)):
        d.line((x+a, b, x+c, e), 220, 2)
    d.rounded_rectangle((x-5, 137, x+5, 156), 4, 0, 255)
    d.rectangle((x-17, 66, x+17, 71), 0, stone if night else 0)
    d.rectangle((x-9, 47, x+9, 66), 255, 0, 2)
    d.polygon([(x-13, 48), (x, 34), (x+13, 48)], 0, stone if night else 0)
    d.line((x, 27, x, 36), 0 if not night else 230, 2)
    # Three large, separate animals instead of a noisy colony.
    for a, b, s, up in ((116, 175, 1.35, True), (292, 169, 1.4, True), (-70, 188, 1.5, True), (470, 186, 1.5, True)):
        if a < 0 or a > 400:
            d.ellipse((a-52, b-5, a+52, b+15), 0)
        _seal(d, a, b, s, night, up)


def _nuevo_gulf(d, r, night):
    for edge in ([(WEST, 76), (30, 80), (96, 88), (126, 108)], [(326, 108), (350, 98), (420, 90), (EAST, 84)]):
        _fill(d, edge, 64 if night else 190, 108)
        d.line(edge, 180 if night else 0, 2)
    d.line((WEST, 108, EAST, 108), 0, 2)


def _pinguinera(d, r, night):
    beach = [(x, argentina_life.shoreline(x)) for x in range(190, EAST+1, 6)]
    d.polygon(beach+[(EAST, 240), (190, 243)], 124 if night else 255)
    d.line(beach, 0, 2)
    d.polygon([(WEST, 204), (-80, 206), (-20, 240), (WEST, 240)], 124 if night else 255, 0)
    for x, y, h, left in ((456, 184, 40, True), (500, 182, 36, False), (-108, 222, 38, False)):
        argentina_life.penguin(d, x, y, h, 0, night, left)


def _barrancas(d, r, night):
    # Long horizontal cliffs belong to Ischigualasto even without red rock.
    for edge, tone in (([(WEST, 105), (-116, 92), (-20, 90), (4, 101), (88, 98), (116, 112), (314, 112), (344, 94), (472, 90), (496, 102), (EAST, 99)], (58, 176)),):
        _fill(d, edge, tone[0] if night else tone[1], 143)
        d.line(edge, 170 if night else 0, 2)
        for y in (119, 130):
            d.line((WEST, y, EAST, y), 104 if night else 0)
    d.rectangle((WEST, 141, EAST, 240), 86 if night else 244)
    d.line((WEST, 141, EAST, 141), 0, 2)
    for x, y, n in ((-110, 166, 60), (12, 160, 74), (292, 158, 70), (438, 170, 66), (70, 204, 90), (270, 210, 86)):
        d.line(_curve((x, y), (x+n//2, y-6), (x+n, y+2)), 28 if night else 170)


def _hongo(d, r, night):
    lit, shade = (206, 34) if night else (255, 92)
    d.ellipse((186, 174, 312, 189), 0 if night else 130)
    # El Hongo: a slender sandstone neck under one wide, tilted slab.
    stem = [(183, 183), (193, 165), (202, 144), (199, 122), (194, 105), (238, 105), (233, 125), (231, 145), (239, 166), (249, 183)]
    d.polygon(stem, lit, 0)
    d.polygon([(220, 105), (238, 105), (233, 125), (231, 145), (239, 166), (249, 183), (227, 183), (221, 162), (216, 144), (221, 124)], shade, 0)
    cap = [(147, 101), (151, 84), (166, 72), (190, 66), (229, 62), (260, 68), (280, 80), (287, 94), (279, 106), (247, 113), (188, 113), (160, 110)]
    d.polygon(cap, lit, 0)
    d.polygon([(287, 94), (279, 106), (247, 113), (188, 113), (160, 110), (147, 101), (190, 104), (240, 100), (262, 86), (260, 68), (280, 80)], shade)
    d.line(cap+cap[:1], 235 if night else 0, 2)
    for path in ([(166, 88), (205, 86), (238, 82)], [(204, 155), (217, 157)], [(203, 133), (216, 134)]):
        d.line(path, 70 if night else 130)
    # The valley's naturally round stones: the 'bowling pitch'.
    for x, y, q in ((66, 172, 13), (320, 174, 14), (356, 183, 10), (-88, 180, 15), (-34, 172, 10), (456, 181, 16), (508, 172, 11)):
        d.ellipse((x-q, y-3, x+q*2, y+4), 0 if night else 150)
        d.ellipse((x-q, y-q*2+2, x+q, y+2), shade, 0)
        d.ellipse((x-q+1, y-q*2+3, x+q*.55, y+1), lit)


def _nahuel_huapi(d, r, night):
    _massif(d, r, [(WEST, 92), (-90, 48), (-24, 88), (48, 52), (104, 86), (152, 44), (180, 60), (216, 22), (286, 82), (344, 46), (404, 86), (470, 48), (EAST, 84)], 138, night, .5)
    hill = [(WEST, 126), (-40, 118), (70, 128), (128, 116), (310, 116), (372, 128), (450, 118), (EAST, 124)]
    _fill(d, hill, 0, 145)
    # Llao Llao: three clear roofs, large windows, and a pale lawn below.
    d.polygon([(96, 144), (122, 129), (308, 129), (340, 144)], 116 if night else 255, 0)
    wall = 170 if night else 255
    for x, w in ((117, 66), (246, 68)):
        d.rectangle((x, 107, x+w, 131), wall, 0)
        d.polygon([(x-6, 108), (x+7, 92), (x+w-7, 92), (x+w+6, 108)], 0, 190 if night else 0)
        for a in range(x+10, x+w-3, 15):
            d.rectangle((a-3, 114, a+4, 123), 0 if not night else 255, 0)
    d.rectangle((179, 91, 249, 133), wall, 0)
    d.polygon([(170, 93), (190, 65), (238, 65), (258, 93)], 0, 190 if night else 0)
    d.polygon([(198, 93), (214, 74), (230, 93)], wall, 0)
    for a in range(190, 245, 16):
        for b in (99, 115):
            d.rectangle((a-4, b, a+4, b+9), 0 if not night else 255, 0)
    d.line((WEST, 144, EAST, 144), 0, 2)


def _arrayanes(d, r, night):
    _fill(d, [(WEST, 184), (-30, 198), (40, 210), (96, 240)], 0)
    _fill(d, [(326, 240), (374, 208), (450, 194), (EAST, 184)], 0)
    for x, y, h in ((-108, 198, 112), (-42, 202, 86), (30, 214, 124), (378, 211, 118), (446, 202, 88), (514, 196, 114)):
        # Tiered silhouettes, with no per-needle highlights.
        d.line((x, y-h, x, y), 0, 5)
        for j in range(5):
            b, w = y-h+j*h*.18, h*(.09+j*.036)
            d.polygon([(x, b-5), (x-w, b+h*.24), (x+w, b+h*.24)], 0)
            d.line((x-w*.8, b+h*.215, x-w*.15, b+h*.05), 210)


def _wetland(d, r, night):
    _fill(d, [(WEST, 116), (20, 117), (128, 121), (232, 121), (340, 116), (EAST, 115)], 0, 125)
    for x, h in ((-112, 55), (-44, 44), (36, 32), (152, 62), (284, 58), (350, 33), (440, 62), (508, 48)):
        _caranday(d, x, 121, h, night)


def _caranday(d, x, y, h, night):
    a, b = x+h//11, y-h
    d.line((x, y, a, b), 0, 1+h//22)
    size = h*.24
    for i in range(17):
        u = -pi*1.18+i*pi*1.36/16
        p, q = a+size*cos(u), b+size*sin(u)
        d.line((a, b, p, q), 0, 2)
        if night or i % 3 == 0:
            d.line((a, b, p, q), 190 if night else 214)
    d.ellipse((a-size*.33, b-size*.3, a+size*.33, b+size*.42), 0)


def _camalotes(d, r, night):
    bank = [(214, 194), (238, 183), (280, 177), (350, 175), (440, 172), (EAST, 170)]
    d.polygon(bank+[(EAST, 206), (420, 206), (270, 203)], 0)
    d.line(bank, 170 if night else 0, 2)
    # One large capybara carries the scene; its family waits off to the east.
    _capybara(d, 287, 180, 1.9, night)
    _capybara(d, 454, 173, 1.45, night)
    for x, h, lean in ((-128, 78, 6), (-104, 55, -4), (-70, 71, 8), (-39, 58, 5), (-8, 82, 7), (12, 58, -5), (29, 77, 6), (48, 47, 5), (388, 56, -7), (510, 72, -5), (532, 54, 4)):
        stem = _curve((x, 242), (x, 242-h*.6), (x+lean, 242-h))
        d.line(stem, 0, 3)
        d.line((x+lean, 230-h, x+lean, 245-h), 0, 6)
        if night:
            d.line((x+lean-1, 232-h, x+lean-1, 243-h), 150)


def _capybara(d, x, y, s, night, ink=0):
    """Barrel body, short legs and the unmistakable square muzzle."""
    if night and not ink:
        # A moonlit rim lifts the whole silhouette off the dark lagoon.
        for a, b in ((-2, 0), (0, -2), (2, -1)):
            _capybara(d, x+a, y+b, s, night, 225)
    rim = ink or 226
    for a in (-15, -10, 6, 11):
        d.line((x+a*s, y-7*s, x+a*s, y), ink, max(2, round(3.4*s)))
    d.rounded_rectangle((x-20*s, y-20*s, x+15*s, y-4*s), 7*s, ink)
    d.polygon([(x+6*s, y-19*s), (x+13*s, y-25*s), (x+20*s, y-25*s), (x+29*s, y-22*s), (x+30*s, y-14*s),
               (x+22*s, y-12*s), (x+13*s, y-7*s)], ink)
    d.ellipse((x+11*s, y-28*s, x+15*s, y-23*s), ink)
    d.arc((x-19*s, y-19*s, x-3*s, y-7*s), 185, 275, rim)
    d.line((x-10*s, y-19*s, x+5*s, y-19*s), rim)
    d.ellipse((x+20*s-1, y-22*s, x+20*s+1, y-22*s+2), 255)
    d.line((x+25*s, y-15*s, x+29*s, y-16*s), rim)


# far plate, near plate, first water row (or None), focus of the sun's path
_ART = {'obelisco': (_obelisk, _plaza, None, None), 'colon': (_opera, _lavalle, None, None),
        'puertomadero': (_docks, _woman_bridge, 152, 205), 'iguazu': (_cataract, _jungle, None, None),
        'mendoza': (_cordon, _malbec, None, None), 'lanin': (_lanin, _huechulafquen, 139, 214),
        'aconcagua': (_south_wall, _horcones, 173, 217), 'laslenas': (_valle, _village, None, None),
        'cardones': (_calchaqui, _quebrada, None, None), 'peritomoreno': (_icefield, _mirador, 152, 198),
        'ushuaia': (_beagle, _eclaireurs, 135, 160), 'valdes': (_nuevo_gulf, _pinguinera, 109, 171),
        'ischigualasto': (_barrancas, _hongo, None, None), 'bariloche': (_nahuel_huapi, _arrayanes, 145, 210),
        'ibera': (_wetland, _camalotes, 125, 184)}
KEYS = tuple(_ART)
WATER = {key: art[2] for key, art in _ART.items() if art[2] is not None}


@lru_cache(maxsize=4)
def _panorama(key, night):
    """Both opaque layers at full width. Only scenery is ever cached."""
    r = Random(key)
    back, front = (Image.new('L', (WIDTH, 240), _CLEAR) for _ in range(2))
    far, near, water, _ = _ART[key]
    far(World(ImageDraw.Draw(back)), r, night)
    if key == 'mendoza':
        _vineyard(World(ImageDraw.Draw(back)), r, night)
    if water is not None:
        _lake(back, r, water, night)
    near(World(ImageDraw.Draw(front)), r, night)
    return back, front


@lru_cache(maxsize=6)
def _plates(key, night):
    return tuple(_split(im.crop((WING, 0, WING+400, 240))) for im in _panorama(key, night))


def wing(key, right, night):
    """Overscan plates for panorama, drawn outside-in like its own artists."""
    plates = []
    for im in _panorama(key, bool(night)):
        im = im.crop((WIDTH-WING-JOIN, 0, WIDTH, 240) if right else (0, 0, WING+JOIN, 240))
        plates.extend(_split(ImageOps.mirror(im) if right else im))
    return tuple(plates)


def life(d, key, right, t, night, kind, options):
    """Run the same world-space motion through either overscan window."""
    d = World(d, EAST-1 if right else WING, right)
    argentina_life.behind(d, key, t, night, kind, options)
    if getattr(options, 'traffic', True) and key in argentina_life.CROSSING:
        argentina_life.traffic(d, key, t, night)
    argentina_life.front(d, key, t, night, kind, options)


def draw(im, key, t, night, kind, options, tilt=0):
    """Paint onto the caller's L sky in place. Time in seconds, tilt in pixels."""
    key = key.strip().casefold()
    back, front = _plates(key, bool(night))
    _, _, water, focus = _ART[key]
    tilt = max(-28, min(28, tilt))
    far, near = round(-.42*tilt), round(.39*tilt)
    if not getattr(options, 'motion', True):
        t = 0
    plain = ImageDraw.Draw(im)
    distant, close = World(plain, far), World(plain, near)
    birds = getattr(options, 'wildlife', True) and not night and kind in ('sun', 'partly', 'unknown')
    if birds and key not in argentina_life.CONDORS:
        argentina_life.birds(distant, key, t)
    _paste(im, back, far)
    if birds and key in argentina_life.CONDORS:
        argentina_life.birds(distant, key, t)
    if water is not None:
        _ripples(plain, water, t, kind, night, focus+far)
    argentina_life.behind(distant, key, t, night, kind, options)
    traffic = getattr(options, 'traffic', True)
    if traffic and key not in argentina_life.CROSSING:
        argentina_life.traffic(distant, key, t, night)
    _paste(im, front, near)
    if traffic and key in argentina_life.CROSSING:
        argentina_life.traffic(close, key, t, night)
    argentina_life.front(close, key, t, night, kind, options)
