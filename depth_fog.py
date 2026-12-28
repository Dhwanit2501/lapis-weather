"""Wind-advected fog in the depth planes of the twenty landscape prints.

The native plates are flat, so we paint a small, static depth map in their
coordinates. Each pixel sees only the slices *in front of* its depth. This
also attenuates passing cars without needing a second copy of the traffic.
"""
from functools import lru_cache
from math import cos, floor, sin, tau
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from bridge_art import SIZE


# (centre, vertical extent) in pixels, far to near. Upper stratus, the
# inversion itself, then broken, faster streamers skimming the surface.
# The inversion climbs the ridge at Sutro but hugs the Merced in Yosemite.
_SLICES = (
    ((108, 98), (130, 76), (143, 72)),  # Golden Gate
    ((73, 72), (100, 50), (140, 40)),   # Painted Ladies
    ((51, 102), (72, 136), (118, 62)),  # Sutro
    ((99, 90), (128, 74), (151, 42)),   # Mori Point
    ((61, 88), (112, 74), (143, 50)),   # Point Reyes
    ((73, 94), (110, 56), (132, 42)),   # Redwood Creek
    ((104, 90), (129, 68), (148, 50)),  # western span
    ((79, 60), (106, 70), (144, 40)),   # Lombard
    ((93, 70), (116, 56), (137, 38)),   # Nob Hill
    ((75, 72), (105, 64), (133, 42)),   # Twin Peaks
    ((99, 60), (121, 48), (144, 42)),   # Emerald Bay
    ((110, 58), (134, 54), (151, 42)),  # Tunnel View
    ((85, 86), (111, 70), (137, 54)),   # Bixby Creek
    ((90, 80), (121, 54), (148, 36)),   # Palace lagoon
    ((84, 72), (119, 60), (145, 44)),   # Alcatraz
    ((96, 72), (122, 62), (158, 42)),   # Dragon Gate
    ((91, 74), (115, 56), (133, 36)),   # Pier 39
    ((98, 66), (128, 68), (151, 44)),   # Lone Cypress
    ((91, 54), (113, 48), (137, 34)),   # Napa
    ((95, 76), (125, 60), (152, 42)),   # Boardwalk
)


def _span(index):
    # Both bridges converge to the left. Give the roadway (including two
    # lanes of moving windows/headlights) its own perspective in depth.
    gate = index == 0
    z = Image.new('L', SIZE, 242)
    d = ImageDraw.Draw(z)
    for x in range(400):
        y = round(143 - .061*x if gate else 146 - .105*x)
        d.line((x,y-5,x,y+8), max(84, 248-round(.47*x)))
    if gate:
        from bridge_art import bridge, shore
        # Punch out individual columns, crosspieces and hangers, not the
        # rectangle around them. Far fog is visible through the open truss.
        steel = bridge()[1]
        ramp = bytes(max(75, min(242, round(365-1.17*x))) for x in range(400))
        distance = Image.frombytes('L', SIZE, ramp*240)
        z.paste(distance, mask=steel)
        return ImageChops.multiply(z, shore())
    # The nearer X-braced pier stands well in front of downtown.
    for x in (221,243):
        d.rectangle((x-4,24,x+4,179),55)
    for y in range(26,172,25):
        d.line((221,y,243,y),64,4)
        d.line((221,y,243,y+25),64,3)
        d.line((243,y,221,y+25),64,3)
    d.rectangle((213,174,251,181),35)
    for x in (304,318,332,352,375,392):
        d.rectangle((x,184-round((x-304)*.27),x+6,215),0)
    return z


@lru_cache(maxsize=6)
def _depth(index):
    """Optical distance: black at the eye, white beyond all three slices."""
    if index in (0,6):
        return _span(index)
    z = Image.new('L', SIZE, 230)
    d = ImageDraw.Draw(z)

    def slope(points, tone):
        d.polygon([*points,(399,239),(0,239)], tone)

    if index == 1:
        # Follow the seven staggered roofs, keeping Steiner Street clear.
        x = 45
        for i in range(7):
            w = 36+2*i
            peak = 107-5*i
            d.polygon([(x-12,peak+w//2),(x,peak),(x+w//2,peak),
                       (x+w,peak+w//2),(x+w,192),(x-12,192)], 78)
            x += w
        slope([(0,108),(46,121),(320,108),(399,84)], 66)
        slope([(0,149),(399,135)], 28)
    elif index == 2:
        # Let a thick bank swallow the antennas before it spills over the
        # transmitter's windbreak and thins out on the switchback below.
        d.ellipse((110,5,301,113),255)
        slope([(0,91),(46,103),(67,151),(133,139),(178,121),(205,133),
               (256,111),(304,148),(333,138),(367,100),(399,96)], 78)
        slope([(0,146),(140,173),(245,164),(399,138)], 0)
    elif index in (3,4):
        from coastal_art import coast
        # Reuse actual cliff edges, lantern room and handrails. Distant
        # offshore stacks sit deeper in the same column of air.
        land = coast(index,0,False,False)[1]
        if index == 3:
            slope([(0,157),(130,147),(243,152),(399,75)],42)
            distance = bytes(max(115,min(224,224-2*(x-80))) for x in range(400))
            z.paste(Image.frombytes('L', SIZE, distance*240),mask=land)
            slope([(0,182),(238,170),(308,127),(399,73)],36)
        else:
            z.paste(66,mask=land)
        return z
    elif index == 5:
        # Light-filled clearing behind four buttressed trunks.
        slope([(0,147),(124,149),(215,122),(285,139),(399,157)],78)
        for x,lean,w in ((16,4,31),(97,13,22),(326,-12,28),(391,-1,28)):
            d.line((x+lean,0,x,159),5,2*w)
    elif index == 7:
        slope([(0,74),(95,104),(151,119),(197,139),(251,135),
               (309,101),(399,75)],92)
        slope([(0,121),(112,134),(209,162),(276,160),(399,117)],24)
    elif index == 8:
        # Haze at the vanishing point, never a hard static cutout where
        # the moving cable car used to be.
        slope([(0,119),(56,128),(114,85),(272,68),(310,122),(399,145)],65)
        slope([(0,142),(399,166)],20)
    elif index == 9:
        slope([(0,111),(70,118),(144,134),(200,129),(256,136),
               (344,113),(399,117)],45)
        d.rounded_rectangle((58,89,98,127),10,0)
        d.rectangle((67,124,84,176),0)
    elif index in (10,11):
        if index == 10:
            from tahoe_art import tahoe
            ink = tahoe(0,False,False)[0]
            slope([(0,58),(70,94),(145,120),(213,137),(315,97),(399,67)],145)
            slope([(0,80),(60,100),(107,160),(230,184),(305,151),(399,74)],26)
        else:
            from yosemite_art import yosemite
            ink = yosemite(0,False,False)[0]
            # El Cap and Cathedral Rocks project in front of Half Dome.
            # Two overlapping V's leave pockets beside Bridalveil and trap
            # the low streamers just above the bends of the Merced.
            slope([(0,54),(132,72),(146,113),(188,138),(227,124),
                   (254,84),(283,61),(321,92),(399,48)],98)
            d.polygon([(81,133),(123,143),(169,125),(194,119),(258,126),
                       (307,138),(260,157),(205,173),(154,158)],185)
            slope([(0,107),(84,134),(154,155),(207,177),(266,159),
                   (320,148),(399,111)],37)
        z = z.filter(ImageFilter.GaussianBlur(5))
        # The nearest firs are carved in solid black, unlike the distant
        # ridges. Retain individual needles even over the brightest bank.
        z.paste(4, mask=ink.point([255]+[0]*255))
        return z
    elif index == 12:
        slope([(0,48),(87,89),(115,134),(142,164),(223,192),
               (273,154),(310,92),(399,51)],43)
        d.line((64,86,342,86),147,19)
        for x in (118,282):
            d.line((x,78,x,146),98,11)
    elif index == 13:
        slope([(0,64),(60,99),(100,127),(158,135),(252,135),
               (313,114),(365,91),(399,68)],64)
        d.ellipse((155,34,261,135),132)
    elif index == 14:
        slope([(0,159),(45,127),(162,108),(214,110),(289,140),(399,158)],121)
        d.rectangle((238,31,261,102),90)
    elif index == 15:
        slope([(0,67),(87,96),(130,125),(192,175),(235,175),
               (307,117),(352,80),(399,52)],62)
        d.rectangle((144,58,283,100),52)
        for x in (119,165,261,307):
            d.line((x,97,x,164),46,17)
    elif index == 16:
        slope([(0,122),(114,130),(194,148),(274,125),(323,89),(399,91)],92)
        slope([(0,140),(90,131),(172,128),(241,141),(399,130)],11)
    elif index == 17:
        slope([(0,135),(79,163),(123,145),(149,113),(196,102),
               (270,109),(322,169),(399,194)],56)
        d.line((202,67,206,114),57,22)
    elif index == 18:
        slope([(0,125),(55,122),(114,84),(162,117),(200,121),
               (268,132),(328,116),(355,97),(399,120)],95)
        slope([(0,156),(119,134),(221,144),(399,155)],12)
    elif index == 19:
        slope([(0,119),(117,126),(165,142),(270,134),(351,122),(399,113)],97)
        d.ellipse((177,44,278,142),120)
        d.rectangle((0,148,399,239),54)
    return z.filter(ImageFilter.GaussianBlur(4))


_PERIOD = 768


@lru_cache(maxsize=3)
def _volume(layer):
    """Seamless anisotropic turbulence, with folds at five scales."""
    r = Random(4013+layer)
    h = 96
    tile = None
    for w,rows,weight in ((12,3,1),(24,6,.38),(54,10,.32),(106,20,.21),(201,36,.12)):
        # Wrap control points before interpolation; the derivative matches
        # across the seam too. The first octave lifts entire banks at once.
        raw = Image.frombytes('L',(w,rows),r.randbytes(w*rows))
        strip = Image.new('L',(w+4,rows))
        strip.paste(raw,(2,0))
        strip.paste(raw.crop((w-2,0,w,rows)))
        strip.paste(raw.crop((0,0,2,rows)),(w+2,0))
        noise = strip.resize((_PERIOD,h),Image.Resampling.BICUBIC,box=(2,0,w+2,rows))
        tile = noise if tile is None else Image.blend(tile,noise,weight)
    # Threshold the field against a vertical falloff. This gives real gaps
    # in the close wisps rather than three bands sliding over one another.
    ramp = bytes(min(255,round((abs(y-47.5)/41)**1.65*222)) for y in range(h))
    falloff = Image.frombytes('L',(1,h),ramp).resize(tile.size,Image.Resampling.NEAREST)
    tile = ImageChops.subtract(tile,falloff)
    knee = (14,45,76)[layer]
    tile = tile.point(lambda p: 255*min(1,max(0,(p-knee)/111)))
    repeat = Image.new('L',(_PERIOD+401,h))
    repeat.paste(tile)
    repeat.paste(tile.crop((0,0,401,h)),(_PERIOD,0))
    return repeat


@lru_cache(maxsize=18)
def _slice(index, layer):
    centre,h = _SLICES[index][layer]
    top = centre-h//2
    # For a pixel within a slice only its front fraction contributes.
    near,far = ((135,245),(50,210),(5,130))[layer]
    depth = _depth(index).crop((0,top,400,top+h))
    depth = depth.point(lambda p: 255*min(1,max(0,(p-near)/(far-near))))
    if index == 2 and layer == 1:
        # At maximum lift the drifting slice extends outside its window.
        # Feather the ends so it never clips against a straight edge.
        rows = bytes(min(255,16*y,16*(h-y-1)) for y in range(h))
        fade = Image.frombytes('L',(1,h),rows).resize(depth.size,Image.Resampling.NEAREST)
        depth = ImageChops.multiply(depth,fade)
    tile = _volume(layer)
    return top, depth, tile.resize((tile.width,h),Image.Resampling.BILINEAR)


def _drift(tile, index, layer, t, wind, amount):
    # Interpolate between adjacent crops so even a near-calm day doesn't
    # tick by one pixel every few frames on the one-bit panel.
    x = (index*97 + layer*157 - t*wind*(1.7,3.1,5.2)[layer]) % _PERIOD
    left = int(x)
    a = tile.crop((left,0,left+400,tile.height))
    b = tile.crop((left+1,0,left+401,tile.height))
    cloud = Image.blend(a,b,x-left)
    if index == 2 and layer == 1:
        # Orographic lift. The same bank can hide the antenna tips,
        # break below them, then sink back toward the service decks.
        lift = 23*amount*sin(.16*t)
        y = floor(lift)
        a = cloud.crop((0,y,400,cloud.height+y))
        b = cloud.crop((0,y+1,400,cloud.height+y+1))
        cloud = Image.blend(a,b,lift-y)
    return cloud


@lru_cache(maxsize=16)
def _opacity(gain):
    return [round(p*gain) for p in range(256)]


def _beam(im, t, bank, top, strength, night):
    # Same five-second Fresnel sweep as living_bay.atmosphere. The sky
    # already has the direct fan; only droplets in its path scatter light.
    phase = tau*t/5
    x = round(182+191*sin(phase))
    reach = abs(x-182)
    if reach < 19:
        return
    y = round(61+9*cos(phase))-top
    h = round(3+reach*.078)
    fan = Image.new('L',bank.size)
    d = ImageDraw.Draw(fan)
    d.polygon([(182,59-top),(x,y-h),(x,y+h),(182,63-top)],255)
    fan = fan.filter(ImageFilter.GaussianBlur(3))
    light = ImageChops.multiply(bank,fan)
    im.paste(255,(0,top),light.point(_opacity(strength*(.85 if night else .65))))


def draw(im, index, t, weather, night):
    """Apply in place to a 400×240 L scene after vehicles, before camera/UI."""
    if not 0 <= index < len(_SLICES):
        return
    amount = getattr(weather,'fog',0) or 0
    if getattr(weather,'code',None) in (45,48):
        amount = max(.88,amount)
    if not amount > 0:
        return
    amount = min(1.,amount)
    east = getattr(weather,'wind',None) or 0
    wind = (1 if east >= 0 else -1) * (.8+min(40,abs(east))/18)
    visibility = getattr(weather,'visibility',None)
    # A low ceiling can coexist with good surface visibility. Then the
    # near streamers are sparse, even with a substantial elevated bank.
    low = .55 if visibility is None else min(1,max(0,1-visibility/7000))
    gains = (.49,.58+.22*low,.36+.32*low)
    tones = (94,139,113) if night else (177,232,204)
    for layer in range(3):
        top,depth,tile = _slice(index,layer)
        cloud = _drift(tile,index,layer,t,wind,amount)
        bank = ImageChops.multiply(cloud,depth)
        opacity = amount*gains[layer]
        im.paste(tones[layer],(0,top),bank.point(_opacity(opacity)))
        if index == 4 and layer == 0:
            _beam(im,t,bank,top,amount,night)
