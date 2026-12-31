"""Six native-resolution ink drawings for the World collection.

Only opaque scenery is cached. The sky (including clouds and celestial objects),
weather, camera motion, typography and final panel screen belong to living_bay.
"""
from functools import lru_cache
from math import cos, pi, sin
from random import Random

from PIL import Image, ImageChops, ImageDraw

import ambient
from travel_art import _buildings, _grove, _layer, _split, _water, _waves


SCENES = (('alps', 'Swiss Alps'), ('paris', 'Eiffel Tower'),
          ('venice', 'Venice Canals'), ('sydney', 'Sydney Harbour'),
          ('iceland', 'Northern Lights'), ('dubai', 'Dubai Skyline'))
_WATER = {'paris': 157, 'venice': 146, 'sydney': 155, 'iceland': 139, 'dubai': 154}


def _fir(d, r, x, y, h, snow):
    d.line((x, y-h, x, y), 0, 1+h//24)
    for side in (-1, 1):
        for i in range(2, h-2, 2):
            w = 1+round(i*r.uniform(.10, .24))
            b = y-h+i
            d.polygon([(x, b-4), (x+side*w, b+2), (x, b+1)], 0)
            if r.random() < (.7 if side < 0 else .18):
                d.line((x+side*w, b+1, x+side*w//2, b-1), snow)


def _peaks(d, r, night):
    # Broken snowfields on the near face, long shadows falling to the right.
    snow = 176 if night else 255
    for x, y, w in ((-6, 69, 83), (69, 84, 84), (124, 73, 87), (372, 58, 84), (309, 78, 65)):
        d.polygon([(x-w, 146), (x-w//2, y+21), (x-17, y+14), (x, y), (x+8, y+3),
                   (x+27, y+27), (x+w//2, y+24), (x+w, 143)], 79 if night else 151)
        for j in range(18):
            a = x-r.randrange(-6, 33)
            b = y+round(abs(x-a)*.7)+r.randrange(4)
            d.polygon([(a, b), (a-31, b+36), (a-5, b+13)], snow)
        d.polygon([(x, y), (x+8, y+3), (x+27, y+27), (x+w//2, y+24),
                   (x+w, 143), (x-6, 137), (x+7, y+31)], 32 if night else 90)

    # Matterhorn seen from Zermatt: hooked summit, Hörnli ridge and sheer north face.
    crest = [(78, 142), (141, 106), (162, 98), (183, 78), (193, 75), (205, 61),
             (213, 57), (221, 37), (218, 32), (229, 34), (240, 43), (247, 55),
             (253, 79), (261, 88), (268, 104), (284, 113), (333, 141)]
    spine = [(276, 135), (249, 119), (244, 105), (235, 98), (233, 81),
             (226, 71), (228, 62), (223, 54), (224, 46), (218, 32)]
    # Open up a sliver of sky between the summit and the celestial disk.
    crest = [(x+round(max(0, 90-y)*.20), y) for x, y in crest]
    spine = [(x+round(max(0, 90-y)*.20), y) for x, y in spine]
    d.polygon(crest+[(180, 157)], snow)
    d.polygon(crest[8:]+spine, 18 if night else 53)
    for i in range(145):
        x = r.randrange(161, 237)
        y = round(61+abs(x-216)*.8)+r.randrange(38)
        w = r.randrange(7, 38)
        tone = r.choice((0, 66, 99, snow))
        d.polygon([(x, y), (x-w, y+w), (x-w//2, y+w//4)], tone)
        if i%2:
            d.line((x-1, y, x-w-3, y+w-2), snow)
    for i in range(51):
        y = r.randrange(48, 111)
        x = 226+round(.40*(y-48)+max(0, 90-y)*.20)+r.randrange(9)
        h = r.randrange(3, 18)
        d.line((x, y, x+h//2, y+h), r.choice((0, 0, 110, snow)), 1+i%2)
    d.line(spine, snow, 2)
    d.line(crest, 255 if night else 0)
    for j in range(2):
        pts = []
        for x in range(0, 404, 3):
            y = round(145+j*12-abs(x-180)*.22+sin(.045*x+j)*7+r.randrange(4))
            pts.append((x, y))
        d.polygon(pts+[(403, 240), (0, 240)], 46 if night else 103-j*40)
        for x, y in pts:
            d.line((x, y-r.randrange(6), x, y+9), 0)
    # The lift disappears into the trees. Two parallel haul ropes, gently sagging.
    for dy in (0, 4):
        rope = [(x, _cable(x)+dy) for x in range(0, 282, 2)]
        d.line(rope, 0, 2)
        if night:
            d.line(rope, 185)


def _cable(x):
    return round(62+.34*x-.00025*x*x)


def _village(d, r, night):
    snow = 154 if night else 250
    d.polygon([(0, 150), (121, 169), (241, 151), (354, 134), (400, 138),
               (400, 240), (0, 240)], snow)
    for i in range(116):
        x, y = r.randrange(400), r.randrange(170, 240)
        d.line((x, y, x+30, y-4), r.choice((70, 115, 151)))
    for x in range(0, 410, 6):
        y = 175-round(abs(x-114)*.12)
        _fir(d, r, x, y, r.randrange(9, 34), 154)
    for x, y, w in ((160, 170, 12), (203, 163, 14), (345, 152, 15), (286, 178, 26)):
        d.polygon([(x-w, y), (x-w, y-w), (x, y-w*1.5), (x+w, y-w),
                   (x+w*2, y-w), (x+w*2, y)], 0)
        for i in range(2, w, 3):
            d.line((x-w, y-i, x+w, y-i), 92 if night else 165)
        d.rectangle((x+w, y-w-10, x+w+5, y-w), 0)
        d.polygon([(x-w-5, y-w), (x, y-w*1.6), (x+w*1.35, y-w*1.6),
                   (x+w*2+5, y-w), (x+w, y-w), (x, y-w*1.45)], snow, 0)
        for a in range(x-w+4, x+w*2-3, w//2):
            d.rectangle((a-1, y-w+2, a+w//3, y-w//3), 0)
            d.rectangle((a, y-w+3, a+w//3-1, y-w//3-1), 255 if night else 113)
            d.line((a+w//6, y-w+3, a+w//6, y-w//3), 0)
        d.line((x-w-1, y-w//3, x+w*2, y-w//3), 255, 2)
        for a in range(x-w, x+w*2, 4):
            d.line((a, y-w//3, a, y), 0, 2)
    for x, y, h in ((-1, 200, 95), (32, 197, 89), (54, 204, 68), (85, 217, 82),
                    (111, 219, 55), (232, 180, 62), (247, 186, 44), (360, 198, 71),
                    (380, 212, 120), (397, 211, 101)):
        _fir(d, r, x, y, h, snow)
    for x in range(162, 418, 24):
        y = 224-(x-162)//5
        d.line((x, y-16, x, y), 0, 4)
        d.line((x, y-13, x+24, y-18), 0, 3)
        d.line((x, y-15, x+24, y-20), 255)


def _lift(d, t, night, offset):
    for i in range(2):
        x = round((99+i*152+t*6)%304)-26
        y = _cable(x)+4*i
        x += offset
        d.line((x-6, y-2, x+6, y+2), 0, 4)
        d.line([(x, y), (x-4, y+7), (x, y+12)], 0, 3)
        y += 11
        d.rounded_rectangle((x-15, y, x+15, y+22), 5, 0, 255)
        for a in (-11, -3, 5):
            d.rectangle((x+a, y+4, x+a+6, y+11), 255 if night else 212)
            d.line((x+a, y+8, x+a+4, y+4), 255)
        d.line((x-13, y+13, x+13, y+13), 255)
        d.line((x-2, y+17, x+2, y+17), 255, 2)
        d.line((x, y+15, x, y+20), 255, 2)


def _eiffel(d, x, night):
    # Paired tapering trusses with open sky between the legs, not a solid cone.
    iron = 246 if night else 0
    tiers = ((35, 2, 2), (55, 4, 4), (78, 7, 5), (96, 13, 7),
             (111, 22, 10), (125, 31, 11), (142, 46, 13))
    for side in (-1, 1):
        for (y, w, g), (b, v, h) in zip(tiers, tiers[1:]):
            a, z = x+w*side, x+v*side
            c, u = a-g*side, z-h*side
            d.polygon([(a, y), (z, b), (u, b), (c, y)], 0)
            for j in range(4):
                k = j/4
                m = (j+1)/4
                d.line((a+(z-a)*k, y+(b-y)*k, c+(u-c)*m, y+(b-y)*m), 224)
                d.line((c+(u-c)*k, y+(b-y)*k, a+(z-a)*m, y+(b-y)*m), 224)
            for edge, end in ((a, z), (c, u)):
                d.line((edge, y, end, b), 0, 3)
                if night:
                    d.line((edge, y, end, b), iron, 1 if y >= 78 else 2)
        for y, w, b, v in ((60, 2, 77, 5), (77, 5, 96, 9), (99, 9, 111, 15)):
            d.line((x+w*side, y, x-v*side, b), 0, 3)
            if night:
                d.line((x+w*side, y, x-v*side, b), iron)
    d.arc((x-30, 114, x+30, 168), 180, 360, 0, 5)
    d.arc((x-30, 114, x+30, 168), 180, 360, iron, 2)
    for a in range(-21, 22, 3):
        d.line((x+a, 110, x+a, 116+a*a//60), 0)
    d.line((x, 13, x, 34), iron, 2)
    d.rectangle((x-2, 24, x+2, 33), 0, iron)
    for y, w in ((31, 5), (95, 16), (108, 26)):
        d.rectangle((x-w, y-2, x+w, y+4), 0)
        d.line((x-w, y, x+w, y), 255)
        for a in range(x-w+1, x+w, 3):
            d.point((a, y+2), 255)
        if night:
            d.line((x-w, y+4, x+w, y+4), 255)


def _seine(d, r, night):
    _buildings(d, r, night, 149, 73, 28, 170, far=True)
    # Mansard roofs, stacks of chimney pots, dormers and wrought iron balconies.
    for x in (*range(-14, 160, 34), 292, 326, 360, 394):
        y = r.randint(92, 122)
        wall = r.choice((49, 83) if night else (177, 245))
        d.rectangle((x, y, x+34, 149), wall, 0)
        d.polygon([(x-1, y), (x+4, y-15), (x+28, y-15), (x+35, y)], 0)
        d.line((x+4, y-14, x+28, y-14), 183)
        for a in (x+5, x+9, x+25):
            d.rectangle((a, y-20, a+2, y-12), 0)
        for a in range(x+4, x+32, 8):
            d.rectangle((a, y-7, a+3, y-3), 255)
            d.line((a+1, y-6, a+1, y-3), 0)
            for b in range(y+3, 142, 11):
                lit = r.randrange(2)
                d.rectangle((a, b, a+3, b+6), 255 if night and lit else 0)
                d.line((a-2, b+5, a+6, b+5), 0)
                d.line((a-1, b+8, a+6, b+8), 255)
    _eiffel(d, 233, night)
    for x in range(0, 407, 10):
        _grove(d, r, x, r.randint(140, 147), 7 if 185 < x < 275 else r.randint(9, 19), night)
    d.rectangle((0, 146, 400, 157), 0)
    for y in (147, 154):
        d.line((0, y, 400, y), 175)
    for x in range(2, 400, 16):
        d.rectangle((x, 149, x+6, 153), 255 if night else 151)


def _pont(d, r, night):
    for x in (-112, 44, 200, 356):
        arc = [(x+i, round(178-.0049*i*(156-i))) for i in range(157)]
        d.polygon(arc+[(x+156, 135), (x, 135)], 0)
        d.line(arc, 255, 2)
        d.line([(a, b+4) for a, b in arc], 0, 3)
        for a, b in arc[::7]:
            d.line((a, b-2, a+(a-x-78)//14, b-8), 180)
        d.rectangle((x-9, 133, x+9, 181), 0)
        for y in (135, 163, 168, 177):
            d.line((x-8, y, x+8, y), 255)
        d.line((x-7, 138, x-7, 177), 151, 3)
        if x != 200:
            d.line((x, 104, x, 135), 0, 3)
            for a in (x-8, x, x+8):
                b = 97 if a == x else 105
                d.line((x, 118, a, b+5), 0, 2)
                d.ellipse((a-4, b-6, a+4, b+5), 255, 0)
                d.line((a-4, b-5, a+4, b-5), 0, 2)
    for x in range(0, 402, 5):
        d.line((x, 131, x, 136), 0, 2)
    for y in (130, 136, 141):
        d.line((0, y, 400, y), 0, 2)
        d.line((0, y+2, 400, y+2), 245)
    for side in (0, 400):
        for j in range(9):
            _grove(d, r, abs(side-j*7), 180+j*6, 20, night)


def _bateau(d, x, t, night):
    y = 174+round(sin(t*1.4))
    d.polygon([(x-40, y-8), (x+43, y-8), (x+32, y), (x-35, y)], 0)
    d.rectangle((x-34, y-17, x+29, y-7), 0, 255)
    for a in range(x-31, x+28, 6):
        d.rectangle((a, y-15, a+3, y-10), 255 if night else 178)
    d.line((x-36, y-5, x+38, y-5), 255)
    d.line((x-30, y-18, x-30, y-25), 0)
    d.rectangle((x-38, y-25, x-30, y-21), 0)
    d.line((x-34, y-25, x-34, y-21), 255, 3)
    for i in range(7):
        a = x-68+i*6+round(sin(t*3+i)*4)
        d.line((a, y+i%3, a+10, y+i%3), 255)


def _rialto(d, r, night):
    _buildings(d, r, night, 146, 182, 38, 190, far=True)
    # Campanile: fluted shaft, open belfry, pyramidal copper spire.
    x = 238
    d.rectangle((x-10, 66, x+10, 134), 65 if night else 189, 0)
    for a in range(x-7, x+10, 4):
        d.line((a, 68, a, 121), 0, 2)
    d.rectangle((x-12, 44, x+12, 66), 215, 0, 2)
    for a in range(x-10, x+11, 5):
        d.rounded_rectangle((a, 53, a+3, 62), 2, 0)
    d.line((x-13, 51, x+13, 51), 0, 2)
    d.line((x, 12, x, 21), 255 if night else 0, 2)
    d.polygon([(x-12, 44), (x, 17), (x+12, 44)], 0)
    d.polygon([(x-10, 43), (x, 19), (x-2, 43)], 232 if night else 151)
    d.line((x-12, 45, x+12, 45), 255)
    # Single segmental arch, stepped shopping arcades and central portico.
    wall = 117 if night else 243
    arch = [(a, 117+round(.0047*(a-196)**2)) for a in range(113, 280)]
    d.polygon(arch+[(301, 120), (196, 88), (91, 120)], wall, 0)
    d.line(arch, 0, 6)
    d.line(arch, 255)
    for a, b in arch[::6]:
        d.line((a, b-3, a+(a-196)//14, b-9), 0)
    for side in (-1, 1):
        for i in range(9):
            a = 196+side*(17+i*10)
            b = 89+3*i
            d.rectangle((a-5, b, a+5, b+19), wall)
            d.rounded_rectangle((a-3, b+3, a+3, b+15), 3, 0)
            if night and i%3:
                d.rectangle((a-1, b+6, a+1, b+13), 255)
        for b in (87, 105, 109):
            d.line((196, b, 196+side*102, b+31), 0, 3)
            d.line((196, b-2, 196+side*102, b+29), 255)
    d.polygon([(181, 106), (181, 84), (196, 73), (211, 84), (211, 106)], wall, 0, 2)
    d.line((181, 84, 211, 84), 0, 2)
    d.rounded_rectangle((189, 87, 203, 113), 7, 0)
    d.rectangle((181, 103, 211, 109), wall, 0)
    for a in range(183, 211, 3):
        d.line((a, 105, a, 108), 0)


def _palazzi(d, r, night):
    # Each pair of receding facades frames a narrower stretch of open water.
    for side in (-1, 1):
        for i, (a, b) in enumerate(((77, 105), (105, 148), (148, 208))):
            near, far = 196+side*b, 196+side*a
            y = 78-19*i+r.randint(-9, 9)
            foot = 150+i*i*9
            h = 10+i*4
            w = 2+i
            wall = r.choice((67, 96, 121) if night else (160, 205, 248))
            d.polygon([(near, y-h), (far, y), (far, 145+i*i*4), (near, foot)], wall, 0)
            d.line((near, y-h, far, y), 0, 6)
            d.line((near, y-h-2, far, y-2), 255)
            d.line((near, foot, far, 145+i*i*4), 0, 8)
            d.line((near, foot-4, far, 141+i*i*4), 255)
            for j in range(4):
                x = far+side*round((b-a)*(j+.5)/4)
                for k in range(3):
                    v = y+5+k*(h+8)-round(j*h/4*(1-k*.33))
                    # Pointed Venetian lights with quatrefoil tracery and balustrades.
                    d.polygon([(x-w, v+h), (x-w, v+4), (x, v-1), (x+w, v+4), (x+w, v+h)], 0)
                    d.line((x, v+3, x, v+h), 255 if night else 118)
                    d.point((x, v+1), 255)
                    d.line((x-w-1, v+h-3, x+w+1, v+h-3), 0, 2)
                    d.line((x-w-1, v+h, x+w+1, v+h), 255)
                    d.line((x-w-2, v+h+1, x+w+2, v+h+1), 0, 2)
                v = 142+round((foot-145)*j/4)
                d.rounded_rectangle((x-w-1, v-h-6, x+w+1, v), w, 0)
                d.line((x-w, v-h, x-w, v-5), 255 if night else 134)
        # Spiral barber-pole moorings and pointed gilt finials.
        for j in range(3):
            x = 196+side*(86+j*31)
            y = 159+j*22
            w = 3+j*2
            h = 26+j*20
            d.rectangle((x-w, y-h, x+w, y), 0)
            for a in range(y-h+2, y-w, w*2):
                d.line((x-w+1, a+w, x+w-1, a), 255, w-1)
            d.ellipse((x-w, y-h-2*w, x+w, y-h), 255, 0, 2)
            d.line((x, y-h-2*w-4, x, y-h-2*w), 0, 2)


def _gondola(d, x, t, night):
    y = 172+round(1.5*sin(t*1.6))
    hull = [(x-53, y-21), (x-44, y-11), (x-24, y-7), (x+29, y-7),
            (x+43, y-11), (x+52, y-23), (x+48, y-7), (x+34, y),
            (x-36, y), (x-46, y-6)]
    d.polygon(hull, 0, 255)
    d.line(hull[:6], 0, 2)
    if night:
        d.line([(u, v+1) for u, v in hull[:6]], 255)
    d.line((x+51, y-23, x+48, y-10), 0, 3)
    for j in range(4):
        d.line((x+50, y-21+j*3, x+56-j, y-21+j*3), 0)
    d.line((x-36, y-4, x+32, y-4), 255 if night else 138)
    # Gondolier leans into a long stroke, hands anchored to the moving oar.
    a = x-30+round(sin(2*t)*3)
    v = y-32
    d.line([(x-35, y-9), (x-31, y-18), (x-26, y-10)], 0, 3)
    d.line((x-31, y-18, a, v), 0, 7)
    for b in range(v+2, y-17, 3):
        d.line((a-3, b, a+2, b), 255)
    d.ellipse((a-3, v-6, a+3, v), 0)
    d.rectangle((a-4, v-9, a+4, v-6), 0)
    d.line((a-6, v-6, a+6, v-6), 0, 2)
    if night:
        d.line((a-6, v-7, a+6, v-7), 255)
        d.line((a+3, v-5, a+3, v+2), 255)
    hand = a+10, v+6+round(cos(2*t)*3)
    blade = x-55-round(sin(2*t)*11), y+4
    d.line([(a, v+3), hand, blade], 0, 2)
    d.line((blade[0], y+3, blade[0]+6, y), 0, 4)
    for i in range(14):
        a = x-52+i*6+round(sin(i+t)*6)
        d.line((a, y+2+i%6, a+9, y+2+i%6), 255 if i%3 else 0)


def _curve(start, control, end):
    return [(round((1-p)**2*start[0]+2*p*(1-p)*control[0]+p*p*end[0]),
             round((1-p)**2*start[1]+2*p*(1-p)*control[1]+p*p*end[1]))
            for p in (j/24 for j in range(25))]


def _shell(d, a, peak, b, night):
    # Two circular-looking ribs meet at the tip of each tiled sail.
    x, y = peak
    left = _curve(a, (x+(a[0]-x)*(.79 if x > b[0] else .32), y+3), peak)
    right = _curve(b, (x+(b[0]-x)*(.32 if x > b[0] else .72), y+5), peak)
    seam = _curve(((a[0]+b[0])//2, a[1]), (x+3, y+11), peak)
    d.polygon(left+right[::-1], 253, 0)
    d.polygon(left+seam[::-1], 89 if night else 165)
    for j in range(1, 23, 3):
        d.line([left[j], seam[j]], 0 if night else 91)
    d.line(left, 0, 2)
    d.line([(u+2, v) for u, v in left], 255)
    d.line(right, 0, 2)
    d.line([(u-1, v) for u, v in right], 255)
    if y < 85:
        for i in range(1, 5):
            rib = [((u*i+a*(5-i))//5, (v*i+b*(5-i))//5)
                   for (u, v), (a, b) in zip(right, seam)]
            d.line(rib[:16], 165 if night else 177)
    d.line(seam, 255)


def _port_jackson(d, r, night):
    _buildings(d, r, night, 150, 141, 54, 106, far=True)
    _buildings(d, r, night, 151, 109, 35, 187)
    # Harbour Bridge double chord arch, tapering lattice web and vertical hangers.
    arch = []
    for x in range(4, 245):
        p = (x-4)/240
        y = round(135-263*p*(1-p))
        top = round(y-28+62*p*(1-p))
        if not (x-4)%8:
            if y < 119:
                d.line((x, y, x, 119), 245 if night else 0)
            if arch:
                u, v, z = arch[-1]
                d.line((u, z, x, y), 0, 2)
                d.line((u, v, x, top), 0, 2)
            d.line((x, top, x, y), 202 if night else 0)
            arch.append((x, y, top))
    for j in (1, 2):
        chord = [(p[0], p[j]) for p in arch]
        d.line(chord, 0, 5)
        d.line([(a, b-1) for a, b in chord], 255)
    d.line((0, 120, 250, 120), 0, 8)
    d.line((0, 119, 250, 119), 255)
    for x in (10, 233):
        d.polygon([(x-13, 148), (x-8, 76), (x+8, 76), (x+13, 148)], 0)
        d.rectangle((x-7, 77, x+3, 147), 82 if night else 190)
        for b in (80, 86, 116, 124, 139):
            d.rectangle((x-10, b, x+10, b+3), 0)
            d.line((x-9, b, x+9, b), 255)
        for a in range(x-5, x+3, 3):
            d.line((a, 91, a, 103), 0)
    for x in range(0, 407, 11):
        _grove(d, r, x, 144, r.randrange(4, 11), night)
    # Bennelong Point: staggered fans, glass curtain walls and terraced podium.
    d.polygon([(151, 142), (176, 119), (261, 125), (342, 111), (384, 144)], 0)
    for a in range(166, 368, 5):
        d.line((a, 143, a+(a-242)//8, 125), 221 if night else 142)
    for a, peak, b in (((210, 135), (192, 72), (286, 135)), ((267, 134), (348, 85), (320, 134)),
                       ((235, 138), (226, 54), (323, 138)), ((198, 136), (160, 87), (249, 136)),
                       ((182, 140), (143, 111), (211, 140)), ((283, 139), (347, 95), (320, 139)),
                       ((321, 139), (381, 108), (359, 139))):
        _shell(d, a, peak, b, night)
    d.rectangle((145, 140, 387, 154), 0)
    for y in (140, 144, 151):
        d.line((145, y, 387, y), 255)
    for x in range(154, 380, 6):
        d.rectangle((x, 146, x+3, 149), 255 if night else 113)
    d.line((0, 154, 400, 154), 0, 2)


def _yacht(d, x, y, h, t, night):
    w = h//2
    y += round(1.5*sin(t*1.4+h))
    d.line((x, y-h, x, y), 0, 2)
    for side in (-1, 1):
        edge = _curve((x+side*2, y-h+5), (x+side*w*.4, y-h*.54), (x+side*w, y-10))
        d.polygon(edge+[(x+side*2, y-9)], 176 if night and side < 0 else 255, 0)
    d.polygon([(x-w-3, y-7), (x+w+4, y-7), (x+w-5, y), (x-w, y)], 0)
    d.line((x-w, y-5, x+w, y-5), 255)
    for i in range(5):
        a = x-w-i*6+round(4*sin(t*3+i))
        d.line((a, y+i%3, a+11, y+i%3), 255)


def _cove(d, r, night):
    for side in (0, 400):
        for j in range(18):
            a = abs(side-j*6)
            b = 179+j*3+r.randrange(18)
            d.polygon([(a-26, 240), (a-14, b+6), (a, b), (a+12, b+5), (a+19, 240)], 0)
            d.line((a-13, b+7, a, b, a+12, b+5), 183 if night else 255)
            d.line((a-9, b+13, a+7, b+7), 132)


def _kirkjufell(d, r, night):
    snow = 189 if night else 255
    # Flat-topped, terraced basalt silhouette, snow caught in the horizontal beds.
    for x in range(0, 400, 32):
        b = r.randrange(96, 122)
        d.polygon([(x-75, 139), (x-8, b), (x, b+3), (x+21, b-6), (x+58, 139)], 92 if night else 163)
        d.line((x-54, 125, x-8, b, x, b+3, x+21, b-6), snow, 3)
    d.rectangle((0, 124, 400, 139), 35 if night else 119)
    left = [(42, 137), (77, 126), (88, 116), (108, 110), (123, 94), (132, 78),
            (136, 67), (146, 60), (153, 50), (171, 49)]
    right = [(181, 54), (187, 65), (190, 79), (196, 86), (199, 104),
             (207, 113), (215, 128), (253, 138)]
    d.polygon(left+right, 0)
    d.polygon(left+[(166, 69), (173, 87), (162, 107), (177, 135)], 74 if night else 132)
    d.polygon(left[5:]+right[:3]+[(174, 61), (172, 76), (166, 60),
                                (157, 67), (159, 59), (141, 77)], snow)
    for i in range(10):
        y = 64+i*7
        x, z = 141-i*6, 186+i*3
        for j in range(3):
            a = r.randrange(x, z-11)
            b = y+r.randrange(3)
            d.polygon([(a, b), (a+r.randint(7, 25), b-2), (a+7, b+1), (a-8, b+7)],
                      snow if r.randrange(3) else 0)
    d.line(left+right, snow if night else 0)
    d.line((0, 138, 400, 138), 0, 3)
    for i in range(70):
        a, b = r.randrange(400), r.randrange(128, 138)
        d.line((a, b, a+r.randrange(11), b), 255 if i%3 else 0)


def _chapel(d, r, night):
    # Snow bank and small tarred timber church on the near shore.
    snow = 175 if night else 255
    bank = [(152, 201), (217, 176), (245, 164), (298, 147), (345, 142), (400, 126)]
    d.polygon(bank+[(400, 240), (0, 240)], snow, 0)
    for i in range(230):
        a = r.randrange(161, 418)
        b = round(219-(a-161)*.34+r.randrange(53))
        d.line((a, b, a+r.randrange(7, 24), b-4), r.choice((35, 101, 147)))
    for a in range(322, 414, 15):
        b = 165-(a-322)//4
        d.line((a, b, a, b-17), 0, 3)
        d.line((a-5, b-12, a+5, b-12), 0, 2)
    d.polygon([(247, 166), (247, 123), (269, 101), (311, 106), (333, 126),
               (333, 152), (293, 163)], 0)
    d.polygon([(269, 101), (311, 106), (336, 128), (290, 127)], snow, 0, 2)
    for i in range(13):
        a = 249+i*6
        d.line((a, 131, a, 161-i//2), 67 if night else 95)
    d.rectangle((256, 97, 278, 164), 0)
    d.line((256, 97, 256, 163), 255)
    d.polygon([(252, 99), (267, 69), (282, 99)], 0)
    d.line((252, 99, 267, 69, 268, 96), snow, 2)
    d.line((267, 62, 267, 74), 0, 2)
    d.line((263, 66, 271, 66), 0, 2)
    for y in (99, 117):
        d.line((254, y, 280, y), 255)
    for x, y in ((267, 102), (267, 124), (300, 133), (313, 132), (326, 131)):
        d.rounded_rectangle((x-3, y, x+3, y+11), 3, 255 if night else 174)
        d.line((x, y+1, x, y+11), 0)
        d.line((x-3, y+5, x+3, y+5), 0)
    d.rectangle((261, 143, 273, 164), 0, 255)
    d.line((269, 154, 270, 154), 255)
    d.line((249, 167, 292, 163, 334, 153), 0, 3)
    d.polygon([(261, 166), (274, 166), (249, 180), (216, 187), (179, 216),
               (121, 226), (209, 184), (238, 178)], 85 if night else 126)
    _cove(d, r, night)


def _aurora(im, t):
    # Lighten rather than replace the sky. Stars and moon stay bright; two
    # irregular curtains fold back on themselves, fading toward the zenith.
    glow = Image.new('L', (200, 119))
    d = ImageDraw.Draw(glow)
    for i in range(2):
        for x in range(8, 391, 2):
            u = x*.028+t*.24+i*1.7
            y = round(58+26*i+14*sin(u)+7*cos(2.3*u+.1*t)+5*sin(x*.044-t*.38))
            h = max(5, round(27+9*cos(u*.9)+6*sin(x*.37+t*.48)+9*sin(x*.107+t*.3)))
            gain = (1+.37*sin(x*.13-t*.42)+.19*sin(x*2.23))*(1-.37*i)
            gain *= min(1, (x-8)/60, (390-x)/60)
            for j, value in enumerate((14, 39, 71, 112)):
                d.line((x//2, max(8, y-h+j*h//4), x//2, max(8, y-h+(j+1)*h//4)), round(gain*value))
    glow = glow.resize((400, 119), Image.Resampling.BILINEAR)
    im.paste(ImageChops.screen(im.crop((0, 0, 400, 119)), glow), (0, 0))


def _dubai(d, r, night):
    _buildings(d, r, night, 153, 295, 79, 124, far=True)
    # Emirates Towers' matching sloping crowns.
    for x, y, w in ((276, 73, 22), (304, 58, 25)):
        d.polygon([(x, 146), (x, y), (x+w, y+22), (x+w, 146)], 0)
        d.polygon([(x+2, y+6), (x+w-2, y+23), (x+5, 132)], 118 if night else 233)
        d.line((x, y-8, x, 129), 255 if night else 0)
        for a in range(y+25, 143, 5):
            d.line((x+4, a, x+w-3, a), 255 if night else 0)
    _buildings(d, r, night, 152, 305, 53, 92, start=125)
    # Burj Khalifa: tapering spire, narrow silver core and asymmetric setbacks.
    x = 231
    d.line((x, 8, x, 80), 255 if night else 0)
    d.rectangle((x-1, 23, x+1, 64), 0)
    for j in range(11, -1, -1):
        side = 1 if j%2 else -1
        w = 3+j*2
        a, z = sorted((x+side*w, x+side*(w-5)))
        y = 36+j*8
        d.rectangle((a, y, z, 147), 50 if night else (120 if side > 0 else 222), 0)
        for b in range(y+3, 146, 3):
            d.line((a+1, b, z-1, b), (255 if r.randrange(3) else 56) if night else 0)
        d.line((a, y+1, a, 145), 255)
        d.line((a, y, z, y), 255 if night else 0)
    d.line((x-1, 28, x-1, 146), 255)
    d.line((x+1, 34, x+1, 146), 0)
    # Burj Al Arab: curved exoskeleton, fabric atrium, projecting helipad.
    a = _curve((52, 151), (45, 98), (102, 63))
    b = _curve((121, 151), (128, 88), (102, 63))
    d.polygon(a+b[::-1], 0)
    d.polygon([(64, 147), (72, 110), (96, 77), (111, 147)], 121 if night else 244)
    for y in range(106, 151, 6):
        d.line((66+(150-y)//5, y, 110, y), 255 if night else 113)
    for i in range(2, 21, 4):
        d.line([a[i], a[i+4]], 255, 2)
        d.line([b[i], b[i+4]], 255, 2)
    d.line((102, 49, 102, 77, 116, 150), 0, 4)
    d.line((101, 53, 101, 77, 115, 150), 255)
    d.line((51, 144, 69, 129, 60, 117, 84, 99, 79, 89, 99, 68), 255, 2)
    d.line((105, 84, 134, 84), 0, 5)
    d.line((105, 83, 134, 83), 255)
    _buildings(d, r, night, 152, 142, 20, 80, start=123)
    for x in range(0, 403, 9):
        _grove(d, r, x, 148, 5, night)
    d.line((0, 153, 400, 153), 0, 3)
    for x in range(0, 400, 6):
        d.line((x, 152, x+3, 152), 255)


def _palms(d, r, night):
    for x, y, h, lean in ((5, 207, 87, 13), (392, 211, 117, -35), (357, 211, 78, -24)):
        a = x+lean
        b = y-h
        trunk = _curve((x, y), (x, b+23), (a, b))
        d.line(trunk, 0, 7)
        for u, v in trunk[::2]:
            d.line((u-3, v, u+1, v-2), 121 if night else 191)
        for i in range(13):
            angle = i*2*pi/13
            reach = round(h*r.uniform(.27, .49))
            arc = _curve((a, b), (a+reach*cos(angle)*.68, b+reach*(sin(angle)*.57-.53)),
                         (a+reach*cos(angle), b+reach*(.26+.68*sin(angle))))
            d.line(arc, 0, 2)
            for j, (u, v) in enumerate(arc[::2]):
                d.line((u, v, u+round(cos(angle)*4), v+9-j//2), 0, 2)
            d.line(arc[2:13], 128 if night else 151)
    for x in range(0, 410, 12):
        _grove(d, r, x, round(198+23*sin(x*.008)), 12, night)


_JET_STEPS = tuple(j/10 for j in range(11))


def _jets(d, t):
    # Staggered fan jets travel in waves to either side of the central pool.
    for j in range(-10, 11):
        x = 203+j*12
        h = round(6+(1+sin(t*1.45-abs(j)*.65))*(19-abs(j)))
        dx = round(14*sin(t*.93+j*.2))
        y = 168+round(5*cos(j*.38))
        for side in (-1, 1):
            arc = [(x+dx*p+side*9*p*p, y-h*p*(2.6-1.88*p)) for p in _JET_STEPS]
            d.line(arc[:8], 0, 3)
            d.line(arc, 255, 2)
            for u, v in arc[7:]:
                d.point((u+round(3*sin(j+u+t*3)), v+4), 255)
        d.line((x-7, y, x+7, y), 255)


_ART = {'alps': (_peaks, _village), 'paris': (_seine, _pont),
        'venice': (_rialto, _palazzi), 'sydney': (_port_jackson, _cove),
        'iceland': (_kirkjufell, _chapel), 'dubai': (_dubai, _palms)}


@lru_cache(maxsize=6)
def _plates(key, night):
    r = Random(key)
    back, front = _layer(), _layer()
    far, near = _ART[key]
    far(ImageDraw.Draw(back), r, night)
    if key in _WATER:
        _water(back, r, _WATER[key], night)
    near(ImageDraw.Draw(front), r, night)
    return _split(back), _split(front)


def _paste(im, plate, dx):
    layer, mask = plate
    if dx:
        # Match the edge extension of the outer camera, without shifting the sky.
        layer = ambient.camera(layer, 0, 0, dx)
        mask = ambient.camera(mask, 0, 0, dx)
    im.paste(layer, mask=mask)


def draw(im, key, t, night, kind, options, tilt=0):
    """Paint in place on the caller's 400 × 240 L sky; t is elapsed seconds."""
    key = key.strip().casefold()
    back, front = _plates(key, bool(night))
    tilt = max(-28, min(28, tilt))
    far, near = round(-.42*tilt), round(.39*tilt)
    if key == 'iceland' and night and kind in ('moon', 'partly', 'sun', 'unknown'):
        _aurora(im, t)
    d = ImageDraw.Draw(im)
    if getattr(options, 'wildlife', True) and not night and kind in ('sun', 'partly', 'unknown'):
        for i in range(3):
            x = round((t*8+77+15*i)%460)-25+far
            y = round(38+i*5+sin(t*.61+i)*5)
            wing = round(2.6*sin(t*3.7+i))
            d.line([(x-5, y+wing), (x-2, y-1), (x, y+1), (x+2, y-1), (x+5, y+wing)], 0)
    _paste(im, back, far)
    if key in _WATER:
        _waves(d, _WATER[key], t, night, kind, 201+far)
    if key == 'dubai':
        _jets(d, t)
    traffic = getattr(options, 'traffic', True)
    if traffic and key == 'alps':
        _lift(d, t, night, far)
    elif traffic and key == 'sydney':
        _yacht(d, round((t*5+125)%478)-39, 179, 47, t, night)
        _yacht(d, round((t*3+350)%460)-30, 168, 27, t, night)
    _paste(im, front, near)
    if traffic and key == 'paris':
        _bateau(d, round((t*6+184)%503)-49, t, night)
    elif traffic and key == 'venice':
        _gondola(d, round(195+36*sin(t*.132)), t, night)
    elif key == 'alps':
        # Puffs rising from the nearest chalet's chimney.
        for i in range(6):
            p = (i/6+t*.23)%1
            x = 314+near+round(p*13+sin(7*p+t)*2)
            y = 141-round(26*p)
            d.line((x, y, x+2+round(p*4), y-2), round(255-141*p), 2)
