"""More India ink landscapes. The host supplies sky, precipitation, HUD and camera."""
from functools import lru_cache
from math import cos, pi, sin
from random import Random

from PIL import Image, ImageDraw

from india_art import _CLEAR, _arch, _chhatri, _coping, _dome, _layer, _tree


SCENES = (
    ('amritsar', 'Golden Temple'),
    ('varanasi', 'Varanasi Ghats'),
    ('jaipur', 'Hawa Mahal'),
    ('kerala', 'Kerala Backwaters'),
    ('goa', 'Goa Beaches'),
    ('kashmir', 'Dal Lake'),
    ('sealink', 'Mumbai Sea Link'),
    ('bengaluru', 'Vidhana Soudha'),
    ('somnath', 'Somnath Temple'),
    ('gir', 'Gir National Park'),
)
_WATER = {'amritsar': 147, 'varanasi': 159, 'kerala': 143, 'goa': 131,
          'kashmir': 139, 'sealink': 154, 'somnath': 148}
_WET = ('rain', 'storm')
_CLEAR_SKY = ('sun', 'partly', 'moon', 'unknown')


def _wall(d, left, right, top, base, stone, step, night):
    d.rectangle((left, top, right, base), stone, 0)
    _coping(d, left-2, right+2, top)
    for x in range(left+step//2, right-step//3, step):
        _arch(d, x, top+5, step//3, base, 0)
        if night and x%7 < 4:
            _arch(d, x, top+7, step//3-1, base-1, 255)
        d.line((x-step//2+1, top+4, x-step//2+1, base-1), 255)


def _amritsar(d, f, r, night):
    # Harmandir Sahib. The long white parikrama and the lower causeway
    # are deliberately less bright than the gilded sanctuary at night.
    marble, gold = (90, 242) if night else (254, 214)
    for x in range(0, 410, 23):
        _wall(d, x, x+23, r.randint(104, 113), 130, marble, 7, night)
    for x, w, y in ((57, 16, 93), (96, 9, 102), (315, 9, 103), (359, 15, 98)):
        _dome(d, x, y, w, night)
        _wall(d, x-w, x+w, y, 127, marble, w, night)
    _wall(d, 0, 402, 120, 136, marble, 10, night)
    _coping(d, 0, 401, 136)
    d.rectangle((0, 140, 400, 147), 37 if night else 181)
    d.rectangle((0, 137, 176, 144), 0)
    for x in range(2, 176, 7):
        d.line((x, 138, x-1, 143), 255, 2)
    for x in range(8, 160, 24):
        d.line((x, 119, x, 137), 0, 2)
        d.ellipse((x-2, 115, x+2, 120), 255, 0)
    # Inverted lotus, ribbed with gold leaf, above the sheesh mahal.
    _wall(d, 179, 241, 65, 100, gold, 12, night)
    _dome(d, 210, 64, 28, night)
    for k in range(-5, 6):
        d.line([(210+k, 35), (210+k*4, 43), (210+5*k, 54), (210+4*k, 63)],
               255 if k < 0 else 55)
    for x in range(185, 238, 6):
        d.polygon([(x-3, 64), (x, 56+abs(x-210)//8), (x+3, 64)], gold, 0)
    for x in (143, 170, 243, 269):
        _chhatri(d, x, 73 if x in (170, 243) else 79, 8, night)
    _wall(d, 136, 279, 90, 142, gold, 13, night)
    d.rectangle((136, 93, 172, 141), 122, 0)
    for x in (144, 158, 269):
        for y in (95, 120):
            _arch(d, x, y, 5, y+19, 0)
            _arch(d, x, y+2, 4, y+18, gold)
            _arch(d, x, y+5, 3, y+17, 0)
    for x in range(136, 280, 7):
        _dome(d, x, 89, 3, night)
        d.polygon([(x-3, 114), (x, 110), (x+3, 114)], 255, 0)
    _coping(d, 131, 284, 90, 4)
    _coping(d, 132, 283, 114, 4)
    _wall(d, 164, 258, 117, 142, 255, 19, night)
    for x in (136, 166, 256, 278):
        d.rectangle((x-3, 93, x+3, 141), gold, 0)
        d.line((x-1, 95, x-1, 140), 255)
        for y in (97, 111, 118, 135):
            _coping(d, x-4, x+4, y, 2)
    # Projecting central oriel and cusped doorway.
    _wall(d, 190, 230, 84, 112, gold, 10, night)
    _coping(d, 186, 234, 108, 5)
    for w, y, tone in ((17, 113, gold), (14, 114, 0), (12, 116, 255), (9, 119, 0)):
        _arch(d, 210, y, w, 142, tone)
    for x in (204, 210, 216):
        d.line((x, 127, x, 141), 207)
    _coping(d, 127, 288, 141, 5)
    # Edge of the marble bathing steps, chains dipping into the pool.
    for x in (-8, 51, 110, 277, 336, 395):
        f.rounded_rectangle((x-4, 177, x+4, 226), 4, 0, 255)
        _coping(f, x-6, x+6, 184)
        if x not in (110, 395):
            f.line([(x+i, 187+round(16*sin(i*pi/59))) for i in range(60)], 0, 2)
    for x in (0, 400):
        f.polygon([(x-100, 240), (x, 189), (x+100, 240)], marble, 0)


def _spire(d, x, y, w, h, night):
    # Curved Nagara tower with stepped ribs, fluted amalaka and kalasha.
    face, shadow = (218, 78) if night else (255, 124)
    sides = [(w, y), (w-1, y-h//3), (w*3//4, y-2*h//3), (w*2//5, y-h)]
    d.polygon([(x-a, b) for a, b in sides] + [(x+a, b) for a, b in reversed(sides)], face, 0)
    d.polygon([(x, y-h), (x, y)] + [(x+a, b) for a, b in sides], shadow, 0)
    for k in (-4, -2, 1, 3, 4):
        d.line([(x+a*k//5, b) for a, b in sides], 0 if k < 3 else face, max(1, w//12))
    for i in range(2, h, 4):
        a = round(w*(1-.6*(i/h)**2))
        d.line((x-a, y-i, x+a, y-i), 0)
        d.line((x-a+1, y-i+1, x-a//3, y-i+1), face)
    b = y-h
    d.ellipse((x-w//2, b-6, x+w//2, b+1), face, 0)
    for i in range(-w//2+2, w//2, 3):
        d.line((x+i, b-4, x+i, b), 0)
    d.line((x, b-15, x, b-5), 255 if night else 0)
    d.ellipse((x-2, b-10, x+2, b-5), face, 0)


def _varanasi(d, f, r, night):
    # A receding bend of the Ganga. Parallel stone courses turn at each ghat.
    stone = 123 if night else 235
    d.rectangle((0, 136, 400, 159), 48 if night else 192)
    for left, right, top, step in ((0, 112, 82, 12), (111, 167, 94, 11),
                                   (165, 244, 101, 10), (243, 290, 113, 8),
                                   (290, 352, 116, 7), (352, 403, 126, 6)):
        for x in range(left, right, step*2):
            y = top+r.randint(-6, 6)
            d.rectangle((x, y, x+step*2, 140), r.choice((stone, stone-38)), 0)
            for b in range(y, 128, step+3):
                _wall(d, x, x+step*2, b, b+step+2, stone, step, night)
    for x, y, w, h in ((307, 125, 8, 20), (248, 118, 10, 29), (224, 106, 13, 40),
                       (165, 97, 12, 31), (190, 106, 17, 53), (117, 111, 17, 40)):
        _spire(d, x, y, w, h, night)
        _wall(d, x-w-2, x+w+2, y, 137, stone, w, night)
    for x in (16, 62, 209, 283, 351):
        _tree(d, r, x, 123, 13, night)
    for x in (24, 65, 223, 261):
        _chhatri(d, x, 93 if x < 100 else 108, 9, night)
    for left, right, top, bottom in ((0, 109, 109, 158), (108, 207, 121, 155),
                                      (207, 284, 129, 149), (284, 354, 135, 143)):
        d.rectangle((left, top, right, bottom), stone, 0)
        for y in range(top, bottom, 3):
            d.line((left, y, right, y), 0)
            u = r.randint(left, right-20)
            d.line((u, y, u+19, y), stone)
        for x in (left, right-22):
            d.polygon([(x, top), (x+10, top), (x+23, bottom), (x+8, bottom)], 41, 0)
            d.line((x, top, x+9, bottom), 255, 2)
        for _ in range(9):
            x, y = r.randint(left, right), r.randint(top+4, bottom)
            d.line((x, y-6, x, y), 0, 3)
            d.ellipse((x-1, y-9, x+1, y-7), 0)
            d.line((x, y-4, x+1, y-2), 255)
    for x, y, w in ((27, 139, 19), (70, 133, 14), (136, 147, 12), (189, 141, 10), (256, 140, 9)):
        d.line((x, y, x, y-w-4), 0, 2)
        d.pieslice((x-w, y-w-1, x+w, y-2), 180, 360, 255, 0)
        for k in (-2, -1, 0, 1, 2):
            d.line((x, y-w, x+k*w//3, y-w//2-1), 0)
    for i in range(5):
        _coping(f, 0, 119-14*i, 160+i*8, 7)
    for x in (13, 47):
        f.line((x, 211, x+6, 146), 0, 5)
        f.line((x-1, 208, x+5, 147), 255)
        f.line((x, 182, x+53, 211), 0, 2)


def _jaipur(d, f, r, night):
    # The five tapering storeys of the Palace of Winds. Rounded jharokhas
    # project through the floor bands, with white lime tracery and stone jali.
    pink = 103 if night else 184
    d.rectangle((0, 112, 400, 172), pink, 0)
    for x in range(0, 410, 22):
        _wall(d, x, x+22, r.randrange(98, 112), 136, pink, 11, night)
    for y, count, height in ((57, 3, 21), (78, 7, 20), (98, 11, 22),
                             (120, 13, 24), (144, 15, 27)):
        left, right = 200-11*count, 200+11*count
        d.rectangle((left, y, right, y+height), pink, 0)
        for i in range(count):
            x = left+11+i*22
            b = y+height
            crown = y-(5 if i%2 else 1)
            if i in (0, count-1) or count == 3:
                _dome(d, x, crown, 9, night)
            d.rounded_rectangle((x-10, crown, x+10, b), 7, pink, 0)
            d.line((x+9, y+5, x+9, b-1), 0, 2)
            for a in (-6, 0, 6):
                v = crown+3+abs(a)//2
                _arch(d, x+a, v, 3, b-5, 255)
                _arch(d, x+a, v+2, 2, b-6, 0)
                if night and r.randrange(3) == 0:
                    d.line((x+a, v+5, x+a, b-7), 255, 2)
                else:
                    for k in range(v+5, b-7, 3):
                        d.point((x+a+k%2, k), 255)
            if count >= 11:
                for a in (-9, 9):
                    d.line((x+a, crown+6, x+a, b-5), 255)
                if i%2:
                    d.polygon([(x-10, crown+1), (x, crown-6), (x+10, crown+1)], pink, 0)
                    d.line((x-8, crown+1, x+8, crown+1), 255)
                    d.ellipse((x-1, crown-4, x+1, crown-2), 255)
            _coping(d, x-10, x+10, b-5, 4)
            for a in range(x-8, x+10, 4):
                d.line((a, b-4, a+2, b-2), 255)
    d.rectangle((0, 171, 400, 240), 51 if night else 213)
    for y in (171, 174, 179, 187, 200, 218):
        d.line((0, y, 400, y), 0)
    for _ in range(91):
        x, y = r.randrange(400), r.randrange(181, 239)
        d.line((x, y, x+r.randrange(2, 19), y), r.choice((0, 128, 255)))
    for x in (26, 374):
        _tree(f, r, x, 151, 22, night)
        f.line((x, 152, x, 180), 0, 6)
        f.line((x-1, 157, x-1, 179), 255)
        f.line((x, 156, x-12, 141), 0, 3)
        _coping(f, x-20, x+20, 176, 8)


def _coconut(d, x, y, h, lean, night):
    # Bent trunk traced in segments, then split-leaf fronds, not fans.
    scale = h/80
    trunk = [(round(x+lean*(1-(1-u/12)**2)), y-round(h*u/12)) for u in range(13)]
    d.line(trunk, 0, max(2, round(scale*6)))
    d.line([(a-round(2*scale), b) for a, b in trunk], 156 if night else 220)
    for a, b in trunk[:-1]:
        d.line((a-2*scale, b, a+scale, b-1), 89)
    a, b = trunk[-1]
    for j in range(10):
        angle = j*.63+.28*sin(x)
        length = h*(.51+.11*sin(j*2.5))
        pts = []
        for i in range(19):
            u = i/18
            xx = a+round(cos(angle)*length*u)
            yy = b+round(length*u*(.69*sin(angle)-.73+.83*u))
            pts.append((xx, yy))
            drop = scale*(1+34*u*(1-u))
            d.line((xx, yy, xx+round(drop*cos(angle)*.55), yy+round(drop)), 0, 2 if i%3 else 1)
        d.line(pts, 167 if night else 0)
    for k in (-3, 0, 4):
        d.ellipse((a+k-2, b+1, a+k+2, b+6), 0)


def _kerala(d, f, r, night):
    for x in range(0, 410, 7):
        _tree(d, r, x, 130, r.randint(5, 14), night)
    for x in range(0, 410, 18):
        h = r.randint(33, 50) if x < 100 or x > 301 else r.randint(18, 38)
        _coconut(d, x, 138, h, r.randint(-11, 11), night)
    for x in (49, 114, 346):
        _wall(d, x-20, x+20, 126, 139, 241, 10, night)
        d.polygon([(x-25, 128), (x-9, 116), (x+11, 116), (x+25, 128)], 0)
        for a in range(-21, 23, 4):
            d.line((x+a, 126, x+a//2, 117), 133)
    d.rectangle((0, 138, 400, 143), 0)
    for x in range(0, 406, 11):
        d.line((x, 141, x+r.randint(3, 9), 141), 255)
    for x, h, lean in ((8, 102, 34), (32, 75, 12), (393, 98, -36), (373, 75, -6)):
        _coconut(f, x, 173, h, lean, night)
    for x in (0, 400):
        f.ellipse((x-73, 164, x+73, 192), 0)
        for i in range(-49, 59, 8):
            _tree(f, r, x+i, 169, r.randint(4, 12), night)
        for i in range(40):
            a, b = x+r.randint(-90, 90), r.randint(193, 235)
            f.ellipse((a-5, b-2, a+6, b+2), 0, 245)
            f.line((a, b, a+r.randint(-4, 4), b-5), 0)


def _kettuvallam(d, x, y, night):
    # Woven coir houseboat: barrel roof over two cabins, open dining deck,
    # high swept-up bow and coir lashings on the black jackwood hull.
    d.polygon([(x-103, y-23), (x-90, y-14), (x+75, y-14), (x+94, y-21),
               (x+109, y-36), (x+106, y-23), (x+89, y-9), (x+62, y),
               (x-70, y), (x-95, y-10)], 0, 255)
    d.line([(x-96, y-15), (x-80, y-10), (x+70, y-10), (x+93, y-17), (x+105, y-29)], 255)
    for a in range(x-76, x+75, 9):
        d.line((a, y-9, a-2, y-3), 143)
    roof = 179 if night else 234
    d.rounded_rectangle((x-81, y-57, x+30, y-14), 18, roof, 0, 2)
    d.rectangle((x-81, y-35, x+30, y-14), roof, 0)
    for a in range(x-79, x+28, 6):
        b = min(x+12, max(x-63, a))
        d.line([(a, y-36), ((a+b)//2, y-49), (b, y-55)], 76)
    for i in (3, 9, 16):
        d.line((x-76+i//2, y-37-i, x+24-i//2, y-37-i), 0)
    for a in range(x-76, x+23, 16):
        d.rectangle((a, y-33, a+12, y-19), 0)
        d.line((a+6, y-32, a+6, y-20), 255)
        if night:
            d.rectangle((a+1, y-31, a+4, y-21), 255)
    d.polygon([(x+14, y-37), (x+23, y-47), (x+59, y-46), (x+74, y-37)], roof, 0, 2)
    for a in range(x+18, x+74, 7):
        d.line((a, y-38, x+26+(a-x-18)//2, y-45), 0)
    for a in (27, 48, 67):
        d.line((x+a, y-37, x+a, y-13), 0, 3)
        d.line((x+a, y-35, x+a, y-14), 255)
    d.line((x+26, y-23, x+69, y-23), 0, 2)
    for a in range(x+27, x+69, 4):
        d.line((a, y-23, a, y-14), 0)
    for a in (-60, -19, 25, 65):
        d.ellipse((x+a-5, y-17, x+a+5, y-7), 0, 255)
        d.ellipse((x+a-2, y-14, x+a+2, y-10), 255)


def _goa(d, f, r, night):
    # Aguada's squat four-storey lighthouse and laterite ramparts.
    d.polygon([(0, 114), (119, 105), (210, 104), (231, 117), (248, 131), (0, 131)],
              42 if night else 118, 0)
    for x in range(0, 230, 6):
        _tree(d, r, x, 116+x//32, r.randint(4, 10), night)
    d.polygon([(0, 102), (200, 100), (219, 107), (212, 119), (0, 121)], 98 if night else 160, 0)
    for x in range(4, 197, 10):
        d.rectangle((x, 98, x+6, 104), 0)
        d.line((x+3, 110, x+5, 114), 0, 2)
    x = 193
    d.polygon([(x-16, 104), (x-8, 61), (x+8, 61), (x+17, 104)], 255, 0)
    d.polygon([(x+5, 62), (x+8, 62), (x+17, 103), (x+8, 103)], 112)
    for i in range(4):
        y = 62+11*i
        _coping(d, x-12-2*i, x+12+2*i, y, 2)
        d.line((x-1, y+4, x-1, y+8), 0, 3)
    d.rectangle((x-7, 51, x+7, 62), 255, 0, 2)
    for a in (x-3, x+3):
        d.line((a, 52, a, 62), 0)
    d.polygon([(x-11, 52), (x, 44), (x+11, 52)], 0)
    d.line((x, 39, x, 46), 0)
    # Curving tide line, dune and the spreading crown of a coconut palm.
    beach = [(x, 175+round(43*sin(x*.009-1.2))) for x in range(0, 405, 4)]
    f.polygon(beach+[(402, 240), (0, 240)], 124 if night else 244, 0)
    f.line([(x, y-2) for x, y in beach], 255, 3)
    for x, y in beach:
        for _ in range(4):
            a = r.randint(0, 7)
            b = y+r.randint(3, 61)
            f.line((x+a, b, x+a+r.randint(1, 5), b), r.choice((0, 135)))
    for x, y, h, lean in ((8, 176, 115, 48), (22, 167, 83, 8), (399, 214, 120, -47)):
        _coconut(f, x, y, h, lean, night)
    for x in range(0, 85, 10):
        _tree(f, r, x, 171+x//7, 14, night)
    # Drawn up on the sand, a fishing canoe and outrigger.
    f.polygon([(259, 181), (295, 192), (361, 196), (386, 189), (372, 208), (287, 201)], 0, 255)
    f.line([(268, 186), (295, 196), (357, 200), (380, 194)], 255)
    for x in (300, 354):
        f.line((x, 191, x-18, 211), 0, 4)
        f.line((x, 191, x-18, 211), 255)
    f.line((270, 208, 364, 214), 0, 4)
    f.line((270, 207, 364, 213), 255)


def _kashmir(d, f, r, night):
    # Pir Panjal: broken snowfields, rock ribs and successive wooded spurs.
    snow = 162 if night else 255
    peaks = [(0, 89), (46, 57), (65, 78), (92, 65), (126, 86), (153, 61),
             (172, 67), (210, 31), (237, 59), (245, 53), (281, 83),
             (326, 61), (347, 79), (376, 49), (400, 67)]
    for (a, b), (c, e) in zip(peaks, peaks[1:]):
        for x in range(a, c):
            y = round(b+(x-a)*(e-b)/(c-a))+r.randint(-2, 2)
            d.line((x, y, x, 139), (53 if night else 131) if b < e else (97 if night else 183))
            edge = r.randint(6, 17)+round(4*sin(x*.47)) if b > e else r.randint(1, 7)
            d.line((x, y, x, y+edge), snow)
            d.line((x, y, x, y+1), snow if night else 47)
            if x%4 == 0:
                d.line((x, y+edge, x-r.randint(2, 18), y+edge+21), snow)
    for i, tone in enumerate((70, 42, 0) if night else (155, 84, 16)):
        for x in range(401):
            y = round(85+19*i+9*sin(x*.039+i*1.8)+5*cos(x*.081))+r.randint(-3, 2)
            d.line((x, y, x, 139), tone)
            if i == 2 and x%5 == 0:
                d.polygon([(x-3, y+3), (x, y-r.randint(8, 18)), (x+3, y+3)], 0)
    for x in (63, 108, 283, 341):
        _wall(d, x-22, x+22, 122, 136, 214, 7, night)
        d.polygon([(x-27, 124), (x-18, 116), (x+17, 116), (x+27, 124)], 0, snow)
        d.line((x-16, 119, x+17, 119), 131)
        _coping(d, x-25, x+25, 136)
    # Chinar boughs and floating lotus pads frame the shikara.
    for x in (0, 400):
        sign = 1 if x == 0 else -1
        f.line([(x, 174), (x+sign*15, 127), (x+sign*23, 79)], 0, 9)
        for y in (85, 97, 109):
            f.line([(x+sign*12, y+27), (x+sign*38, y+10), (x+sign*58, y)], 0, 4)
        for a in range(0, 66, 8):
            _tree(f, r, x+sign*a, 66+a//2, r.randint(12, 23), night)
        for i in range(22):
            a, b = x+sign*r.randrange(134), r.randint(188, 232)
            f.ellipse((a-12, b-3, a+12, b+3), 0, 255)
            f.line((a, b, a+6, b-3), 255)
            if i%5 == 0:
                for k in (-1, 0, 1):
                    f.polygon([(a, b), (a+5*k-4, b-6), (a+7*k, b-13+abs(k)*4),
                               (a+5*k+4, b-5)], 255, 0)


def _sealink(d, f, r, night):
    # Worli across Mahim Bay. Background towers are deliberately faint,
    # leaving the two diamond pylons and split fans in sharp relief.
    for x in range(0, 403, 9):
        y = r.randint(96 if x < 150 or x > 320 else 121, 131)
        d.rectangle((x, y, x+10, 154), 48 if night else 188, 86 if night else 134)
        for b in range(y+2, 149, 4):
            d.line((x+1, b, x+7, b), 82 if night else 151)
            if night and r.randrange(3) == 1:
                d.point((x+r.randint(1, 7), b), 255)
    d.rectangle((0, 148, 400, 154), 0)
    deck = 131
    stay = 255 if night else 0
    for x, y, radius in ((75, 79, 68), (218, 30, 127)):
        w = radius//8
        for sign in (-1, 1):
            for j in range(13):
                end = round(x+sign*radius*(1-.061*j))
                start = y+6+round(j*radius/33)
                d.line((x+sign*(j*w//17), start, end, deck), stay)
            beam = [(x, y), (x+sign*w, deck-11), (x+sign*(w//2), 153)]
            d.line(beam, 0, 7)
            d.line([(a-1, b) for a, b in beam], 255, 3)
            d.line([(a+1, b) for a, b in beam], 103)
        for b in range(y, y+radius//4, 6):
            d.line((x-2, b, x+2, b), 0, 2)
        _coping(d, x-w-4, x+w+4, 150, 4)
    for x in (1, 141, 340, 376):
        d.polygon([(x-10, 136), (x+10, 136), (x+4, 144), (x+4, 154),
                   (x-4, 154), (x-4, 144)], 0)
        d.line((x-2, 138, x-2, 153), 255, 2)
    _coping(d, 0, 401, deck, 7)
    d.line((0, deck+5, 400, deck+5), 139)
    for x in range(0, 400, 23):
        d.line((x, 119, x, deck), 0)
        d.line((x, 119, x+5, 119), stay, 2)
    # Interlocking concrete tetrapods along the sea wall.
    for i in range(38):
        x = r.randint(-12, 412)
        y = 179+round(38*sin(pi*x/400))+r.randint(-7, 27)
        f.ellipse((x-19, y+5, x+19, y+50), 0)
        for j in range(3):
            u = i+j*pi*2/3
            a, b = x+round(16*cos(u)), y+round(16*sin(u))
            f.line((x, y, a, b), 0, 14)
            f.line((x-4, y, a-4, b), 196, 3)
            f.ellipse((a-6, b-4, a+6, b+4), 70, 255)


def _bengaluru(d, f, r, night):
    # East portico. Long symmetrical wings, smaller domed corner pavilions,
    # central drum, State Emblem and the twelve granite columns.
    stone = 156 if night else 249
    for x in range(0, 408, 12):
        _tree(d, r, x, 137, r.randint(12, 21), night)
    for x in (63, 337):
        _dome(d, x, 88, 18, night)
        _wall(d, x-21, x+21, 88, 118, stone, 8, night)
    for y in (103, 120, 137):
        _wall(d, 34, 366, y, y+17, stone, 10, night)
    for x in (63, 110, 290, 337):
        d.rectangle((x-17, 102, x+17, 155), stone, 0)
        for y in (98, 115, 133):
            _wall(d, x-19, x+19, y, y+17, stone, 12, night)
        _coping(d, x-21, x+21, 150)
    _dome(d, 200, 68, 31, night)
    for x in range(173, 228, 6):
        d.line((x, 65, 200+(x-200)//2, 35+abs(x-200)//3), 88)
    _wall(d, 165, 235, 66, 93, stone, 10, night)
    for x in (148, 252):
        _chhatri(d, x, 75, 10, night)
    # Silhouetted lions over the drum.
    d.rectangle((194, 24, 206, 30), 0, 255)
    for x in (196, 200, 204):
        d.ellipse((x-2, 15, x+2, 21), 0, 255 if night else 0)
        d.line((x, 21, x, 25), 0, 3)
    d.rectangle((127, 91, 273, 155), 0)
    for x in range(134, 267, 12):
        d.rectangle((x-3, 107, x+3, 152), stone)
        d.line((x+2, 109, x+2, 152), 100)
        d.line((x-2, 108, x-2, 152), 255)
        if night:
            d.line((x+5, 130, x+5, 146), 255)
        for y in (105, 110, 148):
            _coping(d, x-5, x+5, y)
    d.rectangle((123, 89, 277, 105), stone, 0)
    for x in range(129, 274, 4):
        d.line((x, 96, x, 99+x%3), 0, 2)
    for y in (88, 92, 103):
        _coping(d, 119, 281, y)
    d.rectangle((0, 154, 400, 240), 33 if night else 115)
    for i in range(12):
        y = 153+2*i
        d.line((125-3*i, y, 275+3*i, y), stone)
        d.line((125-3*i, y+1, 275+3*i, y+1), 0)
    for x in range(0, 404, 5):
        if not 100 < x < 300:
            _tree(d, r, x, 162, r.randint(4, 9), night)
    for y in (176, 180, 205, 209):
        _coping(d, 0, 400, y, 3)
    for x in (17, 383):
        f.line((x, 181, x, 108), 0, 7)
        for i in range(13):
            a, b = x+r.randint(-50, 50), r.randint(91, 125)
            f.line((x, 147, a, b), 0, 4)
            _tree(f, r, a, b, r.randint(11, 17), night)
    for x in range(0, 416, 10):
        _tree(f, r, x, 227, 14, night)


def _somnath(d, f, r, night):
    # The Arabian Sea beyond a low promontory, shikhara and stepped mandapas.
    d.polygon([(0, 122), (186, 117), (261, 130), (279, 140), (0, 140)], 0)
    stone = 187 if night else 238
    for x in (15, 41, 68, 293):
        _coconut(d, x, 136, r.randrange(32, 53), r.randint(-14, 9), night)
    _spire(d, 224, 112, 36, 69, night)
    for x, h in ((190, 31), (199, 43), (243, 45), (256, 32), (214, 25), (234, 28)):
        _spire(d, x, 114, 11, h, night)
    for x, y, w in ((151, 107, 41), (96, 116, 30), (53, 122, 22)):
        for i in range(7):
            a = w-i*w//8
            b = y-4*i
            _coping(d, x-a, x+a, b, 5)
            for k in range(x-a+2, x+a, 5):
                d.line((k, b+2, k, b+3), stone, 2)
        _spire(d, x, y-25, 7, 6, night)
        _wall(d, x-w, x+w, y+5, 139, stone, 11, night)
    _wall(d, 181, 267, 114, 138, stone, 14, night)
    for x in (184, 201, 221, 240, 262):
        d.rectangle((x-5, 111, x+5, 139), stone, 0)
        _arch(d, x, 115, 3, 132, 0)
        d.line((x, 121, x, 130), 255, 2)
        for y in (111, 132):
            _coping(d, x-7, x+7, y)
    for y in (137, 141, 145):
        _coping(d, 0, 277, y)
    f.polygon([(0, 149), (285, 149), (314, 163), (276, 173), (163, 176),
               (129, 189), (68, 194), (42, 219), (0, 232)], 0)
    for i in range(90):
        x = r.randrange(298)
        y = r.randint(150, 157+round(.15*(298-x)))
        w = r.randint(4, 14)
        f.polygon([(x-w, y+2), (x-3, y-w//2), (x+w, y-1), (x+5, y+6)],
                  r.choice((0, 0, 48)), 113 if night else 164)
        f.line((x-w, y+2, x-3, y-w//2), 255)


def _teak(d, r, x, y, h, night):
    # Forked dry-forest canopy. Negative space between the limbs is important.
    sign = -1 if x > 200 else 1
    w = max(3, h//9)
    d.line([(x, y), (x-w, y-h//3), (x+w, y-2*h//3)], 0, w)
    d.line((x-w//3, y, x-w-w//3, y-h//3), 139, 2)
    for j in range(14):
        a = x+sign*r.randint(-h//2, h)
        b = y-h+r.randrange(h//5)+abs(x-a)//7
        u, v = (x+a)//2, b+r.randint(7, h//2)
        d.line([(x-w, y-h//3), (u, v), (a, b)], 0, max(1, w//3))
        _tree(d, r, a, b, r.randint(h//8, h//4), night)


def _gir(d, f, r, night):
    for j in range(2):
        for x in range(401):
            y = round(89+22*j+12*sin(x*.021+j)+5*cos(x*.06))+r.randrange(4)
            d.line((x, y, x, 146), (82 if night else 182)-57*j)
    for x in range(0, 410, 7):
        _tree(d, r, x, 134, r.randrange(4, 14), night)
    d.rectangle((0, 138, 400, 240), 77 if night else 191)
    for _ in range(630):
        x, y = r.randrange(400), r.randrange(139, 234)
        d.line((x, y, x+r.randint(-5, 5), y-r.randint(1, 9)), r.choice((0, 97, 255)))
    for x, h in ((50, 80), (90, 47), (333, 52), (371, 88)):
        _teak(d, r, x, 149, h, night)
    # A sunlit boulder and the narrow track around it.
    d.polygon([(0, 212), (193, 161), (338, 151), (363, 151), (263, 164), (102, 234), (0, 240)],
              130 if night else 245)
    d.polygon([(71, 224), (118, 177), (211, 170), (249, 172), (290, 167),
               (329, 178), (355, 218), (281, 240), (97, 240)], 0, 255)
    d.polygon([(119, 178), (242, 173), (290, 168), (328, 178), (251, 192), (147, 198)],
              91 if night else 161)
    for x in (125, 214, 289):
        d.line([(x, 183), (x+28, 193), (x+35, 213)], 0, 2)
    for x in range(-4, 418, 3):
        y = 195+round(41*sin(pi*x/400))
        f.line((x, 240, x+r.randint(-17, 17), y-r.randrange(43)), 0, 3)
        f.line((x, 240, x+r.randint(-6, 6), y-r.randrange(30)), 215)


def _lion(d, t, night, dx):
    # Asiatic lion at rest. A low mane leaves his ears visible; the pale
    # belly fold, extended paws and black brush of the tail break the outline.
    x = 260+dx
    coat, dark = (178, 58) if night else (241, 114)
    tail = [(x-103-4*j, 155+round(1.1*j+4*sin(.36*j+t))) for j in range(19)]
    d.line(tail, 0, 6)
    d.line(tail, coat, 3)
    u, v = tail[-1]
    d.ellipse((u-7, v-3, u+1, v+4), 0)
    d.ellipse((x-126, 128, x-66, 172), coat, 0, 2)
    d.polygon([(x-108, 132), (x-57, 139), (x-28, 117), (x+10, 137),
               (x+22, 166), (x+51, 170), (x+53, 177), (x+15, 179),
               (x-21, 173), (x-76, 175), (x-102, 169)], coat, 0, 2)
    d.polygon([(x-22, 132), (x-7, 159), (x+13, 173), (x-34, 168), (x-81, 174)], dark)
    d.line([(x-108, 144), (x-87, 146), (x-81, 158), (x-104, 165),
            (x-74, 166), (x-65, 175), (x-110, 174), (x-119, 167)], 0, 2)
    d.line([(x-29, 157), (x-21, 170), (x+23, 176)], coat, 9)
    d.line([(x-36, 158), (x-25, 174), (x+27, 182)], 0, 2)
    for a in (14, 43):
        d.ellipse((x+a-4, 169, x+a+10, 180), coat, 0)
        for b in (0, 4):
            d.line((x+a+b, 176, x+a+b, 180), 0)
    y = 110+round(1.6*sin(t*.95))
    for j in range(30):
        a = 2*pi*j/30
        u, v = x+round(30*cos(a)), y+round(36*sin(a))+6
        d.polygon([(u-9, v-9), (u+8, v-5), (u+round(6*cos(a)), v+9+j%6)], 0, dark)
    d.ellipse((x-33, y-34, x+33, y+43), 0)
    for side in (-1, 1):
        a = x+side*22
        d.ellipse((a-8, y-27, a+8, y-10), 0, coat, 3)
        d.line([(x+side*14, y-23), (a, y+9), (a+side*6, y+26)], dark, 2)
    d.polygon([(x-20, y-13), (x-11, y-22), (x+10, y-22), (x+20, y-13),
               (x+17, y+6), (x+9, y+19), (x, y+24), (x-11, y+19), (x-18, y+6)], coat)
    for side in (-1, 1):
        a = x+side*10
        d.line([(x+side*4, y+6), (x+side*6, y-7), (x+side*14, y-10)], dark, 3)
        d.line((a-4*side, y-3, a+4*side, y-6), 0, 3)
        if t%6 > .22:
            d.point((a, y-4), 255)
        d.ellipse((x+side*5-6, y+6, x+side*5+6, y+16), 255, 0)
        d.line((a, y+10, a+side*13, y+13), 255)
    d.polygon([(x-6, y+4), (x+6, y+4), (x, y+10)], 0)
    d.line((x-6, y+17, x+6, y+17), 0, 2)


def _reflect(im, waterline, r, night, sea):
    # Make a broken, foreshortened mirror of the ink, not the caller's sky.
    # Rough open sea gets a shorter reflection than sheltered inland water.
    tone = 36 if night else (126 if sea else 181)
    height = 240-waterline
    length = 35 if sea else height
    src = im.crop((0, 0, 400, waterline)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    mirror = src.point([tone if i == _CLEAR else round(.65*i+.35*tone) for i in range(256)])
    mirror = mirror.resize((400, length))
    d = ImageDraw.Draw(im)
    d.rectangle((0, waterline, 400, 240), tone)
    for j in range(height):
        spread = 1+j//12+int(sea)*2
        if j < length:
            y = min(length-1, max(0, j+r.randint(-spread, spread)))
            im.paste(mirror.crop((0, y, 400, y+1)), (r.randint(-spread, spread), waterline+j))
        for _ in range(12):
            x = r.randrange(400)
            d.line((x, waterline+j, x+r.randint(2, spread+4), waterline+j),
                   r.choice((tone, tone, tone+35, 0, 135 if night else 255)))


@lru_cache(maxsize=6)
def _plates(key, night):
    r = Random(key)
    back, front = (Image.new('L', (400, 240), _CLEAR) for _ in range(2))
    painter = {'amritsar': _amritsar, 'varanasi': _varanasi, 'jaipur': _jaipur,
               'kerala': _kerala, 'goa': _goa, 'kashmir': _kashmir, 'sealink': _sealink,
               'bengaluru': _bengaluru, 'somnath': _somnath, 'gir': _gir}[key]
    painter(ImageDraw.Draw(back), ImageDraw.Draw(front), r, night)
    if key in _WATER:
        _reflect(back, _WATER[key], r, night, key in ('goa', 'somnath', 'sealink'))
    return _layer(back), _layer(front)


def _shore(d, key, t, night, kind, dx):
    # Local glints belong to the landmark and lag with it, unlike spray.
    wet = kind in _WET
    if key == 'goa' and (night or kind == 'fog'):
        width = round((.5+.5*cos(t*1.25))**3 * 112)
        for i in range(0, width, 4):
            h = 1+i//13
            d.line((dx+200+i, 56-h, dx+200+i, 56+h), 219-i)
        d.ellipse((dx+190, 53, dx+196, 59), 255)
    elif key == 'varanasi' and not wet:
        # Smoke curling up from the riverside brass lamps.
        for x, y in ((86, 140), (172, 143), (218, 143)):
            d.line((dx+x, y, dx+x, y-10), 0, 3)
            for k in range(8):
                u = (t*.29+k/8)%1
                a = dx+x+round(11*u+4*sin(t+u*7))
                b = y-11-round(u*36)
                d.line((a, b, a+3, b-3), 255 if u < .62 else 169, 2)
    elif key == 'kashmir' and kind in ('fog', 'snow', 'cloud'):
        # Travelling fingers of mist below the snow line.
        for j in range(16):
            x = round((j*93+t*3)%516)-85
            y = 86+j*7%27
            d.line((x, y, x+40+j%5*9, y), 124 if night else 240, 1+j%3)
    elif key in ('sealink', 'amritsar') and (night or wet):
        for x in ((75, 141, 218, 340) if key == 'sealink' else (9, 57, 104, 168, 255, 280)):
            for j in range(12):
                a = dx+x+round(4*sin(t*2+j+x))
                b = _WATER[key]+j*3
                d.line((a, b, a+2+j//3, b), 255)
    elif key == 'kerala' and wet:
        # Monsoon runoff under the tiled eaves.
        for i in range(12):
            x = dx+(49, 114, 346)[i%3]+(i//3-2)*10
            y = 128+round((t*44+i*7)%15)
            d.line((x, y, x-1, y+3), 255)


def _water(d, key, t, kind, night, dx):
    _shore(d, key, t, night, kind, dx)
    y = _WATER[key]
    rough = kind in _WET
    for i in range(126):
        u = t*(1.2+i%4*.23)*(1.7 if rough else 1)+i*3.7
        b = y+1+i*23%(237-y)
        x = dx+i*151%423-11+round(5*sin(u))
        d.line((x, b, x+2+round((3+i%4)*(1+cos(u))), b), 255 if i%3 else 0)
    if rough:
        for i in range(21):
            u = (t*1.3+i*.37)%1
            a, b = i*71%400, y+6+i*19%(231-y)
            d.ellipse((a-u*6, b-u*2, a+u*6, b+u*2), outline=255 if u < .65 else 93)
    elif kind in _CLEAR_SKY:
        for i in range(2, 236-y, 2):
            x = dx+(294 if key == 'goa' else 210)+round((i*.4+6)*sin(t*1.6+i*5.7))
            d.line((x, y+i, x+3+i//8, y+i), 255)
    if key in ('goa', 'somnath'):
        # Swell rolls towards the viewer, then breaks into streaks of foam.
        for j in range(4):
            u = (t*(.16 if rough else .093)+j/4)%1
            pts = [(x, y+round(4+102*u*u+u*(6*sin(.064*x+j)+3*sin(.153*x-t))))
                   for x in range(0, 406, 5)]
            d.line(pts, 0, 3 if rough else 2)
            d.line([(x, b+2) for x, b in pts], 255, 1+round(3*u))
            for x, b in pts[::3]:
                d.line((x, b+5, x+7*sin(t+x), b+4), 255)
    elif key == 'varanasi':
        # Small lamps drifting downstream.
        for j in range(11):
            x, b = round((j*83+2*t)%420)-10, 164+j*31%44
            d.ellipse((x-4, b-2, x+4, b+1), 0, 255)
            if not rough:
                d.line((x, b-2, x+sin(t*5+j), b-6+sin(t*7+j)), 255, 2)
                d.line((x-1, b+4, x+2, b+4), 255)


def _rowboat(d, key, t, x, y):
    lake = key == 'kashmir'
    w = 74 if lake else 54
    if lake:
        # Scalloped shikara awning over upholstered seats.
        for a in (-30, -8, 16, 38):
            d.line((x+a, y-10, x+a, y-36), 0, 3)
            d.line((x+a, y-11, x+a, y-35), 255)
        d.polygon([(x-40, y-31), (x-29, y-42), (x+19, y-44),
                   (x+34, y-41), (x+48, y-31)], 255, 0, 2)
        for a in range(-36, 46, 9):
            d.line((x+a, y-32, x+a//2, y-42), 0, 3)
            d.pieslice((x+a-4, y-37, x+a+4, y-26), 0, 180, 0, 255)
        d.rounded_rectangle((x-21, y-20, x+29, y-9), 4, 255, 0, 2)
    else:
        for a in (-14, -1, 15, 28):
            d.ellipse((x+a-3, y-24, x+a+3, y-18), 0)
            d.line((x+a, y-18, x+a+3, y-9), 0, 7)
            d.line((x+a, y-16, x+a+3, y-11), 255)
    d.polygon([(x-w, y-22), (x-w+17, y-11), (x+w-21, y-11), (x+w, y-24),
               (x+w-6, y-12), (x+w-31, y), (x-w+22, y), (x-w+6, y-11)], 0, 255)
    d.line([(x-w+8, y-14), (x-w+19, y-8), (x+w-19, y-8), (x+w-5, y-18)], 255)
    for i in range(x-w+26, x+w-24, 8):
        d.line((i, y-6, i+4, y-4), 255)
    a = x-w+23
    u = t*2.4
    b = a+round(6*sin(u))
    d.ellipse((b-4, y-35, b+4, y-27), 0)
    d.line((b-4, y-32, b+4, y-32), 255)
    d.line((a, y-12, b, y-27), 0, 8)
    d.line((b, y-24, b+10, y-19), 0, 4)
    oar = [(b+9, y-21), (a+7+round(20*sin(u)), y+4-round(5*cos(u)))]
    d.line(oar, 255, 4)
    d.line(oar, 0, 2)
    a, b = oar[1]
    d.ellipse((a-3, b-4, a+3, b+3), 0)


def _boats(d, key, t, night, dx):
    if key == 'kerala':
        x = dx+201+round(70*sin(.056*t))
        y = 178+round(1.3*sin(t*1.2))
        _kettuvallam(d, x, y, night)
    elif key in ('kashmir', 'varanasi'):
        x = dx+round(218+84*sin(.072*t))
        y = 178+round(1.5*sin(t*1.4))
        _rowboat(d, key, t, x, y)
    else:
        x = dx+round((t*4+355)%500)-50 if key == 'goa' else dx+341+round(20*sin(.17*t))
        y = 157+round(1.8*sin(t*1.51))
        d.line((x, y-39, x, y-6), 255 if night else 0, 2)
        d.polygon([(x+2, y-37), (x+3, y-10), (x+23, y-10)], 255, 0)
        d.polygon([(x-2, y-33), (x-4, y-10), (x-19, y-11)], 0, 255)
        d.polygon([(x-24, y-9), (x+28, y-9), (x+16, y), (x-17, y)], 0, 255)
    for j in range(22):
        a = x-58+j*5+round(4*sin(t*1.5+j))
        b = y+2+j*17%11
        d.line((a, b, a+10, b), 0 if j%3 else 255)


def _road(d, key, t, night, dx):
    if key == 'amritsar':
        # Pilgrims crossing the causeway; no boats in the sacred pool.
        for i in range(19):
            x = dx+round((i*53+t*(4 if i%3 else -3))%130)
            y = 127+i%3+round(sin(t*4+i))
            d.ellipse((x-2, y-2, x+2, y+2), 255 if i%2 else 0, 0)
            d.line((x, y+3, x, 137), 0, 4)
            d.line((x-1, y+3, x-1, 134), 255)
    elif key == 'sealink':
        for i in range(13):
            sign = -1 if i%2 else 1
            x = dx+round((i*81+sign*t*(25+i%5))%468)-34
            d.rectangle((x-7, 127, x+7, 130), 0, 255 if night else 0)
            d.rectangle((x-4, 124, x+3, 127), 0)
            d.line((x-2, 125, x+1, 125), 255)
            d.line((x+6*sign, 128, x+9*sign, 128), 255)
    elif key == 'jaipur':
        x = dx+round((t*17+282)%528)-64
        d.rounded_rectangle((x-24, 155, x+16, 183), 6, 0, 255)
        d.rectangle((x-22, 162, x+12, 174), 255, 0)
        d.rectangle((x-9, 162, x+4, 175), 0)
        d.polygon([(x+16, 158), (x+26, 178), (x+24, 184), (x+11, 184)], 255, 0)
        d.line((x+17, 164, x+21, 173), 0, 3)
        d.line((x-22, 178, x+17, 178), 255)
        for a in (-15, 20):
            d.ellipse((x+a-5, 180, x+a+5, 190), 0, 255)
            d.ellipse((x+a-2, 183, x+a+2, 187), 255)
    elif key == 'gir' and not night:
        # A distant open safari jeep, behind the rock and its occupant.
        x = dx+round((t*7+129)%514)-57
        d.rectangle((x-19, 138, x+21, 146), 0, 255)
        d.line([(x-16, 139), (x-16, 128), (x+6, 128), (x+11, 139)], 0, 3)
        d.line((x-16, 127, x+6, 127), 255)
        for a in (-12, 12):
            d.ellipse((x+a-4, 143, x+a+4, 151), 0, 255)
            d.point((x+a, 147), 255)
        for a in (-8, 2):
            d.ellipse((x+a-2, 131, x+a+2, 135), 0)
            d.line((x+a, 135, x+a, 139), 0, 4)
    elif key == 'bengaluru':
        x = dx+round((t*24+300)%592)-96
        d.rounded_rectangle((x-41, 157, x+41, 193), 6, 255, 0, 2)
        for a in range(x-38, x+39, 10):
            d.rectangle((a, 162, a+7, 174), 0)
            d.line((a, 165, a+7, 165), 201)
        d.line((x-40, 181, x+40, 181), 0, 5)
        d.rectangle((x+21, 162, x+30, 190), 0)
        for a in (-26, 16):
            d.ellipse((x+a-6, 188, x+a+6, 200), 0, 255)
            d.ellipse((x+a-2, 192, x+a+2, 196), 255)


def _land(d, key, t, night, kind, dx):
    if key == 'gir':
        # Wind bows the golden seed heads independently of the lion.
        for i in range(55):
            x = dx+i*73%422-11
            y = 155+i*31%58
            h = 8+i%18
            lean = round((10 if kind in _WET else 4)*sin(2*t+x*.076))
            d.line([(x, y), (x+2, y-h//2), (x+lean, y-h)], 0)
            d.line((x+lean, y-h, x+lean+2, y-h-4), 255, 2)
    else:
        for i in range(52):
            if kind in _WET:
                x = dx+i*113%402
                y = 181+i*13%32
                u = (t*1.26+i*.72)%1
                d.ellipse((x-7*u, y-u*2, x+7*u, y+2*u), outline=255)
            else:
                x = dx+round((i*113+t*(6+i%5))%440)-20
                y = 162+round((i*31+t*8)%52+4*cos(t*1.7+i))
                d.line((x, y, x+4*sin(t*3+i), y+2), 255 if night else 0, 2)
    if key == 'jaipur' and kind in _CLEAR_SKY:
        x = dx+245+round(6*sin(t*.9))
        y = 38+round(6*sin(t*1.6))
        d.polygon([(x-9, y), (x, y-12), (x+9, y), (x, y+12)], 255, 0)
        d.polygon([(x-8, y), (x, y-11), (x, y+10)], 0)
        d.line([(x+round(3*sin(i*.42-t*2)), y+10+i) for i in range(15)], 0)


def draw(im, key, t, night, kind, options, tilt=0):
    """Paint on a supplied 400×240 L sky; the toolbar covers the last 25 rows."""
    key = key.strip().casefold()
    (back, mask), (front, foreground) = _plates(key, bool(night))
    if not getattr(options, 'motion', True):
        t = 0
    tilt = min(28, max(-28, tilt))
    far, near = round(-.39*tilt), round(.42*tilt)
    d = ImageDraw.Draw(im)
    wildlife = getattr(options, 'wildlife', True)
    traffic = getattr(options, 'traffic', True)
    if wildlife and not night and kind in _CLEAR_SKY:
        for i in range(4):
            x = round((t*7+81+i*17)%479)-26
            y = 38+round(4*sin(t+i)+4*i)
            w = round(3*cos(4*t+i))
            d.line([(x-6, y+w), (x-2, y-1), (x, y+1), (x+2, y-1), (x+6, y+w)], 0)
    if kind not in _CLEAR_SKY:
        haze = .48 if kind == 'fog' else .23
        light = {'rain': 91, 'storm': 58, 'fog': 222, 'snow': 247}.get(kind, 159)
        back = back.point([round(v*(1-haze)+light*haze*(.46 if night else 1)) for v in range(256)])
    im.paste(back, (far-12, 0), mask)
    if key in _WATER:
        from ocean_swell import coast_view
        if key in ('goa','somnath') and coast_view(im,key,t,night,kind,_WATER[key],options):
            _shore(d,key,t,night,kind,far)
        else:
            _water(d, key, t, kind, night, far)
        if traffic and key in ('kerala', 'kashmir', 'varanasi', 'goa', 'somnath'):
            _boats(d, key, t, night, near)
    else:
        _land(d, key, t, night, kind, far)
    if traffic:
        _road(d, key, t, night, far)
    if key == 'gir' and wildlife and kind != 'storm':
        _lion(d, t, night, far)
    if key == 'somnath':
        x = 224+far
        d.line((x, 15, x, 39), 255 if night else 0, 2)
        flutter = 4*sin(t*(5 if kind in _WET else 3))
        d.polygon([(x, 16), (x+15, 18+flutter), (x+38, 15-flutter),
                   (x+13, 29+flutter), (x, 27)], 255 if night else 0, 0)
        d.line((x+1, 20, x+23, 22+flutter), 0 if night else 255)
    im.paste(front, (near-12, 0), foreground)
