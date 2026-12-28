"""Original 400 × 240 travel plates, drawn in ink before the panel's 1-bit screen.

The caller supplies a sky, then handles weather, camera, captions and dithering.
Static drawings use a reserved transparent gray so all ink stays native resolution.
"""
from functools import lru_cache
from math import cos, exp, pi, sin
from random import Random

from PIL import Image, ImageDraw


_SIZE = (400, 240)
_CLEAR = 1
_WATER = {'nyc': 157, 'london': 157, 'mumbai': 135, 'ahmedabad': 158,
          'fuji': 151, 'river': 154}


def _layer():
    return Image.new('L', _SIZE, _CLEAR)


def _split(im):
    return im, im.point([255, 0] + [255]*254)


def _buildings(d, r, night, base, center, height, span, start=0, end=400, far=False):
    """Successively nearer blocks with individual silhouettes and grouped lights."""
    x = start
    while x < end:
        w = r.randint(5, 13) if far else r.randint(10, 23)
        h = 7 + round((.32 + .68*exp(-((x-center)/span)**2))*height*r.uniform(.32, 1))
        y = base-h
        wall = r.choice((165, 190) if far else (63, 105, 151, 215))
        if night:
            wall = 56 if far else 9
        side = (31 if night else 110) if far else 0
        edge = x + w*2//3
        if r.randrange(3):
            d.rectangle((x+2, y-r.randint(1, 5), edge, y), wall)
        if r.randrange(5) == 0:
            d.line((edge, y-7, edge, y), side)
        d.rectangle((x, y, x+w, base), side)
        d.rectangle((x, y, edge, base), wall)
        if not far:
            d.line((x, y, x+w, y), 145 if night else 0)
            d.line((x, y+1, x, base), 86 if night else 255)
        stripe = not far and r.randrange(4) == 0
        for yy in range(y+3, base-1, 4):
            if stripe and not night:
                d.line((x+1, yy, edge, yy), 0, 2)
            for xx in range(x+2, x+w-1, 4):
                if r.random() < (.36 if night else .8) and (not stripe or night):
                    light = night or xx > edge or wall < 90
                    d.line((xx, yy, xx+1, yy), (153 if far else 255) if light else side)
        x += w + r.choice((-1, 0, 1, 3))


def _grove(d, r, x, y, radius, night):
    for _ in range(28):
        u = r.uniform(-1, 1)
        a = x + round(u*radius)
        b = y + round((u*u + r.random() - .85)*radius*.65)
        w = r.randint(1, 2+radius//3)
        d.ellipse((a-w, b-w, a+w, b+w), 0)
        shade = r.choice((64, 135, 242))
        if not night or shade == 242:
            d.line((a-w+1, b-1, a, b-w), shade)


def _ridge(d, r, base, amplitude, tone):
    phase = r.uniform(0, 2*pi)
    points = []
    for x in range(0, 403, 2):
        wave = sin(x*.021+phase) + .35*sin(x*.049-phase) + .15*sin(x*.13+phase)
        points.append((x, round(base+wave*amplitude+r.uniform(-2, 2))))
    d.polygon(points + [(402, 240), (0, 240)], tone)
    return points


def _span(d, left, right, sag, deck, spacing, night):
    x0, y0 = left
    x1, y1 = right
    cable = []
    for x in range(x0, x1+1):
        p = (x-x0)/(x1-x0)
        y = round(y0 + (y1-y0)*p + sag*4*p*(1-p))
        cable.append((x, y))
        if x % spacing == 0 and y < deck(x):
            d.line((x, y, x, deck(x)), 155 if night else 25)
    d.line(cable, 0, 3)
    d.line([(x, y-1) for x, y in cable], 255)


def _truss(d, start, end, deck, h, pitch, night):
    d.polygon([(start, deck(start)), (end, deck(end)), (end, deck(end)+h),
               (start, deck(start)+h)], 0)
    for x in range(start, end-pitch+1, pitch):
        d.line([(x, deck(x)+2), (x+pitch//2, deck(x+pitch//2)+h-1),
                (x+pitch, deck(x+pitch)+2)], 180 if night else 255)
    for dy in (-2, 1, h):
        d.line((start, deck(start)+dy, end, deck(end)+dy), 255 if dy == 1 or night else 0)
    for x in range(start, end, 6):
        d.line((x, deck(x)-2, x, deck(x)), 255 if night else 0)


def _brooklyn(d, r, night):
    _buildings(d, r, night, 156, 131, 88, 97, far=True)
    # One World Trade: the glass prism turns through an octagon at mid-height.
    d.line((109, 27, 109, 63), 180 if night else 0)
    d.rectangle((108, 47, 110, 63), 0)
    d.polygon([(94, 150), (100, 58), (116, 56), (123, 150)], 10, 0)
    d.polygon([(101, 59), (116, 57), (107, 135)], 56 if night else 255)
    d.polygon([(95, 147), (100, 60), (107, 135)], 29 if night else 144)
    d.line([(94, 145), (100, 58), (116, 56)], 238 if night else 0)
    for y in range(61, 136, 3):
        x = r.randrange(101, 116)
        d.line((x, y, x+3, y), 255 if night else 116)
    _buildings(d, r, night, 157, 150, 65, 145)
    _buildings(d, r, night, 157, 60, 28, 280)
    d.rectangle((0, 152, 400, 157), 0)
    d.line((0, 153, 400, 153), 255)
    for x in range(5, 400, 10):
        d.line((x, 154, x, 156), 173)

    def deck(x):
        return round(142-.097*x)

    for delta in (0, 32):
        _span(d, (41+delta//3, 91), (230+delta, 51), 42, deck, 7 if not delta else 14, night)
        _span(d, (230+delta, 51), (446+delta, 67), 35, deck, 9 if not delta else 18, night)
    for x in range(116, 396, 16):
        d.line((230 if x < 233 else 263, 54, x, deck(x)), 192 if night else 9)
    # Granite abutments; each pointed arch is open right through to the skyline.
    for x, y, w, foot in ((34, 86, 28, 158), (213, 44, 67, 178)):
        p = w//7
        face = 49 if night else 203
        d.rectangle((x, y, x+w, y+p+2), face, 0)
        for a in (x, x+(w-p)//2, x+w-p):
            d.polygon([(a-2, foot), (a, y-3), (a+p, y-3), (a+p+3, foot)], 0)
            d.rectangle((a+1, y-2, a+p-2, foot-6), face)
            d.line((a+1, y, a, foot-7), 255)
            d.line((a-1, y-3, a+p, y-3), 255 if night else 0, 2)
            for b in range(y+p+3, foot-6, 4):
                d.line((a+1, b, a+p-1, b), 0 if b%8 else 114)
                d.point((a+1+r.randrange(p-2), b-1), 0)
        for a, b in ((x+p, x+(w-p)//2), (x+(w+p)//2, x+w-p)):
            mid = (a+b)//2
            arc = [(a, y+p*3), (a+2, y+p*2), (mid, y+p), (b-2, y+p*2), (b, y+p*3)]
            d.polygon(arc+[(b, y+p-2), (a, y+p-2)], face)
            d.line(arc, 0, max(2, p//2))
            d.line([(u-1, v-2) for u, v in arc], 255)
        for b in (y+2, y+p-3, foot-12):
            d.rectangle((x-2, b, x+w+2, b+2), 0)
            d.line((x-2, b, x+w+1, b), 255)
        d.rectangle((x-4, foot-10, x+w+5, foot), 0)
        d.line((x-4, foot-8, x+w+5, foot-8), 255)
    d.line((246, 21, 246, 44), 245 if night else 0)
    _truss(d, 0, 400, deck, 10, 9, night)


def _tower(d, x, y, w, night):
    """Tower Bridge: slate roofs, flanking pinnacles, Gothic stonework, piers."""
    light = 74 if night else 235
    d.rectangle((x-w, y+15, x+w, 161), light, 0, 2)
    d.polygon([(x-w, y+17), (x-6, y-3), (x+5, y-3), (x+w, y+17)], 0)
    for a in range(-5, 7, 3):
        d.line((x+a, y, x+a*2, y+12), 180)
    for a in range(x-w+7, x+w-5, 5):
        for b in range(y+23, 112, 11):
            d.rectangle((a, b, a+2, b+6), 0)
            d.line((a+1, b+1, a+1, b+4), 255 if night else 67)
    for b in (y+14, y+20, 89, 107, 124, 147):
        d.rectangle((x-w-2, b, x+w+2, b+3), 0)
        d.line((x-w-1, b+1, x+w+1, b+1), 255)
    d.polygon([(x-8, 132), (x-7, 118), (x, 111), (x+7, 118), (x+8, 132)], 0)
    for a in (x-w, x+w):
        d.rectangle((a-4, y+10, a+5, 155), 0)
        d.rectangle((a-3, y+12, a+1, 151), light)
        d.line((a-3, y+12, a-3, 153), 255)
        d.polygon([(a-6, y+10), (a, y-14), (a+6, y+10)], 0)
        d.line((a, y-12, a-3, y+7), 255)
        d.line((a, y-21, a, y-12), 255 if night else 0)
        for b in (y+10, y+24, 84, 110, 145):
            d.rectangle((a-5, b, a+6, b+3), 0)
            d.line((a-4, b+1, a+4, b+1), 255)
            d.line((a, b+5, a, b+10), 255 if night else 0, 2)
    for a in (x-w+4, x+w-7):
        d.rectangle((a, 113, a+3, 146), 0)
        d.line((a+1, 115, a+1, 146), 185)
    for a in range(x-9, x+10, 4):
        d.line((a, 144, a+1, 144), 255 if night else 0, 3)
    d.rectangle((x-w-10, 153, x+w+11, 165), 0)
    for b in (154, 160, 163):
        d.line((x-w-9, b, x+w+9, b), 181 if b==160 else 255)


def _thames(d, r, night):
    _buildings(d, r, night, 156, 216, 49, 120, far=True)
    d.polygon([(153, 155), (171, 55), (179, 151)], 21 if night else 104)
    d.line((169, 73, 165, 144), 242, 2)
    _buildings(d, r, night, 157, 133, 23, 240)
    for a, b in (((-48, 132), (111, 69)), ((264, 57), (453, 134))):
        for dy in (0, 6):
            _span(d, (a[0], a[1]+dy), (b[0], b[1]+dy), 17, lambda x: 133, 9, night)
    _truss(d, 112, 263, lambda x: 69, 10, 8, night)
    _truss(d, 0, 400, lambda x: 134, 8, 12, night)
    for x in (116, 265):
        d.polygon([(x, 141), (x+67, 141), (x+24, 152), (x-24, 152), (x-67, 141)], 0)
    _tower(d, 116, 47, 19, night)
    _tower(d, 265, 39, 22, night)
    for x, w in ((116, 19), (265, 22)):
        _truss(d, x-w-6, x+w+6, lambda u: 134, 7, 8, night)
        for a in range(x-6, x+7, 5):
            d.line((a, 121, a, 129), 255 if night else 113)

def _marine(d, r, night):
    _ridge(d, r, 116, 8, 41 if night else 165)
    _buildings(d, r, night, 135, 97, 61, 120, far=True)
    _buildings(d, r, night, 135, 310, 46, 121, 92)
    # Stepped Art Deco apartment blocks; wraparound balcony bands.
    for x, y, w in ((220, 100, 38), (252, 85, 48), (294, 95, 41), (328, 67, 53), (375, 81, 39)):
        face = 49 if night else 226
        d.rounded_rectangle((x+6, y-4, x+w, 145), 5, face, 0)
        d.rounded_rectangle((x, y, x+w, 145), 8, face, 0)
        for b in range(y+5, 137, 9):
            for a in range(x+4, x+w-3, 6):
                d.rectangle((a, b, a+3, b+4), 255 if r.random() < .6 and night else 0)
            d.line((x-1, b+6, x+w, b+6), 0, 2)
            d.line((x+1, b+5, x+w, b+5), 255)
        d.rectangle((x+w-12, y-8, x+w-5, 139), face, 0)
        for a in (x+w-10, x+w-8):
            d.line((a, y-6, a, y+29), 0)
    for x in range(100, 410, 11):
        _grove(d, r, x, 132, r.randint(4, 11), night)


def _drive(x):
    return round(136 + .000006*(max(0, x-120)**3))


def _esplanade(d, r, night):
    for factor, tone in ((1, 0), (.79, 148), (.73, 255), (.69, 31 if night else 126),
                         (.40, 255), (.38, 0), (.34, 65 if night else 198)):
        path = [(x, round(135+factor*(_drive(x)-135))) for x in range(47, 402, 2)]
        d.polygon(path+[(401, 134), (47, 134)], tone)
    for x in range(240, 401, 3):
        y = _drive(x)
        size = 1+(x-240)//24
        # Interlocked tetrapods break the swash at the foot of the sea wall.
        for _ in range(3):
            a = x-r.randrange(2*size)
            b = y+r.randrange(size*2)
            d.line([(a-size, b+size), (a, b), (a+size, b+size//2)], 0, size)
            d.line((a, b-size, a, b+size//2), 0, size)
            d.line((a-size, b+size-1, a, b-1, a, b-size), 195)
    for x in range(128, 390, 15):
        y = _drive(x)
        d.line((x, y-1, x, y-(y-135)*.18), 203)
    for x in (49, 55, 62, 70, 79, 89, 100, 112, 126, 141, 157, 174, 193, 214, 237, 262, 289, 320, 354, 394):
        y = 135 + round((_drive(x)-135)*.77)
        h = 3+round((x/105)**2.7)
        a = x+h//6
        d.line([(x, y), (x, y-h+3), (a, y-h)], 0, 1+h//25)
        radius = 1+h//22
        d.ellipse((a-radius-1, y-h-radius-1, a+radius+1, y-h+radius+1), 255 if night else 0)
        d.ellipse((a-radius, y-h-radius, a+radius, y-h+radius), 255)


@lru_cache(maxsize=24)
def _palms(frame, night):
    layer = _layer()
    d = ImageDraw.Draw(layer)
    t = 2*pi*frame/20
    for x, y, h in ((236, 140, 32), (254, 143, 38), (284, 152, 55), (355, 187, 109), (390, 211, 96)):
        w = h//16
        a = x-h//7 + round(sin(t+x)*h*.016)
        d.polygon([(x-w, y), (x, y-h//3), (a-w//2, y-h), (a+w//2, y-h),
                   (x+w, y-h//3), (x+w, y)], 0)
        d.line([(x-w, y), (x, y-h//3), (a-w//2, y-h)], 112 if night else 255)
        for i in range(11):
            angle = i*2*pi/11
            length = (.32+.12*sin(i*17+x))*h
            b = y-h
            pts = []
            for j in range(10):
                f = j/9
                u = a+length*f*cos(angle)+sin(t*2+i)*f*f*h*.025
                v = b+length*f*(.56*sin(angle)-.7+.95*f)+cos(t+i)*f*f*h*.03
                pts.append((round(u), round(v)))
                if j > 1:
                    d.line((u, v, u+(1-f)*w*cos(angle), v+(1-f)*w*2), 0, max(1, w//3))
            d.line(pts, 0, max(1, w//2))
            if night:
                d.line(pts[2:6], 190)
    return _split(layer.crop((210, 33, 400, 214)))


def _sabarmati(d, r, night):
    _buildings(d, r, night, 146, 309, 45, 125, far=True)
    # Domes and minarets above the old city, stepped riverfront below.
    for x, h in ((37, 28), (63, 37), (91, 27), (337, 27), (362, 37)):
        y = 143-h
        d.ellipse((x-12, y-12, x+12, y+12), 25 if night else 223, 0)
        d.line((x, y-19, x, y-11), 0, 2)
        d.rectangle((x-14, y, x+14, 145), 42 if night else 159, 0)
        for a in range(x-10, x+12, 7):
            d.rounded_rectangle((a, y+4, a+5, y+18), 3, 245 if night else 0)
    for x in (23, 104, 318, 377):
        d.rectangle((x-3, 92, x+3, 146), 40 if night else 224, 0)
        d.polygon([(x-5, 94), (x, 79), (x+5, 94)], 0)
        for b in (94, 103, 119):
            d.rectangle((x-5, b, x+5, b+2), 0)
            d.line((x-3, b+1, x+3, b+1), 255)
    for x in range(0, 409, 9):
        _grove(d, r, x, 137, r.randint(6, 12), night)
    for y in range(144, 160, 3):
        d.line((0, y, 400, y), 0, 3)
        d.line((0, y, 400, y), 132 if night else 240)
    # Atal footbridge: asymmetric triangular kite sails over the exposed spine.
    for x in (36, 161, 298):
        d.polygon([(x-17, 136), (x+17, 136), (x+6, 150), (x+6, 166),
                   (x-6, 166), (x-6, 150)], 0)
        d.line((x-12, 140, x-4, 150, x-4, 163), 255, 2)
        d.rectangle((x-12, 163, x+12, 167), 0)
    bays = [(-38, 101), (31, 83), (95, 97), (158, 67), (222, 78), (298, 56), (364, 81), (433, 73)]
    for i, ((x, y), (a, b)) in enumerate(zip(bays, bays[1:])):
        mid = (a+x)//2
        d.polygon([(x, y+11), (a, b+11), (mid, 128)], 35 if night else 175, 0)
        d.polygon([(x, y), (a, b), (mid+8, 112)], (234, 56, 159)[i%3], 0)
        d.polygon([(x, y), (mid+8, 112), (mid-7, 95)], 0)
        for p, q in (((x, y), (a, b)), ((x, y), (a, 135)), ((a, b), (x, 135)),
                     ((x, y), (mid, 134)), ((a, b), (mid, 134))):
            d.line([p, q], 0, 4)
            d.line([p, q], 255, 2)
        for u in range(x, a, 6):
            d.line((u, 125, u, 133), 0)
    d.line((0, 124, 400, 124), 0, 2)
    _truss(d, 0, 400, lambda x: 133, 7, 14, night)


def _volcano(d, r, night):
    left = [(0, 141), (45, 127), (83, 107), (116, 82), (136, 63), (154, 44), (157, 40)]
    rim = [(163, 39), (167, 42), (174, 40), (185, 41), (189, 39), (196, 42)]
    right = [(207, 55), (221, 69), (237, 85), (263, 103), (293, 118), (349, 136)]
    ridge = left + rim + right
    d.polygon(ridge+[(349, 157), (0, 157)], 40 if night else 110, 0)
    d.polygon([(177, 42), (144, 123), (125, 145), (345, 145)] + right[::-1], 9 if night else 32)
    # Snow tongues follow separate branching radial gullies down the cone.
    snow = 179 if night else 255
    d.polygon(ridge[3:-4]+[(216, 83), (185, 68), (133, 87)], snow)
    for i in range(76):
        u = r.uniform(-1, 1)
        x = 176+u*19
        y = 43+r.random()*21
        h = r.uniform(20, 62)
        a = x+u*h*1.35
        b = y+h
        shade = r.choice((snow, snow, 91 if night else 178, 0)) if u < 0 else r.choice((0, 0, 62, snow))
        d.polygon([(x+u*(y-43)*.82, y), (a, b), (a+3, b-7),
                   (x+u*h*.8, y+h*.57)], shade)
    d.line(ridge, 255 if night else 0, 2)
    for j, y in enumerate((122, 136, 144)):
        pts = _ridge(d, r, y, 8-j, (88, 46, 0)[j] if night else (165, 81, 18)[j])
        for x, b in pts:
            d.line((x, b-r.randint(0, 4), x, b+4), 0 if j else 119)
    for x in range(17, 271, 5):
        h = r.randint(1, 6)
        d.rectangle((x, 150-h, x+3, 151), r.choice((0, 38, 255, 182)))
    d.line((0, 151, 400, 151), 0, 2)


def _pagoda(d, r, night):
    # Five tiers, bracketed eaves and nine-ring finial above cherry boughs.
    x = 310
    d.polygon([(x, 9), (x+5, 63), (x-5, 63)], 0)
    for y in range(23, 50, 3):
        w = 3+(y-23)//7
        d.line((x-w, y, x+w, y), 255 if night else 0, 2)
    for i in range(5):
        y = 50 + 27*i
        w = 39 + i*5
        d.rectangle((x-w+18, y+18, x+w-18, y+48), 0)
        for a in range(x-w+20, x+w-19, 8):
            d.rectangle((a, y+25, a+5, y+38), 255 if a<x or night else 123)
            d.line((a+2, y+26, a+2, y+38), 0)
        roof = [(x-w-4, y+11), (x-w+5, y+14), (x-16, y+7), (x-7, y),
                (x+7, y), (x+16, y+7), (x+w-5, y+14), (x+w+4, y+11)]
        edge = [(x-w+4, y+20), (x-15, y+24), (x+15, y+24), (x+w-4, y+20)]
        d.polygon(roof + edge[::-1], 0)
        d.line([(u, v+1) for u, v in roof], 182)
        for j in range(-6, 7):
            d.line((x+2*j, y+6+abs(j), x+round(j*w/7), y+20-abs(j)//2), 99)
        d.line(edge, 255, 2)
        d.line([(u, v+3) for u, v in edge], 0, 3)
        for a in range(x-w+9, x+w-6, 5):
            d.line((a, y+22, a, y+27), 0, 3)
            d.point((a, y+24), 255)
    d.polygon([(0, 194), (68, 215), (126, 240), (201, 240), (319, 188), (400, 175), (400, 242), (0, 242)], 0)
    for side in (0, 400):
        for i in range(12):
            a = side + (1 if not side else -1)*i*12
            y = 163+i*7 if not side else 132+i*8
            _grove(d, r, a, y+23, 26, night)
            for _ in range(55):
                u = a+r.randint(-23, 22)
                v = y+r.randint(-10, 23)
                radius = r.randint(1, 4)
                d.ellipse((u-radius, v-radius, u+radius, v+radius), r.choice((96, 255, 255, 175)), 0)
                d.point((u, v), 0)

def _tokyo(d, r, night):
    _buildings(d, r, night, 153, 134, 82, 135, far=True)
    # Open steel lattice of Tokyo Tower between the utility wires.
    x = 225
    d.line((x, 12, x, 58), 255 if night else 0, 2)
    for b in range(20, 53, 7):
        d.line((x-1, b, x+2, b), 255 if night else 0, 3)
    for y, w, z, v in ((48, 2, 70, 5), (70, 5, 94, 10), (94, 10, 119, 16), (119, 16, 149, 35)):
        for side in (-1, 1):
            d.line((x+w*side, y, x+v*side, z), 0, 4)
            d.line((x+w*side, y, x+v*side, z), 255, 1)
            d.line((x+w*side, y, x-v*side, z), 255 if night else 0, 2)
            d.line((x-w*side, y, x+v*side, z), 0)
        d.line((x-w, y, x+w, y), 255 if night else 0, 2)
    for y, w in ((55, 5), (93, 15)):
        d.rectangle((x-w, y, x+w, y+7), 0)
        d.line((x-w, y+1, x+w, y+1), 255)
        for a in range(x-w+2, x+w, 3):
            d.line((a, y+3, a, y+5), 255)
    _buildings(d, r, night, 163, 201, 41, 120, 103, 278)
    # Elevated commuter line behind the shopping alley.
    _truss(d, 108, 284, lambda x: 141, 8, 11, night)
    d.rectangle((0, 163, 400, 240), 42 if night else 146)
    for _ in range(210):
        a, b = r.randrange(400), r.randrange(168, 240)
        d.line((a, b, a+r.randrange(1, 11), b), r.choice((0, 75, 120, 212)))
    for side in (-1, 1):
        d.line((196+side*13, 162, 196+side*158, 240), 255, 2)
        for i in range(3):
            d.line((196+side*(28+i*8), 162, 196+side*(209+i*29), 240), 0)
    for i in range(-4, 5):
        d.polygon([(191+i*13, 190), (199+i*13, 190), (204+i*23, 209), (188+i*23, 209)], 238)


# Vertical projecting signs: 酒, 茶, 本, 駅 (pixel lettering drawn for the panel).
_GLYPHS = (
    ('100111111', '010010010', '000111111', '100110011', '010101101', '000100001', '010111111', '010100001', '100111111'),
    ('001000100', '111111111', '001010100', '000101000', '011000110', '100010001', '011111110', '001010100', '010010010'),
    ('000010000', '000010000', '111111111', '000111000', '001010100', '010010010', '100010001', '001111100', '000010000'),
    ('111101111', '101001001', '111101001', '101001111', '111101100', '101001100', '111101010', '000101010', '101010001'),
)


def _alley(d, r, night):
    for side in (-1, 1):
        for i, (a, b) in enumerate(((31, 52), (52, 83), (83, 137), (137, 228))):
            near, far = 196+side*b, 196+side*a
            x, z = sorted((near, far))
            y = 115-i*27 + r.randrange(-19, 11)
            foot = 155+round(b*.32)
            top = y-12-i*6
            d.polygon([(near, top), (far, y), (far, foot-9-i*3), (near, foot)],
                      r.choice((20, 31, 49) if night else (92, 157, 208)), 0)
            for v in range(y+5, 135, 11+6*i):
                for u in range(x+2, z-4, 5+i*3):
                    d.rectangle((u, v, u+3+2*i, v+6+i*3), 0)
                    if r.random() < .68 and night:
                        d.rectangle((u+1, v+1, u+2+i*2, v+4+i*3), 255)
                d.line((x, v+8+i*3, z, v+8+i*3), 0, 2)
            d.rectangle((x, 141, z, foot-10), 0)
            for u in range(x+3, z-4, 4+i):
                d.line((u, 146, u, foot-14), r.choice((255, 213, 89, 0)), 1+i)
            d.polygon([(near, 113-i*3), (far, 131), (far-side*7, 145), (near, 137)], 0)
            d.line((far-side*7, 144, near, 136), 255, 2)
            d.line((far, foot-11-i*3, near, foot), 0, 5)
            d.line((far, foot-9-i*3, near, foot+2), 255)
            if i:
                sx = far-side*(i+3)
                sy = y-8
                w = 6+i
                d.rounded_rectangle((sx-w, sy, sx+w+2, sy+38), 3, 0)
                d.rounded_rectangle((sx-w+1, sy+1, sx+w, sy+36), 2, 255)
                for row, cells in enumerate(_GLYPHS[(i+side)%4]):
                    for col, pixel in enumerate(cells):
                        if pixel == '1':
                            d.line((sx-4+col, sy+4+row*3, sx-4+col, sy+5+row*3), 0)
                d.line((sx-4, sy+33, sx+4, sy+33), 0)
    # Transformers, insulators and hanging service wires, receding in perspective.
    for x, y, h in ((148, 67, 110), (279, 57, 133), (75, 21, 181)):
        d.line((x, y, x, y+h), 0, 5)
        d.line((x-2, y, x-2, y+h), 181)
        for a in (y+5, y+13, y+23):
            d.line((x-19, a, x+19, a), 0, 3)
            for b in (x-15, x-9, x+10, x+15):
                d.rectangle((b, a-4, b+2, a), 0)
                d.point((b+1, a-3), 255)
        d.rectangle((x+3, y+26, x+13, y+44), 0)
        d.line((x+5, y+27, x+5, y+41), 196, 2)
    for x, y, a, b, sag in ((-6, 0, 75, 25, 8), (75, 25, 148, 77, 6), (75, 30, 280, 61, 26),
                            (148, 72, 279, 62, 15), (279, 61, 402, 6, 8), (279, 62, 402, 62, 18)):
        for dy in (0, 4, 12):
            d.line([(x+(a-x)*i/24, y+dy+(b-y)*i/24+sag*i*(24-i)/144) for i in range(25)], 0)
    for x, y, w in ((38, 137, 15), (98, 142, 8), (337, 134, 13), (371, 130, 16)):
        d.rectangle((x-w//2, y-3, x+w//2, y+w*3+2), 0)
        d.rounded_rectangle((x-w, y, x+w, y+w*3), w-2, 255 if night else 192, 0, 2)
        for v in range(y+6, y+w*3-5, 4):
            d.line((x-w+2, v, x+w-2, v), 149 if night else 64)
        d.line((x, y+6, x, y+w*3-5), 0, 2)
        d.line((x-w//2, y+w, x+w//2, y+w), 0, 2)
    d.rounded_rectangle((154, 101, 181, 112), 3, 0)
    d.line((148, 103, 155, 103), 0, 2)


def _train(d, x, y, night):
    for a in (x, x+50, x+100):
        d.rounded_rectangle((a, y-13, a+48, y), 3, 83 if night else 235, 0)
        d.line((a+2, y-3, a+46, y-3), 0, 2)
        for u in range(a+3, a+46, 6):
            d.rectangle((u, y-10, u+3, y-6), 255 if night else 0)
        d.point((a+47, y-3), 255)


def _hills(d, r, night):
    for i, y in enumerate((93, 121, 146, 168)):
        ridge = _ridge(d, r, y+r.randint(-6, 6), 15+i*3, (94, 58, 19, 4)[i] if night else (177, 133, 65, 16)[i])
        if i < 2:
            continue
        for x, b in ridge[::3]:
            h = r.randint(3, 16)
            d.polygon([(x-3, b+2), (x, b-h), (x+4, b+2)], 0)
            d.line((x, b-h, x-2, b), 119)
    for _ in range(4):
        x = r.randint(-40, 345)
        y = r.randrange(128, 180)
        for j in range(r.randint(4, 10)):
            a = x+12*j
            b = y+j*4+r.randint(-4, 4)
            d.rectangle((a, b-9, a+13, b), 17 if night else 239, 0)
            d.polygon([(a-2, b-9), (a+5, b-16), (a+15, b-9)], 0)
            for u in (a+2, a+7):
                d.rectangle((u, b-7, u+2, b-4), 255 if night else 0)
    for x in range(0, 400, 15):
        _grove(d, r, x, r.randint(180, 197), 11, night)
    d.rectangle((0, 191, 399, 240), 33 if night else 151)
    for j in range(80):
        a = r.randint(-20, 400)
        y = r.randint(191, 240)
        d.line((a, y, a+26, y-6), r.choice((77, 108, 185)))
    for x in range(6, 400, 52):
        d.rectangle((x, 186, x+8, 239), 0)
        d.line((x+2, 187, x+2, 225), 115)
    _truss(d, 0, 400, lambda x: 184, 7, 13, night)
    for side in (0, 400):
        for i in range(12):
            _grove(d, r, abs(side-i*10), 164+i*6, 23, night)


def _district(d, r, night, river):
    center = r.randint(92, 314)
    _ridge(d, r, 112, 12, 60 if night else 177)
    _buildings(d, r, night, 154, center, 97, 151, far=True)
    _buildings(d, r, night, 154, r.randint(66, 332), 87, 118)
    if river:
        w = r.choice((34, 46, 64))
        for x in range(-w, 400, w):
            d.arc((x, 131, x+w, 193), 180, 360, 0, 6)
            d.arc((x, 131, x+w, 193), 180, 360, 238, 2)
            d.rectangle((x-3, 139, x+3, 154), 0)
        _truss(d, 0, 400, lambda x: 127, 6, 8, night)
    else:
        _buildings(d, r, night, 190, r.randint(18, 340), 69, 169)
        d.rectangle((0, 190, 400, 239), 0)
        for x in range(0, 400, 30):
            d.rectangle((x, 201, x+29, 240), 89 if night else 196, 0, 2)
            for a in range(x+4, x+24, 7):
                for b in (210, 222):
                    d.rectangle((a, b, a+4, b+6), 255 if night else 0)
        _truss(d, 0, 400, lambda x: 168, 11, 13, night)
        for x in range(8, 400, 55):
            d.rectangle((x, 177, x+10, 207), 0)
            d.line((x+2, 181, x+2, 208), 120 if night else 255)
        for x in range(0, 400, 14):
            _grove(d, r, x, r.randint(182, 198), 13, night)

def _water(plate, r, y, night):
    # Reflect only the architecture, not the caller's changing weather or sky.
    h = 240-y
    mirror = plate.crop((0, y-h, 400, y)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    sky = 60 if night else 204
    mirror = mirror.point([round(.56*(sky if v == _CLEAR else v)+.44*sky) for v in range(256)])
    d = ImageDraw.Draw(plate)
    for row in range(h):
        spread = 1+row//8
        shift = r.randint(-spread, spread)
        j = max(0, min(h-1, row+r.randint(-spread, spread)))
        plate.paste(mirror.crop((0, j, 400, j+1)), (shift, y+row))
        if shift:
            a = 0 if shift > 0 else 400+shift
            d.line((a, y+row, a+abs(shift), y+row), sky)
        for _ in range(15):
            a = r.randrange(400)
            d.line((a, y+row, a+r.randint(1, 4+spread), y+row),
                   r.choice((sky, sky, 0 if night else 109, 94 if night else 255)))


def _waves(d, top, t, night, kind, focus):
    h = 239-top
    for i in range(138):
        u = i*2.37+t*(.8+i%5*.21)
        y = 1+i*17%h
        x = i*113%417-14 + round((3+y*.07)*sin(u))
        d.line((x, y+top, x+2+i%14, y+top), 255 if i%3 == 0 else 0)
    if kind in ('moon', 'partly', 'sun', 'unknown'):
        for j in range(1, h, 2):
            x = focus + round(sin(j*4.1+t*1.5)*(6+j*.25))
            w = round(2+(1+cos(j+t))*j*.12)
            d.line((x-w, top+j, x+w, top+j), 255)
    if night:
        for a in (51, 95, 173, 302, 353):
            for j in range(2, h, 4):
                x = a+round(sin(t*1.8+j+a)*(3+j*.1))
                d.line((x, top+j, x+j//8, top+j), 211)


def _launch(d, x, y, t, night):
    y += round(sin(t*1.8))
    d.polygon([(x-21, y-6), (x+24, y-7), (x+16, y), (x-16, y)], 0)
    d.rectangle((x-16, y-12, x+13, y-6), 255, 0)
    for a in range(-13, 13, 5):
        d.rectangle((x+a, y-10, x+a+2, y-8), 0)
    d.line((x-6, y-13, x-6, y-20), 255 if night else 0)
    d.line((x-10, y-16, x+1, y-16), 0)
    d.line((x-18, y-5, x+19, y-5), 255)
    for j in range(6):
        a = x-32+j*6+round(3*sin(t+j))
        d.line((a, y+2+j%3, a+9, y+2+j%3), 255)


def _cars(d, scene, t, night):
    for j in range(6):
        x = round((t*(11+j%3*3)+j*73)%439)-24
        y = {'mumbai': 135+round((_drive(x)-135)*.47), 'london': 132,
             'nyc': round(139-.097*x), 'river': 125}[scene]
        if scene == 'mumbai' and x < 181:
            continue
        if scene == 'london' and not j%3:
            d.rounded_rectangle((x-11, y-10, x+10, y), 2, 0)
            for a in range(-9, 10, 4):
                for b in (-8, -4):
                    d.line((x+a, y+b, x+a+1, y+b), 255, 2)
        else:
            d.rectangle((x-5, y-3, x+5, y), 0)
            d.rectangle((x-3, y-5, x+2, y-4), 0)
            d.line((x-2, y-4, x+1, y-4), 255)
        d.line((x+3, y-2, x+6 if night else x+4, y-2), 255)


def _quay(d, r, night, scene):
    if scene == 'ahmedabad':
        # Broad limestone steps lead down to the public promenade.
        for i in range(5):
            y = 227+6*i
            d.polygon([(0, y-26), (203, y), (400, y-6), (400, 240), (0, 240)], 0)
            d.line([(0, y-24), (203, y+2), (400, y-4)], 122 if night else 243, 2)
        for x in range(0, 60, 6):
            _grove(d, r, x, 197+x//3, 21, night)
        return
    if scene == 'london':
        for x, y, w in ((0, 173, 9), (16, 185, 7), (39, 192, 11), (62, 211, 8),
                        (347, 222, 10), (366, 204, 12), (387, 187, 14)):
            d.rectangle((x-w, y, x+w, 239), 0)
            d.ellipse((x-w, y-2, x+w, y+2), 193, 0)
            for j in range(7):
                a = x+r.randint(-w+1, w-1)
                d.line((a, y+4, a, y+r.randint(8, 42)), r.choice((55, 94, 179)))
            d.line((x-w, y+7, x+w, y+8), 255, 2)
        return
    # Mooring chains frame the open channel.
    for x in (0, 42, 84, 126, 168, 210, 252, 294, 336, 378):
        y = 207+round(19*sin(x/117))
        end = 207+round(19*sin((x+42)/117))
        d.rectangle((x-4, y, x+5, 240), 0)
        d.line((x-3, y+1, x+4, y+1), 255)
        d.line((x-2, y+3, x-2, 239), 99)
        d.line([(x+n, y+6+round((end-y)*n/42+n*(42-n)*.018)) for n in range(43)], 0, 2)
    d.polygon([(0, 221), (168, 246), (403, 215), (403, 241), (0, 241)], 0)
    for x in (0, 399):
        _grove(d, r, x, 223, 32, night)


@lru_cache(maxsize=6)
def _plates(scene, key, night):
    # Seed with the string itself: stable across processes, independent of hash().
    r = Random(key)
    back, front = _layer(), _layer()
    d, f = ImageDraw.Draw(back), ImageDraw.Draw(front)
    if scene == 'nyc':
        _brooklyn(d, r, night)
    elif scene == 'london':
        _thames(d, r, night)
    elif scene == 'mumbai':
        _marine(d, r, night)
        _esplanade(f, r, night)
    elif scene == 'ahmedabad':
        _sabarmati(d, r, night)
    elif scene == 'fuji':
        _volcano(d, r, night)
        _pagoda(f, r, night)
    elif scene == 'tokyo':
        _tokyo(d, r, night)
        _alley(f, r, night)
    elif scene == 'hills':
        _hills(d, r, night)
    else:
        _district(d, r, night, scene == 'river')
    if scene in _WATER:
        if scene not in ('fuji', 'mumbai'):
            _quay(f, r, night, scene)
        top = _WATER[scene]
        # Retain footings projecting past the far shore.
        piers = back.crop((0, top, 400, 240))
        _water(back, r, top, night)
        if scene in ('nyc', 'london', 'ahmedabad'):
            front.paste(piers, (0, top), _split(piers)[1])
    return _split(back), _split(front) if front.getextrema() != (_CLEAR, _CLEAR) else None


def draw(im, key, t, night, kind, options, tilt=0):
    """Paint in-place over an L sky. t is elapsed seconds; camera belongs to caller."""
    key = key.strip().casefold()
    scene = key.partition(':')[0]
    if scene not in _WATER and scene not in ('tokyo', 'hills'):
        scene = 'city'
    (plate, mask), foreground = _plates(scene, key, bool(night))
    d = ImageDraw.Draw(im)
    if getattr(options, 'wildlife', True) and not night and kind in ('sun', 'partly', 'unknown'):
        for i in range(3):
            x = round((t*7.7+86+14*i)%518)-27
            y = round(54+i*4+sin(.83*t+i)*4)
            wing = round(2.4*sin(t*4+i))
            d.line([(x-4, y+wing), (x-2, y-1), (x, y+1), (x+2, y-1), (x+4, y+wing)], 0)
    im.paste(plate, mask=mask)
    traffic = getattr(options, 'traffic', True)
    if scene in _WATER:
        top = _WATER[scene]
        _waves(d, top, t, night, kind, 135 if scene == 'mumbai' else 206)
        if traffic and scene != 'fuji':
            _launch(d, round((t*6+135)%484)-42, top+39, t, night)
    if scene in ('tokyo', 'city', 'hills') and traffic:
        y = {'tokyo': 140, 'city': 167, 'hills': 183}[scene]
        _train(d, round((t*24+260)%562)-155, y, night)
    if foreground:
        layer, mask = foreground
        im.paste(layer, mask=mask)
    if scene in ('nyc', 'london', 'mumbai', 'river') and traffic:
        _cars(d, scene, t, night)
    if scene == 'nyc':
        for j in range(9):
            y = 23+j
            d.line([(246+i, y+round(1.6*sin(i*.4-t*3)*i/15)) for i in range(16)],
                   255 if j%2 else 0)
        d.rectangle((246, 23, 252, 27), 0)
        d.point((248, 25), 255)
    elif scene == 'mumbai':
        if night:
            # Glints below the arc of lamps on the Queen's Necklace.
            for i in range(14):
                for j in range(6):
                    a = 52+i*9+i*i//2 + round((j+1)*sin(t*1.6+i+j))
                    y = 137+j*3+i%2
                    d.line((a, y, a+2+j, y), 235 if j%2 else 179)
        layer, mask = _palms(round(t*3.8)%20, bool(night))
        im.paste(layer, (210, 33), mask)
    elif scene == 'tokyo':
        for i in range(3):
            light = i == int(t/4)%3
            a = 157+i*8
            d.ellipse((a, 104, a+5, 109), 255 if light else 63)
        for i in range(16):
            y = 211+i*2
            a = 127+i*11+round(sin(t*2+i)*6)
            d.line((a, y, a+8, y), 255 if night else 74)
    elif scene == 'fuji':
        for i in range(17):
            f = (i*.37+t*.058)%1
            x = round(350-i*6-88*f+6*sin(i+t*1.5))
            y = round(110+i%4*9+132*f)
            d.line((x, y, x+2, y+round(sin(i+t))), 0)
            d.line((x, y-1, x+1, y-1), 255)
    elif scene in ('city', 'hills'):
        for i in range(38):
            x = 7+i*11
            y = 233+i%5
            dx = round(7*sin(t*.87+i*.34))
            d.line((x, 240, x+dx, y-14-i%13), 0, 2)
            d.line((x+dx, y-19-i%13, x+dx, y-14-i%13), 208)
