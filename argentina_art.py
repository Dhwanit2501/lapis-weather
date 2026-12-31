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
from global_art import _curve, _fir, _paste
from india_art import _arch, _coping
from travel_art import _CLEAR, _buildings, _grove, _split
from west_art import _granite, _rough, _tuft
from world_more import _lantern, _ripples


SCENES = (('obelisco', 'Obelisco'), ('colon', 'Teatro Colón'),
          ('puertomadero', 'Puerto Madero'), ('iguazu', 'Cataratas del Iguazú'),
          ('mendoza', 'Viñedos de Mendoza'), ('lanin', 'Volcán Lanín'),
          ('aconcagua', 'Aconcagua'), ('laslenas', 'Las Leñas'),
          ('cardones', 'Los Cardones, Salta'), ('peritomoreno', 'Glaciar Perito Moreno'),
          ('ushuaia', 'Faro de Ushuaia'), ('valdes', 'Península Valdés'),
          ('purmamarca', 'Cerro Siete Colores'), ('bariloche', 'Bariloche'),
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


def _massif(d, r, ridge, floor, night, snow=.7, reach=1.):
    """Facets fall away from a fixed crest: lit to the west, ink to the east."""
    rim = _rough(r, ridge, 4, 1.8)
    _fill(d, rim, 66 if night else 160, floor)
    white = 190 if night else 255
    for (x, y), (u, v) in zip(rim, rim[1:]):
        h = (floor-y)*reach
        if h < 4:
            continue
        for j in range(2):
            n = h*r.uniform(.3, .95)
            run = n*r.uniform(.15, .62)*(1 if v > y else -1)
            lit = v <= y
            tones = ((white, white, 112, 84) if lit else (0, 0, 24, 88))
            if r.random() > snow and lit:
                tones = (84, 100) if night else (178, 208)
            d.polygon([(x, y), (u, v), (u+run, v+n), (x+run*.55, y+n*.62)], r.choice(tones))
    for i in range(len(rim)*2):
        x, y = r.choice(rim)
        if floor-y < 14:
            continue
        b = y+(floor-y)*r.uniform(.1, .8)
        a = x+r.uniform(-.4, .5)*(b-y)
        n = r.randint(3, 13)
        d.line((a, b, a+n*r.choice((-1, 1))*.6, b+n), r.choice((0, 0, white, 120)))
    d.line(rim, 220 if night else 0)
    return rim


def _snowline(d, r, ridge, tone, size):
    for x, y in ridge:
        if r.random() < .8:
            d.polygon([(x-3, y+1), (x, y), (x+4, y+2), (x+r.randint(-7, 5), y+r.randint(size//2, size))], tone)


def _wood(d, r, edge, night, low=5, high=14, floor=240, tone=0):
    """A ragged forest edge with snow-free crowns."""
    rim = _rough(r, edge, 4, 1)
    _fill(d, rim, tone, floor)
    for x, y in rim:
        _fir(d, r, x, y+4, r.randint(low, high), 122 if night else 178)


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
        for _ in range(26):
            a = r.randrange(WIDTH)
            d.line((a, y+row, a+r.randint(1, 4+spread), y+row),
                   r.choice((sky, sky, 0 if night else 109, 94 if night else 255)))


def _speckle(d, r, area, count, inks, length=9):
    left, top, right, bottom = area
    for _ in range(count):
        x, y = r.randrange(left, right), r.randrange(top, bottom)
        d.line((x, y, x+r.randrange(1, length), y-r.randrange(2)), r.choice(inks))


def _apartments(d, r, x, w, y, base, night):
    """Belle Époque Buenos Aires: slate mansard, dormers and iron balconies."""
    wall = r.choice((52, 74, 88)) if night else r.choice((184, 226, 255))
    d.rectangle((x, y, x+w, base), wall, 0)
    d.rectangle((x+w-4, y, x+w, base), 0)
    d.polygon([(x-1, y), (x+4, y-15), (x+w-5, y-15), (x+w+1, y)], 0)
    d.line((x+4, y-15, x+w-5, y-15), 210)
    if r.randrange(3) == 0:
        d.pieslice((x+2, y-30, x+20, y-2), 180, 360, 0)
        d.line((x+11, y-37, x+11, y-28), 200 if night else 0)
        d.arc((x+4, y-28, x+18, y-4), 190, 265, 220)
    for a in range(x+4, x+w-7, 8):
        d.rectangle((a, y-10, a+4, y-3), 0, 235)
        for b in range(y+4, base-7, 12):
            lit = night and r.randrange(5) < 3
            d.rectangle((a, b, a+3, b+7), 255 if lit else 0)
            d.line((a-1, b+8, a+5, b+8), 0 if not night else 150)
    for b in range(y, base-6, 24):
        d.line((x, b, x+w, b), 255)
        d.line((x, b+1, x+w, b+1), 0)


def _obelisk(d, r, night):
    _buildings(d, r, night, 152, 215, 49, 210, WEST, EAST, True)
    for x, w in ((-150, 47), (-102, 39), (-62, 44), (-17, 38), (22, 41), (64, 33), (98, 29),
                 (128, 25), (277, 24), (302, 29), (332, 35), (368, 42), (411, 38), (450, 46), (497, 50)):
        y = round(118-abs(x+w/2-215)*.235)+r.randrange(-7, 8)
        _apartments(d, r, x, w, max(26, y), 154, night)
    # Corrientes: a lit marquee on each corner.
    for x, y in ((124, 121), (276, 121)):
        d.rectangle((x, y, x+27, y+12), 255 if night else 0, 0 if night else 255)
        for a in range(x+3, x+25, 4):
            d.line((a, y+3, a, y+9), 0 if night else 255, 2)
    # 67 metres of white stone; four small windows below the pyramidion.
    stone, shade = (222, 58) if night else (255, 88)
    d.polygon([(195, 158), (204, 29), (215, 9), (226, 29), (235, 158)], 0)
    d.polygon([(197, 157), (206, 30), (217, 30), (221, 157)], stone)
    d.polygon([(221, 157), (217, 30), (224, 30), (233, 157)], shade)
    d.polygon([(206, 28), (215, 12), (217, 28)], stone)
    d.polygon([(217, 28), (215, 12), (224, 28)], shade)
    d.line((205, 29, 225, 29), 0)
    for y in (35, 40):
        d.rectangle((210, y, 213, y+2), 0)
    for y in range(52, 157, 9):
        w = round((y-29)*.075)
        d.line((206-w, y, 217+w//2, y), 176 if night else 206)
    d.rectangle((209, 143, 214, 157), 0)
    d.rectangle((190, 156, 240, 161), 0)
    d.line((191, 157, 239, 157), 255)
    # Nueve de Julio's lanes all converge behind the monument.
    d.rectangle((WEST, 158, EAST, 240), 50 if night else 176)
    for x in range(-760, 1200, 88):
        if abs(x-215) > 70:
            for j in range(5):
                p, q = .10+j*.19, .19+j*.19
                d.line((215+(x-215)*p, 158+82*p, 215+(x-215)*q, 158+82*q), 255, 1+j//2)
    d.rectangle((WEST, 181, EAST, 201), 28 if night else 112)
    for x in range(WEST, EAST, 23):
        d.line((x, 191, x+11, 191), 255)
    for y in (180, 202):
        d.line((WEST, y, EAST, y), 255, 2)


def _hedge(d, r, path, night, size=3):
    """Clipped foliage: a black body with leaves only on the sunny side."""
    for (x, y), (u, v) in zip(path, path[1:]):
        d.line((x, y, u, v), 0, 2*size+3)
        n = max(1, round(max(abs(u-x), abs(v-y))/2))
        for i in range(n+1):
            a, b = x+(u-x)*i/n, y+(v-y)*i/n
            d.ellipse((a-size-1, b-size-1, a+size+1, b+size+1), 0)
        for i in range(n):
            a, b = x+(u-x)*i/n, y+(v-y)*i/n
            d.point((a-r.randrange(size+1), b-r.randrange(size+1)), 196 if night else 236)


def _jacaranda(d, r, x, y, h, night):
    w = h//14+1
    d.line([(x, y), (x+2, y-h//2), (x-3, y-h*2//3)], 0, 2*w)
    for s in (-1, 1):
        d.line([(x+1, y-h//2), (x+s*h//5, y-h*3//4), (x+s*h//3, y-h*4//5)], 0, w+1)
    d.line((x-w+1, y-2, x-w+2, y-h//2), 170)
    for i in range(11):
        u = r.randrange(-h*2//5, h*2//5+1)
        _grove(d, r, x+u, y-h*4//5+round(u*u/h)-r.randrange(h//5), h//6+3, night)


def _plaza(d, r, night):
    grass = [(141, 178), (150, 168), (190, 163), (246, 163), (285, 168), (294, 178)]
    d.polygon(grass, 78 if night else 224, 0)
    # The clipped green initials on the north lawn.
    d.rectangle((174, 140, 204, 176), 40 if night else 255)
    d.rectangle((226, 140, 258, 176), 40 if night else 255)
    _hedge(d, r, [(180, 145), (180, 172)], night)
    for y in (145, 158, 171):
        _hedge(d, r, [(180, y), (194, y)], night, 2)
    _hedge(d, r, [(194, 145), (198, 149), (198, 154), (194, 158), (199, 162), (199, 168), (194, 171)], night, 2)
    _hedge(d, r, [(232, 172), (242, 145), (252, 172)], night, 2)
    _hedge(d, r, [(236, 164), (248, 164)], night, 1)
    d.line((143, 179, 292, 179), 255)
    for x, y, h in ((-128, 184, 83), (-78, 181, 71), (-31, 184, 77), (18, 182, 67), (66, 179, 58), (105, 177, 45),
                    (326, 177, 47), (365, 180, 62), (410, 183, 74), (461, 182, 69), (517, 184, 82)):
        _jacaranda(d, r, x, y, h, night)
    for x in (-54, 42, 132, 303, 388, 489):
        _lantern(d, x, 178, night)


def _opera(d, r, night):
    stone, pale = (92, 176) if night else (214, 255)
    for x, w, y in ((-150, 42, 74), (-107, 38, 88), (-68, 43, 79), (-24, 35, 98), (12, 32, 106),
                    (384, 33, 103), (418, 39, 86), (458, 41, 77), (500, 46, 83)):
        _apartments(d, r, x, w, y, 158, night)
    # Stage house, then the raised salon with its broad pediment.
    d.rectangle((166, 49, 264, 90), 88 if night else 150, 0)
    for x in range(172, 262, 9):
        d.line((x, 51, x, 66), 0, 2)
    d.polygon([(162, 50), (174, 38), (256, 38), (268, 50)], 0)
    d.line((174, 39, 256, 39), 255)
    for x in range(177, 256, 6):
        d.line((x, 40, x+(x-215)//12, 48), 104)
    d.polygon([(126, 72), (215, 49), (304, 72)], 0)
    d.polygon([(138, 70), (215, 51), (292, 70)], stone)
    d.polygon([(158, 69), (215, 55), (272, 69)], 0)
    for x in range(172, 262, 6):
        h = 9-abs(x-215)//7
        d.line((x, 68, x, 68-h), pale, 2)
    d.rectangle((130, 72, 300, 102), stone, 0)
    for x in range(139, 298, 19):
        d.rectangle((x-7, 76, x+7, 99), pale)
        _arch(d, x, 79, 5, 98, 0)
        if night:
            _arch(d, x, 82, 3, 97, 255)
        d.line((x, 81, x, 98), 0 if night else 190)
        for a in (x-9, x+9):
            d.line((a, 75, a, 100), 0, 3)
            d.line((a, 76, a, 99), 255)
    # Two long storeys: paired columns above, rusticated arches at street level.
    d.rectangle((47, 101, 383, 158), stone, 0)
    d.rectangle((47, 131, 383, 158), 70 if night else 190, 0)
    for y in range(134, 158, 5):
        d.line((48, y, 382, y), 0 if night else 128)
    for x in range(57, 380, 18):
        d.rectangle((x-6, 105, x+6, 129), pale)
        _arch(d, x, 109, 4, 127, 0)
        d.polygon([(x-7, 107), (x, 103), (x+7, 107)], 0, 255)
        if night and r.randrange(5):
            _arch(d, x, 112, 2, 126, 255)
        for a in (x-9, x-7):
            d.line((a, 105, a, 129), 0)
        d.line((x-8, 105, x-8, 129), 255)
        _arch(d, x, 136, 5, 157, 0)
        if night:
            _arch(d, x, 140, 3, 157, 236)
        d.line((x, 139, x, 157), 0 if night else 130)
    for x, y, a, b in ((47, 100, 383, 0), (47, 130, 383, 0), (130, 72, 300, 0)):
        _coping(d, x-3, a+3, y)
    for a in range(50, 382, 5):
        d.line((a, 95, a, 99), 0 if not night else 170, 2)
    d.line((48, 94, 129, 94), 0, 2)
    d.line((301, 94, 382, 94), 0, 2)
    for x in (54, 121, 309, 376):
        d.polygon([(x-5, 94), (x-3, 84), (x, 78), (x+3, 84), (x+5, 94)], 0)
        d.line((x-1, 83, x-3, 92), 255)
    # Glazed marquee over the Libertad entrance.
    d.polygon([(166, 137), (264, 137), (274, 144), (156, 144)], 0)
    for x in range(160, 274, 7):
        d.line((x, 143, 215+(x-215)*.88, 138), 255)
    for y in range(156, 168, 4):
        w = (y-156)*2
        d.rectangle((40-w, y, 390+w, y+4), 118 if night else 255, 0)
    d.rectangle((WEST, 168, EAST, 240), 62 if night else 194)
    for y in (172, 193, 206):
        d.line((WEST, y, EAST, y), 0)
        d.line((WEST, y+1, EAST, y+1), 255)
    d.rectangle((WEST, 174, EAST, 192), 25 if night else 108)
    for x in range(WEST, EAST, 26):
        d.line((x, 183, x+13, 183), 255)
    for x in range(WEST, EAST, 19):
        d.line((x, 207, x+(x-215)//5, 240), 0)


def _lavalle(d, r, night):
    # Rubber trees and lanterns frame, but do not cross, the façade.
    for x, y, h in ((-119, 212, 116), (-49, 209, 98), (13, 212, 104), (418, 211, 109), (488, 209, 95), (540, 214, 118)):
        _jacaranda(d, r, x, y, h, night)
    for x in range(WEST, 116, 11):
        _hedge(d, r, [(x, 211), (x+11, 211)], night, 4)
    for x in range(326, EAST, 11):
        _hedge(d, r, [(x, 211), (x+11, 211)], night, 4)
    for x in (-86, 108, 330, 455):
        _lantern(d, x, 209, night)


def _docks(d, r, night):
    # Glass residential towers east of the basins, English brick to the west.
    _buildings(d, r, night, 150, 345, 70, 160, WEST, EAST, True)
    for x, w, y in ((304, 19, 71), (328, 17, 48), (349, 21, 62), (376, 23, 39), (404, 19, 67), (430, 25, 46),
                    (462, 20, 74), (489, 24, 55), (521, 25, 70)):
        glass = 24 if night else r.choice((90, 143, 205))
        d.rectangle((x, y, x+w, 150), 0)
        d.rectangle((x+1, y+1, x+w*2//3, 149), glass)
        d.rectangle((x+3, y-5, x+w-5, y), 0)
        for b in range(y+4, 147, 4):
            d.line((x+1, b, x+w-1, b), 0 if not night else 60)
            for a in range(x+2, x+w-1, 4):
                if r.randrange(3) == 0:
                    d.line((a, b+2, a+1, b+2), 255)
        d.line((x+1, y+1, x+1, 149), 190 if night else 255)
    for x in range(-150, 152, 50):
        y = 113
        brick = 58 if night else 150
        d.rectangle((x, y, x+47, 150), brick, 0)
        for b in range(y+3, 149, 3):
            d.line((x+1, b, x+46, b), 28 if night else 112)
        d.polygon([(x-1, y), (x+7, y-10), (x+40, y-10), (x+48, y)], 0)
        d.line((x+7, y-10, x+40, y-10), 255)
        for a in range(x+6, x+44, 9):
            for b in (y+5, y+16, y+27):
                d.rounded_rectangle((a-2, b, a+3, b+7), 2, 255 if night and r.randrange(3) else 0, 220)
        for b in (y+13, y+24):
            d.line((x, b, x+47, b), 255)
    d.rectangle((WEST, 146, EAST, 152), 0)
    d.line((WEST, 147, EAST, 147), 235)
    for x in range(WEST, EAST, 12):
        _grove(d, r, x, 146, 4, night)


def _woman_bridge(d, r, night):
    # Calatrava's leaning mast; the stays only fan toward the swing span.
    white = 230 if night else 255

    def deck(x):
        return round(148-10*exp(-((x-222)/120)**2))
    base, tip = (232, 143), (161, 24)
    for i in range(18):
        p = .20+i*.043
        a, b = base[0]+(tip[0]-base[0])*p, base[1]+(tip[1]-base[1])*p
        x = 246+i*6
        d.line((a, b, x, deck(x)), 176 if night else 0)
    d.polygon([(219, 146), (tip[0]-1, tip[1]), (tip[0]+1, tip[1]), (246, 146)], 0)
    d.polygon([(221, 145), (tip[0], tip[1]+1), (233, 145)], white)
    d.line((226, 144, 163, 29), 96)
    for x0, x1 in ((WEST, 60), (59, 226), (225, 386), (385, EAST)):
        path = [(x, deck(x)) for x in range(x0, x1+1, 4)]+[(x1, deck(x1))]
        d.polygon(path+[(x, y+8) for x, y in path[::-1]], 0)
        d.line(path, white, 3)
        d.line([(x, y+6) for x, y in path], 128)
        d.line([(x, y-8) for x, y in path], 0 if not night else 200)
        for x, y in path[::2]:
            d.line((x, y-8, x, y), 0 if not night else 160)
    for x, w in ((60, 9), (232, 15), (385, 9)):
        d.polygon([(x-w, 155), (x+w, 155), (x+w-3, 177), (x-w+3, 177)], 0)
        d.line((x-w+2, 156, x-w+4, 175), 220, 2)
        d.ellipse((x-w-6, 173, x+w+6, 181), 0, 220)
    # Retained dock cranes, their jibs clear of the monument.
    for x, s in ((-88, 1), (359, 1), (482, -1)):
        for a in (-13, 13):
            d.line((x+a, 214, x+a//3, 128), 0, 4)
            d.line((x+a-1, 213, x+a//3-1, 129), 210)
        for y in (149, 170, 192):
            w = 4+(y-128)//10
            d.line((x-w, y, x+w, y), 0, 2)
            d.line((x-w, y, x+w+2, y+19), 0)
        d.rectangle((x-10, 110, x+9, 130), 0, 255)
        d.rectangle((x-6, 114, x+1, 120), 255 if night else 170)
        d.line((x, 112, x+36*s, 74), 0, 4)
        d.line((x, 111, x+36*s, 73), 230)
        d.line((x-8*s, 104, x+36*s, 74), 0)
        d.line((x+36*s, 74, x+36*s, 108), 0)
        d.rectangle((x+36*s-2, 108, x+36*s+2, 112), 0)
    d.polygon([(WEST, 207), (30, 207), (92, 214), (400, 214), (EAST, 207), (EAST, 240), (WEST, 240)], 0)
    d.line([(WEST, 208), (30, 208), (92, 215), (400, 215), (EAST, 208)], 255, 2)


def _curtain(d, r, box, night):
    left, right, top, foot = box
    white = 212 if night else 255
    d.polygon([(left, top), (right, top), (right+3, foot), (left-3, foot)], white)
    for x in range(left+1, right, 3):
        y = top+r.randrange(4)
        while y < foot-3:
            n = r.randint(5, 21)
            d.line((x, y, x+r.randrange(-1, 2), min(foot, y+n)), r.choice((white, 104, 160, 190, 50, 0)))
            y += n+r.randrange(5)
    d.line((left, top, right, top), 0)
    d.line((left, top-1, right, top-1), 255)
    d.line((right, top, right+3, foot), 0, 3)


def _cataract(d, r, night):
    # Subtropical forest, the upper river's bright lip and two basalt steps.
    _fill(d, _rough(r, [(WEST, 58), (-40, 63), (60, 56), (150, 60), (270, 55), (400, 61), (EAST, 56)], 5), 66 if night else 146)
    for x in range(WEST, EAST+8, 7):
        _grove(d, r, x, 66+r.randrange(7), r.randint(6, 11), night)
    d.rectangle((WEST, 71, EAST, 90), 118 if night else 236)
    _speckle(d, r, (WEST, 72, EAST, 84), 130, (0, 128, 255), 15)
    for x in range(WEST, EAST, 5):
        d.line((x, 82+r.randrange(6), x+r.randrange(-3, 4), 157), r.choice((0, 0, 26, 70)), 6)
    for box in argentina_life.FALLS:
        _curtain(d, r, box, night)
    ledge = _rough(r, [(WEST, 137), (-60, 144), (20, 139), (92, 146), (131, 142), (170, 157), (219, 160),
                      (262, 145), (330, 143), (410, 140), (490, 146), (EAST, 139)], 5)
    _fill(d, ledge, 0)
    for x, y in ledge:
        if not 152 < x < 243:
            _grove(d, r, x, y+3, r.randint(5, 11), night)
        d.line((x, y+13, x+r.randrange(-4, 5), y+r.randint(20, 44)), r.choice((0, 47, 88, 128)), 2)
    for box in argentina_life.LOWER:
        _curtain(d, r, box, night)
    # Ferns and palms hold the basalt promontories between the torrents.
    for x in (-94, -40, 21, 66, 116, 276, 319, 356, 408, 461, 530):
        for j in range(4):
            _grove(d, r, x+r.randint(-7, 7), 82+j*17, r.randint(4, 8), night)
    pool = _rough(r, [(156, 156), (240, 156), (246, 170), (262, 180), (273, 193), (126, 193), (138, 179), (151, 169)], 4, 3)
    d.polygon(pool, 140 if night else 240)
    _speckle(d, r, (133, 159, 273, 190), 85, (60, 150, 255), 18)
    d.rectangle((WEST, 187, EAST, 240), 62 if night else 156)
    _speckle(d, r, (WEST, 188, EAST, 240), 520, (0, 0, 100, 255), 17)


def _broadleaf(d, r, x, y, size, night):
    for i in range(9):
        u = -pi*(i+.5)/9+r.uniform(-.1, .1)
        a, b = x+size*cos(u), y+size*.8*sin(u)
        m, n = x+size*.55*cos(u), y+size*.5*sin(u)-size*.13
        d.polygon([(x, y), (m-size*.12, n-size*.06), (a, b), (m+size*.12, n+size*.1)], 0,
                  118 if night else 190)
        d.line((x, y, a, b), 150 if night else 226)


def _jungle(d, r, night):
    # A footbridge to the balcony, partly swallowed by the understory.
    rail = [(x, round(187+.00042*(x-330)**2)) for x in range(262, EAST+1, 6)]
    d.polygon(rail+[(x, y+6) for x, y in rail[::-1]], 0)
    for x, y in rail[::2]:
        d.line((x, y-12, x, y+(26 if x % 24 == 0 else 2)), 0, 2)
        d.line((x-1, y-12, x-1, y), 210)
    for j in (6, 12):
        d.line([(x, y-j) for x, y in rail], 0, 2)
        d.line([(x, y-j) for x, y in rail], 235)
    d.line([(x, y+1) for x, y in rail], 255)
    for i, x in enumerate((301, 309, 338, 377, 386, 431, 490)):
        y = round(187+.00042*(x-330)**2)
        h = 13+i % 3
        d.rectangle((x-2, y-h+4, x+2, y-1), 0, 255)
        d.ellipse((x-2, y-h-1, x+2, y-h+4), 0, 255)
    for x in range(WEST, 145, 13):
        _broadleaf(d, r, x, 226-max(0, 90-x)//8, r.randint(24, 37), night)
    for x in range(286, EAST+10, 15):
        _broadleaf(d, r, x, 229-max(0, x-330)//12, r.randint(20, 32), night)
    for x, y, h in ((-117, 226, 129), (6, 235, 118), (398, 238, 139), (528, 231, 121)):
        _pindo(d, r, x, y, h, night)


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
    # Snow above Luján de Cuyo, bare precordillera, then a windbreak of poplars.
    _massif(d, r, [(WEST, 78), (-101, 62), (-70, 73), (-28, 52), (8, 68), (54, 71), (88, 57), (121, 62), (150, 41),
                   (176, 32), (194, 45), (221, 38), (243, 27), (269, 49), (301, 60), (337, 45), (372, 63),
                   (420, 52), (457, 70), (497, 57), (EAST, 73)], 119, night, .85)
    far = _rough(r, [(WEST, 104), (-60, 93), (10, 102), (95, 95), (170, 105), (260, 96), (350, 105), (440, 94), (EAST, 103)], 5)
    _fill(d, far, 38 if night else 118)
    for x, y in far:
        d.line((x, y+2, x+r.randrange(-8, 3), y+14), r.choice((20, 70, 90) if night else (70, 160, 196)))
    d.rectangle((WEST, 119, EAST, 240), 60 if night else 198)
    for x in (*range(WEST, 160, 7), *range(318, EAST+4, 7)):
        h = r.randint(20, 37)
        d.polygon([(x-3, 128), (x-4, 128-h*.55), (x, 128-h), (x+4, 128-h*.5), (x+3, 128)], 0)
        d.line((x-2, 126, x-1, 128-h*.8), 140 if night else 220)
    # Adobe winery: tiled roof, arcaded gallery and stubby bell gable.
    wall = 128 if night else 255
    d.rectangle((179, 110, 302, 131), wall, 0)
    d.polygon([(173, 111), (185, 100), (296, 100), (308, 111)], 0)
    for x in range(184, 300, 5):
        d.line((x, 101, 240+(x-240)*1.1, 110), 150)
    d.polygon([(226, 111), (226, 92), (233, 92), (233, 87), (240, 82), (247, 87), (247, 92), (254, 92), (254, 111)], wall, 0)
    _arch(d, 240, 89, 4, 98, 0)
    d.line((240, 91, 240, 96), 255)
    d.line((240, 73, 240, 82), 0 if not night else 210)
    d.line((237, 76, 243, 76), 0 if not night else 210)
    for x in range(187, 299, 13):
        _arch(d, x, 114, 4, 130, 0)
        if night:
            _arch(d, x, 118, 2, 130, 255)


def _vine(i, y):
    """World x of trellis i, projected toward the winery door."""
    return 240+i*(6+(y-131)*.62)


def _vineyard(d, r, night):
    # Rows widen in perspective; pale soil opens between leafy trellises.
    d.rectangle((WEST, 131, EAST, 240), 96 if night else 236)
    light = 158 if night else 244
    for i in range(-40, 32):
        d.line((_vine(i+.5, 132), 132, _vine(i+.5, 250), 250), 70 if night else 176)
    for i in range(-40, 32):
        y = 134.
        while y < 250:
            w = 1+(y-131)*.115*min(1, 2.2/hypot(1, i*.62))
            x = _vine(i, y)
            if WEST-20 < x < EAST+20:
                d.ellipse((x-w, y-w*1.1, x+w, y+w*.7), 0)
                for _ in range(1+int(w/2)):
                    a, b = x+r.uniform(-.7, .6)*w, y-r.uniform(-.2, 1.)*w
                    d.line((a, b, a+w*.25, b-1), r.choice((light, light, 118)))
            y += max(.5, w*.85/hypot(1, i*.62))
    for i in range(-20, 21, 2):
        for y in (149, 171, 203):
            x, h = _vine(i, y), (y-131)*.30
            if WEST < x < EAST:
                d.line((x, y-h, x, y), 0, 1+int(h/8))
                d.line((x-1, y-h, x-1, y), light)


def _malbec(d, r, night):
    # One close trellis with split leaves and heavy fruit, clear of the label.
    d.line((348, 128, 352, 240), 0, 7)
    d.line((346, 131, 350, 240), 190, 2)
    for y in (143, 168):
        d.line((330, y+3, EAST, y-6), 0, 2)
        d.line((330, y+2, EAST, y-7), 220)
    for i in range(26):
        x, y = 338+(i % 13)*17+r.randrange(-4, 5), 143+(i//13)*24+r.randrange(-6, 7)
        n = r.randint(12, 17)
        ink = r.choice((0, 32, 70) if night else (0, 0, 90))
        lobes = [(x+n*.62*cos(u), y+n*.55*sin(u)) for u in (-pi/2, -.25, .8, pi-.8, pi+.25)]
        for grow, tone in ((1.4, 210 if night else 255), (0, ink)):
            for a, b in lobes:
                w = n*.42+grow
                d.ellipse((a-w, b-w, a+w, b+w), tone)
        for a, b in lobes:
            d.line((x, y+n*.35, a, b), 200)
    for x, y in ((372, 181), (411, 188), (455, 178), (503, 187)):
        for j in range(8):
            for i in range(max(1, 6-j)):
                a, b = x+(i-(5-j)/2)*6, y+j*5
                d.ellipse((a-4, b-4, a+4, b+4), 0, 200)
                d.line((a-2, b-1, a-1, b-2), 255)


def _lanin(d, r, night):
    _massif(d, r, [(WEST, 93), (-96, 80), (-55, 95), (-7, 85), (41, 99), (90, 104), (150, 111), (300, 109),
                   (345, 93), (392, 101), (432, 83), (478, 97), (EAST, 82)], 137, night, .35)
    # A perfect stratovolcano, permanently iced around the summit.
    snow = 205 if night else 255
    west = [(214-round(170*(j/20)**1.35), 24+round(112*j/20)) for j in range(21)]
    east = [(220+round(172*(j/20)**1.35), 24+round(112*j/20)) for j in range(21)]
    d.polygon(west[::-1]+[(217, 21)]+east, 48 if night else 138)
    d.polygon(west[:13][::-1]+[(217, 21)]+[(x-round(j*1.7), y) for j, (x, y) in enumerate(east[:12])], snow)
    d.polygon([(217, 21)]+east+[(245, 136), (231, 82), (224, 48)], 22 if night else 88)
    for i in range(150):
        u = r.uniform(-.84, .84)
        y = 25+r.randrange(83)
        x = 217+round(u*170*((y-24)/112)**1.35)
        n = r.randint(5, 25)
        lean = round(u*n*.9)
        dark = u > .06
        ink = r.choice((0, 0, 60, snow) if dark else (snow, snow, 0, 128, 180))
        d.polygon([(x, y), (x+2, y), (x+lean+3, y+n), (x+lean, y+n)], ink)
    for i in range(30):
        # Tongues of ice end at different contours on the lava ribs.
        u = -.8+i/18.5
        y = r.randrange(68, 117)
        x = 217+round(u*158*((y-24)/112)**1.35)
        d.polygon([(x-5, y-11), (x+4, y-14), (x+round(u*12), y+8)], snow if u < 0 or i % 3 == 0 else 0)
    d.line(west, 0 if not night else 214)
    d.line([(217, 21)]+east, 0 if not night else 160)
    _wood(d, r, [(WEST, 122), (-60, 130), (40, 126), (130, 133), (240, 131), (330, 127), (430, 131), (EAST, 121)], night, 5, 12, 138, 24 if night else 58)
    d.line((WEST, 138, EAST, 138), 0, 2)


def _pehuen(d, r, x, y, h, night):
    """Araucaria: tall bare trunk below upswept, scaled candelabra limbs."""
    w = max(2, h//20)
    d.polygon([(x-w, y), (x-w//2-1, y-h), (x+w//2+1, y-h), (x+w, y)], 0)
    for b in range(y-h+8, y, 5):
        d.line((x-w+1, b, x, b+2), 150 if night else 214)
    for j in range(5):
        b = y-h*(.62+.088*j)
        reach = h*(.36-.052*j)
        for s in (-1, 1):
            for k, q in ((1., 0), (.7, h*.035)):
                arm = _curve((x, b), (x+s*reach*.7, b+h*.055+q), (x+s*reach*k, b-h*.055))
                d.line(arm, 0, max(2, h//27))
                for i, (u, v) in enumerate(arm[4::2]):
                    d.line((u-s*2, v+3, u+s*2, v-4), 0, 2)
                    if i % 2 == 0:
                        d.line((u, v-3, u+s, v-1), 156 if night else 232)
    for s in (-1, 0, 1):
        d.line((x, y-h*.95, x+s*h*.07, y-h*1.06), 0, 3)


def _huechulafquen(d, r, night):
    bank = _rough(r, [(WEST, 171), (-70, 181), (0, 194), (90, 211), (190, 219), (290, 212), (350, 196), (430, 181), (EAST, 169)], 6)
    _fill(d, bank, 0)
    for x, y in bank:
        _tuft(d, x, y+4, r.randint(6, 13), r.randrange(-3, 4), 150 if night else 224)
    _speckle(d, r, (WEST, 215, EAST, 240), 130, (70, 140, 210))
    for x, y, w, h in ((-101, 197, 44, 19), (105, 220, 42, 17), (281, 222, 53, 22), (470, 199, 58, 26)):
        _granite(d, r, x, y, w, h, night)
    for x, y, h in ((-108, 188, 128), (-49, 199, 93), (29, 212, 123), (77, 214, 71),
                    (342, 208, 80), (378, 202, 132), (444, 190, 97), (510, 187, 137)):
        _pehuen(d, r, x, y, h, night)


def _south_wall(d, r, night):
    _massif(d, r, [(WEST, 87), (-104, 70), (-77, 84), (-31, 67), (4, 83), (54, 78), (86, 90), (120, 77), (300, 71),
                   (338, 80), (371, 62), (409, 82), (447, 66), (489, 85), (EAST, 71)], 140, night, .5)
    crest = [(83, 121), (111, 91), (132, 76), (146, 55), (163, 45), (172, 32), (190, 27), (200, 31), (217, 28),
             (228, 21), (239, 25), (249, 39), (266, 44), (279, 59), (301, 74), (320, 95), (356, 122)]
    _massif(d, r, crest, 142, night, .85, .85)
    snow = 208 if night else 255
    # Sheer sedimentary bands and hanging glaciers on the three-kilometre wall.
    for j in range(8):
        y = 48+j*10
        left, right = 151-j*8, 262+j*10
        band = _rough(r, [(left, y+8), (190, y+r.randrange(4)), (229, y+5), (right, y+12)], 5, 2)
        d.line(band, r.choice((0, 0, 72)), 2)
        d.line([(x, b-2) for x, b in band if r.random() < .75], snow)
    for x, y, w, h in ((178, 39, 22, 24), (207, 37, 26, 31), (190, 68, 31, 22), (231, 66, 25, 28), (169, 91, 27, 19), (217, 97, 35, 18)):
        for i in range(9):
            # Broken ice aprons spill over one band and taper onto the next.
            a, b = x+r.randint(-w//2, w//2), y+r.randrange(h//2)
            n, q = r.randint(4, 10), r.randint(6, h)
            d.polygon([(a-n, b+2), (a, b-1), (a+n, b+1), (a+n//2, b+q//2), (a-r.randrange(5), b+q)], snow)
            d.line((a+n, b+1, a+n//2, b+q//2, a-1, b+q), r.choice((0, 80, 150)))
    for side, edge in ((0, [(WEST, 89), (-80, 101), (-12, 104), (47, 117), (96, 135), (150, 151)]),
                       (1, [(278, 151), (321, 133), (365, 121), (420, 100), (480, 101), (EAST, 84)])):
        rim = _rough(r, edge, 4)
        _fill(d, rim, (34, 24)[side] if night else (118, 80)[side], 152)
        for x, y in rim:
            n = r.randint(8, max(9, 150-y))
            d.line((x, y+2, x+(-1)**side*n//2, min(151, y+n)), r.choice((0, 60, 100) if night else (0, 70, 164, 220)), 2)
        d.line(rim, 0)
    d.rectangle((WEST, 150, EAST, 156), 40 if night else 128)
    _speckle(d, r, (WEST, 148, EAST, 156), 190, (0, 220, 96))


def _horcones(d, r, night):
    # The small lagoon is held between brown moraine and clumps of coirón.
    for edge in ([(WEST, 157), (-60, 161), (12, 171), (71, 188), (125, 209), (170, 240)],
                 [(260, 240), (300, 214), (342, 193), (399, 176), (468, 163), (EAST, 158)]):
        rim = _rough(r, edge, 4)
        _fill(d, rim, 42 if night else 138)
        for x, y in rim:
            for _ in range(3):
                b = r.randint(y, 240) if y < 240 else 240
                d.line((x, b, x+r.randint(2, 11), b-1), r.choice((0, 78, 124) if night else (0, 90, 206, 244)))
        d.line(rim, 0, 2)
    for i in range(43):
        x = r.choice((r.randrange(WEST, 118), r.randrange(312, EAST)))
        y = 188+(118-x)//10 if x < 200 else 188+(x-312)//10
        _tuft(d, x, min(238, y+r.randrange(28)), r.randint(9, 20), 4, 164 if night else 240)
    for x, y, w, h in ((-92, 193, 49, 25), (39, 197, 37, 19), (351, 213, 59, 31), (394, 197, 32, 16), (494, 196, 61, 32)):
        _granite(d, r, x, y, w, h, night)


def _valle(d, r, night):
    snow = 190 if night else 252
    _massif(d, r, [(WEST, 60), (-104, 44), (-66, 66), (-20, 49), (28, 66), (72, 47), (111, 66), (145, 48), (177, 27),
                   (196, 36), (212, 24), (237, 42), (262, 35), (291, 58), (330, 40), (369, 61), (414, 38), (460, 60),
                   (502, 41), (EAST, 57)], 140, night, .95)
    slope = _rough(r, [(WEST, 118), (-70, 111), (0, 124), (80, 118), (150, 109), (220, 101), (300, 91), (370, 83), (450, 72), (EAST, 78)], 6)
    _fill(d, slope, snow)
    d.line(slope, 104 if night else 150)
    # Wind-buffed runs, with rock and dark gullies where snow cannot settle.
    for i in range(42):
        x = r.randrange(WEST, EAST)
        y = 124+r.randrange(50)-max(0, x-150)//8
        d.line((x, y, x-r.randint(16, 56), y+r.randint(6, 24)), r.choice((94, 132, 154) if night else (132, 184, 214)))
    for x, y, w, h in ((-107, 134, 43, 17), (24, 136, 31, 12), (330, 112, 38, 15), (410, 104, 47, 19), (498, 107, 49, 21)):
        _granite(d, r, x, y, w, h, night)


def _village(d, r, night):
    snow = 176 if night else 255
    ground = _rough(r, [(WEST, 184), (-40, 179), (60, 183), (150, 191), (260, 198), (350, 187), (450, 181), (EAST, 187)], 7)
    _fill(d, ground, snow)
    _speckle(d, r, (WEST, 192, EAST, 240), 150, (110, 150, 204), 32)
    # Steep-roofed apartment hotels, connected by a ground-floor gallery.
    d.rectangle((-131, 171, 91, 189), 0)
    for x in range(-126, 88, 11):
        d.rectangle((x, 176, x+6, 184), 255 if night else 200)
    for x, w, y in ((-111, 35, 105), (-47, 28, 122), (24, 40, 111), (73, 24, 133), (369, 38, 112), (438, 29, 124), (503, 41, 107)):
        base = 190
        d.polygon([(x-w, base), (x, y), (x+w, base)], 0)
        d.polygon([(x-w+7, base), (x, y+12), (x+w-7, base)], 58 if night else 184)
        d.polygon([(x-w-4, base-3), (x-1, y-5), (x+5, y+1), (x-w+4, base)], snow, 0)
        for b in range(y+26, base-3, 12):
            q = round((b-y-12)*(w-7)/(base-y-12))-4
            d.line((x-q-3, b+8, x+q+4, b+8), 0, 2)
            for a in range(x-q, x+q-2, 7):
                d.rectangle((a, b, a+4, b+6), 255 if night and r.randrange(3) else 0, 220 if not night else 0)
    d.rectangle((338, 180, EAST, 190), 0)
    for x in range(343, EAST, 11):
        d.rectangle((x, 182, x+6, 188), 255 if night else 200)
    for x, y in ((189, 80), (303, 47)):
        # Lift towers stand in front of the runs, square to the haul rope.
        top = argentina_life.haul(x)
        foot = 151 if x < 200 else 132
        d.line((x, top-6, x, foot), 0, 5)
        d.line((x-1, top-4, x-1, foot), 220)
        d.line((x-12, top-1, x+12, top-7), 0, 3)
    for dy in (-3, 4):
        d.line([(x, argentina_life.haul(x)+dy) for x in range(WEST, EAST+1, 8)], 0 if not night else 200)
    for x in range(WEST, EAST, 24):
        if not 112 < x < 325:
            continue
        d.line((x, 206, x, 222), 0, 3)
        d.line((x, 209, x+24, 209), 0, 2)
        d.line((x, 208, x+24, 208), 200)


def _calchaqui(d, r, night):
    for i, edge in enumerate(([(WEST, 72), (-80, 59), (-10, 67), (70, 57), (140, 72), (210, 60), (290, 70), (370, 54), (460, 69), (EAST, 58)],
                              [(WEST, 98), (-60, 82), (40, 95), (115, 84), (205, 101), (290, 91), (360, 81), (450, 96), (EAST, 83)],
                              [(WEST, 113), (-30, 108), (80, 119), (205, 124), (300, 116), (410, 106), (EAST, 113)])):
        rim = _rough(r, edge, 5)
        tone = ((72, 50, 30) if night else (188, 142, 92))[i]
        _fill(d, rim, tone)
        for x, y in rim:
            # Eroded pleats catch low sun on alternating faces.
            n = r.randint(9, 25)
            d.polygon([(x, y), (x+n//2, y+n), (x-n//4, y+n)], max(0, tone-r.choice((0, 34, 60))))
            d.line((x, y, x-n//3, y+n), min(255, tone+62))
        d.line(rim, min(255, tone+80) if night else 40)
    d.rectangle((WEST, 128, EAST, 240), 76 if night else 222)
    _speckle(d, r, (WEST, 129, EAST, 240), 460, (0, 60, 130) if night else (70, 128, 176, 255), 13)
    # Recta Tin Tin runs dead straight to its vanishing point.
    d.polygon([(202, 128), (205, 128), (247, 240), (105, 240)], 30 if night else 96)
    d.line((202, 128, 105, 240), 250, 2)
    d.line((205, 128, 247, 240), 250, 2)
    for y in (133, 140, 150, 164, 184, 211):
        a, b = 203.5-(y-128)*.24, 203.5-(y+(y-126)*.34-128)*.24
        d.line((a, y, b, y+(y-126)*.34), 255, 1+(y-128)//25)
    for i in range(70):
        x, y = r.randrange(WEST, EAST), r.randrange(131, 180)
        if abs(x-204) > 13+(y-128):
            _tuft(d, x, y, 3+(y-128)//5, 1, 170)
    for i in range(36):
        x = r.choice((r.randrange(WEST, 150), r.randrange(252, EAST)))
        _cardon(d, r, x, 133+r.randrange(15), r.randint(9, 25), night)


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
    for x, y, h in ((-117, 215, 126), (-46, 201, 76), (22, 199, 93), (78, 186, 47), (292, 207, 141), (346, 191, 71), (391, 212, 103), (463, 203, 87), (521, 216, 137)):
        d.ellipse((x-h//6, y-3, x+h//2, y+4), 34 if night else 128)
        _cardon(d, r, x, y, h, night)
        for s in (-1, 1):
            _tuft(d, x+s*r.randint(9, 17), y+6, r.randint(10, 19), s*2, 190)
    for x, y, w, h in ((-80, 219, 39, 19), (59, 216, 35, 17), (318, 222, 46, 21), (430, 223, 41, 21), (493, 219, 32, 15)):
        _granite(d, r, x, y, w, h, night)
    for x in range(WEST, EAST, 18):
        if not 88 < x < 254:
            _tuft(d, x, 236, r.randint(13, 24), r.randrange(-4, 5), 160 if night else 236)


def _icefield(d, r, night):
    _massif(d, r, [(WEST, 42), (-101, 25), (-62, 52), (-20, 34), (24, 55), (70, 38), (111, 56), (141, 50), (168, 62),
                   (214, 68), (260, 57), (289, 39), (318, 51), (351, 29), (388, 49), (430, 26), (474, 51), (511, 36), (EAST, 47)], 104, night, .6)
    ice = 176 if night else 248
    surface = [(WEST, 97), (-60, 90), (20, 84), (110, 74), (180, 68), (240, 70), (310, 80), (400, 90), (480, 96), (EAST, 99)]
    _fill(d, _rough(r, surface, 6), ice, 150)
    # Crevasses open across the flow, tightening toward the distant ice cap.
    for i in range(330):
        x, y = r.randrange(WEST, EAST), 73+r.randrange(39)
        if y < 74+abs(x-205)*.085:
            continue
        n = 3+(y-70)//5
        d.line([(x, y), (x+n//2, y-2), (x+n, y+1)], r.choice((60, 100, 132) if night else (92, 146, 190)))
    # The sixty-metre front: towers, blue clefts, overhangs and an ink waterline.
    x = WEST-5
    while x < EAST:
        w = r.randint(7, 15)
        y = 101+r.randrange(-7, 8)+round(4*sin(x*.035))
        cap = [(x, y+4), (x+w*.25, y-r.randint(1, 6)), (x+w*.6, y-r.randrange(5)), (x+w, y+5)]
        d.polygon(cap+[(x+w+1, 151), (x, 151)], r.choice((ice, ice, 214 if not night else 140)), 0)
        d.polygon([(x+w*.62, y), (x+w, y+5), (x+w+1, 151), (x+w*.75, 151)], r.choice((44, 78) if night else (116, 150, 176)))
        for _ in range(3):
            a, b = x+r.uniform(.05, .6)*w, r.randint(y+5, 137)
            d.line([(a, b), (a+r.randrange(-2, 3), b+r.randint(6, 20))], r.choice((0, 112, 168)))
        if r.randrange(3) == 0:
            d.polygon([(x+w-2, y+9), (x+w+2, y+7), (x+w+1, 150), (x+w-3, 150)], 0)
        x += w
    for x in (-88, 37, 176, 263, 418):
        _arch(d, x, 139, r.randint(4, 8), 152, 0)
    d.line((WEST, 151, EAST, 151), 0, 2)


def _mirador(d, r, night):
    # Magellan beech and the stepped steel balconies on the peninsula.
    bank = _rough(r, [(WEST, 218), (-50, 224), (70, 229), (180, 236), (240, 226), (300, 209), (365, 194), (440, 183), (EAST, 172)], 6)
    _fill(d, bank, 0)
    for x, y in bank:
        _grove(d, r, x, y+5, r.randint(6, 12), night)
    for x, y, h in ((377, 198, 95), (430, 189, 118), (497, 183, 101), (541, 178, 127)):
        d.line([(x, y), (x-4, y-h//2), (x+3, y-h)], 0, 5)
        d.line([(x-2, y), (x-6, y-h//2), (x+1, y-h)], 160)
        for i in range(9):
            b = y-h*(.38+i*.066)
            s = -1 if i % 2 else 1
            n = r.randint(17, 31)*(1-i*.055)
            d.line((x, b+6, x+s*n, b-4), 0, 2)
            for j in range(4):
                d.ellipse((x+s*n*(j+1)/4-9, b-7+abs(j-2)*2, x+s*n*(j+1)/4+8, b+1+abs(j-2)), 0)
                d.line((x+s*n*(j+1)/4-6, b-5+abs(j-2)*2, x+s*n*(j+1)/4+4, b-6+abs(j-2)*2), r.choice((90, 170, 234)))
    path = [(262, 217), (305, 210), (305, 203), (351, 197), (351, 189), (430, 182), (EAST, 169)]
    d.line([(x, y+2) for x, y in path], 0, 7)
    d.line(path, 230, 2)
    for (x, y), (u, v) in zip(path, path[1:]):
        for a in range(x, u, 9):
            b = y+(v-y)*(a-x)/(u-x)
            d.line((a, b-13, a, b), 0, 2)
            d.line((a, b-12, a, b), 214)
    for j in (7, 13):
        d.line([(x, y-j) for x, y in path], 0, 3)
        d.line([(x, y-j) for x, y in path], 240)


def _beagle(d, r, night):
    # Navarino on the horizon, then the snow-capped Martial range.
    _massif(d, r, [(WEST, 73), (-105, 57), (-65, 79), (-21, 53), (17, 74), (62, 60), (101, 79), (143, 65), (171, 82), (210, 74),
                   (255, 86), (291, 63), (321, 74), (356, 50), (397, 72), (438, 48), (477, 75), (512, 58), (EAST, 70)], 131, night, .85)
    _wood(d, r, [(WEST, 117), (-40, 122), (70, 119), (180, 126), (300, 121), (410, 116), (EAST, 121)], night, 2, 6, 134, 22 if night else 72)
    d.line((WEST, 134, EAST, 134), 220, 1)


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
    stone = 176 if night else 255
    rock = _rough(r, [(84, 184), (99, 172), (127, 168), (141, 157), (166, 155), (185, 148), (231, 147), (262, 154), (281, 163), (310, 168), (339, 184)], 4, 2)
    d.polygon(rock+[(325, 191), (105, 191)], 0)
    for x, y in rock:
        for _ in range(4):
            b = r.randint(y+2, 189) if y < 187 else 188
            d.line((x, b, x+r.randint(3, 11), b-r.randrange(5)), r.choice((60, 100, 148, 0)), r.randint(1, 3))
        if r.randrange(3):
            d.line((x, y, x+4, y+1), stone, 2)
    # Banded brick tower: 11 metres, gallery and glazed lantern.
    x = 211
    d.polygon([(x-18, 151), (x-10, 71), (x+10, 71), (x+18, 151)], 0)
    for top, foot, tone in ((73, 98, 48 if night else 78), (98, 125, stone), (125, 150, 48 if night else 78)):
        a, b = 9+(top-71)*.1, 9+(foot-71)*.1
        d.polygon([(x-a, top), (x+a*.55, top), (x+b*.55, foot), (x-b, foot)], tone)
        d.polygon([(x+a*.3, top), (x+a, top), (x+b, foot), (x+b*.3, foot)], 0 if tone < 100 else 128)
        d.line((x-a+1, top, x-b+1, foot), 246, 2)
    for y in range(76, 150, 4):
        w = 7+(y-71)//11
        d.line((x-w, y, x+w-4, y), 28 if not 98 < y < 125 else 196)
    d.rounded_rectangle((x-5, 134, x+4, 150), 4, 0, 235)
    d.rectangle((x-3, 106, x+2, 114), 0)
    _coping(d, x-14, x+14, 69)
    for a in range(x-13, x+14, 4):
        d.line((a, 62, a, 69), 0 if not night else 210)
    d.line((x-13, 62, x+13, 62), 0 if not night else 230, 2)
    d.rectangle((x-7, 52, x+7, 69), 0)
    d.rectangle((x-5, 54, x+5, 67), 255 if night else 222)
    d.line((x, 53, x, 68), 0)
    d.polygon([(x-10, 53), (x-5, 45), (x+5, 45), (x+10, 53)], 0)
    d.line((x, 34, x, 46), 0 if not night else 230)
    # Hut, solar panel, sea lions and imperial cormorants share the skerry.
    d.rectangle((248, 139, 271, 156), stone, 0)
    d.polygon([(244, 140), (251, 132), (268, 132), (275, 140)], 0)
    d.rectangle((255, 144, 262, 156), 0)
    for a, b, s, up in ((116, 172, 1, True), (138, 169, .9, False), (158, 160, .8, True), (292, 169, 1, True), (314, 174, .9, False), (177, 170, 1, False), (240, 171, 1.1, True), (269, 178, 1, False)):
        _seal(d, a, b, s, night, up)
    for a in (187, 193, 200, 230, 236, 279, 286, 147, 107):
        b = 147+round(max(0, abs(a-210)-20)*.18)
        d.line((a, b-8, a, b), 0, 3)
        d.line((a, b-9, a+3, b-10), 0)
        d.line((a+1, b-6, a+1, b-2), 255)
    for x, y, w, h in ((-112, 197, 87, 31), (-61, 199, 62, 22), (375, 217, 68, 27), (424, 204, 94, 39), (507, 207, 77, 29)):
        _granite(d, r, x, y, w, h, night)
        _seal(d, x-6, y-h+4, .9, night, x % 2 == 0)


def _nuevo_gulf(d, r, night):
    # Pale marine terraces stand back from an unbroken Atlantic horizon.
    for edge, tone in (([(WEST, 72), (-60, 75), (30, 79), (87, 87), (122, 99), (132, 108)], 188),
                       ([(301, 108), (322, 100), (371, 93), (440, 86), (EAST, 80)], 170)):
        rim = _rough(r, edge, 5, .8)
        _fill(d, rim, tone*2//5 if night else tone, 108)
        d.line(rim, 0, 2)
        for x, y in rim:
            for j in range(1, 5):
                b = y+j*(108-y)/5
                d.line((x, b, x+6, b+r.choice((-1, 0, 1))), r.choice((60, 100, 0) if night else (108, 235, 150)))
            d.line((x, y+3, x+r.randrange(-4, 3), 106), r.choice((0, 80, 130)))
    d.rectangle((WEST, 107, EAST, 110), 40 if night else 150)
    d.line((WEST, 108, EAST, 108), 0)


def _pinguinera(d, r, night):
    # Shingle beach with bunchgrass, burrows and a few nesting Magellanics.
    beach = _rough(r, [(WEST, 193), (-50, 200), (40, 209), (140, 216), (235, 210), (300, 197), (360, 186), (440, 177), (EAST, 168)], 5)
    _fill(d, beach, 96 if night else 226)
    d.line([(x, y-2) for x, y in beach], 255, 3)
    d.line(beach, 0)
    for x, y in beach:
        for _ in range(4):
            b = r.randint(y+2, 240)
            d.ellipse((x, b, x+r.randint(1, 4), b+1), r.choice((0, 80, 140, 255)))
    for x in (*range(-140, 30, 24), *range(379, EAST, 21)):
        y = 225-max(0, x-330)//7 if x > 200 else 222
        _tuft(d, x, y, r.randint(16, 29), 5, 170 if night else 240)
    for x, y in ((388, 198), (447, 192), (502, 189), (-91, 219), (-37, 223)):
        d.pieslice((x-16, y-9, x+16, y+13), 180, 360, 0)
        argentina_life.penguin(d, x+5, y+3, 20, 0, night, x % 2 == 0)


def _seven_colours(d, r, night):
    _massif(d, r, [(WEST, 71), (-90, 57), (-30, 72), (40, 60), (100, 70), (170, 58), (250, 66), (330, 53), (400, 67), (470, 55), (EAST, 69)], 130, night, .2)
    crest = _rough(r, [(WEST, 103), (-90, 88), (-42, 94), (4, 77), (47, 81), (88, 61), (126, 57), (151, 42), (184, 37),
                       (212, 46), (239, 41), (270, 57), (306, 62), (342, 80), (386, 77), (433, 94), (490, 89), (EAST, 103)], 4, 1.4)
    _fill(d, crest, 90 if night else 196, 143)
    # Seven folded beds sweep across the hill, not horizontal wallpaper stripes.
    tones = (56, 128, 22, 160, 84, 178, 40) if night else (118, 246, 62, 206, 146, 255, 84)
    for j, tone in enumerate(tones):
        top = []
        for x, y in crest:
            fold = 9*sin(x*.031+j*.18)+5*sin(x*.071)+(x-190)*.055
            top.append((x, min(143, max(y, y+3+j*12.5+fold))))
        d.polygon(top+[(EAST, 143), (WEST, 143)], tone)
        d.line(top, 0 if j % 2 == 0 else 220, 1)
        for x, y in top:
            if y < 139 and r.random() < .8:
                n = r.randint(4, 11)
                d.line((x, y+2, x+r.randrange(-4, 5), min(142, y+n)), r.choice((0, tone, 104, 240)))
    for i in range(27):
        x, y = r.choice(crest)
        # Dry gullies cut every coloured bed at the same bearing.
        d.line(_rough(r, [(x, y+3), (x+r.randint(-16, 17), y+34), (x+r.randint(-32, 33), 143)], 5, 2), 0 if i % 3 else 220, 1+i % 2)
    d.line(crest, 0 if not night else 214, 2)
    d.rectangle((WEST, 143, EAST, 240), 72 if night else 216)
    for x in range(WEST, EAST+9, 9):
        _grove(d, r, x, 146, r.randint(3, 7), night)


def _purmamarca(d, r, night):
    wall = 104 if night else 232
    for x, w, y in ((-133, 48, 137), (-80, 41, 143), (-34, 53, 134), (25, 47, 141), (78, 43, 136), (124, 37, 142),
                    (275, 38, 141), (317, 51, 135), (373, 41, 142), (419, 55, 133), (479, 46, 140), (528, 38, 136)):
        d.rectangle((x, y, x+w, 173), r.choice((wall, 72 if night else 172)), 0)
        d.rectangle((x-3, y-4, x+w+3, y), 0)
        d.line((x-2, y-3, x+w+2, y-3), 236)
        for a in range(x+3, x+w, 7):
            d.line((a, y+2, a, y+4), 0, 2)
        for b in range(y+9, 171, 7):
            d.line((x+2, b, x+w-2, b), 60 if night else 196)
        d.rectangle((x+7, y+13, x+15, 173), 0)
        d.rectangle((x+w-15, y+13, x+w-7, y+22), 255 if night else 0, 0 if night else 255)
    # Santa Rosa de Lima: thick white walls and a single squat bell tower.
    white = 206 if night else 255
    d.rectangle((193, 129, 269, 174), white, 0)
    d.polygon([(188, 130), (198, 118), (264, 118), (274, 130)], 0)
    for x in range(199, 266, 5):
        d.line((x, 119, 231+(x-231)*1.14, 129), 156)
    d.rectangle((170, 103, 196, 174), white, 0)
    d.rectangle((191, 104, 196, 174), 78 if night else 164)
    _coping(d, 167, 199, 102)
    d.polygon([(168, 102), (183, 89), (198, 102)], 0)
    d.line((183, 77, 183, 90), 0 if not night else 230, 2)
    d.line((179, 81, 187, 81), 0 if not night else 230, 2)
    _arch(d, 181, 108, 6, 124, 0)
    d.polygon([(181, 111), (185, 120), (177, 120)], 220)
    _arch(d, 181, 145, 7, 174, 0)
    d.line((181, 147, 181, 174), 170)
    for x in (212, 232, 252):
        _arch(d, x, 138, 3, 152, 255 if night else 0)
    d.rectangle((WEST, 173, EAST, 240), 88 if night else 228)
    _speckle(d, r, (WEST, 175, EAST, 240), 230, (0, 128, 180, 255), 16)
    # The algarrobo's old limbs and an adobe corner give the lane scale.
    for x, y, h, s in ((345, 214, 130, 1), (-61, 211, 111, -1)):
        d.line([(x, y), (x-7*s, y-h//3), (x+9*s, y-h*2//3)], 0, 11)
        d.line([(x-3, y), (x-10*s, y-h//3), (x+5*s, y-h*2//3)], 170, 2)
        for i in range(7):
            a, b = x+r.randint(-49, 52), y-r.randint(h*3//5, h)
            d.line([(x-3*s, y-h//2), ((x+a)//2, b+13), (a, b)], 0, 4)
            _grove(d, r, a, b, 17, night)
    for x, y, h in ((63, 208, 75), (430, 207, 93), (-120, 208, 85), (509, 211, 71)):
        _cardon(d, r, x, y, h, night)
    for x in range(WEST, EAST, 12):
        if not 75 < x < 300:
            _tuft(d, x, 233, r.randint(8, 18), 2, 180)


def _nahuel_huapi(d, r, night):
    _massif(d, r, [(WEST, 66), (-105, 49), (-63, 67), (-22, 44), (18, 63), (58, 50), (94, 65), (124, 45), (148, 33), (167, 41),
                   (184, 25), (203, 37), (218, 33), (246, 55), (283, 48), (318, 66), (353, 45), (392, 58), (429, 39), (472, 63), (512, 46), (EAST, 59)], 138, night, .75)
    _wood(d, r, [(WEST, 104), (-80, 99), (0, 112), (90, 107), (170, 116), (280, 110), (380, 102), (460, 107), (EAST, 98)], night, 4, 10, 144, 30 if night else 70)
    # Llao Llao on its lawn: long wings below a cypress-shingled central roof.
    lawn = _rough(r, [(79, 144), (117, 132), (160, 124), (287, 122), (336, 132), (380, 144)], 5)
    d.polygon(lawn, 84 if night else 226, 0)
    _speckle(d, r, (110, 134, 340, 143), 55, (0, 140), 7)
    wall = 118 if night else 255
    for x, w, y in ((127, 60, 107), (237, 74, 105)):
        d.rectangle((x, y, x+w, 128), wall, 0)
        d.polygon([(x-5, y+1), (x+6, y-13), (x+w-5, y-13), (x+w+6, y+1)], 0)
        for a in range(x+7, x+w-5, 4):
            d.line((a, y-12, a, y-1), 100)
        d.line((x+6, y-13, x+w-5, y-13), 240)
        for a in range(x+5, x+w-3, 9):
            d.polygon([(a-3, y-3), (a, y-8), (a+3, y-3)], 236, 0)
            for b in (y+4, y+13):
                d.rectangle((a-2, b, a+2, b+5), 255 if night and r.randrange(3) else 0)
    d.rectangle((179, 93, 243, 130), wall, 0)
    d.polygon([(172, 95), (188, 71), (234, 71), (250, 95)], 0)
    for a in range(188, 236, 4):
        d.line((a, 73, 211+(a-211)*1.5, 93), 118)
    d.line((188, 71, 234, 71), 255)
    d.polygon([(200, 95), (211, 78), (222, 95)], wall, 0)
    d.rectangle((208, 87, 214, 93), 0)
    for a in range(185, 241, 8):
        for b in (100, 110, 120):
            d.rectangle((a, b, a+4, b+6), 255 if night and r.randrange(4) else 0)
    for a in (194, 229):
        d.rectangle((a, 62, a+5, 77), 0, 220)
    for x in (101, 112, 119, 319, 329, 342, 356):
        _fir(d, r, x, 143, r.randint(18, 36), 140 if night else 214)
    d.line((WEST, 144, EAST, 144), 0, 2)


def _arrayanes(d, r, night):
    bank = _rough(r, [(WEST, 183), (-70, 195), (10, 202), (99, 216), (190, 228), (285, 219), (344, 202), (420, 193), (EAST, 180)], 6)
    _fill(d, bank, 0)
    for x, y in bank:
        _tuft(d, x, y+5, r.randint(7, 17), r.randrange(-4, 5), 146 if night else 226)
    for x, y, w, h in ((-104, 211, 61, 25), (57, 220, 55, 20), (292, 226, 63, 23), (468, 208, 65, 30)):
        _granite(d, r, x, y, w, h, night)
    for x, y, h in ((-114, 204, 126), (-50, 204, 95), (13, 208, 120), (371, 204, 134), (408, 201, 90), (466, 197, 143), (526, 193, 105)):
        _fir(d, r, x, y, h, 154 if night else 232)
    # Cinnamon-barked arrayanes branch almost from the water.
    for x, y, s in ((58, 218, 1), (344, 212, -1), (434, 203, 1)):
        for i in range(4):
            path = _curve((x+i*3, y), (x+s*(i*9-12), y-37), (x+s*(i*19-27), y-65-i*5))
            d.line(path, 0, 6)
            d.line([(a-1, b) for a, b in path], 186 if night else 238, 2)
            _grove(d, r, *path[-1], 13, night)


def _wetland(d, r, night):
    far = [(WEST, 113), (-60, 109), (40, 113), (150, 116), (260, 114), (360, 110), (450, 113), (EAST, 108)]
    _fill(d, _rough(r, far, 5), 50 if night else 108, 124)
    for x in range(WEST, EAST+8, 8):
        if not 128 < x < 222:
            _grove(d, r, x, 115-r.randrange(6), r.randint(4, 9), night)
    # Fan palms rise singly over the drowned grassland.
    for x, h in ((-113, 52), (-85, 38), (-31, 57), (6, 43), (46, 35), (92, 50), (118, 31), (246, 39), (276, 62), (299, 45), (351, 36), (389, 56), (434, 41), (481, 60), (520, 45)):
        _caranday(d, x, 121, h, night)
    d.rectangle((WEST, 120, EAST, 125), 0)
    for x in range(WEST, EAST, 4):
        d.line((x, 125, x+r.randrange(-2, 3), 119-r.randrange(5)), r.choice((0, 0, 170)))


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
    # Floating island: capybara and jabiru, with an open channel to the west.
    bank = _rough(r, [(230, 188), (252, 178), (290, 173), (345, 172), (420, 168), (490, 172), (EAST, 165)], 5)
    d.polygon(bank+[(EAST, 215), (430, 209), (300, 204), (243, 196)], 0)
    for x, y in bank:
        _tuft(d, x, y+4, r.randint(5, 13), r.randrange(-2, 3), 150 if night else 230)
    for x in range(236, EAST, 7):
        y = 194+(x-236)//17 if x < 430 else 206
        d.ellipse((x-5, y-3, x+6, y+3), 80 if night else 190, 0)
        d.line((x, y, x+5, y-1), 0)
    _jabiru(d, 336, 173, 45, night)
    _capybara(d, 285, 177, 1.15, night)
    _capybara(d, 383, 173, .8, night)
    _capybara(d, 470, 174, 1., night)
    for i in range(210):
        # Bulrushes close over the camera, leaving a window for the water.
        x = r.choice((r.randrange(WEST, 88), r.randrange(338, EAST)))
        edge = min(abs(x-88), abs(x-338)) if 0 < x < 400 else 90
        h = 18+edge*.55+r.randrange(23)
        lean = r.randint(-9, 12)
        d.line(_curve((x, 242), (x, 242-h*.6), (x+lean, 242-h)), r.choice((0, 0, 0, 70 if night else 118)), 2)
        if i % 5 == 0:
            d.line((x+lean, 242-h-9, x+lean, 242-h), 0, 4)
            d.line((x+lean-1, 242-h-8, x+lean-1, 242-h-1), 180)
        elif i % 3 == 0:
            d.line((x+1, 236, x+1+lean//3, 242-h*.7), 156 if night else 238)
    for x, y in ((112, 217), (139, 226), (172, 219), (206, 229), (244, 221), (281, 229), (317, 224)):
        d.ellipse((x-13, y-4, x+13, y+4), 96 if night else 222, 0)
        d.polygon([(x, y), (x+14, y-3), (x+12, y+3)], 0)
        if x % 2:
            for u in (-5, 0, 5):
                d.polygon([(x-3, y-2), (x-3+u, y-11), (x+1, y-2)], 255, 0)


def _capybara(d, x, y, s, night):
    rim = 235 if night else 226
    d.polygon([(x-20*s, y-4*s), (x-19*s, y-14*s), (x-9*s, y-18*s), (x+7*s, y-17*s), (x+13*s, y-22*s), (x+25*s, y-21*s),
               (x+28*s, y-13*s), (x+19*s, y-10*s), (x+12*s, y-3*s)], 0)
    for a in (-15, -9, 5, 10):
        d.line((x+a*s, y-6*s, x+a*s, y), 0, max(2, round(3*s)))
    d.ellipse((x+12*s, y-25*s, x+16*s, y-20*s), 0)
    d.line((x-18*s, y-14*s, x-9*s, y-17*s, x+7*s, y-16*s, x+13*s, y-21*s, x+24*s, y-20*s), rim)
    d.point((x+20*s, y-17*s), 255)
    for a in range(-14, 9, 5):
        d.line((x+a*s, y-12*s, x+(a+3)*s, y-11*s), 90)


def _jabiru(d, x, y, h, night):
    """White stork, naked black neck and heavy upturned bill."""
    white = 214 if night else 255
    for a in (-2, 4):
        d.line((x+a, y, x+a+1, y-h*.45), 0, 2)
    d.polygon([(x-15, y-h*.42), (x-9, y-h*.62), (x+3, y-h*.70), (x+9, y-h*.58), (x+4, y-h*.40)], white, 0)
    d.line((x-12, y-h*.44, x+2, y-h*.55), 128)
    neck = _curve((x+5, y-h*.64), (x+10, y-h*.78), (x+4, y-h*.94))
    d.line(neck, 0, 5)
    d.line(neck[:7], white, 3)
    d.ellipse((x-1, y-h, x+8, y-h*.89), 0)
    d.polygon([(x+6, y-h*.99), (x+22, y-h*.93), (x+24, y-h*.96), (x+21, y-h*.89), (x+6, y-h*.91)], 0)


# far plate, near plate, first water row (or None), focus of the sun's path
_ART = {'obelisco': (_obelisk, _plaza, None, None), 'colon': (_opera, _lavalle, None, None),
        'puertomadero': (_docks, _woman_bridge, 152, 205), 'iguazu': (_cataract, _jungle, None, None),
        'mendoza': (_cordon, _malbec, None, None), 'lanin': (_lanin, _huechulafquen, 139, 214),
        'aconcagua': (_south_wall, _horcones, 157, 217), 'laslenas': (_valle, _village, None, None),
        'cardones': (_calchaqui, _quebrada, None, None), 'peritomoreno': (_icefield, _mirador, 152, 198),
        'ushuaia': (_beagle, _eclaireurs, 135, 160), 'valdes': (_nuevo_gulf, _pinguinera, 109, 171),
        'purmamarca': (_seven_colours, _purmamarca, None, None), 'bariloche': (_nahuel_huapi, _arrayanes, 145, 210),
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
