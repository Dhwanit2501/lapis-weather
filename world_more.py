"""Ten ink landscapes. The caller supplies the sky, precipitation, HUD and screen.

All coordinates are panel pixels. Keep the skyline behind the clock quiet and
put the distinctive silhouettes in the gap between the two upper readouts.
"""
from functools import lru_cache
from math import cos, pi, sin
from random import Random

from PIL import ImageDraw

from global_art import _curve, _fir, _paste, _yacht
from travel_art import _buildings, _grove, _layer, _ridge, _split, _water


SCENES = (('centralpark', 'New York Central Park'), ('bigben', 'London Big Ben'),
          ('kyoto', 'Kyoto'), ('santorini', 'Santorini'),
          ('singapore', 'Marina Bay'), ('fjords', 'Norwegian Fjords'),
          ('hongkong', 'Hong Kong Harbour'), ('rockies', 'Canadian Rockies'),
          ('amsterdam', 'Amsterdam Canals'), ('maldives', 'Maldives'))


def _lantern(d, x, y, night):
    d.line((x, y-35, x, y), 0, 3)
    d.line((x-1, y-19, x-1, y-4), 198)
    d.polygon([(x-6, y-32), (x, y-38), (x+6, y-32), (x+3, y-23), (x-3, y-23)], 0)
    d.rectangle((x-3, y-31, x+3, y-25), 255 if night else 211)
    d.line((x, y-31, x, y-25), 0)
    for b in (y-22, y-4):
        d.line((x-3, b, x+3, b), 0, 3)
        d.line((x-3, b, x+3, b), 255)


def _boughs(d, r, night, blossom=False):
    # Long foreshortened limbs, with clusters of foliage catching the light.
    for x, y, s in ((-10, 190, 1), (414, 200, -1)):
        d.line([(x, y), (x+31*s, y-61), (x+24*s, y-94)], 0, 14)
        for i in range(9):
            a = x+s*r.randint(9, 115)
            b = y-r.randint(75, 122)
            u, v = (x+31*s+a)//2, b+13
            d.line([(x+29*s, y-59), (u, v), (a, b)], 0, 5-i//2)
            d.line((u, v, u+22*s, v-7), 0, 2)
            if blossom:
                for j in range(35):
                    p, q = a+r.randrange(-16, 17), b+r.randrange(-8, 9)
                    d.ellipse((p-3, q-2, p+3, q+2), 211 if night else 255, 0)
                    d.point((p, q), 0)
            else:
                _grove(d, r, a, b, 19, night)


def _manhattan(d, r, night):
    _buildings(d, r, night, 140, 235, 53, 200, far=True)
    # San Remo's twin Italianate crowns above the west shore of the Lake.
    for a in (181, 249):
        for w, y, h in ((15, 63, 62), (12, 55, 10), (8, 42, 15), (6, 36, 7)):
            d.rectangle((a-w, y, a+w, y+h), 54 if night else 222, 0)
            for u in range(a-w+2, a+w, 4):
                for v in range(y+2, y+h-2, 6):
                    d.rectangle((u, v, u+1, v+3), 255 if night and r.randrange(3) else 0)
            d.rectangle((a+w-4, y, a+w, y+h), 0)
            d.line((a-w-2, y, a+w+2, y), 0, 3)
            d.line((a-w-1, y-1, a+w+1, y-1), 255)
        d.polygon([(a-7, 36), (a, 25), (a+7, 36)], 0)
        d.line((a, 23, a, 34), 255 if night else 0)
    _buildings(d, r, night, 139, 213, 35, 241)
    d.rectangle((0, 126, 400, 142), 0)
    for x in range(0, 411, 9):
        _grove(d, r, x, r.randrange(112, 133), 18, night)


def _bow_bridge(d, r, night):
    # A shallow cast-iron bow: openwork roundels, flared feet, planted urns.
    rail = [(x, 107+round(.00071*(x-199)**2)) for x in range(47, 352)]
    arch = [(x, 127+round(.00165*(x-199)**2)) for x, y in rail]
    d.polygon([(x, y+10) for x, y in rail]+arch[::-1], 0)
    d.line(arch, 0, 6)
    for x, y in rail[::8]:
        d.ellipse((x-4, y+1, x+4, y+9), 0, 255)
        d.point((x, y+5), 255)
        d.line((x-4, y, x-4, y+11), 255)
        h = round(.00094*(x-199)**2)
        d.line((x, y+14, x, y+17+h), 255)
    for path, delta in ((rail, 0), (rail, 11), (arch, 0)):
        pts = [(x, y+delta) for x, y in path]
        d.line(pts, 0, 5)
        d.line(pts, 255, 2)
    for x, y in rail[8::48]:
        d.polygon([(x-6, y-10), (x+6, y-10), (x, y), (x-3, y)], 0, 255)
        _grove(d, r, x, y-12, 6, night)
    _boughs(d, r, night)
    for x in range(0, 415, 8):
        h = min(x, 400-x)
        if h < 104:
            for i in range(3):
                _grove(d, r, x, 142+h//2+i*21, 21, night)
    for side in (0, 400):
        for i in range(44):
            a = abs(side-r.randint(0, 118))
            y = 170+abs(side-a)//3+r.randrange(26)
            d.line((a, y, a+r.randrange(-5, 7), y-r.randrange(4, 19)), 142 if night else 205)
            d.line((a-3, y+2, a+4, y+2), 0, 2)
    _lantern(d, 62, 164, night)


def _parliament(d, r, night):
    _buildings(d, r, night, 153, 310, 39, 147, far=True)
    stone = 80 if night else 202
    # Westminster: pierced Gothic galleries, buttresses and pinnacles.
    d.rectangle((0, 100, 302, 155), 0)
    for x in range(0, 298, 9):
        y = 92 if x%45 else 81
        d.rectangle((x, y, x+7, 148), stone)
        d.line((x, y-7, x, 151), 0, 2)
        d.polygon([(x, y), (x+3, y-6), (x+7, y)], 0)
        for b in (101, 118, 134):
            d.line((x, b, x+9, b), 255)
            for a in (x+2, x+5):
                d.rounded_rectangle((a, b+3, a+1, b+13), 1, 255 if night and r.randrange(3) else 0)
    for x in (67, 128, 283):
        d.polygon([(x-8, 98), (x-7, 81), (x, 62), (x+7, 81), (x+8, 98)], 0)
        for a in range(x-6, x+7, 4):
            d.line((a, 79, a, 98), 244)
    # Elizabeth Tower. Show a sliver of the second dial on the return wall.
    x = 215
    d.rectangle((193, 55, 247, 151), 0)
    d.rectangle((195, 55, 234, 151), stone)
    for a in range(197, 247, 5):
        d.line((a, 102, a, 149), 255 if a > 234 or night else 0, 2)
        d.line((a, 51, a, 62), 255)
    for a, w in ((241, 5), (x, 18)):
        d.ellipse((a-w, 64, a+w, 100), 255, 0, 2)
        for j in range(12):
            u = j*pi/6
            d.line((a+(w-2)*cos(u), 82+15*sin(u), a+(w-2)*.78*cos(u), 82+12*sin(u)), 0, 2)
        d.line([(a-w*.53, 76), (a, 82), (a+w*.56, 73)], 0, 2)
    d.polygon([(190, 51), (202, 35), (206, 35), (216, 13), (222, 30), (230, 35), (249, 51)], 0)
    d.line((209, 33, 216, 14, 216, 34), 255 if night else 121, 2)
    for a in range(207, 227, 4):
        d.line((a, 31, a, 36), 255)
    d.polygon([(193, 50), (206, 35), (219, 35), (225, 50)], 209 if night else 125)
    d.line((216, 8, 216, 30), 255 if night else 0, 2)
    for a in range(199, 227, 5):
        d.line((a, 48, a+4, 38), 0)
    for a in (194, 233, 246):
        d.polygon([(a-3, 54), (a, 38), (a+3, 54)], 0)
    for y in (35, 51, 62, 101, 108, 130, 149):
        w = 14 if y == 35 else 30
        d.rectangle((219-w, y-1, 219+w, y+2), 0)
        d.line((219-w, y, 219+w, y), 255)
    d.rectangle((0, 150, 400, 157), 0)
    d.line((0, 151, 400, 151), 255)


def _westminster(d, r, night):
    for x in range(-66, 410, 123):
        arch = [(x+i, 173-round(i*(123-i)*.006)) for i in range(124)]
        d.polygon(arch+[(x+123, 140), (x, 140)], 0)
        d.line(arch, 0, 5)
        d.line(arch, 255)
        for u, v in arch[::6]:
            d.line((u, v-3, u, 147), 191)
        d.rectangle((x-7, 139, x+7, 176), 0)
        d.line((x-6, 142, x-6, 174), 152, 3)
        d.line((x-9, 166, x+9, 166), 255, 2)
        _lantern(d, x, 141, night)
    for y in (140, 144):
        d.line((0, y, 400, y), 0, 4)
        d.line((0, y+1, 400, y+1), 255)


def _higashiyama(d, r, night):
    for i in range(3):
        _ridge(d, r, 100+i*19, 16-i*3, (84 if night else 181)-i*34)
    # Yasaka's five receding tiled roofs, lifted corners and nine-ring finial.
    x = 221
    d.line((x, 10, x, 46), 255 if night else 0, 2)
    for i in range(9):
        d.line((x-3, 18+i*2, x+3, 18+i*2), 255 if night else 0)
    for i in range(5):
        y, w = 48+i*20, 34+i*5
        d.rectangle((x-20, y-3, x+20, y+23), 0)
        for u in range(x-17, x+18, 6):
            d.rectangle((u, y+6, u+3, y+14), 255 if night else 210)
        edge = [(x-w, y-4), (x-w+6, y-1), (x-10, y-9), (x, y-15),
                (x+10, y-9), (x+w-6, y-1), (x+w, y-4)]
        lip = [(x+j, y+5-round(7*(j/w)**4)) for j in range(-w, w+1)]
        d.polygon(edge+lip[::-1], 0)
        d.line(lip, 255, 2)
        for u, v in lip[4:-3:5]:
            d.line((u, v-2, u+(x-u)//7, v-5), 148)
        d.line((x-w, y-7, x-w, y), 0, 2)
        d.line((x+w, y-7, x+w, y), 0, 2)
    # A stone lane leading to the temple.
    d.polygon([(207, 147), (232, 147), (410, 240), (-30, 240)], 76 if night else 216)
    for b in (150, 155, 162, 172, 186, 206, 233):
        w = (b-147)*2
        d.line((220-w, b, 220+w, b), 0)
        for a in range(220-w, 220+w, (b-147)//2+12):
            d.line((a, b, a+(a-220)//6, b+3+(b-149)//4), 0)


def _machiya(d, r, night):
    for side in (-1, 1):
        for i, (a, b) in enumerate(((24, 50), (49, 88), (85, 146), (141, 251))):
            x, z = 219+side*a, 219+side*b
            top, base = 116-i*14, 155+a//3
            rise = (b-a)//3
            d.polygon([(x, top), (z, top-23), (z, base+rise+1), (x, base)], 0)
            for j in range(12):
                p = j/12
                u = x+round(p*(z-x))
                y = top+round(19-12*p)
                d.line((u, y, u, base-4+round(p*rise)), 255 if night else 196, i+1)
            for y in (top, top+23):
                d.line((x, y, z, y-18), 0, 11)
                d.line((x, y+4, z, y-14), 255, 2)
                for j in range(14):
                    u, v = x+round(j*(z-x)/14), y-round(18*j/14)
                    d.line((u, v-3, u-side*4, v+2), 150)
            for j in range(1, 4):
                v = top+25+(base-top-25)*j//4
                d.line((x, v, z, v+(rise+18)*j//4-18), 0, 2)
            d.line((x, base-6, z, base+rise-6), 0, 4)
            d.line((x, base, z, base+rise), 255)
    _boughs(d, r, night, True)
    # Ribbed paper lanterns suspended from the eaves.
    for side in (-1, 1):
        for i, w in enumerate((5, 7, 10)):
            x, y = 219+side*(58+i*49), 137-i*5
            d.line((x, y-30, x, y), 0, 2)
            d.ellipse((x-w, y-w-5, x+w, y+w+5), 255, 0, 2)
            for v in range(y-w, y+w+1, 4):
                d.line((x-w+2, v, x+w-2, v), 111 if night else 0)
            d.rectangle((x-3, y+w+4, x+3, y+w+7), 0)


def _caldera(d, r, night):
    for x, y in ((12, 98), (134, 112), (310, 92)):
        d.polygon([(x-146, 133), (x-73, y+7), (x-6, y), (x+31, y+2),
                   (x+70, y+19), (x+134, 133)], 51 if night else 153)
        for j in range(65):
            a = x+r.randrange(-66, 26)
            b = y+r.randrange(6, 17)
            d.line((a, b, a-10, b+8), 105 if night else 195)
    d.rectangle((0, 126, 400, 132), 0)


def _oia(d, r, night):
    chalk = 137 if night else 255
    # Tangled paths, whitewashed terraces, shutters, parapets.
    for i in range(4):
        for x in range(134-i*33, 433, 28+i*10):
            y = 154+i*29-(x-100)//5+r.randrange(-11, 9)
            w = 25+i*9
            d.rounded_rectangle((x, y, x+w+9, y+61), 4, chalk, 0)
            d.rectangle((x+w, y+3, x+w+8, y+59), 65 if night else 125)
            d.line((x+3, y+4, x+w+7, y+4), 0)
            for a in range(x+6, x+w-3, 11):
                d.rectangle((a-1, y+9, a+6, y+20), 0)
                d.rectangle((a, y+10, a+4, y+18), 255 if night else 69)
                d.line((a+2, y+10, a+2, y+19), 0)
    # Bell wall with three open arches and hanging bells.
    for x, y in ((170, 91), (194, 91), (182, 68)):
        d.rounded_rectangle((x-13, y-12, x+13, y+16), 12, chalk, 0)
        d.rounded_rectangle((x-7, y-6, x+7, y+11), 6, 0)
        d.polygon([(x, y-5), (x+5, y+7), (x-5, y+7)], 255)
        d.point((x, y+9), 255)
        d.line((x-13, y+14, x+13, y+14), 0, 2)
    d.rectangle((157, 106, 207, 157), chalk, 0)
    d.rounded_rectangle((174, 114, 190, 152), 7, 0)
    for x, y, w in ((250, 86, 38), (328, 130, 29), (117, 168, 24)):
        d.rounded_rectangle((x-w+4, y-10, x+w-3, y+72), 6, chalk, 0)
        d.rectangle((x+w//2, y, x+w-4, y+70), 55 if night else 161)
        for a in range(x-w+10, x+w-7, 14):
            d.rounded_rectangle((a-3, y+8, a+3, y+27), 3, 0)
            if night:
                d.rectangle((a-2, y+11, a+2, y+25), 255)
        d.pieslice((x-w, y-w, x+w, y+w), 180, 360, 0)
        d.arc((x-w+3, y-w+2, x+w-3, y+w), 183, 272, 255, 3)
        for j in range(1, 6):
            d.arc((x-w+j*5, y-w+3, x+w, y+w), 193, 239, 127)
        d.line((x-w, y+1, x+w, y+1), 255, 2)
        d.line((x-w, y+3, x+w, y+3), 0, 2)
    for x, y in ((182, 55), (250, 48), (328, 101)):
        d.line((x, y-15, x, y), 255 if night else 0, 3)
        d.line((x-6, y-10, x+6, y-10), 255 if night else 0, 2)
    for i in range(16):
        x, y = 270-i*7, 148+i*6
        d.rectangle((x, y, x+47, y+6), chalk, 0)
    for i in range(14):
        _grove(d, r, r.randrange(314, 410), r.randrange(163, 226), 17, night)


def _marina(d, r, night):
    _buildings(d, r, night, 156, 85, 51, 126, far=True)
    _buildings(d, r, night, 156, 70, 79, 55, end=126)
    # Three splayed hotel towers, stepped window bands and the SkyPark's
    # long cantilever. Keep clean negative space between the three legs.
    for x in (164, 222, 280):
        d.polygon([(x-28, 154), (x-14, 65), (x+16, 65), (x+19, 154)], 0)
        d.polygon([(x-26, 154), (x-14, 66), (x-8, 66), (x-13, 154)], 255)
        for b in range(70, 151, 4):
            a = x-10-(b-70)//10
            d.line((a, b, x+10, b), 65 if night else 211, 2)
            if night:
                for u in range(a, x+9, 4):
                    if r.randrange(3):
                        d.line((u, b, u+2, b), 255)
        d.line((x+12, 67, x+16, 151), 255, 3)
    deck = [(113, 53), (138, 54), (322, 47), (310, 60), (297, 65),
            (153, 71), (132, 68), (121, 62)]
    d.polygon(deck, 0)
    d.line((120, 57, 318, 50), 255, 2)
    d.line((135, 65, 160, 68, 299, 62, 313, 55), 255)
    for x in range(141, 307, 7):
        y = 53-(x-143)//26
        _grove(d, r, x, y-2, r.randint(3, 6), night)
    # The ArtScience Museum's cupped lotus petals.
    for x, y in ((111, 101), (150, 92), (77, 109), (175, 107), (110, 114), (145, 108)):
        left = _curve((124, 149), (x-12, 139), (x-10, y+4))
        right = _curve((137, 149), (x+11, 128), (x+10, y))
        d.polygon(left+right[::-1], 168 if night else 255, 0, 2)
        d.line(left, 255)
        d.line(right[2:-2], 0, 3)
    d.rectangle((0, 148, 400, 155), 0)
    for x in range(2, 400, 6):
        d.line((x, 151, x+3, 151), 255)


def _merlion(d, r, night):
    # Lion's mane and the scale-covered tail rising out of a ring of foam.
    d.polygon([(298, 192), (322, 185), (400, 170), (400, 240), (245, 240)], 0)
    for y in range(189, 237, 9):
        d.line((313, y, 400, y-12), 255)
    d.ellipse((292, 168, 370, 184), 0, 255)
    head = [(310, 102), (306, 99), (307, 92), (316, 90), (321, 82), (331, 80),
            (337, 76), (342, 82), (350, 85), (361, 106), (353, 101), (359, 119),
            (350, 114), (347, 129), (330, 142), (348, 166), (315, 168),
            (310, 153), (322, 128), (318, 110), (308, 110), (306, 106), (319, 101)]
    d.polygon(head, 255, 0, 2)
    d.polygon([(307, 92), (314, 92), (310, 97)], 0)
    d.ellipse((320, 88, 325, 91), 0)
    for i in range(4):
        x = 328+i*5
        d.line([(x, 87), (x+2, 96), (x-4, 105), (x, 114), (x-3, 122)], 0, 2)
    for i in range(5):
        for j in range(3):
            a, b = 318+j*6-i, 132+i*6
            d.arc((a, b, a+7, b+7), 0, 180, 0)
    for x in range(303, 359, 7):
        d.arc((x, 160+r.randrange(7), x+11, 174), 180, 360, 255, 4)


def _fjord(d, r, night):
    _ridge(d, r, 91, 16, 71 if night else 172)
    # Alternating headlands fold toward the vanishing point in Geirangerfjord.
    for i, ridge in enumerate(([(0, 26), (69, 41), (113, 57), (163, 60), (188, 92), (235, 123), (252, 142)],
                               [(400, 18), (327, 27), (293, 42), (270, 86), (235, 112), (176, 143)],
                               [(0, 38), (60, 45), (99, 62), (113, 104), (127, 124), (159, 145)])):
        bottom = 143+i*4
        d.polygon(ridge+[(ridge[-1][0], bottom), (ridge[0][0], bottom)], (67 if night else 142)-i*30)
        for (x, y), (u, v) in zip(ridge, ridge[1:]):
            for a in range(x, u, 2 if x < u else -2):
                b = y+round((v-y)*(a-x)/(u-x))+r.randrange(4)
                z = r.randint(b, bottom)
                shade = r.choice((0, 30, 114 if night else 207))
                if 296 < a < 345:
                    shade = 0
                d.line((a, b, a+(x-u)//6, z), shade, r.randrange(1, 4))
                if b < 68:
                    d.line((a, b-3, a-2, b+r.randrange(8)), 255)
        d.line(ridge, 213 if night else 0)
    for a in range(0, 122, 2):
        b = 115+a//4
        _fir(d, r, a, b, r.randrange(7, 23), 121)
    # Lip of the falls.
    d.line((305, 42, 337, 38), 0, 6)


def _boathouses(d, r, night):
    d.polygon([(0, 134), (60, 157), (161, 187), (180, 194), (0, 240)], 0)
    for x in range(0, 98, 6):
        _fir(d, r, x, 151+x//3, r.randrange(29, 88), 188)
    for x, y in ((37, 161), (79, 173), (125, 183)):
        d.polygon([(x-21, y), (x-21, y-24), (x-6, y-39), (x+11, y-39),
                   (x+25, y-23), (x+25, y)], 0, 255)
        d.line((x-21, y-24, x-4, y-40, x+12, y-24, x+24, y-24), 255, 3)
        d.rectangle((x-13, y-20, x+4, y-1), 255 if night else 180)
        d.line((x-4, y-20, x-4, y), 0, 2)
        for a in range(x+13, x+25, 4):
            d.line((a, y-20, a, y-2), 144)
        d.line((x-23, y, x+27, y), 255, 2)
        for a in range(x-21, x+26, 9):
            d.line((a, y+2, a, y+13), 0, 3)
    for i in range(68):
        a = r.randrange(3, 138)
        b = 183+a//9+r.randrange(17)
        d.line((a, b, a+10, b+1), 95 if night else 167)
    for x in range(330, 430, 12):
        _fir(d, r, x, 248, 55+x-330+r.randrange(20), 155)


def _victoria(d, r, night):
    _ridge(d, r, 97, 19, 57 if night else 173)
    _buildings(d, r, night, 153, 192, 76, 232, far=True)
    _buildings(d, r, night, 149, 203, 83, 180)
    # Bank of China's triangular trusses and twin masts.
    d.polygon([(148, 136), (148, 82), (165, 67), (165, 36), (188, 57), (188, 136)], 0)
    for x in (165, 169):
        d.line((x, 18, x, 58), 255 if night else 0)
    for y in (69, 102):
        for s in (-1, 1):
            d.line((168-19*s, y+32, 168+19*s, y), 255, 2)
    d.line((167, 40, 187, 57, 148, 84), 255, 2)
    d.line((168, 44, 168, 135), 255)
    # Stepped silver fins of Two IFC.
    d.rounded_rectangle((225, 38, 259, 146), 15, 0)
    for a in range(-14, 15, 4):
        y = 29+abs(a)//4*5
        d.line((242+a, y, 242+a, 134), 0, 4)
        d.line((242+a, y+1, 242+a, 135), 255, 2 if a <= 0 else 1)
    for b in range(56, 130, 5):
        d.line((228, b, 256, b), 0)
    # Central Plaza's illuminated sword-like spire and faceted cap.
    d.polygon([(294, 145), (294, 77), (306, 60), (320, 77), (320, 145)], 0)
    d.line((306, 43, 306, 75), 255 if night else 0)
    d.line((295, 77, 306, 61, 318, 77), 255)
    for a in range(297, 320, 4):
        d.line((a, 78, a, 142), 255)
    for b in range(80, 139, 12):
        d.line((294, b, 320, b), 255, 2)
    _buildings(d, r, night, 155, 109, 34, 225)
    d.rectangle((0, 146, 400, 155), 0)
    for x in range(0, 400, 3):
        d.line((x, 148, x+1, 148+r.randrange(6)), r.choice((0, 255, 255)))


def _promenade(d, r, night):
    for x in range(-19, 420, 69):
        d.rectangle((x-5, 188, x+5, 240), 0)
        d.line((x-4, 189, x-4, 229), 233)
        d.ellipse((x-8, 186, x+8, 192), 0, 255)
        chain = _curve((x, 195), (x+35, 231), (x+69, 195))
        d.line(chain, 0, 4)
        for u, v in chain[::2]:
            d.point((u, v), 255)


def _ten_peaks(d, r, night):
    # Moraine Lake: broken glacial saddles, sheer bedding planes, snow chutes.
    snow = 192 if night else 255
    _ridge(d, r, 86, 22, snow)
    for x, y, w in ((13, 67, 62), (64, 56, 52), (117, 73, 61), (170, 53, 52),
                    (387, 39, 71), (337, 59, 54), (291, 65, 55), (237, 29, 78)):
        ridge = [(x-w, 131), (x-31, y+29), (x-22, y+25), (x-16, y+9),
                 (x-8, y+10), (x-4, y+2), (x+9, y), (x+17, y+6), (x+19, y+21),
                 (x+25, y+22), (x+31, y+38), (x+w, 132)]
        d.polygon(ridge, snow, 0)
        d.polygon(ridge[6:]+[(x-11, 134), (x+11, y+30)], 0)
        for i in range(36):
            a = r.randrange(-27, 8)
            b = y+max(0, -a+2)+r.randrange(4, 28)
            h = r.randrange(6, 33)
            d.polygon([(x+a, b), (x+a-h, b+h+3), (x+a-4, b+h//2)], r.choice((0, 0, 91, snow)))
        for i in range(14):
            a = r.randrange(12, 28)
            b = y+2*a+r.randrange(-12, 8)
            d.line((x+a, b, x+a+9, b+21), r.choice((0, 98, snow)))
        for i in range(15):
            u = r.randrange(-12, 14)
            v = r.randrange(26, 53)
            d.line((x+u, y+v, x+u-14, y+v+24), 112 if u < 10 else 222)
        d.line(ridge, 255 if night else 0)
    for j in range(2):
        pts = [(x, 139+j*7-abs(x-202)//(4+j)+round(6*sin(x*.03+j))) for x in range(0, 407, 3)]
        d.polygon(pts+[(408, 149), (0, 149)], (44 if night else 97)-j*40)
        for x, y in pts:
            _fir(d, r, x, y+5, r.randrange(6, 16), 133)


def _moraine(d, r, night):
    for x, y, h in ((-9, 239, 193), (30, 215, 147), (56, 225, 99), (67, 209, 72),
                    (363, 228, 110), (391, 229, 181), (419, 220, 147)):
        _fir(d, r, x, y, h, 158 if night else 233)
    for x in range(0, 417, 19):
        y = 222-abs(x-191)//5+r.randrange(22)
        d.polygon([(x-19, 244), (x-16, y+4), (x-7, y), (x+6, y+2), (x+24, 244)], 0)
        d.polygon([(x-16, y+4), (x-7, y), (x+6, y+2), (x-4, y+8)], 223 if not night else 129)
        d.line((x-4, y+8, x-12, y+19), 169)


def _canals(d, r, night):
    _buildings(d, r, night, 147, 203, 46, 198, far=True)
    # Westerkerk's stacked belfries and open crown.
    for i, w in enumerate((15, 11, 8)):
        y = 83-i*19
        d.rectangle((211-w, y, 211+w, y+(43 if i == 0 else 19)), 0)
        for x in range(213-w, 211+w, 5):
            d.rounded_rectangle((x, y+3, x+2, y+15), 1, 255)
        d.rectangle((208-w, y-2, 214+w, y+1), 0, 255)
    d.ellipse((201, 27, 221, 42), 0, 255)
    d.ellipse((207, 28, 215, 42), 0, 255)
    d.line((211, 15, 211, 28), 0, 2)
    d.line((206, 20, 216, 20), 0, 2)
    # Each merchant house has its own neck, bell or stepped gable.
    x = -16
    for i, w in enumerate((49, 44, 35, 39, 29, 29, 28, 37, 37, 43, 54)):
        mid = x+w//2
        y = 62+max(0, 52-abs(206-mid)//2)+r.randrange(-6, 13)
        brick = (0, 56, 0, 103)[i%4] if night else (0, 136, 232, 48)[i%4]
        trim = 255 if brick < 150 else 0
        if i%3 == 0:
            half = [(x, y)]
            for j in range(1, 5):
                half.extend([(x+j*w//10, y-5*j+5), (x+j*w//10, y-5*j)])
        elif i%3 == 1:
            half = [(x, y), (mid-8, y-9), (mid-8, y-19), (mid, y-22)]
        else:
            half = _curve((x, y), (mid-5, y-2), (mid-6, y-14))+[(mid, y-18)]
        face = half+[(2*mid-a, b) for a, b in reversed(half)]
        d.polygon(face+[(x+w, 152), (x, 152)], brick, 0)
        d.line(face, trim, 2)
        d.line((x+1, y, x+1, 151), 255)
        d.rectangle((mid-3, y-11, mid+3, y-5), 0, 255)
        d.line((mid, y-15, mid+7, y-15), trim, 2)
        for j in range(3):
            a = x+(2*j+1)*w//6
            for b in range(y+3, 142, 17):
                d.rectangle((a-4, b, a+4, b+12), 255 if night and r.randrange(3) else 0, trim)
                d.line((a, b, a, b+12), brick if night else 189)
                d.line((a-4, b+4, a+4, b+4), brick if night else 255)
        x += w
    d.rectangle((0, 146, 400, 152), 0)
    d.line((0, 147, 400, 147), 255)


def _bikes(d, r, night):
    for x in (43, 321, 370):
        d.line((x, 102, x, 153), 0, 6)
        for i in range(13):
            _grove(d, r, x+r.randrange(-19, 22), r.randrange(72, 121), 15, night)
    # Humpback brick bridge with iron railings and parked bicycles.
    arch = [(x, 149+round(.0026*(x-205)**2)) for x in range(63, 348)]
    d.polygon(arch+[(414, 232), (414, 155), (205, 126), (-15, 157), (-15, 242)], 0)
    for x, y in arch[::7]:
        d.line((x, y, x+(x-205)//12, y-10), 255)
    d.line(arch, 255, 2)
    for x in range(0, 408, 8):
        y = 127+round(.14*abs(x-205))
        d.line((x, y-11, x, y), 0, 2)
    for y in (116, 127, 131):
        path = [(-10, y+30), (205, y), (410, y+29)]
        d.line(path, 0, 4)
        d.line(path, 255)
    for x in (109, 256):
        y = 118+round(.14*abs(x-205))
        for u in (x-13, x+13):
            d.ellipse((u-9, y-9, u+9, y+9), None, 255, 4)
            d.ellipse((u-8, y-8, u+8, y+8), None, 0, 2)
        frame = [(x-13, y), (x-5, y-13), (x+9, y-13), (x, y), (x-13, y),
                 (x, y), (x-6, y-17), (x-10, y-17)]
        for color, w in ((255, 4), (0, 2)):
            d.line(frame, color, w)
            d.line([(x+13, y), (x+7, y-20), (x+14, y-20)], color, w)
    for x in (74, 298):
        _lantern(d, x, 144, night)


def _palm(d, x, y, lean, h, night):
    a, b = x+lean, y-h
    trunk = _curve((x, y), (x+lean//4, b+9), (a, b))
    d.line(trunk, 0, 1+h//14)
    for u, v in trunk[::2]:
        d.line((u-h//32, v, u+1, v-2), 143)
    for i in range(12):
        u = i*pi/6
        w = h*(.4+.1*cos(i*7))
        stem = _curve((a, b), (a+w*cos(u)*.76, b+w*(.56*sin(u)-.65)),
                      (a+w*cos(u), b+w*(.43+.68*sin(u))))
        for j, (p, q) in enumerate(stem[::2]):
            d.line((p, q, p+cos(u)*h*.062, q+(17-j)*h*.009), 0, 1+h//51)
        d.line(stem, 0, 2)
        if night:
            d.line(stem[:16], 160)


def _atoll(d, r, night):
    d.rectangle((0, 118, 400, 124), 0)
    for x in range(275, 409, 9):
        _grove(d, r, x, 113, 11, night)
    for x in (304, 318, 351, 384):
        _palm(d, x, 119, r.randint(-15, 17), r.randint(21, 41), night)
    # Thatched overwater villas on piles, diminishing out toward the reef.
    for x, w in ((9, 47), (84, 35), (141, 27), (187, 22), (225, 15)):
        y = 119-w//6
        for a in range(x-w, x+w, max(5, w//3)):
            d.line((a, y, a, 124), 0, 3)
        d.rectangle((x-w, y-w, x+w, y), 0)
        for a in range(x-w+3, x+w-4, 6):
            d.rectangle((a, y-w+2, a+3, y-3), 255 if night else 169)
        d.line((x-w-4, y, x+w+4, y), 255, 2)
        d.polygon([(x-w-7, y-w+7), (x-5, y-w*1.73), (x+5, y-w*1.73), (x+w+7, y-w+7)], 0)
        for a in range(-w, w, 2):
            d.line((x+a, y-w+6, x+a*.62, y-w-r.randrange(w//3)), r.choice((0, 147, 229)))
        d.line((x-w-6, y-w+7, x+w+6, y-w+7), 0, 2)


def _beach(d, r, night):
    coast = _curve((-15, 178), (236, 242), (418, 159))
    d.polygon(coast+[(416, 240), (-16, 240)], 134 if night else 255)
    d.line(coast, 0, 3)
    d.line([(x, y-3) for x, y in coast], 255, 2)
    for x, y in coast[1:-1]:
        for j in range(8):
            a, b = x+r.randrange(-10, 11), y+r.randrange(8, 39)
            d.line((a, b, a+r.randrange(7), b), r.choice((90, 150, 210)))
    _palm(d, 32, 200, 53, 105, night)
    _palm(d, 368, 182, -103, 114, night)
    _palm(d, 393, 191, -11, 102, night)
    for a in range(0, 79, 5):
        _grove(d, r, a, 192+a//3, 18, night)
        _grove(d, r, 400-a, 176+a//2, 17, night)


# Moving details never enter the plate cache.
def _canoe(d, x, y, t, night):
    y += round(sin(t*1.6))
    for u in (x-9, x+9):
        a = u+round(2*sin(t*2))
        d.line((u, y-4, a, y-13), 0, 6)
        d.ellipse((a-3, y-18, a+2, y-13), 0, 255 if night else 0)
        blade = u+round(13*sin(t*2))
        d.line((a+3, y-13, blade, y+2), 0, 2)
        d.line((blade-3, y+2, blade+4, y+2), 255)
    hull = [(x-27, y-10), (x-16, y-6), (x+17, y-6), (x+28, y-10),
            (x+21, y), (x-19, y)]
    d.polygon(hull, 0, 255)
    d.line((x-19, y-3, x+21, y-3), 149)


def _junk(d, x, t):
    y = 178+round(sin(t*1.6))
    for a, w, h in ((x-26, 20, 42), (x+23, 27, 51), (x-6, 31, 75)):
        d.line((a, y-h, a, y-9), 0, 2)
        # Bamboo battens radiate from the mast across a fan of canvas.
        left = _curve((a+1, y-h+3), (a-w, y-h+11), (a-w*.62, y-15))
        right = _curve((a+1, y-h+3), (a+w*.46, y-h*.6), (a+w*.37, y-23))
        d.polygon(left+right[::-1], 0, 255)
        for j in range(5, 24, 4):
            d.line([left[j], right[j]], 255)
        d.line((a, y-h+3, a, y-16), 201)
    d.polygon([(x-47, y-21), (x-18, y-12), (x+23, y-10), (x+47, y-18),
               (x+31, y), (x-35, y)], 0, 255)
    for a in range(x-34, x+32, 7):
        d.line((a, y-8, a+3, y-8), 255, 2)


def _traffic(d, key, t, night, near):
    if key in ('centralpark', 'rockies'):
        _canoe(d, 201+round(65*sin(.14*t)), 171, t, night)
    elif key == 'bigben':
        x = round((t*14+131)%470)-45+near
        d.rounded_rectangle((x, 113, x+41, 138), 4, 0, 255)
        for y in (117, 128):
            for a in range(x+3, x+38, 8):
                d.rectangle((a, y, a+5, y+5), 255)
        for a in (x+7, x+33):
            d.ellipse((a-3, 134, a+3, 140), 0, 255)
        d.line((x+2, 125, x+40, 125), 255)
    elif key == 'kyoto':
        # A parasol on the sloping lane.
        x = 217+round(11*sin(t*.27))+near
        y = 173+round(5*cos(.27*t)+sin(4*t))
        for side in (-1, 1):
            a = x+side*round(5*sin(3*t))
            d.line((x, y-9, a, y), 0, 3)
        d.polygon([(x-4, y-24), (x+4, y-24), (x+8, y-4), (x-8, y-4)], 0, 255)
        d.line((x-5, y-15, x+4, y-15), 255, 2)
        d.line((x, y-35, x, y-16), 0, 2)
        d.pieslice((x-15, y-35, x+15, y-14), 180, 360, 255, 0, 2)
        for a in range(-12, 13, 6):
            d.line((x, y-35, x+a, y-25), 0)
    elif key in ('santorini', 'maldives'):
        x = 65+round(32*sin(.2*t)) if key == 'santorini' else 193+round(66*sin(.13*t))
        _yacht(d, x, 157, 38, t, night)
    elif key == 'hongkong':
        _junk(d, 204+round(118*sin(.09*t)), t)
    else:
        # A fjord ferry, glass-topped canal boat, or low river taxi.
        if key == 'singapore':
            x = 112+round(54*sin(.15*t))
        else:
            x = 212+round(64*sin(.15*t))
        y = 177+round(sin(t*1.6))
        decks = 2 if key == 'fjords' else 1
        w = 37 if key == 'amsterdam' else 26
        d.polygon([(x-w-7, y-8), (x+w+9, y-8), (x+w, y), (x-w, y)], 0, 255)
        for i in range(decks):
            b, a = y-8-i*9, w-i*7
            d.rounded_rectangle((x-a, b-9, x+a, b), 3, 255, 0)
            for u in range(x-a+3, x+a-4, 6):
                d.rectangle((u, b-6, u+3, b-2), 0)
        if decks == 2:
            d.rectangle((x-13, y-31, x-7, y-26), 0)
            d.line((x+5, y-36, x+5, y-26), 0, 2)
        d.line((x-w, y-4, x+w, y-4), 255)


def _wildlife(d, t, key, far):
    # A loose skein of gulls enters over the water; don't cross the dials.
    for i in range(4):
        x = round((t*8+119+14*i)%480)-40+far
        height = 48 if key in ('fjords', 'rockies', 'amsterdam') else 68
        y = round(height-i*5+sin(.56*t+i)*4)
        wing = round(4*sin(t*3.7+i))
        d.line([(x-6, y+wing), (x-3, y-1), (x, y+1), (x+3, y-1), (x+6, y+wing)], 0)


def _lagoon_life(d, key, t):
    if key == 'centralpark':
        for j in range(3):
            a = 209+round(60*sin(.21*t))-j*17
            b = 182+j*3+round(sin(2*t+j))
            w = 6 if j == 0 else 4
            d.ellipse((a-w, b-4, a+w, b+1), 0)
            d.ellipse((a+w-2, b-8, a+w+2, b-4), 0)
            d.line((a+w, b-6, a+w+5, b-6), 0)
            d.line((a-w-4, b+1, a+w+3, b+1), 255)
    elif key == 'maldives':
        for j in range(2):
            p = ((t-j*.58)%8)/3
            if p > 1:
                continue
            x = 141+round(119*p)-17*j
            h = round(15*sin(p*pi))
            y = 181+6*j-h
            d.polygon([(x-13, y+min(h, 6)), (x-4, y), (x-5, y-6), (x, y-2),
                       (x+6, y-1), (x+12, y+min(3, h)), (x, y+min(h, 3))], 0)
            d.line((x-13, 182+6*j, x+5, 182+6*j), 255)


def _ripples(d, top, t, kind, night, focus):
    wet = kind in ('rain', 'storm')
    for i in range(150):
        p = i*.67+t*(1.7 if wet else .94)
        y = top+1+(i*37)%(239-top)
        x = i*101%418-10+round(9*sin(p))
        if wet:
            age = (i*.17+t*1.7)%1
            w = round(2+6*age)
            d.arc((x-w, y-1, x+w, y+1), 0, 280, 255 if age < .62 else 0)
            if age < .16:
                d.line((x, y, x+1, y-3), 255)
        else:
            d.line((x, y, x+2+i%12, y), 255 if i%3 else 0)
    if kind in ('sun', 'moon', 'partly', 'unknown'):
        for j in range(2, 239-top, 2):
            x = focus+round((5+j*.25)*sin(t*1.4+j*4.18))
            w = round(3+j*.09*(1+sin(t+j)))
            d.line((x-w, top+j, x+w, top+j), 255)
    if night:
        for i in range(45):
            x = i%5*77+47+round(9*sin(i+2*t))
            y = top+2+i*7%50
            d.line((x, y, x+i%9, y), 210)


def _details(d, key, t, night, kind, far, near):
    gust = kind in ('rain', 'storm')
    if key == 'singapore':
        drift = round(14+7*sin(t*1.9)) if gust else 0
        arc = _curve((310+near, 103), (252+near, 80), (218+near+drift, 169))
        d.line(arc, 0, 5)
        d.line(arc, 255, 3)
        for i, (x, y) in enumerate(arc[7:]):
            a = x+round(i*.31*sin(i+6*t))
            d.line((a, y, a+1, y+3), 255)
        for i in range(15):
            x = 218+near+drift+round(17*sin(i*5+t*2))
            y = 168+round(4*sin(i+t*6))
            d.line((x, y, x+6, y), 255)
    elif key == 'fjords':
        # Seven Sisters: veils separate in the wind and burst into spray.
        for j in range(7):
            x = 303+j*5+far
            for i in range(27):
                age = (i*4+t*25+j)%107
                a = x+round(sin(.11*age+t+j)+age*(.09 if gust else .025))
                y = 43+round(age)
                d.line((a, y, a+1, y+3), 255 if i%3 else 151, 1+j%2)
            x += 10 if gust else 3
            d.ellipse((x-5, 145+round(2*sin(t*4+j)), x+9, 151), 255)
    elif key in ('kyoto', 'centralpark'):
        # Cherry petals or windblown leaves. A wet stone path catches glints.
        for i in range(39):
            p = (i*.31+t*(.23 if gust else .1))%1
            a = (i*157)%410+round(35*p+8*sin(t+i+p*5))+near
            b = 82+round(p*123)
            if gust:
                if b >= 153:
                    d.line((a, b, a+9, b-1), 255)
            else:
                d.line((a, b, a+2, b+round(2*sin(t*3+i))), 255 if key == 'kyoto' else 0, 2)
    elif key == 'santorini':
        # Breeze off the caldera; the striped pennant snaps taut in a squall.
        x = 366+near
        d.line((x, 72, x, 123), 255 if night else 0, 2)
        flap = 1 if gust else 3
        cloth = [(x-i, 72+round(flap*sin(i*.29-t*(6 if gust else 3)))) for i in range(29)]
        for i in range(12):
            d.line([(u, v+i) for u, v in cloth], 255 if i%3 else 0, 2)
        d.rectangle((x-9, 71, x, 80), 0)
        d.line((x-4, 72, x-4, 79), 255, 2)
        d.line((x-8, 75, x, 75), 255, 2)
    elif key == 'maldives':
        for i in range(62):
            p = i/61
            x = round(-15+502*p-69*p*p)+near
            y = round(173+128*p-147*p*p+3*sin(t*1.8+i*.6))
            d.line((x, y, x+8, y+1), 255, 2 if gust else 1)


# Local weather remains below the sky: spindrift on the glacier, wind on
# the lagoon, mist banks between the headlands and low over city wharves.
_MIST = {'centralpark': 104, 'bigben': 126, 'kyoto': 134, 'santorini': 127,
         'singapore': 144, 'fjords': 112, 'hongkong': 129, 'rockies': 107,
         'amsterdam': 138, 'maldives': 128}


def _weather(d, key, t, kind, night, far):
    if kind in ('rain', 'storm') and key in ('bigben', 'hongkong', 'amsterdam'):
        # Rippling pools of lamplight under the bridges or harbour skyline.
        lights = {'bigben': (57, 180, 303), 'hongkong': (165, 242, 306),
                  'amsterdam': (174, 205, 231)}
        for a in lights[key]:
            for j in range(15):
                x = a+far+round((2+j*.56)*sin(t*3+j*.8+a))
                y = 159+j*3
                d.line((x-4, y, x+j//2, y), 255 if night or j%3 else 0, 1+j%2)
    if kind == 'fog':
        for i in range(28):
            x = (i*87+round(t*(2+i%4)))%540-124+far
            y = _MIST[key]+i%15+round(2*sin(i+.3*t))
            d.line((x, y, x+36+i%5*18, y), 112 if night else 197, 1+i%2)
    elif kind == 'snow':
        for i in range(89):
            x = i*223%420-10+round(5*sin(2*t+i))
            y = 98+round((i*51+t*(7+i%4*3))%100)
            d.line((x, y, x+1, y+1), 255, 1+i%2)
    elif kind == 'storm':
        for i in range(36):
            x = (i*131+round(t*23))%430-24
            y = 158+round((i*19+t*4)%52)
            d.line([(x, y), (x+4, y-2), (x+7, y), (x+18, y)], 255, 2)
    elif key == 'rockies':
        for i in range(24):
            p = (.21*t+i*.17)%1
            a = 238+round(p*27)+far
            b = 36+round(p*13+sin(i+p*4)*4)
            d.line((a, b, a+4, b+1), 255)


# (horizon, near layer, first water row, sun path on the water)
_ART = {'centralpark': (_manhattan, _bow_bridge, 142, 200),
        'bigben': (_parliament, _westminster, 157, 223),
        'kyoto': (_higashiyama, _machiya, None, None),
        'santorini': (_caldera, _oia, 132, 94),
        'singapore': (_marina, _merlion, 155, 181),
        'fjords': (_fjord, _boathouses, 151, 198),
        'hongkong': (_victoria, _promenade, 155, 267),
        'rockies': (_ten_peaks, _moraine, 149, 211),
        'amsterdam': (_canals, _bikes, 152, 205),
        'maldives': (_atoll, _beach, 124, 213)}


@lru_cache(maxsize=6)
def _plates(key, night):
    r = Random(key)
    back, front = _layer(), _layer()
    horizon, foreground, water, _ = _ART[key]
    horizon(ImageDraw.Draw(back), r, night)
    if water is not None:
        _water(back, r, water, night)
    foreground(ImageDraw.Draw(front), r, night)
    return _split(back), _split(front)


def draw(im, key, t, night, kind, options, tilt=0):
    """Paint onto the caller's L sky in place. Time in seconds, tilt in pixels."""
    key = key.strip().casefold()
    back, front = _plates(key, bool(night))
    _, _, water, focus = _ART[key]
    tilt = max(-28, min(28, tilt))
    far, near = round(-.42*tilt), round(.39*tilt)
    if not getattr(options, 'motion', True):
        t = 0
    d = ImageDraw.Draw(im)
    wildlife = getattr(options, 'wildlife', True) and not night and kind in ('sun', 'partly', 'unknown')
    if wildlife:
        _wildlife(d, t, key, far)
    _paste(im, back, far)
    if water is not None:
        _ripples(d, water, t, kind, night, focus+far)
    if key == 'fjords':
        _details(d, key, t, night, kind, far, near)
    if wildlife:
        _lagoon_life(d, key, t)
    _weather(d, key, t, kind, night, far)
    traffic = getattr(options, 'traffic', True)
    in_front = key in ('bigben', 'amsterdam', 'kyoto')
    if traffic and not in_front:
        _traffic(d, key, t, night, near)
    _paste(im, front, near)
    if traffic and in_front:
        _traffic(d, key, t, night, near)
    if key != 'fjords':
        _details(d, key, t, night, kind, far, near)
