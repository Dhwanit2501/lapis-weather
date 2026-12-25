"""Small calendar illustrations for the one-bit living landscapes."""
from functools import lru_cache
from math import cos, sin, tau

from PIL import Image, ImageDraw, ImageFilter


def _cutout(silhouette, highlights=None):
    # A contrasting one-pixel keyline keeps the cut paper readable over
    # the darkest trees as well as over open sky, without a backing panel.
    rim = silhouette.filter(ImageFilter.MaxFilter(3))
    if highlights is None:
        return silhouette, rim
    ink = rim.copy()
    ink.paste(highlights, mask=silhouette)
    return ink, rim


def _star(d, x, y, r):
    d.line((x-r, y, x+r, y), 255)
    d.line((x, y-r-1, x, y+r+1), 255)
    if r >= 3:
        d.rectangle((x-1, y-1, x+1, y+1), 255)


@lru_cache(maxsize=1)
def _bough():
    branch = Image.new('1', (66, 56))
    lights = Image.new('1', branch.size)
    d, h = ImageDraw.Draw(branch), ImageDraw.Draw(lights)
    d.line([(0, 6), (19, 11), (35, 12), (54, 10)], 255, 3)
    for x, y, dx, dy in ((0, 6, 16, 11), (2, 7, 18, -3), (15, 11, 17, 9),
                         (20, 11, 16, -6), (32, 12, 18, 5), (38, 12, 18, -7),
                         (44, 11, 17, 0)):
        d.line((x, y, x+dx, y+dy), 255, 2)
        for i in range(0, dx-3, 2):
            a, b = x+i, y+round(dy*i/dx)
            for side in (-1, 1):
                d.line((a, b, a+5-side*round(dy/5), b+round(dy/3)+side*4), 255)
        h.line((x+3, y+round(dy/5), x+dx-3, y+round(dy*.8)), 255)

    # Three different ornaments: striped glass, a large etched globe and a star.
    for x, top, y, r in ((10, 14, 32, 5), (29, 15, 44, 8), (49, 13, 32, 5)):
        d.line((x, top, x, y-r), 255)
        if x == 49:
            d.polygon([(x, y-8), (x+2, y-2), (x+7, y), (x+2, y+2),
                       (x, y+8), (x-2, y+2), (x-7, y), (x-2, y-2)], 255)
            _star(h, x, y, 3)
            continue
        d.rectangle((x-1, y-r-2, x+1, y-r), 255)
        d.ellipse((x-r, y-r, x+r, y+r), 255)
        h.arc((x-r+2, y-r+2, x+r-2, y+r-2), 178, 258, 255)
        if r == 5:
            h.line((x-4, y+1, x+4, y-2), 255, 2)
        else:
            _star(h, x+1, y, 3)
            h.arc((x-6, y-6, x+6, y+6), 20, 109, 255)
    return _cutout(branch, lights)


@lru_cache(maxsize=12)
def _winter(radii):
    # Only the tips of the glints breathe, not the entire ornament.
    glints = Image.new('1', (66, 56))
    d = ImageDraw.Draw(glints)
    for (x, y), r in zip(((12, 47), (41, 27), (57, 43)), radii):
        _star(d, x, y, r)
    ink, mask = (im.copy() for im in _bough())
    spark, rim = _cutout(glints)
    ink.paste(spark, mask=rim)
    mask.paste(255, mask=rim)
    return ink, mask


@lru_cache(maxsize=12)
def _halloween(bats):
    shapes = Image.new('1', (72, 56))
    light = Image.new('1', shapes.size)
    d, h = ImageDraw.Draw(shapes), ImageDraw.Draw(light)
    # Bare, crooked branch and suspended jack-o'-lantern.
    d.line([(0, 13), (12, 8), (23, 11), (37, 5)], 255, 3)
    d.line([(7, 10), (7, 5), (12, 2)], 255, 2)
    d.line([(28, 9), (34, 10), (41, 9)], 255)
    d.line((21, 11, 21, 25), 255)
    d.line([(21, 27), (22, 22), (26, 21)], 255, 3)
    for x in (15, 21, 27):
        d.ellipse((x-9, 25, x+9, 47), 255)
    h.polygon([(11, 34), (14, 29), (18, 34)], 255)
    h.polygon([(24, 34), (28, 29), (31, 34)], 255)
    h.polygon([(19, 37), (21, 34), (23, 37)], 255)
    h.polygon([(10, 36), (16, 39), (26, 39), (32, 36), (26, 43), (16, 43)], 255)
    h.rectangle((16, 39, 18, 40), 0)
    h.rectangle((23, 42, 25, 43), 0)
    h.arc((8, 27, 21, 45), 136, 216, 255)
    h.arc((21, 27, 34, 45), 324, 404, 255)
    for x, y, lift in bats:
        for side in (-1, 1):
            d.polygon([(x+side*u, y+v) for u, v in (
                (0, -1), (2, -4), (2, -1), (6, -4-lift), (10, -3-lift),
                (8, -1), (7, 2), (5, 1), (3, 3), (2, 2), (0, 5))], 255)
    return _cutout(shapes, light)


@lru_cache(maxsize=16)
def _sparks(large, small):
    sparks = Image.new('1', (72, 56))
    d = ImageDraw.Draw(sparks)
    for x, y, radius in ((23, 22, large), (54, 38, small)):
        _star(d, x, y, 2)
        for i in range(12):
            angle = tau*i/12+.14
            reach = radius if i%2 else radius-3
            d.line([(x+round(cos(angle)*r), y+round(sin(angle)*r))
                    for r in (reach//2, reach)], 255)
            if i%2:
                d.point((x+round(cos(angle)*(reach+3)), y+round(sin(angle)*(reach+3))), 255)
    _star(d, 51, 12, 3)
    _star(d, 32, 47, 2)
    return _cutout(sparks)


def decorate(frame, when, t, mode):
    """Decorate in place on selected Pacific dates. No drawing on ordinary days."""
    date = when.month, when.day
    # Keep to the left margin below the clock and well above the place label.
    xy = (0, 85 if mode == 'full' else 3)
    # Quantize before caching so repeated frames only need one small masked paste.
    if (12, 20) <= date <= (12, 26):
        ink, mask = _winter(tuple(2+round(sin(t*.9+i)) for i in (0, 2, 4)))
    elif date == (10, 31):
        bats = tuple((x, y+round(2*sin(t*1.3+i)), round(2*cos(t*2+i)))
                     for x, y, i in ((47, 20, 0), (60, 37, 2)))
        ink, mask = _halloween(bats)
    elif date in ((12, 31), (1, 1), (7, 4)):
        ink, mask = _sparks(15+round(2*sin(.9*t)), 9+round(2*cos(.9*t)))
    else:
        return
    frame.paste(ink, xy, mask)
