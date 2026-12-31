"""Seasonal fieldwork for the twenty California engravings, in plate coordinates.

In one-bit ink, live pasture is a dark fine hatch and standing straw catches
light. Cache only the plantings, never the sky, traffic or a frame of motion.
"""
from functools import lru_cache
from math import pi, sin
from random import Random

from PIL import Image, ImageDraw, ImageFilter

from california import landscape_station


# Patches of grass between trail and cliff, on either side of a switchback,
# etc. Each is translucent so the original engraved cuts and shadows survive.
_SLOPES = {
    0: (((0,158),(34,169),(90,196),(131,220),(65,203),(0,189)),
        ((282,202),(335,167),(399,144),(399,179),(359,178),(317,192))),
    1: (((0,195),(174,186),(399,173),(399,203),(312,196),(132,211),(0,220)),),
    2: (((75,161),(106,154),(144,141),(182,138),(149,149),(163,154),(117,167)),
        ((194,150),(233,141),(265,139),(306,160),(270,165),(245,165),(244,157)),
        ((0,163),(100,178),(138,184),(115,196),(156,197),(197,181),
         (310,168),(399,159),(399,185),(267,195),(159,218),(0,188))),
    3: (((132,116),(154,104),(191,84),(223,73),(244,76),(269,80),(302,89),
         (327,91),(351,86),(328,93),(298,97),(263,92),(231,95),(187,107)),),
    4: (((179,145),(214,144),(303,148),(349,136),(399,117),(399,136),
         (358,140),(323,152),(298,156),(257,153),(221,160)),),
    9: (((4,118),(47,122),(80,122),(122,135),(116,141),(74,135),(23,135)),
        ((217,174),(243,157),(281,146),(329,122),(353,117),(399,118),
         (399,125),(337,130),(310,149),(271,154))),
    12: (((0,52),(16,58),(28,68),(63,81),(91,94),(60,95),(40,99),(19,98),(0,106)),
         ((309,99),(326,87),(358,81),(369,73),(392,70),(399,66),
          (399,91),(372,100),(341,96),(319,102),(309,106))),
    14: (((85,142),(100,128),(137,119),(176,108),(164,125),(122,138)),),
    17: (((0,143),(32,156),(63,166),(87,164),(133,176),(158,181),(83,180),(0,168)),),
    18: (((0,92),(39,97),(44,112),(0,110)),
         ((216,113),(290,100),(326,92),(315,100),(281,115),(218,121))),
}

# Flower banks: x, y, run, rise, mature stem height. Short runs mark pockets
# among rocks; keep the forest walk, water, rails and moving cars clear.
_BANKS = {
    0: ((0,166,74,27,11),(290,202,108,-51,13)),
    1: ((1,202,162,-9,8),(220,193,177,-10,10)),
    2: ((0,171,110,15,10),(268,175,129,-12,11)),
    3: ((144,111,78,-18,5),(233,92,69,2,4),(317,116,79,-38,6)),
    4: ((111,159,38,-8,6),(226,157,76,-5,7),(327,151,70,-22,7)),
    5: ((2,175,91,6,11),(99,157,42,-2,6),(294,179,103,-7,11)),
    6: ((276,217,119,-34,11),),  # grasses along the Embarcadero pilings
    7: ((89,161,35,-38,7),(284,114,41,54,6),(123,174,49,-4,6),
        (215,142,28,0,5),(22,202,36,-23,10),(348,175,48,27,11)),
    9: ((4,133,46,0,5),(241,163,65,-18,5),(331,130,66,-7,5),
        (246,181,66,-11,8)),
    10: ((1,165,79,11,9),(86,182,62,12,8),(294,186,101,-25,9)),
    11: ((1,158,118,22,9),(268,181,125,-29,9)),
    12: ((0,95,41,-3,6),(321,99,73,-13,7)),
    13: ((1,136,137,0,7),(271,137,126,-4,7)),
    14: ((99,137,66,-16,4),(266,120,45,4,5)),
    17: ((0,151,47,15,13),(48,173,51,3,8),(104,180,38,-1,5)),
}

# Deciduous understory and street plantings only. Never strip the redwoods,
# Monterey cypress, palms or Sierra pines of their evergreen silhouettes.
_TREES = {
    0: ((380,168,31),), 1: ((21,172,45),(375,158,39)),
    2: ((47,160,37),(357,158,40)), 5: ((64,170,45),(295,166,38)),
    7: ((48,181,39),(369,189,49)), 8: ((8,131,31),),
    10: ((71,172,43),(340,170,52)), 11: ((50,163,43),(100,173,31),(371,158,44)),
    13: ((49,137,40),(352,135,34)), 14: ((287,120,22),),
    15: ((42,179,48),(370,181,54)), 18: ((24,129,30),(365,128,32)),
}


def _grass(d, r, bank, spring, green, light):
    x0, y0, run, rise, height = bank
    for u in range(0,run,3):
        x = x0 + u
        y = y0 + round(rise*u/run) + r.randrange(-2,3)
        h = r.randint(height//2,height)
        a = x+r.randint(-2,3)
        tone = light-r.randrange(34)-green*12
        d.line((x-2,y-h//2,x,y,a,y-h), (tone,185))
        if green >= 3:
            d.line((x,y,x+3,y-h//2-1), (48,230))
        if spring and r.randrange(12) < 2+green:
            # Poppies and lupine spikes, dark centers in a scalloped rim.
            b = y-h
            if height > 7 and u%4 == 0:
                for j in range(4):
                    d.line((a-1+j%2,b-j,a+1-j%2,b-j),(light,255))
            else:
                w = 2 if height > 6 else 1
                d.ellipse((a-w-1,b-w-1,a+w+1,b+w+1),(0,249))
                d.line((a-w,b,a+w,b),(light,255),2)
                d.line((a,b-w,a,b+w),(light,255),2)
                d.point((a,b),(16,255))
        elif green <= 1 and u%2:
            d.line((a,y-h,a+3,y-h-2),(tone,228),2)


def _tree(d, r, tree, month, light):
    x,y,h = tree
    def at(u,v):
        return x+round(u*h/40), y-round(v*h/40)
    # A forked trunk and smaller alternating spurs; a little backlight on
    # one edge makes the skeleton visible against dark conifers in winter.
    crown = []
    for side in (-1,1):
        for u,v in ((3,40),(11,36),(18,29),(16,20)):
            u *= side
            v += r.randrange(-3,4)
            a,b = (u//2,v-9)
            path = [at(0,0),at(-1,10),at(1,v//2),at(a,b),at(u,v-4),at(u,v)]
            d.line(path,(0,255),3 if h>30 else 2)
            d.line(path,(light,224))
            d.line([at(a,b),at(u+side*2,b+3),at(u+side*5,v-6)],(light,215))
            d.line([at(u,v-4),at(u-side*4,v-1)],(light,230))
            crown.append(at(u,v))
    if month in (12,1,2):
        return
    fall = month in (9,10,11)
    for a,b in crown:
        w = h//6
        for j in range(8 if month!=11 else 3):
            u,v = a+r.randint(-w,w), b+r.randint(-w,w)
            radius = r.randint(2,max(2,w-1))
            box = (u-radius,v-radius,u+radius,v+radius-1)
            leaf = (r.randrange(94,188)*light//252) if fall else 10
            d.ellipse(box,(leaf,255),(0,255))
            d.arc(box,182,262,(light,244))
            if month in (3,4,5,10) and j%2:
                d.line((u-1,v,u+1,v),(light,255),2)


def _leaves(d, trees, t, light):
    # Loose leaves rock downward from the crown, independently of gusts.
    for i,(x,y,h) in enumerate(trees):
        for j in range(2):
            p = (t/(4.8+i+j)+.48*j+.23*i)%1
            angle = p*13+i+j
            a = x+round(h*((j-.5)*.61+.22*sin(angle)+p*.24))
            b = y+round(h*(p-.85)-2*sin(2*angle))
            w = 2+round(sin(angle*1.7))
            slope = round(2*sin(angle))
            d.line((a-w,b-slope,a+w,b+slope),4,4)
            d.line((a-w,b-slope,a+w,b+slope),light,2)


def _vineyard(d, r, month, light, green, *, margin=0):
    # Match getaway_art._vines' perspective and existing posts. In winter
    # open the space between canes and restore the wires and bare spurs.
    bare = month in (12,1,2)
    if bare:
        d.polygon([(0,129),(margin,132),(118+margin,137),(259+margin,132),
                   (399+margin,129),(399+2*margin,128),(399+2*margin,239),(0,239)],
                  (light-34-green*8,229))
    rows = range(-19,24) if margin else range(-11,17)
    for i in rows:
        def row(y):
            return margin+round(162+(i*17+(-2 if i<0 else 2))*(1+(y-133)*.038)+.43*(y-133))
        if bare:
            for offset in (0,7,12):
                d.line((row(135),135-offset//4,row(280),280-offset*3), (19,243))
            for y in (140,155,181,224):
                a = row(y)
                h = 5+(y-134)//4
                d.line((a,y+2,a,y-h),(0,255),2+h//9)
                d.line((a-1,y,a-1,y-h),(light,232))
                for side in (-1,1):
                    w = side*h//3
                    d.line((a,y-h//2,a+w,y-h*2//3,a+w+side,y-h),(0,255),2)
            continue
        for y in range(137,241,3):
            x = row(y)
            if not -10<x<410+2*margin:
                continue
            w = 1+(y-133)//25
            if month in (3,4,5):
                # Mustard blooming in the alleys, not on the trellis.
                a = x+7+(y-133)//4 + r.randint(-w,w)
                d.line((a,y,a-1,y-2*w),(35,211))
                d.line((a-1-w,y-2*w,a+w-1,y-2*w),(light,255),2)
            elif month in (9,10,11):
                for j in range((2,4,1)[month-9]):
                    a = x+r.randint(-3*w,3*w)
                    b = y+r.randint(-w,w)
                    shade = light-r.randrange(0,96)
                    d.polygon([(a-w,b-1),(a,b-w),(a+w,b-1),(a,b+w)],(shade,235))
                    d.line((a-1,b,a,b+w),(32,185))
            else:
                # Deep summer canopy, broken into short runs of sunlit leaf.
                d.line((x-w,y,x+w,y-w),(light-64,195),w)


def _bridalveil(im, t, night, storm, terrain):
    # Match the lip and wind shear in yosemite_art. River flow is a regional
    # runoff cue, not a measurement of Bridalveil Fall. Do not repaint the river.
    gauge = getattr(terrain,'gauge',None)
    flow = .6 if gauge is None else min(1.,gauge.value/2200)
    wind = (9 if storm else 4)+2*sin(t*1.7)
    d = ImageDraw.Draw(im)
    light = 202 if night else 255
    profile = []
    for y in range(93,145,5):
        p = (y-93)/51
        x = 310-3*sin(pi*p)-wind*p*p
        profile.append((x,y,p,3+flow*2+(8+flow*6)*p*p))
    for i in range(8+round(5*flow)):
        s = (i%2*2-1)*(i+1)/13
        phase = i*4+t*4
        points = [(round(x+s*w+p*sin(phase-p*15)),y) for x,y,p,w in profile]
        d.line(points,light if i<5 else light-38-i%4*21,2 if i<5 else 1)
    for j in range(32):
        p = (t*(1+flow*.5)+j*.618)%1
        x = round(310-wind+sin(j*2.3)*(5+11*p))
        y = round(144+j%4-9*sin(pi*p))
        d.line((x,y,x+1,y),light if j%3 else 140)


@lru_cache(maxsize=24)
def _plantings(index, month, night, green, snow):
    layer = Image.new('LA',(400,240))
    d = ImageDraw.Draw(layer)
    light = 178 if night else 252
    spring = month in (3,4,5)
    if not snow:
        if index in _SLOPES:
            # Soften the foot of the near slopes as they recede into shade.
            # Preserve sharp trail edges on the carved, distant hillsides.
            mask = Image.new('L',layer.size)
            hills = ImageDraw.Draw(mask)
            for polygon in _SLOPES[index]:
                hills.polygon(polygon,144)
            if index in (0,1,2,17):
                mask = mask.filter(ImageFilter.BoxBlur(3))
            layer.paste((light-12-green*26,255),(0,0,400,240))
            layer.putalpha(mask)
        for bank in _BANKS.get(index,()):
            _grass(d,Random(bank[0]+index*401),bank,spring,green,light)
        if index == 18:
            _vineyard(d,Random(1828),month,light,green)
        if index in (16,19):
            # Boardwalk railing boxes and hanging baskets on the pier.
            spots = (280,306,336,362,392) if index==16 else (11,48,106,147,291,334,364,396)
            y = 125 if index==16 else 145
            for x in spots:
                d.polygon([(x-7,y),(x+7,y),(x+5,y+5),(x-5,y+5)],(0,255),(light,237))
                _grass(d,Random(x),(x-6,y,14,0,6),spring,green,light)
    for tree in _TREES.get(index,()):
        _tree(d,Random(tree[0]),tree,month,light)
    box = layer.getbbox()
    if box:
        return box, layer.crop(box).split()


def draw(im,index,when,t,night,kind,weather,options,tilt,terrain=None):
    """Apply the plantings and share their growth state with the wide lens."""
    if not 0 <= index < 20 or not getattr(options,'seasons',True):
        return
    month = when.month
    if getattr(terrain,'index',None) != index or not getattr(options,'memory',True):
        terrain = None
    # A wet week outlasts a shower. Do not let a distant home station green
    # the Sierra, or stale terrain from a different scene color these hills.
    moisture = max(getattr(terrain,'soil',0.), .45*getattr(terrain,'wet',0.))
    if (getattr(options,'memory',True) and
            getattr(weather,'station',None) == landscape_station(index)):
        moisture = max(moisture,.45*(getattr(weather,'wet',0.) or 0.))
    flush = (4,5,5,4,2,1,0,0,0,1,2,3)[month-1]
    green = min(6,flush+round(5*moisture))
    snow = kind == 'snow' or getattr(terrain,'depth',0.) > 1
    result = _plantings(index,month,night,green,snow)
    if result:
        box,(ink,mask) = result
        im.paste(ink,box,mask)
    if month in (9,10,11) and not snow and index in _TREES:
        _leaves(ImageDraw.Draw(im),_TREES[index],t,184 if night else 250)
    if index==11 and month in (3,4,5):
        _bridalveil(im,t,night,kind=='storm',terrain)
    return month,green,snow
