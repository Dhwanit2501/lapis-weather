"""Moving daylight for the original 400 × 240 California engravings.

Sun position belongs to the observation clock. Only the cloud field uses the
animation clock, so pausing a scene or swiping to it cannot move the sun.
"""
from functools import lru_cache
from math import cos, pi, sin

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from bridge_art import SIZE, quad, terrain


@lru_cache(maxsize=1)
def _reveal():
    # Leave the whole clock/weather band (including long station names),
    # location caption, carousel and toolbar clear. Feather inside the gap.
    strip = Image.new('L', (1, 240))
    strip.putdata([max(0, min(255, 28*(y-82), 30*(177-y))) for y in range(240)])
    return strip.resize(SIZE, Image.Resampling.NEAREST)


@lru_cache(maxsize=5)
def _receiver(index):
    # Reuse the actual silhouette, never a luminance threshold on the sky.
    # Exclude passing traffic and the balloon from the cached skyline.
    if index == 8:
        from cable_car_art import _plate
        _, mask = _plate(False, False, 0, False)
    elif index == 18:
        from getaway_art import _plate
        mask = _plate(index, False, False).point([255, 0] + [255]*254)
    else:
        from living_bay import plate
        _, mask = plate(index, 0, False, 'sun', traffic=False, wildlife=False)
    if index == 0:
        mask = ImageChops.lighter(mask, terrain().point([255]*255 + [0]))
    water = {0:154, 6:158, 12:135, 13:145, 16:132, 19:157}.get(index)
    if water:
        mask = mask.copy()
        mask.paste(255, (0, water, 400, 240))
    return ImageChops.multiply(mask, _reveal())


@lru_cache(maxsize=2)
def _clouds(layer):
    # Project the compositor's own cumulus mask or dark overcast ceiling.
    # Blur with periodic neighbours, then duplicate the first half for pans.
    from living_bay import cloud_plate
    sky = cloud_plate(layer)
    top = 48 if layer == 2 else 31
    tile = sky.crop((0, top, 1200, top+44))
    if layer == 1:
        tile = ImageChops.invert(tile)
    soft = tile.filter(ImageFilter.GaussianBlur(5)).crop((200, 0, 1000, 44))
    soft = ImageChops.offset(soft, 200, 0)
    tile.paste(soft)
    tile.paste(soft.crop((0, 0, 400, 44)), (800, 0))
    return tile.resize((1200, 106), Image.Resampling.BILINEAR)


def _span(index, shade, light, across):
    """Project each suspension curve, its hangers and the deck onto the bay."""
    if index == 0:
        sea, slope, step = 154, .061, 9
        piers = ((77, 89, 10, 155), (239, 23, 21, 175))
        spans = [(-17,135,77,89,131), (77,89,239,23,148), (239,23,413,113,102)]
    else:
        sea, slope, step = 158, .105, 7
        piers = ((58,101,7,159), (138,81,10,162), (221,24,22,179))
        ends = ((-21,118,5,154), *piers, (436,77,28,188))
        spans = [(x,y+2,u,v+2,round(161-slope*(x+u)/2))
                 for (x,y,_,_), (u,v,_,_) in zip(ends, ends[1:])]

    def deck(x):
        return round((143 if index == 0 else 146) - slope*x)

    def project(x, y):
        # Foreshorten the vertical dimension on the water plane; the nearer
        # end of each span stands higher above the channel.
        h = sea + .065*x - y
        return round(x + .83*h*across), round(sea + .022*x + h*(.078+.052*abs(across)))

    for a,b,c,e,control in spans:
        deck_path, cable = [], []
        for x in range(a, c+1):
            y = quad(b, control, e, (x-a)/(c-a))
            road = deck(x)
            foot, tip = project(x, road), project(x, y)
            deck_path.append(foot)
            cable.append(tip)
            spacing = 5 if index == 0 and x < 155 else step
            if x % spacing == 0 and y < road-3:
                shade.line((foot, tip), 91)
                # Hangers also cut diagonal strokes across the white truss.
                shade.line((x,road-2,x+round(10*across),road+6), 142, 2)
        shade.line(deck_path, 94, 3 if a < 100 else 5)
        shade.line(cable, 125, 2)
    for x,top,w,base in piers:
        for u in (x, x+w):
            shade.line(((u,base), project(u,top)), 108, max(2,w//3))
            rim = u - round(across*w*.14)
            light.line((rim,top,rim,base-7), round(110*abs(across)))


def _bay(shade, light, across, x, y, w, bottom):
    # A recessed return opposite the sun, with a narrow glint on the other
    # side of the bay. The eave shadow is deepest under an overhead sun.
    depth = round(w*(.11+.30*abs(across)))
    left, right = (x, x+w) if across >= 0 else (x+w, x)
    sign = 1 if across >= 0 else -1
    shade.polygon([(right,y), (right-sign*depth,y),
                   (right-sign*(depth//2+2),bottom), (right,bottom)],
                  round(140*abs(across)))
    shade.line((x,y+1,x+w,y+1), 110, 2+round(4*(1-abs(across))))
    light.line((left+2*sign,y+3,left+2*sign,bottom), round(118*abs(across)), 2)
    light.line((x,y-1,x+w,y-1), 71)


def _tree(shade, x, y, h, radius, across):
    # Taper from a narrow trunk to a crown broken up by individual boughs.
    dx, dy = round(h*1.65*across), round(h*(.075+.18*abs(across)))
    shade.line((x,y,x+dx,y+dy), 129, max(2,radius//3))
    for u,v,f in ((0,0,1),(-.8,-.2,.55),(.75,.2,.64),(.28,-.45,.52),(-.5,.43,.45)):
        cx, cy = x+dx+round(u*radius), y+dy+round(v*radius)
        w = round(f*radius)
        shade.ellipse((cx-w,cy-w//2,cx+w,cy+w//2), 115)


def _streets(index, shade, light, across):
    if index == 1:  # Steiner Street: seven different eaves and street trees.
        x = 45
        for i,w in enumerate((36,38,40,42,44,46,48)):
            y = 175-i*2
            _bay(shade,light,across,x+2,y-51-i*2,w-5,y-12)
            _tree(shade,x+3*w//4,y,17,8,across)
            x += w
    elif index == 7:  # Russian Hill: cypresses on either side of the paving.
        for house in ((3,99,49,162),(56,93,40,132),(100,82,39,114),
                      (272,87,34,120),(311,98,45,142),(361,89,38,160)):
            _bay(shade,light,across,*house)
        for tree in ((145,103,48,10),(130,110,38,8),(276,115,54,10),(113,131,47,10),
                     (298,146,59,12),(310,152,43,9),(90,167,68,13)):
            _tree(shade,*tree,across)
    elif index == 8:  # Telegraph poles with double crossarms, and gas lamps.
        for x,w,y,b in ((0,29,85,131),(29,22,96,128),(257,22,106,135),
                        (279,24,98,137),(303,27,91,139),(330,34,84,143),(364,36,80,149)):
            _bay(shade,light,across,x,y,w,b-7)
        for x,y,h,r in ((64,126,35,0),(311,143,58,0),(349,148,53,5),
                        (282,138,30,3),(43,131,25,3)):
            dx, dy = round(1.88*h*across), round(h*(.14+.24*abs(across)))
            a, b = x+dx, y+dy
            shade.line((x,y,a,b), 153, 3)
            if r:
                shade.ellipse((a-r-2,b-r//2-1,a+r+2,b+r//2+1), 152)
            else:
                for k in (0,.15):
                    u,v = a-round(k*dx), b-round(k*dy)
                    shade.line((u-9,v+2,u+9,v-2), 145, 2)
    else:  # Dragon Gate: pillars joined by the shadow of the tiled roof.
        offset = round(87*across)
        bottom = 169+round(9*abs(across))
        for x in (119,165,261,307):
            _bay(shade,light,across,x-5,116,10,159)
            shade.line((x,163,x+offset,bottom), 130, 7)
        shade.line((154+offset,bottom,272+offset,bottom), 115, 5)


def _woods(shade, light, across):
    # Rake through the opening between the two giants, not over their bark.
    # Split beams widen towards the trail. Short flecks reach the creek.
    # Recess the fixed diagonal cuts in redwood_art as the sun turns away.
    for x,w in ((218,2),(228,14),(245,2),(263,6),(284,2)):
        shade.polygon([(x,0),(x+w,0),(x+w-80,117),(x-81,117)],
                      round(88*min(1,1+across)))
    for x,w,strength in ((168,4,96),(178,2,126),(189,15,166),(208,5,123),(223,8,135)):
        end = x+round(74*across)
        light.polygon([(x,55),(x+w,55),(end+w+6,140),(end-3,140)], strength)
        for k in range(5):
            u = end+(k*13 % (w+9))-4 + round(k*4*across)
            v = 141+k*4+x%3
            light.line((u,v,u+w//2+4,v-1), strength, 2)
    for x,y,h in ((157,128,57),(242,117,64),(280,129,50),(184,164,17),(202,153,14)):
        shade.line((x,y,x+round(across*h),y+round(h*.34)), 130, 3 if h<20 else 9)


def _relief(index, shade, light, across):
    # Ridge vertices (summit x, y, width of base, drop) from the engravings.
    # Split the planes along a mobile spur instead of tinting half the frame.
    peaks = {
        2: ((167,136,85,24),(246,132,72,27)),
        3: ((212,83,78,54),(282,91,63,53),(369,91,58,58)),
        10: ((116,77,54,29),(170,48,52,51),(251,53,46,46),(335,53,49,62)),
        11: ((102,62,99,83),(211,74,38,43),(287,70,49,65),(370,59,65,78)),
        12: ((69,93,67,55),(340,89,66,67)),
        17: ((174,122,46,40),(242,120,64,46)),
    }
    for x,y,w,h in peaks[index]:
        foot = x+round(w*.37*across)
        spine = [(x,y),(x-4,y+h//3),(x+2,y+h//2),(foot,y+h)]
        for side in (-1,1):
            points = spine + [(x+side*w,y+h-5),(x+side*w//2,y+h//3)]
            if across*side > 0:
                shade.polygon(points, round(114*abs(across)))
            light.polygon(points, round(32*(1-across*side)))
    if index == 2:
        for x in (187,202,217):
            shade.line((x,137,x+round(98*across),148+round(19*abs(across))), 135, 4)
    elif index == 3:
        _tree(shade,224,73,28,15,across)
        _tree(shade,262,79,22,10,across)
    elif index == 12:
        for x in (118,282):
            _bay(shade,light,across,x-4,88,9,141)
            shade.line((x,145,x+round(61*across),153), 115, 7)
    elif index == 17:
        _tree(shade,207,115,57,32,across)


# Facades and colonnades whose shadow planes follow their masonry courses.
_BUILDINGS = {
    4: ((163,78,34,131),(195,100,84,131),(119,116,36,138)),
    9: ((145,81,10,104),(158,76,11,107),(208,68,12,106),(223,53,16,106),
        (240,80,9,106),(251,72,12,106),(268,83,10,106)),
    13: tuple((x-4,101,8,135) for x in (169,179,188,240,249,259)),
    14: ((107,81,97,110),(205,78,34,111),(243,57,16,105),(246,126,70,146)),
    16: ((274,115,25,129),(299,109,24,129),(323,110,53,129),(376,104,24,129)),
    18: ((81,112,25,134),(106,89,26,134),(133,112,41,134)),
    19: tuple((x-15,135,30,143) for x in (28,65,102,139,176,276,313,350,387)),
}


def _landmarks(index, shade, light, across):
    for building in _BUILDINGS[index]:
        _bay(shade,light,across,*building)
    if index == 4:
        shade.polygon([(165,131),(199,131),(198+round(86*across),151),
                       (176+round(86*across),150)], 110)
    elif index == 9:
        # Pale grassy saddle above Twin Peaks Boulevard, below the skyline.
        light.polygon([(3,117),(65,123),(134,138),(201,131),(131,147),(68,135)],
                      round(50-40*across))
        shade.polygon([(240,157),(281,146),(327,122),(392,118),(310,147)],
                      round(48+44*across))
        for x,y in ((162,163),(187,159),(204,155),(147,137),(131,140)):
            shade.line((x,y,x+round(23*across),y+6), 155, 3)
    elif index in (13,16,19):
        start,end,base,h = {13:(166,260,145,42),16:(274,400,132,30),19:(0,400,157,19)}[index]
        for x in range(start,end,12):
            shade.line((x,base,x+round(h*across),base+12), 87, 5)
    elif index == 18:
        for x in (50,61,72,166,186,195,212,290,298,304):
            _tree(shade,x,134,31,5,across)
        _tree(shade,355,134,40,22,across)


@lru_cache(maxsize=6)
def _sun(index, step, strength):
    # A full crossing has 720 steps, about one per minute. Cache the penumbra
    # and weather gain, not a copy of the scene or any animation timestamps.
    across = 0 if step == 360 else cos(pi*step/720)
    dark = Image.new('L', SIZE)
    bright = Image.new('L', SIZE)
    args = ImageDraw.Draw(dark), ImageDraw.Draw(bright), across
    if index in (0,6):
        _span(index, *args)
    elif index == 5:
        _woods(*args)
    elif index in (1,7,8,15):
        _streets(index, *args)
    elif index in _BUILDINGS:
        _landmarks(index, *args)
    else:
        _relief(index, *args)
    receiver = _receiver(index)
    def soften(mask, radius):
        soft = mask.filter(ImageFilter.GaussianBlur(radius))
        return ImageChops.multiply(soft, receiver).point(lambda v: v*strength/100)
    if index in (2,3,10,11,12,17):
        return soften(dark,1.65), soften(bright,2.4)
    return soften(dark,.68), soften(bright,1.35 if index==5 else .55)


def draw(im, index, t, weather, when, rise, setting, kind, *, offset=0., cover=0.):
    """Light a grayscale scenery frame in place, before foreground and type."""
    if (index not in range(20) or kind not in ('sun','partly','cloud') or
            not rise or not setting or not when or not rise < when < setting):
        return
    fraction = (when-rise)/(setting-rise)
    fog = getattr(weather, 'fog', 0) or 0
    gain = min(1, 4*sin(pi*fraction))*max(0, 1-fog)*(1-.88*cover)
    if gain < .01:
        return
    step = round(fraction*720)
    if kind != 'cloud':
        strength = round(gain*(100 if kind=='sun' else 80))
        dark, bright = _sun(index, step, strength)
        im.paste(0, mask=dark)
        im.paste(255, mask=bright)
    if kind != 'sun':
        wind = getattr(weather, 'wind', None)
        drift = 1 if wind is None else min(2.6,max(-2.6,wind/12))
        layer, speed = (2,7) if kind == 'partly' else (1,8)
        shift = round(101*layer - speed*(t*drift+offset) - 82*cos(pi*fraction)) % 800
        bank = _clouds(layer).crop((shift,0,shift+400,106))
        ground = _receiver(index).crop((0,77,400,183))
        opacity = gain*(.44 if kind=='partly' else .21)
        shade = ImageChops.multiply(bank,ground).point(lambda v: v*opacity)
        im.paste(0, (0,77), shade)
