"""Seven small Bay Area woodcut-style landscapes, drawn in paper and ink.

The artwork is native-size: every mark is a black pixel or a white pixel.
No fonts, assets, resampling, or external resources are used.
"""

from math import ceil
from random import Random

from PIL import Image, ImageDraw


SCENES: tuple[tuple[str, str], ...] = (
    ("Golden Gate Bridge", "Marin Headlands"),
    ("Painted Ladies", "Alamo Square"),
    ("Sutro Tower", "Twin Peaks"),
    ("Pacifica", "Mori Point"),
    ("Point Reyes Lighthouse", "Point Reyes Headlands"),
    ("Muir Woods", "Redwood Creek"),
    ("Bay Bridge", "San Francisco Waterfront"),
)

_W, _H = 376, 131
_INK, _PAPER = 0, 255


def _curve(points):
    """Interpolate a few hand-placed knots, including the two endpoints."""
    if len(points) < 3:
        return points
    padded = [points[0], *points, points[-1]]
    smooth = []
    for i in range(len(points) - 1):
        p, a, b, q = padded[i:i+4]
        steps = max(3, ceil(max(abs(b[0]-a[0]), abs(b[1]-a[1])) / 3))
        for j in range(steps):
            t = j / steps
            smooth.append(tuple(
                a[k] + .5*t*((b[k]-p[k]) + t*(2*p[k]-5*a[k]+4*b[k]-q[k]
                    + t*(-p[k]+3*a[k]-3*b[k]+q[k])))
                for k in (0, 1)
            ))
    return [*smooth, points[-1]]


class _Print:
    def __init__(self, seed):
        self.image = Image.new("L", (_W, _H), _PAPER)
        self.pen = ImageDraw.Draw(self.image)
        self.rng = Random(seed)

    @staticmethod
    def _points(points):
        return [(round(x), round(y)) for x, y in points]

    def line(self, points, width=1, ink=_INK):
        self.pen.line(self._points(points), fill=ink, width=width)

    def curve(self, points, width=1, ink=_INK):
        self.line(_curve(points), width, ink)

    def shape(self, points, ink=_INK, outline=None):
        self.pen.polygon(self._points(points), fill=ink, outline=outline)

    def box(self, x0, y0, x1, y1, ink=_INK, outline=None):
        self.pen.rectangle((round(x0), round(y0), round(x1), round(y1)),
                           fill=ink, outline=outline)

    def dot(self, x, y, ink=_INK):
        self.pen.point((round(x), round(y)), fill=ink)

    def circle(self, x, y, r, ink=_PAPER, outline=_INK):
        self.pen.ellipse((x-r, y-r, x+r, y+r), fill=ink, outline=outline)

    def clipped(self, boundary, paint):
        """Cut texture strokes cleanly at a landform or foliage edge."""
        mask = Image.new("1", self.image.size)
        ImageDraw.Draw(mask).polygon(self._points(boundary), fill=1)
        original = self.pen
        layer = self.image.copy()
        self.pen = ImageDraw.Draw(layer)
        try:
            paint()
        finally:
            self.pen = original
        self.image.paste(layer, mask=mask)

    def reeds(self, x, y, scale=1, ink=_INK, lean=1):
        for dx, dy, tip in [(-4, -5, -2), (-2, -8, -1), (2, -10, 3),
                            (4, -6, 3), (6, -4, 3)]:
            self.line([(x, y), (x+dx*scale*lean, y+dy*scale*.65),
                       (x+(dx+tip)*scale*lean, y+dy*scale)], ink=ink)

    def gull(self, x, y, span, flip=1):
        self.curve([(x-span, y), (x-span*.57, y-2), (x, y+1),
                    (x+span*.41, y-3*flip), (x+span, y-1*flip)])

    def water(self, profiles, ink=_INK):
        """A set of intentionally unaligned rows of broken water marks."""
        for y, left, right, n, low, high in profiles:
            for j in range(n):
                center = left + (right-left)*(j+.5)/n
                x = round(center + self.rng.uniform(-.32,.32)*(right-left)/n)
                length = self.rng.randint(low, high)
                yy = y + self.rng.randrange(-2, 3)
                self.line([(x-length//2, yy), (x+length//2, yy)], ink=ink)


def _suspender(c, left, right, deck, spacing, width=1):
    """A parabola through the two saddles, with hanger wires to the deck."""
    x0, y0 = left[:2]
    x1, y1 = right[:2]
    sag = left[2]

    def cable(x):
        t = (x-x0)/(x1-x0)
        return (1-t)*y0 + t*y1 + 4*sag*t*(1-t)

    c.line([(x, cable(x)) for x in range(x0, x1+1)], width)
    for x in range(x0+spacing, x1, spacing):
        if cable(x)+1 < deck(x):
            c.line([(x, cable(x)+1), (x, deck(x))])


def _golden_gate(c):
    # Sloping deck, with the farther tower (and its piers) at reduced scale.
    far = _curve([(0, 71), (22, 69), (45, 71), (61, 68), (78, 71),
                  (102, 73), (126, 77), (147, 79), (175, 86), (212, 87)])
    c.shape([*far, (0, 88)], _PAPER, _INK)
    c.curve([(0, 77), (33, 73), (67, 75), (101, 80), (151, 84)])
    for x, y, n in [(7, 82, 9), (18, 80, 12), (32, 78, 12), (57, 81, 9),
                    (70, 79, 14), (88, 82, 8), (111, 84, 15)]:
        c.line([(x, y), (x+n, y)])
    city = [(284, 82), (295, 80), (306, 81), (315, 79), (323, 80),
            (333, 77), (342, 79), (353, 78), (375, 75)]
    c.line(city)
    for x, y, h in [(294, 80, 3), (303, 81, 5), (310, 80, 2), (320, 79, 5),
                    (330, 78, 4), (341, 79, 7), (345, 79, 3), (355, 78, 5),
                    (362, 77, 3), (373, 76, 4)]:
        c.box(x, y-h, x+2, y)
    c.water([(91, 27, 356, 12, 3, 11), (97, 20, 363, 13, 5, 15),
             (105, 57, 367, 14, 3, 19), (113, 109, 374, 11, 8, 23),
             (122, 137, 370, 9, 3, 22), (128, 174, 361, 5, 7, 19)])

    def deck(x):
        return 68 + (x-101)*.037

    _suspender(c, (8, 66, 12), (111, 17), deck, 7, 2)
    _suspender(c, (111, 17, 40), (252, 35), deck, 8, 2)
    _suspender(c, (252, 35, 8), (348, 75), deck, 7, 2)
    c.shape([(7, 67), (348, 76), (351, 81), (7, 76)])
    c.line([(48, 72), (338, 79)], ink=_PAPER)
    for x in range(59, 344, 8):
        y = round(72 + (x-48)*.024)
        c.line([(x, y-1), (x+3, y+2)])

    for left, right, top, foot, heavy in [(246, 258, 34, 96, 3), (103, 120, 15, 103, 4)]:
        for x in (left, right):
            c.shape([(x-heavy+1, top+1), (x+2, top-1), (x+3, foot-2),
                     (x-heavy, foot-2)])
            c.line([(x+1, top+3), (x+1, foot-4)], ink=_PAPER)
        for dy in ((7, 19, 32, 44) if heavy == 4 else (6, 15, 25, 37)):
            c.line([(left, top+dy), (right, top+dy)], 2)
            if heavy == 4:
                c.line([(left+1, top+dy+2), (right-2, top+dy+2)])
        c.box(left-heavy-2, foot-4, right+5, foot)
        c.line([(left-3, foot-2), (right+2, foot-2)], ink=_PAPER)
        c.line([(left-7, foot+2), (right-3, foot+2)])

    c.gull(306, 25, 7)
    c.gull(329, 33, 4)
    c.curve([(8, 34), (21, 34), (32, 31), (44, 32), (56, 30)])
    c.line([(14, 37), (42, 37)])
    cliff = [(0, 80), (12, 83), (24, 90), (37, 88), (53, 94), (63, 95),
             (74, 101), (86, 101), (98, 108), (105, 109), (116, 118),
             (129, 119), (149, 130), (0, 130)]
    c.shape(cliff)
    for streak in [[(0, 88), (21, 96), (31, 95), (49, 100), (64, 101), (75, 106)],
                   [(4, 99), (22, 102), (35, 108), (53, 106), (67, 110)],
                   [(42, 114), (61, 112), (77, 116), (93, 113), (104, 119)],
                   [(0, 119), (20, 116), (30, 119), (44, 120)],
                   [(76, 125), (88, 122), (106, 126), (123, 125)]]:
        c.line(streak, ink=_PAPER)
    for x, y, s in [(8, 83, 1), (29, 92,.6), (43, 93,.8), (66, 98,.6), (91, 106,.5)]:
        c.reeds(x, y, s, lean=-1)
    for x, y in [(12,105), (61,118), (17,126), (30,113), (35,126), (71,125), (104,128)]:
        c.reeds(x, y, .52, _PAPER)


def _victorian(c, x, y, w, variant):
    """Street elevation; y is the sidewalk, widths include the cornices."""
    ridge = y - (65 + (variant % 3)*2)
    eave = ridge + 17
    end = x+w
    mid = x+w//2-1
    wall = [(x+2, y), (x+2, eave), (mid, ridge+2), (end-2, eave), (end-2, y)]
    c.shape(wall, _PAPER, _INK)
    # Patterned siding, in short interruptions beside the bay windows.
    for yy in range(eave+3, y-2, 4):
        c.line([(x+4, yy), (x+8, yy)])
        c.line([(end-6, yy), (end-3, yy)])
    c.box(end-9, ridge+4, end-6, eave+1)
    c.line([(end-10, ridge+4), (end-5, ridge+4)])
    c.line([(x, eave), (mid, ridge), (end, eave)], 3)
    c.line([(x+5, eave), (mid, ridge+5), (end-5, eave)])
    c.line([(x+1, eave+2), (end-1, eave+2)], 2)
    if variant in (3, 6):
        c.shape([(mid-4, eave-2), (mid-4, ridge+11), (mid, ridge+8),
                 (mid+4, ridge+11), (mid+4, eave-2)])
        c.box(mid-2, ridge+12, mid+2, eave-3, _PAPER)
        c.line([(mid, ridge+11), (mid, eave-2)])
    elif variant & 1:
        c.box(mid-2, ridge+9, mid+2, eave-1)
        c.line([(mid, ridge+10), (mid, eave-1)], ink=_PAPER)
    else:
        c.circle(mid, ridge+12, 2, _INK)
        c.dot(mid, ridge+12, _PAPER)
    bx = x+7 if variant != 2 else x+11
    bw = 15 if w < 31 else 17
    c.shape([(bx-2, eave+7), (bx+2, eave+4), (bx+bw-2, eave+4),
             (bx+bw+2, eave+7), (bx+bw+2, y-13), (bx-2, y-13)], _PAPER, _INK)
    for yy in [eave+8, eave+22]:
        c.line([(bx-2, yy), (bx+bw+2, yy)])
        for left, right in [(bx, bx+2), (bx+5, bx+bw-5), (bx+bw-2, bx+bw)]:
            c.box(left, yy+2, right, yy+9)
            c.line([(left, yy+5), (right, yy+5)], ink=_PAPER)
            if right-left > 4:
                c.line([((right+left)//2, yy+2), ((right+left)//2, yy+9)], ink=_PAPER)
        c.line([(bx-2, yy+11), (bx+bw+2, yy+11)], 2)
    dx = end-11 if variant != 2 else x+5
    c.box(dx, y-12, dx+5, y-2)
    c.box(dx+1, y-10, dx+4, y-7, _PAPER)
    for j in range(3):
        c.line([(dx-1-j, y-3+j*2), (dx+6+j, y-3+j*2)])
    c.box(x+5, y-7, x+10, y-4)
    c.line([(x+4, y-2), (end-3, y-2)])


def _painted_ladies(c):
    # Urban backdrop, with Salesforce Tower and the Transamerica Pyramid.
    c.curve([(0, 67), (21, 61), (48, 62), (76, 58), (101, 60), (128, 57),
             (154, 59), (169, 54), (188, 58), (218, 60), (256, 59), (300, 60), (375, 59)])
    blocks = [(204, 9, 40), (215, 8, 47), (226, 11, 36), (239, 10, 45),
              (252, 12, 40), (264, 8, 49), (278, 10, 42), (290, 10, 32),
              (307, 8, 46), (317, 11, 37), (331, 7, 48), (350, 9, 44), (361, 14, 51)]
    for x, w, top in blocks:
        c.box(x, top, x+w, 66, _PAPER, _INK)
        for yy in range(top+4, 62, 4):
            for xx in range(x+2, x+w, 3):
                c.dot(xx, yy)
    c.shape([(298, 65), (298, 24), (300, 18), (304, 17), (308, 21), (309, 27),
             (309, 64)], _PAPER, _INK)
    for yy in range(24, 61, 3):
        c.line([(302, yy), (307, yy)])
    c.shape([(335, 64), (342, 24), (345, 15), (353, 64)], _PAPER, _INK)
    c.line([(345, 12), (345, 19)])
    c.line([(343, 33), (343, 63)], 2)
    c.line([(348, 32), (348, 58)])
    c.curve([(36, 25), (49, 24), (56, 21), (66, 22), (76, 19), (90, 21), (113, 21)])
    c.line([(43, 29), (65, 29)])
    c.line([(70, 27), (91, 27)])
    c.gull(195, 23, 5)

    # The fronts graduate upward with the sidewalk. Leave a paper gap
    # between roof silhouettes so the pitch of each one stays readable.
    slope = _curve([(0, 115), (45, 113), (108, 111), (168, 105), (222, 100),
                    (284, 95), (332, 92), (375, 91)])
    c.shape([*slope, (375, 130), (0, 130)], _PAPER)
    c.line(slope, 2)
    c.curve([(14, 120), (52, 118), (109, 116), (171, 110), (230, 105),
             (286, 100), (327, 97), (373, 96)])
    _victorian(c, 44, 113, 31, 0)
    _victorian(c, 77, 111, 31, 1)
    _victorian(c, 110, 108, 32, 2)
    _victorian(c, 144, 105, 32, 3)
    _victorian(c, 178, 102, 32, 4)
    _victorian(c, 212, 100, 34, 5)
    _victorian(c, 249, 97, 32, 6)

    tree = [(0, 88), (4, 84), (4, 78), (9, 75), (13, 78), (15, 72), (21, 69),
            (28, 73), (31, 79), (35, 78), (40, 85), (38, 92), (33, 93),
            (31, 99), (24, 100), (20, 97), (15, 101), (8, 97), (0, 98)]
    c.shape(tree)
    c.shape([(12, 114), (16, 105), (16, 91), (20, 92), (19, 105), (21, 114)])
    for a, b in [((5, 89),(11, 86)), ((15, 80),(21, 77)), ((24, 85),(30, 83)),
                 ((19, 94),(24, 91)), ((30, 91),(35, 89)), ((4, 94),(8, 93))]:
        c.line([a, b], ink=_PAPER)
    for x, y, r in [(283, 87, 6), (292, 85, 8), (301, 87, 7), (316, 87, 5),
                    (327, 85, 7), (340, 85, 7), (356, 84, 8), (368, 82, 10)]:
        c.circle(x, y, r, _INK)
        c.line([(x, y+r-4), (x, y+r+1)])
        c.line([(x-r+3, y), (x-1, y-2)], ink=_PAPER)
    lawn = _curve([(0, 124), (49, 125), (107, 122), (160, 122), (219, 115),
                   (271, 116), (312, 111), (349, 106), (375, 107)])
    c.shape([*lawn, (375, 130), (0, 130)])
    for x, y, s in [(12,126,.5), (37,126,.6), (122,123,.6), (154,123,.4),
                    (230,117,.6), (244,116,.7), (302,113,.6), (332,108,.8), (351,108,.6)]:
        c.reeds(x, y, s)
    for x, y, w in [(14, 128, 10), (49, 128, 17), (109, 126, 13), (129, 129, 10),
                    (179, 126, 23), (207, 124, 10), (247, 121, 26), (285, 125, 13),
                    (318, 117, 14), (346, 122, 16), (356, 114, 11)]:
        c.line([(x, y), (x+w//2, y-1), (x+w, y-1)], ink=_PAPER)


def _sutro(c):
    # Wind-sculpted hill saddles and the familiar triple broadcast mast.
    c.circle(274, 39, 17)
    c.line([(256, 48), (292, 48)], ink=_PAPER, width=2)
    c.line([(259, 53), (289, 53)], ink=_PAPER, width=2)
    for start, stop, y in [(235, 255, 47), (292, 305, 47), (229, 247, 52),
                           (297, 317, 52), (267, 285, 58)]:
        c.line([(start, y), (stop, y)])
    c.curve([(4, 35), (17, 35), (30, 31), (43, 31), (61, 28), (84, 31), (110, 31)])
    c.line([(18, 38), (74, 38)])
    c.line([(83, 36), (97, 36)])
    c.gull(323, 31, 6)
    c.gull(339, 35, 4)

    rear = _curve([(0, 86), (28, 80), (58, 77), (80, 67), (105, 66), (127, 70),
                   (154, 73), (177, 67), (204, 66), (227, 68), (246, 77),
                   (264, 79), (289, 74), (312, 67), (337, 71), (375, 81)])
    c.shape([*rear, (375, 130), (0, 130)], _PAPER)
    c.line(rear)
    for x, y, w in [(8, 86, 20), (34, 82, 12), (63, 77, 15), (85, 71, 20),
                    (105, 74, 10), (125, 76, 18), (241, 83, 15), (268, 82, 14),
                    (287, 78, 24), (314, 73, 15), (338, 77, 14), (359, 82, 13)]:
        c.curve([(x, y), (x+w*.6, y-2), (x+w, y-2)])

    # Two outer tripod legs bow into the waist; the third leg is visible
    # through the open cross bracing and extends up to the center aerial.
    left = [(159, 10), (163, 29), (174, 53), (165, 77)]
    center = [(188, 5), (187, 29), (188, 54), (191, 73)]
    right = [(216, 10), (212, 29), (201, 54), (212, 76)]
    c.line(left, 2)
    c.line(center, 2)
    c.line(right, 2)
    c.line([(154, 10), (163, 10)])
    c.line([(184, 5), (192, 5)])
    c.line([(212, 10), (221, 10)])
    for xl, xr, y in [(156, 218, 23), (161, 215, 29), (172, 204, 48), (172, 204, 54),
                      (170, 206, 62), (166, 210, 70)]:
        c.line([(xl, y), (xr, y)], 2)
    for xl, xm, xr, y, nx, mx, rx, ny in [(163, 187, 212, 30, 172, 188, 203, 48),
                                         (174, 188, 201, 54, 170, 189, 205, 62),
                                         (170, 189, 205, 62, 167, 190, 209, 70)]:
        for a,b in [(xl,mx), (xm,nx), (xm,rx), (xr,mx)]:
            c.line([(a, y), (b, ny)])
    for x, y in [(159, 14), (188, 10), (215, 15)]:
        c.box(x-2, y, x+1, y+7)
        c.line([(x, y+1), (x, y+5)], ink=_PAPER)
    c.box(181, 70, 195, 77, _PAPER, _INK)
    c.shape([(179, 70), (185, 66), (193, 66), (197, 70)])

    mid = _curve([(0, 93), (29, 93), (60, 89), (86, 87), (113, 90), (149, 89),
                  (177, 80), (196, 78), (223, 83), (251, 91), (279, 94),
                  (321, 92), (348, 88), (375, 90)])
    c.shape([*mid, (375, 130), (0, 130)], _PAPER)
    c.line(mid, 2)
    c.curve([(53, 96), (87, 92), (111, 95), (145, 95), (182, 86), (197, 85),
             (219, 89), (241, 96)])
    c.curve([(234, 95), (250, 100), (275, 102), (305, 99), (338, 94), (359, 94)])
    foreground = _curve([(0, 94), (22, 91), (54, 96), (74, 104), (101, 109),
                         (129, 111), (152, 124), (169, 128), (195, 128), (225, 121),
                         (254, 115), (294, 113), (319, 107), (341, 107), (375, 101)])
    c.shape([*foreground, (375, 130), (0, 130)])
    c.curve([(1, 101), (22, 96), (53, 102), (78, 111), (104, 114), (128, 119)], ink=_PAPER)
    c.curve([(244, 124), (267, 120), (296, 118), (319, 114), (341, 114), (374, 106)], ink=_PAPER)
    c.curve([(80, 120), (112, 123), (126, 127)], ink=_PAPER)
    for x, y, s in [(15, 95, .7), (36, 97,.6), (62, 103,.75), (113, 112,.6),
                    (253, 116,.7), (300, 114,.5), (330, 109,.62), (354, 107,.75), (368, 105, .6)]:
        c.reeds(x, y, s)
    for x, y in [(17,111), (40,114), (50,123), (92,126), (277,128), (322,123), (361,118)]:
        c.reeds(x, y, .66, _PAPER)


def _pacifica(c):
    # View out across the surf: headland profile, sweep of the beach, and
    # bright foam left between darker, slightly offset ranks of breakers.
    c.circle(66, 39, 15)
    c.line([(50, 45), (82, 45)], 2, _PAPER)
    c.line([(51, 50), (81, 50)], 2, _PAPER)
    c.line([(54, 48), (78, 48)])
    c.curve([(12, 23), (24, 23), (31, 20), (46, 21)])
    c.line([(16, 27), (38, 27)])
    c.gull(107, 33, 7)
    c.gull(124, 37, 5)
    c.line([(0, 62), (41, 62)])
    c.line([(51, 62), (104, 62)])
    c.line([(119, 62), (159, 62)])
    c.line([(176, 62), (199, 62)])
    c.water([(68, 8, 182, 9, 5, 15), (74, 3, 180, 7, 7, 20),
             (83, 9, 166, 8, 6, 19), (92, 14, 149, 8, 5, 17),
             (104, 2, 121, 6, 8, 21), (117, 1, 94, 5, 10, 21)])
    head = _curve([(174, 75), (189, 68), (202, 58), (219, 52), (235, 41),
                   (258, 37), (274, 41), (294, 40), (319, 47), (345, 44), (375, 35)])
    wall = [*head, (375, 96), (328, 94), (307, 85), (282, 83), (257, 84),
            (229, 78), (212, 79), (196, 74), (184, 78)]
    c.shape(wall)
    shoulders = [*head, (375, 49), (351, 54), (327, 55), (308, 55), (284, 53),
                 (263, 49), (241, 50), (222, 57), (207, 64), (188, 71), (174, 75)]
    c.shape(shoulders, _PAPER)
    c.line(head, 2)
    c.curve([(242, 46), (250, 44), (257, 44), (265, 47), (275, 48),
             (284, 46), (296, 46), (306, 50), (318, 52), (333, 51)])
    # Cut strata inside the ink of the cliff face; the cliff top stays light.
    for s in [[(204,68),(219,63),(239,60),(253,56),(272,58),(294,58),(316,61),(339,58),(366,55)],
              [(221,71),(241,67),(253,63),(272,63),(284,67),(303,68)],
              [(266,72),(280,72),(301,74),(320,68),(336,69),(350,64),(376,60)],
              [(295,80),(310,81),(326,75),(351,74),(370,71)],
              [(328,86),(345,83),(359,85),(375,80)]]:
        c.line(s, ink=_PAPER)
    for x,y,w in [(229,54,7),(241,47,9),(259,43,6),(275,47,11),(296,47,8),
                  (314,52,5),(337,49,7),(359,46,10)]:
        c.line([(x, y), (x+w, y-2)])
    for x,y in [(248,41),(267,40),(287,44),(323,49),(357,45)]:
        c.dot(x,y)
    for x,y,s in [(219,53,.4),(257,38,.42),(278,42,.36),(344,45,.46),(360,41,.38)]:
        c.reeds(x,y,s,lean=-1)

    shore = _curve([(257, 81), (236, 85), (212, 87), (184, 93), (163, 101),
                    (143, 111), (121, 119), (91, 130)])
    c.shape([*shore, (375, 130), (375, 93), (347, 87), (321, 86), (289, 80)], _PAPER)
    c.curve([(16, 128), (65, 124), (109, 114), (153, 97), (180, 89), (209, 84)], 2)
    c.curve([(32, 130), (71, 127), (113, 117), (157, 101), (183, 92), (204, 88)])
    c.line(shore, 2)
    c.curve([(114, 130), (150, 119), (179, 105), (202, 96), (221, 94)])
    c.curve([(142, 129), (166, 120), (193, 107), (219, 99), (241, 95)])
    c.curve([(0, 112), (34, 111), (68, 105), (100, 96), (138, 87), (168, 83)])
    c.curve([(5, 99), (43, 97), (78, 90), (105, 84), (134, 80)])
    for x,y in [(165,126),(180,120),(199,116),(217,106),(235,101),(209,119),(226,114),
                (231,109),(257,99),(247,106),(261,96),(275,97),(287,89),(298,88)]:
        c.line([(x,y),(x+3,y-1)])
    bluff = [(228, 130), (241, 125), (254, 124), (262, 115), (269, 111),
             (280, 109), (288, 101), (301, 104), (308, 100), (325, 100),
             (337, 93), (347, 92), (361, 88), (375, 87), (375, 130)]
    c.shape(bluff)
    for s in [[(247,129),(266,126),(281,119),(296,116),(305,109),(323,110),(344,102),(364,99)],
              [(280,129),(293,124),(311,124),(321,118),(340,114),(365,112)],
              [(325,128),(341,126),(357,121),(375,120)]]:
        c.line(s, ink=_PAPER)
    for x,y,s in [(253,126,.6),(278,111,.6),(288,103,.9),(307,102,.55),
                  (325,102,.6),(345,94,.8),(361,90,.95),(372,89,1)]:
        c.reeds(x,y,s,lean=-1)
    for x,y in [(268,129),(286,123),(304,121),(317,129),(350,119),(370,105)]:
        c.reeds(x,y,.62,_PAPER,lean=-1)


def _point_reyes(c):
    # The lighthouse huddles below its headland, with railings from the
    # upper stairs descending toward the exposed white lantern room.
    c.curve([(0, 55), (42, 55), (79, 54), (117, 55), (146, 56), (191, 55)])
    c.curve([(0, 21), (22, 21), (47, 16), (70, 16), (92, 13), (115, 15), (142, 14)])
    c.curve([(0, 25), (32, 24), (55, 21), (85, 21)])
    c.line([(109, 20), (131, 19)])
    c.curve([(189, 27), (216, 23), (238, 24), (251, 22)])
    c.gull(83, 37, 6)
    c.gull(99, 40, 4)
    c.water([(61, 3, 171, 9, 4, 17), (68, 8, 162, 7, 5, 19),
             (78, 6, 130, 7, 4, 19), (87, 1, 100, 5, 6, 20),
             (98, 2, 74, 4, 6, 20), (109, 1, 52, 3, 9, 19),
             (121, 2, 41, 2, 10, 19)])
    cliff = [(375, 10), (363, 12), (354, 20), (339, 22), (327, 32), (314, 32),
             (305, 38), (297, 40), (281, 48), (265, 48), (253, 58), (235, 63),
             (224, 70), (208, 71), (194, 80), (179, 83), (165, 89), (149, 89),
             (143, 94), (129, 94), (121, 99), (105, 98), (96, 102), (84, 101),
             (76, 110), (65, 109), (60, 115), (48, 119), (41, 128), (24, 130), (375, 130)]
    c.shape(cliff)
    digs = [[(375,20),(361,21),(349,29),(334,33),(318,43),(305,44),(291,50),(283,54)],
            [(375,33),(358,34),(350,40),(332,45),(314,54),(302,55),(289,63),(277,65),(261,76)],
            [(375,49),(355,53),(343,61),(329,64),(314,75),(294,82),(284,88)],
            [(375,59),(359,70),(345,71),(333,80),(315,86)],
            [(372,86),(354,94),(331,99),(322,107),(300,113),(286,122)],
            [(375,104),(352,110),(343,118),(322,124),(313,130)],
            [(274,84),(254,86),(235,97),(219,99),(207,107),(194,112),(182,125)],
            [(256,101),(247,107),(227,113),(215,124),(193,128)],
            [(226,77),(212,80),(200,88),(185,93),(172,99),(152,100),(142,106),(128,109)],
            [(184,103),(172,110),(150,114),(132,120),(111,121),(99,126)],
            [(164,121),(149,126),(126,130)],
            [(123,104),(108,103),(103,109),(90,111),(75,117),(65,117),(54,123)],
            [(103,115),(89,118),(82,124),(69,127)]]
    for d in digs:
        c.line(d, ink=_PAPER)
    for x, y in [(165, 108), (180, 118), (193, 95), (231, 119), (240, 91),
                 (257, 117), (302, 98), (322, 95), (346, 80), (359, 79),
                 (97, 127), (115, 115), (295, 92), (328, 57), (347, 50), (367, 41)]:
        c.line([(x,y),(x+5,y-2)], ink=_PAPER)
        c.dot(x+5,y+1,_PAPER)
    stairs = [(365,24), (347,34), (322,36), (306,48), (282,55), (265,66),
              (239,72), (217,83), (191,87), (165,97), (145,98), (125,100)]
    c.line(stairs, 4, _PAPER)
    railing = [(x,y-4) for x,y in stairs]
    c.line(railing, 1, _PAPER)
    for i in range(len(stairs)-1):
        x,y = stairs[i]
        nx,ny = stairs[i+1]
        for k in range(0, abs(nx-x), 4):
            t = k/abs(nx-x)
            xx, yy = x+(nx-x)*t, y+(ny-y)*t
            c.line([(xx, yy-4), (xx, yy+1)], ink=_INK)
    # Fog signal building and low octagonal 1870 lantern, on its platform.
    c.box(91, 94, 139, 98, _PAPER, _INK)
    c.shape([(94, 94), (94, 80), (105, 77), (119, 80), (119, 94)], _PAPER, _INK)
    c.shape([(92, 81), (105, 76), (121, 81)])
    c.box(98, 84, 101, 88)
    c.box(108, 84, 112, 93)
    c.shape([(118, 94), (120, 75), (132, 75), (135, 94)], _PAPER, _INK)
    c.box(119, 65, 133, 74, _PAPER, _INK)
    for x in (122, 126, 130):
        c.line([(x, 66), (x, 73)])
    c.shape([(117, 65), (126, 58), (135, 65)])
    c.line([(126, 55), (126, 59)])
    c.line([(116, 75), (135, 75)], 2)
    c.box(124, 84, 129, 93)
    c.dot(128, 88, _PAPER)
    for x in range(94, 139, 5):
        c.dot(x, 96)
    for a, b in [((40,123),(49,120)), ((27,124),(33,123)), ((55,115),(65,111)),
                 ((63,108),(75,106)), ((74,102),(86,99)), ((45,115),(51,113))]:
        c.line([a,b])
    c.shape([(6, 117), (14, 114), (19, 108), (24, 110), (29, 115), (38, 116)])
    c.line([(11, 119), (31, 119)])
    c.line([(14, 121), (25, 121)])


def _fern(c, x, y, scale, ink=_INK):
    """Five arching rachises and tapered, paired pinnae."""
    for dx, dy in [(-25,-18), (-18,-25), (-6,-29), (11,-27), (23,-16)]:
        def stem(t):
            return (x+dx*t*scale, y+(dy*t-23*t*(1-t))*scale)

        c.line([stem(k/12) for k in range(13)], ink=ink)
        for k in range(2, 8):
            t = k/8
            xx, yy = stem(t)
            length = (1-t) * 10 * scale
            slant = dx/29 * length
            spread = -dy/30 * length
            c.line([(xx-slant-spread, yy-length*.7), (xx, yy),
                    (xx-slant+spread, yy+length*.1)], ink=ink)


def _muir_woods(c):
    # Layered trunks open into a narrow column of light over the creek.
    rear = _curve([(0, 80), (29, 77), (63, 85), (96, 80), (138, 86), (175, 79),
                   (203, 75), (227, 80), (251, 78), (286, 85), (326, 81), (375, 76)])
    c.line(rear)
    for x, y, top, drift in [(111, 83, 12, 3), (124, 83, 25, -3), (135, 86, 4, -1),
                             (153, 84, 18, 3), (164, 82, 35, -1), (175, 80, 28, 2),
                             (186, 76, 36, -1), (196, 76, 39, 3), (202, 76, 25, -1),
                             (216, 78, 32, 2), (226, 79, 16, 2), (239, 78, 2, -2),
                             (258, 80, 30, 2), (271, 82, 10, -1), (282, 83, 16, -3)]:
        c.curve([(x, y), (x+drift*.65, y*.44+top*.56), (x+drift, top)])
        for k in range(4):
            yy = top+6+k*7+c.rng.randint(-1, 2)
            xx = x+drift*(y-yy)/(y-top)
            w = 3+k*.8
            s = 1 if (x+k)%2 else -1
            c.line([(xx-w*s, yy+3), (xx, yy), (xx+(w+2)*s, yy+1),
                    (xx+(w+4)*s, yy)])
            if k < 3:
                c.line([(xx, yy+2), (xx+(w-1)*s, yy+4)])
    for x,y,l in [(104,90,14),(137,89,20),(169,86,9),(193,83,14),
                    (207,84,5),(224,86,14),(244,85,10),(269,91,16)]:
        c.curve([(x,y),(x+l*.58,y-1),(x+l,y-1)])
    # Rock shelves and little crosswise ripples build depth in the creek.
    left_bank = _curve([(0, 104), (57, 101), (93, 101), (129, 97), (163, 91),
                        (178, 90), (184, 92), (155, 101), (128, 106), (108, 115),
                        (97, 124), (106, 130)])
    right_bank = _curve([(375, 96), (335, 92), (302, 97), (274, 95), (253, 91),
                         (230, 88), (222, 90), (250, 95), (262, 101), (253, 107),
                         (238, 112), (245, 119), (267, 124), (278, 130)])
    c.shape([*left_bank, (0,130)])
    c.shape([*right_bank, (375,130)])
    for s in [[(37,109),(70,105),(92,106),(133,101)],
              [(55,120),(70,117),(89,117),(104,112)],
              [(47,128),(73,126),(88,122)],
              [(274,101),(292,105),(316,101),(334,98)],
              [(265,114),(281,111),(295,113),(322,108)],
              [(277,120),(294,118),(315,121),(354,114)],
              [(294,127),(306,125),(325,128),(350,124),(370,121)]]:
        c.curve(s, ink=_PAPER)
    c.water([(93, 183, 243, 4, 3, 8), (99, 167, 247, 4, 4, 14),
             (105, 147, 246, 5, 5, 16), (113, 128, 232, 5, 4, 18),
             (120, 110, 232, 5, 6, 22), (127, 115, 263, 5, 8, 25)])
    for x,y,w in [(146, 111, 16), (213, 105, 11), (225, 122, 25), (112, 125, 22)]:
        c.shape([(x,y), (x+3,y-3), (x+w-5,y-4), (x+w,y-1), (x+w-2,y+2), (x,y+2)], _PAPER, _INK)
        c.line([(x+2,y+2),(x+w-2,y+2)], 2)

    # Native-pixel cuts in the big redwoods, with burls and flared roots.
    trunks = [
        [(89,-2),(105,-2),(102,27),(106,59),(109,78),(120,97),(108,97),
         (103,95),(89,99),(76,102),(84,91),(86,65)],
        [(257,-2),(264,-2),(266,40),(273,74),(282,91),(267,90),(257,94),
         (249,89),(257,80),(259,63)],
        [(290,-2),(308,-2),(303,26),(302,57),(307,82),(315,93),(309,97),
         (302,95),(291,100),(278,97),(289,90),(292,79),(290,60)],
        [(42,-2),(68,-2),(63,16),(61,43),(63,75),(69,96),(78,105),
         (65,110),(54,106),(40,115),(17,112),(28,102),(36,65),(35,33)],
        [(336,-2),(370,-2),(360,24),(356,53),(362,80),(371,95),(375,101),
         (366,105),(352,101),(340,109),(316,105),(324,98),(333,73),(331,44)],
        [(0,-2),(26,-2),(19,29),(18,66),(24,94),(36,107),(48,112),
         (36,118),(17,116),(0,125)],
    ]
    for trunk in trunks:
        c.shape(trunk)
        lo = min(x for x, _ in trunk)
        hi = max(x for x, _ in trunk)
        w = hi-lo

        def groove():
            for _ in range(13 if w > 40 else 8):
                x = lo + w*c.rng.uniform(.13,.87)
                y = c.rng.randint(-10, 96)
                length = c.rng.randint(8, 26)
                shift = c.rng.uniform(-2.4, 2.4)
                c.curve([(x,y),(x+shift,y+length*.4),(x+shift*.5,y+length*.8),
                         (x+shift*1.4,y+length)], ink=_PAPER)

        c.clipped(trunk, groove)
    for path in [[(46,2),(42,32),(45,67),(41,90),(32,105)],
                 [(53,25),(51,60),(54,87),(63,103)],
                 [(344,2),(341,33),(342,65),(338,86),(329,100)],
                 [(351,39),(350,61),(355,85),(363,99)],
                 [(98,4),(96,33),(96,62),(98,83),(106,92)],
                 [(14,1),(10,32),(10,65),(14,93),(24,106)],
                 [(300,7),(297,36),(297,62),(300,89)]]:
        c.curve(path, ink=_PAPER)
    for x,y,r in [(50,68,3),(346,55,4),(12,47,3),(97,68,2)]:
        c.pen.ellipse((x-r,y-r*2,x+r,y+r*2), fill=_INK, outline=_PAPER)
        c.line([(x,y-2),(x+1,y+2)], ink=_PAPER)
    # Side-lit sprays are deliberately absent from the central light shaft.
    for x,y,s,side in [(18,26,1,-1),(61,15,1,1),(100,30,.7,1),(296,29,.7,-1),
                       (348,19,1,-1),(352,40,.75,1),(45,43,.56,1),(265,21,.65,-1)]:
        c.curve([(x,y),(x+15*s*side,y-6*s),(x+32*s*side,y-9*s)])
        for k in range(5):
            xx, yy = x+(8+k*4)*s*side, y-(4+k)*s
            c.line([(xx-5*s*side, yy+4*s), (xx,yy), (xx+2*s*side,yy-5*s)])
    _fern(c, 80, 109, .77)
    _fern(c, 126, 101, .68)
    _fern(c, 304, 107, .75)
    _fern(c, 66, 128, .67, _PAPER)
    _fern(c, 317, 128, .66, _PAPER)
    _fern(c, 366, 127, .95, _PAPER)
    for x,y in [(116,94),(137,96),(153,92),(231,91),(256,94),(275,95)]:
        c.reeds(x,y,.45)


def _bay_bridge(c):
    # Western span in oblique view: steel lattice and stepped perspective.
    c.curve([(1, 28), (20, 28), (33, 24), (46, 25), (56, 22), (79, 22)])
    c.line([(5, 32), (29, 32)])
    c.line([(39, 30), (60, 30)])
    c.curve([(202,18),(216,18),(231,15),(253,16)])
    c.line([(209,22),(226,21)])
    c.gull(97, 38, 6)
    c.gull(108, 41, 4)
    c.gull(56, 47, 4)
    coast = _curve([(0, 84), (37, 83), (64, 85), (94, 84), (117, 81), (131, 73),
                    (142, 72), (152, 67), (163, 68), (176, 71), (194, 75),
                    (215, 76), (237, 80), (285, 81), (329, 79), (375, 76)])
    c.shape([*coast, (375, 85), (0, 86)], _PAPER, _INK)
    for x,y,l in [(127,79,13),(143,75,10),(157,72,10),(172,75,13),(192,79,16),
                  (216,80,11),(268,84,10),(319,82,13),(348,80,12)]:
        c.line([(x,y),(x+l,y)])
    c.water([(91, 3, 372, 18, 3, 13), (98, 13, 354, 14, 5, 12),
             (105, 3, 359, 15, 6, 18), (114, 7, 339, 13, 5, 20),
             (123, 9, 313, 11, 7, 20), (129, 5, 292, 8, 8, 26)])

    def deck(x):
        return 78 - (x-96)*.074

    _suspender(c, (101, 76, 2), (155, 50), deck, 6)
    _suspender(c, (155, 50, 16), (225, 37), deck, 6)
    _suspender(c, (225, 37, 20), (315, 15), deck, 8, 2)
    _suspender(c, (315, 15, 11), (375, 56), deck, 8, 2)
    c.shape([(99, 77), (375, 56), (375, 63), (99, 81)])
    c.line([(125,78),(375,59)], ink=_PAPER)
    for x in range(129, 375, 6):
        y = 78 - (x-125)*.076
        c.line([(x,y-1),(x+3,y+1)])

    for x,y,w,foot in [(151,49,8,89),(218,35,14,96),(305,13,19,106)]:
        tall = x > 200
        c.line([(x-2,y),(x+w+2,y)], 2 if tall else 1)
        c.line([(x,y-3),(x,y+1)], 2 if tall else 1)
        c.line([(x+w,y-3),(x+w,y+1)], 2 if tall else 1)
        for y0,y1 in [(y+3, y+int((deck(x)-y)*.45)), (y+int((deck(x)-y)*.45),deck(x)-2),
                      (deck(x)+5, foot-3)]:
            c.line([(x,y0),(x+w,y1)])
            c.line([(x+w,y0),(x,y1)])
            c.line([(x,y1),(x+w,y1)], 2 if tall else 1)
        for dx in (0,w):
            c.line([(x+dx,y),(x+dx,foot-1)], 3 if tall else 2)
            if tall:
                c.line([(x+dx+1,y+3),(x+dx+1,foot-2)], ink=_PAPER)
        c.box(x-4, foot-3, x+w+4, foot)
        c.line([(x-2,foot-1),(x+w+2,foot-1)], ink=_PAPER)
    # Tiny Ferry Building profile on the waterfront, distinct from the
    # suspension towers by its square clock and pyramidal roof.
    c.shape([(0, 87), (0, 76), (8, 76), (8, 71), (25, 71), (25, 66), (43, 66),
             (43, 71), (63, 71), (63, 75), (75, 75), (75, 86)], _PAPER, _INK)
    c.box(28, 51, 40, 69, _PAPER, _INK)
    c.box(30, 47, 38, 52, _PAPER, _INK)
    c.shape([(27, 48), (34, 41), (41, 48)])
    c.line([(34,40),(34,43)])
    c.circle(34, 56, 3)
    c.line([(34,54),(34,56),(36,56)])
    c.line([(29, 62), (39, 62)])
    c.box(32, 65, 36, 71)
    for x in range(4, 72, 7):
        c.line([(x, 84), (x, 78), (x+1, 77), (x+2, 77), (x+3, 78), (x+3, 84)])
    c.line([(1,86),(76,86)], 2)
    for x,y,w in [(4,90,41),(56,88,16),(21,93,18)]:
        c.line([(x,y),(x+w,y)])

    # A sail on open water and a high-contrast pier at the near right edge.
    c.shape([(81, 108), (94, 89), (93, 109)], _PAPER, _INK)
    c.line([(96,91),(96,110)])
    c.shape([(98,97),(106,108),(98,108)], _PAPER, _INK)
    c.shape([(79,111),(107,111),(103,114),(84,114)])
    c.line([(83,117),(97,117)])
    c.line([(103,116),(112,116)])
    wharf = [(270, 130), (302, 118), (334, 114), (354, 108), (375, 107), (375, 130)]
    c.shape(wharf)
    c.line([(293,129),(310,122),(338,118),(356,113),(375,112)], ink=_PAPER)
    c.line([(339,129),(357,124),(374,122)], ink=_PAPER)
    for x,y,h in [(301,120,13),(328,116,11),(353,110,14),(372,108,12)]:
        c.box(x,y-h,x+4,y+1)
        c.box(x-1,y-h,x+5,y-h+1)
        c.line([(x+1,y-h+4),(x+1,y-1)], ink=_PAPER)
    c.curve([(303,111),(314,115),(325,113),(330,109),(340,111),(355,100),
             (365,104),(374,101)], 2)


_DRAWINGS = (_golden_gate, _painted_ladies, _sutro, _pacifica, _point_reyes,
             _muir_woods, _bay_bridge)


def draw_scene(index: int) -> Image.Image:
    """Render a fresh 376×131 L image; indices cycle in scene order."""
    slot = index % len(SCENES)
    canvas = _Print(731 + 83*slot)
    _DRAWINGS[slot](canvas)
    return canvas.image
