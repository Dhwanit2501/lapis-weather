"""Ink drawings for the India rotation. The caller owns sky, HUD and screen."""
from functools import lru_cache
from math import cos, pi, sin
from random import Random

from PIL import Image, ImageDraw


SCENES = (
    ('gateway', 'Gateway of India'),
    ('unity', 'Statue of Unity'),
    ('oldcity', 'Ahmedabad Old City'),
    ('taj', 'Taj Mahal'),
    ('udaipur', 'Udaipur Lake Palace'),
    ('kutch', 'Rann of Kutch'),
)
_CLEAR = 1
_WATER = {'gateway': 166, 'unity': 161, 'udaipur': 146}
_CLEAR_SKY = ('sun', 'moon', 'partly', 'unknown')


def _coping(d, x, end, y, h=3):
    d.rectangle((x, y, end, y+h), 0)
    d.line((x+1, y+1, end-1, y+1), 255)


def _arch(d, x, y, w, base, fill):
    # Two centres give a pointed crown, with vertical jambs below the spring.
    side = [(round(w*a), round(w*b)) for a, b in
            ((0, 0), (.48, .26), (.79, .53), (.94, .86), (1, 1.23))]
    d.polygon([(x-w, base)] + [(x-a, y+b) for a, b in reversed(side)] +
              [(x+a, y+b) for a, b in side] + [(x+w, base)], fill)


def _dome(d, x, y, w, night):
    """Bulb, shaded ribs, scalloped lotus collar and kalash finial; y is the lip."""
    curve = [(0, 1.29), (.22, 1.15), (.58, 1), (.84, .8), (.98, .55),
             (1, .34), (.93, .13), (.83, 0)]
    side = [(round(w*a), y-round(w*b)) for a, b in curve]
    top = side[0][1]
    shade = 85 if night else 156
    d.polygon([(x-a, b) for a, b in reversed(side)] + [(x+a, b) for a, b in side],
              182 if night else 255, 0)
    d.polygon([(x+a, b) for a, b in side] + [(x+round(a*.46), b) for a, b in reversed(side)], shade, 0)
    d.line([(x-round(a*.74), b+1) for a, b in side], 255 if night else 140)
    if w > 14:
        for k in range(1, 5):
            d.line([(x+round(a*(.45+.10*k)), b) for a, b in side[2:]], 0 if k == 4 else 108)
        for k in range(-4, 5):
            d.line((x+k, top+2, x+k*3, top+8-abs(k)//2), 0, 2)
    h = max(5, w//2)
    d.line((x, top-h, x, top), 255 if night else 0)
    d.ellipse((x-1, top-h//2-1, x+1, top-h//2+1), 0, 255 if night else 0)
    _coping(d, x-w, x+w, y, 2)


def _chhatri(d, x, y, w, night):
    d.rectangle((x-w, y, x+w, y+w+2), 0)
    for a in (-w+1, -w//3, w//3, w-1):
        d.line((x+a, y, x+a, y+w+1), 255, max(1, w//5))
    _coping(d, x-w-2, x+w+2, y+w+1)
    _dome(d, x, y, w, night)


def _tree(d, r, x, y, w, night):
    for _ in range(2*w):
        a = r.randint(-w, w)
        b = y+(a*a//w)//2-r.randrange(w)
        h = r.randint(1, w//3+1)
        d.ellipse((x+a-h, b-h, x+a+h, b+h), 0)
        if r.randrange(3) or not night:
            d.line((x+a-h, b, x+a, b-h), r.choice((126, 255)))


def _palm(d, x, y, h, night):
    a, b = x+h//8, y-h
    d.polygon([(x-3, y), (a-1, b), (a+1, b), (x+3, y)], 0)
    d.line((x-2, y, a-1, b), 168)
    for i in range(13):
        u = i*2*pi/13
        length = h*(.36+.08*sin(i*36))
        for j in range(15):
            f = j/14
            xx = round(a+cos(u)*length*f)
            yy = round(b+length*f*(.55*sin(u)-.64+.87*f))
            d.line((a, b, xx, yy), 0)
            d.line((xx, yy, xx+round(cos(u)*2), yy+round(h*f*(1-f)*.46)), 0)
            if night and i%2:
                d.point((xx, yy), 192)


def _gateway(d, f, r, night):
    # Apollo Bunder: the hotel's ribbed dome and seaward verandahs behind the arch.
    stone = 121 if night else 223
    for x in range(0, 400, 13):
        y = r.randint(106, 137)
        d.rectangle((x, y, x+14, 154), 59 if night else 160, 0)
        for b in range(y+4, 145, 6):
            d.line((x+2, b, x+10, b), 255 if night else 70)
    for x, y, w in ((68, 96, 17), (23, 112, 8), (107, 112, 8)):
        _dome(d, x, y, w, night)
        for a in range(-w+2, w, 4):
            d.line((x+a, y-3, x+a//2, y-w+abs(a)//2), 0)
        d.rectangle((x-w, y+3, x+w, 150), stone, 0)
        for a in range(x-w+2, x+w-1, 5):
            _arch(d, a, y+5, 1, y+13, 0)
    d.rectangle((0, 115, 145, 152), 0)
    for y in (116, 127, 138):
        _coping(d, 0, 145, y)
        for x in range(2, 145, 6):
            d.line((x, y+3, x, y+10), stone, 2)
            if night and r.randrange(2):
                d.line((x+3, y+4, x+3, y+7), 255)
    for x in range(0, 405, 9):
        _tree(d, r, x, 146, r.randint(6, 12), night)
    for x, h in ((18, 43), (101, 36), (363, 51), (386, 43)):
        _palm(d, x, 152, h, night)
    # Central opening is cut right through the stone to the supplied sky.
    x = 219
    d.rectangle((115, 94, 323, 154), stone, 0, 2)
    d.rectangle((162, 61, 276, 155), stone, 0, 2)
    for a in (142, 296):
        for i in range(-3, 4):
            _arch(d, a+i*5, 99, 1, 106, 0)
        _coping(d, a-23, a+22, 108)
        _arch(d, a, 115, 15, 151, 0)
        _arch(d, a, 117, 13, 151, stone)
        _arch(d, a, 119, 11, 151, 0)
        d.line((a-7, 133, a-7, 150), 122, 2)
    for left, right, y in ((113, 162, 91), (276, 325, 91), (161, 277, 57)):
        _coping(d, left, right, y)
        for a in range(left+2, right, 4):
            d.rectangle((a, y-4, a+2, y-1), stone, 0)
    for a in range(180, 261, 6):
        d.rectangle((a, 63, a+4, 69), 0)
        d.line((a+2, 64, a+2, 68), 255)
        d.line((a+1, 66, a+3, 66), 255)
    _coping(d, 165, 273, 71)
    d.rectangle((178, 77, 260, 154), 233 if not night else 157, 0, 2)
    for w, y, tone in ((38, 80, 0), (35, 83, 255), (33, 85, 0), (28, 89, _CLEAR)):
        _arch(d, x, y, w, 153, tone)
    for a in (189, 249):
        d.ellipse((a-5, 84, a+5, 94), 0)
        d.ellipse((a-2, 87, a+2, 91), 255)
        d.point((a, 89), 0)
    for a in (118, 169, 269, 320):
        h = 39 if a in (169, 269) else 75
        d.rectangle((a-6, h+6, a+6, 154), 0)
        d.rectangle((a-5, h+8, a+2, 152), stone)
        for u in range(a-4, a+5, 3):
            d.line((u, h+10, u, 149), 0 if u >= a else 255)
            _arch(d, u, h+9, 1, h+15, 0)
        for b in range(h+32, 122, 6):
            d.line((a-4, b, a+1, b), 134 if not night else 67)
        for b in (h+4, h+16, h+27, 124, 145, 150):
            _coping(d, a-8, a+8, b)
        d.polygon([(a-6, h+4), (a-4, h-1), (a, h-5), (a+4, h-1), (a+6, h+4)], stone, 0)
        d.line((a, h-11, a, h), 255 if night else 0)
    d.rectangle((0, 151, 400, 166), 0)
    for i in range(5):
        d.line((88-i*5, 152+i*3, 346+i*5, 152+i*3), stone)
    for i in range(44):
        a = r.randrange(400)
        b = r.randint(145, 150)
        d.line((a, b, a, 153), 0, 2)
        d.point((a, b+2), 255)
    for a in (17, 58, 369, 404):
        f.polygon([(a-20, 183), (a+22, 182), (a+14, 188), (a-12, 188)], 0)
        f.line((a, 184, a, 145), 255 if night else 0)
        f.polygon([(a-2, 150), (a-2, 180), (a-16, 180)], 255, 0)
        f.line((a-14, 184, a+16, 184), 255)
    for a in range(0, 401, 50):
        b = 197+round(37*sin(a*pi/400))
        f.rectangle((a-4, b, a+4, 240), 0)
        f.line((a-3, b+1, a+3, b+1), 255)
        f.line([(u, 200+round(37*sin(u*pi/400)+13*sin((u-a)*pi/50)))
                for u in range(a, a+51)], 0, 2)


def _hills(d, r, night, base):
    for i, tone in enumerate((89, 61, 22) if night else (179, 131, 78)):
        ridge = []
        for x in range(0, 403, 2):
            h = 16*sin(x*.024+i*2)+7*sin(x*.073+i)+3*sin(x*.13-i)
            ridge.append((x, round(base+21*i+h+r.uniform(-2, 2))))
        d.polygon(ridge+[(402, 240), (0, 240)], tone)
        for x, b in ridge[::2]:
            d.line((x, b, x-11, b+r.randrange(6, 23)), tone+25)


def _patel(d, night):
    # Hand-cut planes of bronze. The shawl hangs lower on the left, away from
    # the long kurta; the trouser pleats converge on the forward sandal.
    lit, mid, dark = (232, 138, 71) if night else (179, 94, 0)
    outline = [(198, 41), (199, 36), (204, 33), (211, 33), (216, 37),
               (217, 44), (219, 44), (218, 50), (215, 51), (216, 55),
               (226, 59), (230, 66), (232, 82), (231, 93), (232, 101),
               (230, 107), (226, 108), (226, 120), (222, 121), (222, 132),
               (219, 139), (224, 142), (224, 145), (210, 145), (209, 139),
               (205, 124), (203, 144), (199, 147), (184, 147), (185, 143),
               (191, 139), (189, 132), (188, 116), (183, 112), (183, 106),
               (178, 103), (179, 92), (177, 84), (182, 66), (184, 61),
               (199, 55), (199, 51), (196, 49), (195, 44), (198, 44)]
    d.polygon(outline, 0, 245 if night else 0)
    d.polygon([(198, 44), (200, 37), (205, 34), (211, 35), (215, 40),
               (213, 47), (209, 54), (203, 55), (199, 50)], mid)
    d.polygon([(199, 43), (201, 37), (205, 34), (210, 35), (210, 41),
               (207, 43), (205, 42)], 242)
    d.line([(200, 45), (203, 44), (205, 45), (208, 44), (212, 44)], 0, 2)
    d.line([(205, 44), (203, 48), (206, 48)], 255)
    d.line((201, 50, 208, 50), 0)
    d.line((203, 53, 207, 53), 221)
    d.line((216, 45, 216, 48), lit)
    for points, shade in (
        ([(190, 108), (203, 114), (198, 139), (193, 138)], mid),
        ([(207, 114), (221, 114), (217, 137), (213, 137)], mid),
        ([(201, 57), (207, 61), (215, 55), (220, 66), (218, 82),
          (225, 116), (213, 119), (188, 114), (195, 77)], mid),
        ([(198, 61), (204, 65), (200, 80), (205, 86), (192, 111)], lit),
        ([(207, 88), (213, 117), (203, 116)], lit),
        ([(216, 61), (225, 67), (215, 80), (211, 84)], dark),
        ([(192, 59), (201, 55), (195, 73), (192, 117), (184, 112), (187, 88)], 0),
        ([(191, 61), (199, 56), (193, 74), (189, 114), (185, 110)], lit),
        ([(181, 80), (186, 63), (191, 60), (184, 90), (179, 90)], mid),
        ([(221, 59), (227, 64), (231, 90), (226, 92), (225, 70)], mid),
    ):
        d.polygon(points, shade)
    for x in (180, 227):
        d.line((x, 94, x+1, 102), lit, 2)
        d.line((x-1, 92, x+3, 92), 244)
    for k in range(3):
        d.line((190+k*4, 119, 193+k*2, 137), lit)
        d.line((218-k*3, 121, 217-k*2, 134), dark)
        d.line((197, 83+k*6, 213-k*3, 75+k*7), dark)
        d.line((216+k*2, 87, 221+k, 110), dark)
        d.point((206, 64+k*4), 255)
    d.line([(197, 58), (190, 81), (186, 111)], 0)
    d.line((186, 145, 200, 144), 211)
    d.line((212, 141, 222, 143), 211)


def _unity(d, f, r, night):
    _hills(d, r, night, 99)
    # Sardar Sarovar spillways, seen across the river valley.
    d.polygon([(0, 112), (145, 128), (155, 153), (0, 158)], 105 if night else 205, 0)
    for x in range(4, 144, 11):
        y = 112+x//9
        d.polygon([(x, y), (x+8, y+1), (x+12, 151), (x+4, 150)], 0)
        d.line((x+5, y+10, x+6, 149), 225, 3)
        d.line((x+9, y, x+11, 148), 255)
    d.line((0, 111, 145, 127), 255)
    for x in range(0, 411, 7):
        _tree(d, r, x, 155, r.randint(5, 9) if x < 274 else r.randint(8, 19), night)
    d.rectangle((0, 156, 400, 161), 0)
    # An angular plinth opens into the pedestrian bridge.
    d.polygon([(132, 161), (166, 147), (196, 143), (232, 144), (268, 161)], 244, 0)
    d.polygon([(207, 161), (236, 147), (267, 161)], 98, 0)
    d.polygon([(151, 161), (176, 152), (227, 152), (205, 161)], 0)
    for x in range(166, 218, 5):
        d.line((x, 154, x, 159), 196)
    _patel(d, night)
    for x in range(250, 409, 31):
        y = 158+(x-250)//10
        f.line((x, y, x-3, y+12), 0, 5)
        f.line((x-2, y, x-5, y+10), 255)
    f.line((237, 157, 401, 174), 0, 5)
    f.line((237, 156, 401, 173), 255)
    for x in range(240, 401, 4):
        y = 156+(x-237)//10
        f.line((x, y-3, x, y-1), 255 if night else 0)
    for x in range(-5, 410, 8):
        b = 163+round(68*sin(pi*x/400))
        _tree(f, r, x, b, 16, night)
        f.rectangle((x-5, b+6, x+6, 240), 0)


def _haveli(d, r, side, a, b, night):
    # Project courses, shutters and oriel balconies into a single-point street.
    # u is distance along a bay; v is height relative to the eye line.
    def point(u, v):
        depth = a+(b-a)*u
        return round(200+side*depth), round(145+depth*v)

    def panel(u, v, end, base, fill):
        d.polygon([point(u, v), point(end, v), point(end, base), point(u, base)], fill, 0)

    wood = 113 if night else 188
    plaster = (86 if side > 0 else 140) if night else (228 if side > 0 else 164)
    top = -1.19 if b < 100 else -.92
    panel(0, top, 1, .39, plaster)
    panel(.05, -.13, .95, .28, 0)
    for i in range(13):
        u = .12+i*.062
        d.line([point(u, -.12), point(u, .25)], wood if i%3 else 255, 2)
    for v in (.26, .31, .36):
        panel(0, v, 1, v+.035, wood)
    for i in range(3):
        u = i*.31+.04
        panel(u, top+.07, u+.28, -.34, 0)
        panel(u+.04, top+.11, u+.24, -.48, 255 if night and r.randrange(4) else wood)
        for k in range(1, 4):
            d.line([point(u+.05*k, top+.10), point(u+.05*k, -.47)], 0)
        for v in (top+.18, -.58):
            d.line([point(u, v), point(u+.26, v)], 0, 2)
        for edge in (u, u+.27):
            d.line([point(edge, top), point(edge, -.29)], 0, 3)
            d.line([point(edge, top+.03), point(edge, -.33)], 255)
        panel(u, -.47, u+.29, -.34, wood)
        for k in range(5):
            x, y = point(u+.04+k*.05, -.4)
            d.polygon([(x, y-3), (x+2, y), (x, y+3), (x-2, y)], 0)
    for u in (0, .33, .68, .98):
        x, y = point(u, -.25)
        z, base = point(u, .25)
        w = (base-y)//11
        d.polygon([(x-w*2, y), (x+w*2, y), (x, y+2*w)], wood, 0)
        d.rectangle((x-w//2, y+w, z+w//2, base), wood, 0)
        d.line((x, y+w, x, base), 255)
        for h in (y+w, y+2*w, base-w):
            _coping(d, x-w, z+w, h, 2)
    for v in (top, -.31):
        panel(-.13, v, 1, v+.06, 0)
        d.line([point(-.12, v+.015), point(1, v+.015)], 255, 2)
        for k in range(15):
            x, y = point(k*.068, v+.052)
            d.line((x, y, x+3*side, y+5), wood, 2)


def _oldcity(d, f, r, night):
    d.rectangle((0, 148, 400, 240), 65 if night else 191)
    for x in range(-400, 810, 64):
        d.line((200, 146, x, 240), 108 if night else 143)
    for i in range(1, 12):
        y = 147+i*i
        d.line((0, y, 400, y), 128)
        for _ in range(19):
            a = r.randrange(400)
            d.line((a, y, a+r.randint(3, 22), y), 255 if night else 0)
    d.rectangle((141, 110, 258, 151), 96 if night else 162, 0)
    _arch(d, 209, 117, 14, 151, 0)
    for x in range(154, 258, 9):
        d.rectangle((x-2, 101, x+2, 110), 0)
        d.line((x, 102, x, 109), 255)
    _coping(d, 144, 260, 99)
    _coping(d, 144, 260, 111)
    for side in (-1, 1):
        # Continue the middle storey behind the near facade even at full tilt.
        for a, b in ((30, 52), (52, 83), (83, 111)):
            _haveli(d, r, side, a, b, night)
        _haveli(f, r, side, 83, 132, night)
        _haveli(f, r, side, 132, 232, night)
    # Ornamental chabutra (bird feeding tower) on a turned post.
    x = 180
    for i in range(3):
        _coping(f, x-12-i*5, x+12+i*5, 165+i*4, 4)
    f.rectangle((x-5, 114, x+5, 164), 0)
    for a in (x-3, x+1):
        f.line((a, 116, a, 164), 255)
    for y, w in ((159, 9), (154, 7), (126, 7), (120, 11), (113, 17)):
        _coping(f, x-w, x+w, y)
    for a in (-22, -13, -4, 4, 13, 22):
        f.line([(x+a, 83), (x+a, 111), (x, 130)], 0, 5)
        f.line([(x+a-1, 84), (x+a-1, 111), (x-1, 130)], 255)
        f.polygon([(x+a-6, 88), (x+a+6, 88), (x+a, 96)], 0)
    f.rectangle((x-25, 103, x+25, 112), 0)
    for a in range(x-22, x+24, 5):
        f.line((a-1, 106, a+1, 109), 255, 2)
    _coping(f, x-27, x+27, 111)
    f.polygon([(148, 84), (160, 81), (174, 70), (180, 60), (186, 70),
               (200, 81), (212, 84), (206, 89), (154, 89)], 0)
    for a in range(156, 208, 8):
        f.line((180+(a-180)//4, 72, a, 84), 190)
    f.line((150, 85, 209, 85), 255)
    f.line((180, 52, 180, 70), 255 if night else 0, 2)
    f.ellipse((177, 58, 183, 64), 255, 0)
    # A bicycle leaning against the sunlit otla.
    for a in (269, 306):
        f.ellipse((a-13, 170, a+13, 196), None, 0, 3)
        f.ellipse((a-12, 171, a+12, 195), None, 255)
        for j in range(8):
            f.line((a, 183, a+10*cos(j*pi/4), 183+10*sin(j*pi/4)), 78)
    frame = [(269, 183), (280, 164), (300, 164), (289, 183), (269, 183),
             (280, 164), (289, 183), (306, 183), (300, 157), (308, 156)]
    f.line(frame, 255, 4)
    f.line(frame, 0, 2)
    f.line((274, 162, 285, 162), 0, 3)


def _minaret(d, x, top, base, w, night):
    d.polygon([(x-w-2, base), (x-w+1, top), (x+w-1, top), (x+w+2, base)],
              155 if night else 255, 0)
    d.polygon([(x+w-1, top), (x+w+2, base), (x+1, base), (x+1, top)], 77 if night else 137)
    d.line((x-w+2, top, x-w, base), 255)
    for k in range(3):
        y = top+(base-top)*k//3
        _coping(d, x-w-k-1, x+w+k+1, y, 3)
        d.line((x-w, y+5, x+w, y+5), 0)
        d.line((x, y+7, x, y+10), 0, 2)
    _chhatri(d, x, top-w-2, w, night)
    _coping(d, x-w-4, x+w+4, base-3)


def _taj(d, f, r, night):
    marble = 161 if night else 255
    d.rectangle((0, 141, 400, 155), 0)
    for x in range(0, 407, 8):
        _tree(d, r, x, 141, r.randint(4, 12), night)
    for a in (109, 291):
        _minaret(d, a, 94, 141, 4, night)
    d.rectangle((167, 78, 233, 102), marble, 0)
    for x in range(169, 233, 5):
        d.line((x, 79, x, 89), 98 if x > 211 else 153)
    _dome(d, 200, 77, 37, night)
    for x in (145, 255):
        _chhatri(d, x, 78, 11, night)
    d.rectangle((121, 92, 279, 144), marble, 0)
    for x in (131, 153, 247, 269):
        for y in (96, 119):
            d.rectangle((x-10, y, x+10, y+23), marble if 135 < x < 265 else 146, 0)
            _arch(d, x, y+2, 7, y+21, 0)
            _arch(d, x-1, y+4, 5, y+20, 91 if not night else 128)
            _arch(d, x-1, y+10, 3, y+21, 0)
            d.line((x-5, y+14, x+4, y+14), marble)
    _coping(d, 118, 282, 91)
    d.rectangle((164, 86, 236, 144), marble, 0)
    d.rectangle((169, 89, 231, 143), None, 0, 2)
    _arch(d, 200, 93, 26, 143, 0)
    _arch(d, 200, 96, 23, 143, 104 if night else 147)
    _arch(d, 200, 100, 20, 143, 0)
    _arch(d, 200, 106, 14, 143, 159 if night else 110)
    for y in (116, 131):
        for a in (191, 209):
            _arch(d, a, y, 3, y+10, 0)
        _arch(d, 200, y-3, 5, y+11, 255 if night else 0)
    d.line((184, 128, 216, 128), 255)
    for a in (122, 164, 236, 278):
        d.line((a, 75, a, 144), 0, 3)
        d.line((a, 78, a, 143), 255)
        d.ellipse((a-2, 79, a+2, 83), 255, 0)
    for a in (178, 222):
        d.ellipse((a-4, 95, a+4, 103), 0)
        d.ellipse((a-2, 97, a+2, 101), 255)
    for x in (69, 331):
        _minaret(d, x, 75, 149, 6, night)
    _coping(d, 79, 321, 143)
    d.rectangle((53, 146, 347, 153), marble, 0)
    for a in range(55, 347, 4):
        d.line((a, 148, a+1, 151), 0)
    d.rectangle((0, 154, 400, 240), 28 if night else 104)
    for _ in range(550):
        a, b = r.randrange(400), r.randrange(154, 240)
        d.line((a, b, a+r.randrange(1, 6), b), r.choice((0, 131, 202)))
    # Garden paths and the long tank share one vanishing point.
    for w, shade in ((164, marble), (133, 0), (124, marble), (103, 0), (93, 181)):
        d.polygon([(200-w//5, 158), (200+w//5, 158), (200+w, 240), (200-w, 240)], shade)
    for side in (-1, 1):
        for i, (off, y, h) in enumerate(((42, 157, 14), (49, 161, 19), (60, 167, 26),
                                         (79, 177, 39), (108, 192, 54), (155, 217, 88))):
            x = 200+side*off
            w = 2+h//9
            layer = d if i < 3 else f
            layer.line((x, y-h//3, x, y), 0, w//2)
            layer.ellipse((x-w, y-h, x+w, y-h//8), 0)
            for _ in range(h):
                a, b = r.randint(-w, w), r.randint(-h+3, -h//7)
                layer.line((x+a, y+b, x+a+1, y+b+1), 210 if a < -w//2 else 0)
            layer.line((x-w-2, y, x+w+3, y), marble, 2)
            _tree(f, r, x+side*h//2, y+5, 3+i*2, night)


def _udaipur(d, f, r, night):
    _hills(d, r, night, 90)
    for a in range(0, 400, 5):
        y = r.randint(121, 135)
        d.rectangle((a, y, a+5, 145), 35 if night else 139, 0)
        if night:
            d.point((a+1, y+4), 255)
    marble = 170 if night else 255
    # Staggered garden terraces and palms, a long arcade at the waterline.
    for a, y, w in ((127, 94, 44), (177, 86, 55), (228, 93, 27), (260, 101, 38)):
        d.rectangle((a, y, a+w, 136), marble, 0)
        for u in range(a+4, a+w-1, 7):
            _arch(d, u, y+4, 2, y+13, 0)
        _coping(d, a-2, a+w+2, y)
    for a in (141, 191, 218, 280):
        _chhatri(d, a, 77 if a in (191, 218) else 85, 7, night)
    for x in range(79, 327, 8):
        _tree(d, r, x, 116, r.randrange(7, 15), night)
    for x, h in ((96, 40), (150, 49), (171, 40), (235, 51), (253, 37), (316, 46)):
        _palm(d, x, 117, h, night)
    for a, b, y, step in ((46, 352, 116, 11), (65, 117, 101, 10), (264, 329, 93, 9),
                          (119, 234, 108, 12), (174, 215, 94, 13)):
        d.rectangle((a, y, b, 143), marble, 0)
        for v in range(y+5, 134, 16):
            for x in range(a+step//2+1, b-step//2+1, step):
                _arch(d, x, v, step//2-1, v+12, 0)
                if night and r.randrange(4):
                    _arch(d, x, v+3, step//2-2, v+11, 255)
                d.line((x-step//2, v+13, x+step//2, v+13), 0)
        for x in range(a, b, 4):
            d.line((x, y-4, x, y), marble, 2)
        _coping(d, a-2, b+2, y)
    for a, y, w in ((54, 100, 9), (119, 93, 10), (266, 76, 11), (342, 97, 10)):
        d.rectangle((a-w, y, a+w, 143), marble, 0)
        _chhatri(d, a, y, w, night)
        for v in range(y+w+7, 137, 14):
            _arch(d, a, v, w-4, min(v+10, 142), 0)
            d.line((a, v+2, a, v+9), 255, 2)
            _coping(d, a-w-1, a+w+1, v+10)
    _coping(d, 38, 361, 141, 5)
    for k in range(4):
        d.line((164-k*3, 139+2*k, 219+k*3, 139+2*k), marble)
    # Deep foreground: carved lakeside parapet and a spray of bougainvillea.
    for a in range(-10, 425, 26):
        y = 183+round(43*sin(pi*a/400))
        f.rectangle((a, y, a+26, 240), 0)
        _arch(f, a+13, y+6, 9, 240, _CLEAR)
        _coping(f, a-3, a+28, y)
    for x, y in ((3, 174), (19, 188), (386, 183), (368, 195), (348, 205)):
        _tree(f, r, x, y, 21, night)
        for _ in range(25):
            a, b = r.randint(x-17, x+18), r.randint(y-16, y+3)
            f.ellipse((a-2, b-2, a+2, b+2), 255, 0)


def _kutch(d, f, r, night):
    # A sliver of Kala Dungar beyond the salt pan. Avoid a second sky or sun.
    ridge = [(0, 103), (56, 111), (81, 109), (149, 115), (292, 115), (360, 106), (400, 103)]
    d.polygon(ridge+[(400, 125), (0, 125)], 61 if night else 167)
    d.rectangle((0, 119, 400, 240), 159 if night else 245)
    # Bhunga huts: round plaster walls under layered conical thatch.
    for x, y, w in ((341, 125, 13), (371, 128, 19), (28, 131, 22), (71, 126, 14)):
        d.rectangle((x-w, y-w, x+w, y), 232, 0)
        d.rectangle((x-w, y-w, x-w//2, y), 82)
        d.rectangle((x-3, y-w+5, x+4, y), 0)
        for a in range(x-w+2, x+w, 5):
            d.line((a-2, y-5, a, y-2, a+2, y-5), 0)
        d.polygon([(x-w-4, y-w), (x, y-2*w), (x+w+4, y-w)], 0)
        for i in range(-w, w, 3):
            d.line((x+i//2, y-w-w//2+abs(i)//3, x+i, y-w), 133)
        d.line((x, y-2*w-4, x, y-2*w), 255 if night else 0)
    for _ in range(180):
        x = r.randrange(400)
        y = r.randrange(125, 173)
        d.line((x, y, x+r.randrange(1, 16), y), r.choice((94, 165, 218)))
    # Irregular shared vertices form interlocking polygonal salt crystals,
    # growing larger and wider toward camera.
    rows = []
    for j in range(9):
        y, w = 149+round(1.65*j*j), 10+j*5
        rows.append([(x+r.randrange(-w//4, w//4), y+r.randint(-j, j))
                     for x in range(-3*w+(j%2)*w, 540, 2*w)])
    for row, other in zip(rows, rows[1:]):
        for a, b in zip(row, row[1:]):
            x, y = a
            u, v = min(other, key=lambda p: abs(p[0]-x))
            for end in (b, (u, v)):
                mid = ((x+end[0])//2+r.randint(-3, 3), (y+end[1])//2+r.randint(-2, 2))
                pts = [a, mid, end]
                layer = f if y >= 182 else d
                layer.line([(p, q-1) for p, q in pts], 255, 2)
                layer.line(pts, 37 if y > 182 else 135)
                for _ in range(6):
                    layer.point((mid[0]+r.randint(-7, 7), mid[1]+r.randint(-3, 3)), 0)


def _reflect(plate, key, r, night):
    # Reflect masonry, not the caller's changing sky. Compress vertically to
    # bring the dome into the Taj's long narrow reflecting pool.
    pool = key == 'taj'
    y = 158 if pool else _WATER[key]
    top = 147 if pool else y
    height = 240-y
    source = plate.crop((0, 0 if pool else top-height, 400, top))
    sky = 61 if night else 189
    source = source.point([sky if v == _CLEAR else round(.72*v+.28*sky) for v in range(256)])
    mirror = source.transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((400, height))
    d = ImageDraw.Draw(plate)
    for i in range(height):
        w = 18+round(.91*i) if pool else 200
        spread = 1+i//(30 if pool else 11)
        shift = r.randint(-spread, spread)
        j = min(height-1, max(0, i+r.randint(-spread, spread)))
        strip = mirror.crop((200-w+shift, j, 200+w+shift, j+1))
        plate.paste(strip, (200-w, y+i))
        for _ in range(1+w//16):
            x = r.randint(200-w, 200+w)
            d.line((x, y+i, min(200+w, x+r.randint(1, spread+6)), y+i),
                   r.choice((sky, sky, 39 if night else 94, 175 if night else 255)))


def _layer(im):
    # Extend a narrow margin under the camera for parallax at either edge.
    padded = Image.new('L', (424, 240), _CLEAR)
    padded.paste(im, (12, 0))
    for src, dst in ((0, 0), (388, 412)):
        padded.paste(im.crop((src, 0, src+12, 240)).transpose(Image.Transpose.FLIP_LEFT_RIGHT), (dst, 0))
    return padded, padded.point([255, 0]+[255]*254)


@lru_cache(maxsize=6)
def _plates(key, night):
    r = Random(key)
    back, front = (Image.new('L', (400, 240), _CLEAR) for _ in range(2))
    painter = {'gateway': _gateway, 'unity': _unity, 'oldcity': _oldcity,
               'taj': _taj, 'udaipur': _udaipur, 'kutch': _kutch}[key]
    painter(ImageDraw.Draw(back), ImageDraw.Draw(front), r, night)
    if key in _WATER or key == 'taj':
        _reflect(back, key, r, night)
    return _layer(back), _layer(front)


def _ripples(d, key, t, night, kind, dx):
    pool = key == 'taj'
    y = 158 if pool else _WATER[key]
    storm = kind in ('rain', 'storm')
    for i in range(53 if pool else 116):
        row = 1+i*23%(239-y)
        half = 4+round(row*.91) if pool else 208
        u = t*(.83+i%4*.24)*(1.8 if storm else 1)+i*2.39
        x = dx+200+i*97%(2*half)-half+round(5*sin(u))
        w = 1+round((1+cos(u))*(2+i%5))
        d.line((x, y+row, x+w, y+row), 255 if i%3 == 1 or night and i%2 else 0)
    if storm:
        for i in range(12):
            a = (i*.37+t*1.46)%1
            b = y+6+i*17%(232-y)
            x = dx+200+(i*37%62-31 if pool else i*91%380-190)
            d.ellipse((x-6*a, b-2*a, x+6*a, b+2*a), outline=255 if a < .64 else 101)
    elif kind in _CLEAR_SKY and not pool:
        for i in range(2, 238-y, 2):
            x = 221+dx+round((5+.33*i)*sin(i*7.3+t*1.3))
            d.line((x, y+i, x+3+i//6, y+i), 255)
    if pool:
        for i, b in enumerate((165, 175, 191, 213, 236)):
            x = 200+dx
            w = 2+i*2
            h = 3+round(w*(1.15+.3*sin(i+t*2.3)))
            d.ellipse((x-w, b-1, x+w, b+1), 0, 255)
            d.line((x, b-1, x, b-h), 0, 3)
            d.line((x, b, x, b-h-1), 255)
            for j in range(6):
                a = (j*.34+t*1.8)%1
                d.point((x+(-1 if j%2 else 1)*a*w, b-h+round(h*a*a)), 255)


def _boat(d, key, t, dx):
    x = round((t*5.4+284)%542)-70+dx
    y = (181 if key == 'gateway' else 171)+round(1.4*sin(t*1.64))
    if key == 'gateway':
        # Double-deck harbour ferry with open railings.
        d.rectangle((x-25, y-19, x+18, y-6), 255, 0)
        for a in range(x-23, x+18, 5):
            d.rectangle((a, y-17, a+2, y-13), 0)
            d.rectangle((a, y-10, a+3, y-6), 0)
        d.line((x-26, y-20, x+20, y-20), 0, 2)
        d.line((x, y-20, x, y-27), 0)
        d.polygon([(x, y-27), (x-9, y-26+sin(t*3)), (x, y-24)], 0)
    elif key == 'udaipur':
        for u in (-21, -6, 8, 20):
            d.line((x+u, y-6, x+u, y-17), 0, 2)
        d.polygon([(x-27, y-15), (x-16, y-21), (x, y-22), (x+17, y-21), (x+27, y-15)], 0)
        d.line((x-22, y-16, x+21, y-16), 255)
        for u in (-14, 2, 14):
            d.ellipse((x+u-2, y-12, x+u+2, y-8), 0)
            d.line((x+u, y-8, x+u, y-5), 0, 4)
    else:
        d.rectangle((x-16, y-11, x+6, y-6), 255, 0)
        d.line((x-14, y-9, x+4, y-9), 0, 2)
    d.polygon([(x-31, y-7), (x+20, y-7), (x+34, y-10), (x+23, y), (x-24, y)], 0)
    d.line((x-27, y-5, x+26, y-5), 255)
    for i in range(9):
        a = x-47+8*i+round(4*sin(t*2+i))
        d.line((a, y+1+i%3, a+11, y+1+i%3), 255)


def _rickshaw(d, t, dx, night):
    # A three-wheeler comes through the pol gate, easing out to the right.
    u = (t+6)%28/17
    if u > 1:
        return
    scale = .35+u*u
    x = 209+dx+round(253*u**3)
    y = 151+round(74*u*u)
    a, b = round(16*scale), round(31*scale)
    for offset in (-a, 0, a):
        w = max(1, a//5)
        d.rectangle((x+offset-w, y-b//4, x+offset+w, y), 0)
    d.rounded_rectangle((x-a, y-b, x+a, y-b//8), a//2, 255, 0)
    d.rounded_rectangle((x-a+1, y-b+2, x+a-1, y-b//2), a//4, 0)
    d.line((x-a//2, y-b+2, x-a//2, y-b//2), 255)
    d.line((x-a, y-b//2, x+a, y-b//2), 0)
    d.rectangle((x-a//3, y-b//3, x+a//3, y-1), 0)
    w = max(1, a//6)
    h = y-b//3
    for lamp in (x-a//2, x+a//2):
        d.ellipse((lamp-w, h-w, lamp+w, h+w), 255 if night else 0, 0)


def _festival(d, t, night, kind, dx):
    # A toran across the lane, individual pennants tugging at their string.
    gust = 2 if kind in ('rain', 'storm') else 1
    pts = [(x+dx, 39+round(22*sin((x-88)*pi/224))) for x in range(88, 314, 8)]
    d.line(pts, 255 if night else 0)
    for i, (x, y) in enumerate(pts[1:-1:2]):
        tip = round(3*gust*sin(t*2*gust-i*.74))
        d.polygon([(x-5, y), (x+5, y), (x+tip, y+11-abs(tip))], 255 if i%2 or night else 0, 0)
    if night or gust > 1:
        for i in range(38):
            y = 161+i*17%62
            x = dx+210+round((y-145)*.76*sin(i*34.8)+5*sin(i+2*t))
            d.line((x, y, x+i%12, y), 255 if night else 0)
    if kind not in _CLEAR_SKY:
        return
    for i, a in enumerate((208, 251)):
        x = a+dx+round(6*sin(t*.62+i*2))
        y = 19+16*i+round(4*cos(t*1.4+i))
        d.polygon([(x-9, y), (x, y-10), (x+9, y), (x, y+10)], 255, 0)
        d.polygon([(x-8, y), (x, y-9), (x, y+9)], 0)
        d.line([(x+round(k*.6*sin(k*.42-t*2)), y+10+k) for k in range(16)], 255 if night else 0)


def _camel(d, x, y, scale, t, night):
    # Profile of a saddled dromedary. The leading and trailing hooves lift
    # separately; body and head bob at twice the walking cadence.
    bounce = round(1.3*sin(2*t))

    def p(a, b):
        return x+round(a*scale), y+round(b*scale)+bounce

    for i, a in enumerate((-20, -15, 13, 17)):
        phase = t+i*pi+i//2*1.7
        step = round(10*cos(phase))
        foot = (x+round(scale*(a+step)), y-round(scale*7*max(0, sin(phase))))
        d.line([p(a, -34), p(a+step*.47, -18), foot], 0, max(2, round(scale*4)))
        d.line((foot[0]-1, foot[1], foot[0]+4, foot[1]), 0, 2)
    body = [(-24, -38), (-22, -46), (-14, -50), (-7, -60), (0, -62), (7, -58),
            (13, -50), (22, -46), (28, -45), (31, -49), (35, -65), (39, -71),
            (39, -76), (43, -72), (49, -71), (56, -67), (56, -63), (46, -63),
            (43, -59), (39, -44), (33, -36), (24, -34), (20, -35), (17, -23),
            (12, -27), (10, -32), (1, -29), (-13, -30), (-18, -23), (-23, -28)]
    shape = [p(*v) for v in body]
    if night:
        d.line(shape, 255, 3)
    d.polygon(shape, 0)
    d.line([p(-21, -44), p(-29, -32), p(-30+4*sin(t), -22)], 0, 2)
    d.line([p(42, -68), p(46, -64), p(49, -69)], 255)
    d.point(p(45, -69), 255)
    d.polygon([p(-17, -48), p(0, -59), p(16, -46), p(12, -34), p(-15, -35)], 255)
    for i in range(-12, 14, 6):
        d.polygon([p(i-3, -42), p(i, -46), p(i+3, -42), p(i, -38)], 0)
    d.line([p(-16, -37), p(12, -36)], 0)
    d.ellipse([p(-8, -79), p(1, -70)], 0)
    d.line([p(-8, -75), p(1, -75)], 255)
    d.polygon([p(-5, -71), p(0, -71), p(3, -60), p(11, -53), p(7, -43),
               p(3, -55), p(-10, -56)], 0)
    d.line([p(0, -68), p(10, -60), p(17, -62), p(31, -58), p(48, -64)], 0, 1)


def _salt(d, t, night, kind, traffic, dx):
    for i in range(81):
        x = (i*113+29)%400
        y = 122+(i*37)%91
        if kind in _CLEAR_SKY:
            h = round(2*sin(t*1.86+i*2.5))
            if h > 0:
                d.line((x-h, y, x+h, y), 255)
                d.line((x, y-h, x, y+h), 255)
                d.point((x-1, y+1), 0)
        else:
            x = round((x+t*(9+i%5))%420)-10
            d.line((x, y, x+8, y), 216 if night else 120)
    if traffic:
        # Two parties at different depths; one stays visible as the other leaves.
        herd = ((-121, 141, .27), (-164, 143, .34), (102, 149, .45), (37, 156, .65), (-53, 168, 1))
        for i, (offset, base, scale) in enumerate(herd):
            x = dx+round((t*3.7+offset+332)%550)-96
            if x < -60 or x > 464:
                continue
            w = round(21*scale)
            d.polygon([(x-w, base), (x+w, base), (x-w//2, base+4), (x-3*w, base+3)], 101)
            _camel(d, x, base, scale, t*1.78+i, night)


def draw(im, key, t, night, kind, options, tilt=0):
    """Paint onto the supplied L sky. t is in seconds, tilt is horizontal pixels."""
    key = key.strip().casefold()
    (back, mask), (front, near_mask) = _plates(key, bool(night))
    # The outer camera moves everything by tilt. Let the horizon lag slightly
    # behind that motion while objects close to the lens move a little faster.
    tilt = min(28, max(-28, tilt))
    far, near = round(-.38*tilt), round(.42*tilt)
    d = ImageDraw.Draw(im)
    if getattr(options, 'wildlife', True) and not night and kind in _CLEAR_SKY:
        for i in range(4):
            x = round((t*7+82+i*13)%481)-22
            y = round(43+5*i+3*sin(t*.8+i))
            w = round(3*sin(t*4+i))
            d.line([(x-5, y+w), (x-2, y-1), (x, y+1), (x+2, y-1), (x+5, y+w)], 0)
    im.paste(back, (far-12, 0), mask)
    traffic = getattr(options, 'traffic', True)
    if key in _WATER or key == 'taj':
        _ripples(d, key, t, night, kind, far)
        if traffic and key in _WATER:
            _boat(d, key, t, near)
    elif key == 'oldcity':
        _festival(d, t, night, kind, far)
        if traffic:
            _rickshaw(d, t, far, night)
    else:
        _salt(d, t, night, kind, traffic, far)
    im.paste(front, (near-12, 0), near_mask)


