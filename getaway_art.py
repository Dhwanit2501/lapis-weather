"""Wine country and the Boardwalk, drawn at one-bit display scale."""
from functools import lru_cache
from math import cos, sin, pi
from random import Random

from PIL import Image, ImageDraw

_SIZE = 400, 240
_CLEAR = 1  # Unused ink value; only the coverage mask sees this key.


def _grove(d, rng, x, y, width, height, light):
    d.ellipse((x-width,y-height,x+width,y+height), 0)
    for _ in range(width+5):
        u = rng.randint(-width, width)
        v = round(height * (1-(u/width)**2)**.5)
        a, b = x+u, y-rng.randint(-v, v)
        r = rng.randint(1, 2+height//3)
        d.ellipse((a-r,b-r,a+r,b+r), 0)
        if b < y:
            d.arc((a-r,b-r,a+r,b+r), 175, 260, light)
            d.point((a+1,b-r), light)


def _valley(d, rng, night):
    # Two interlocking watersheds. Long cuts pick out the folds of the hills.
    distant = 102 if night else 183
    sun = 132 if night else 235
    d.polygon([(0,89),(22,80),(41,83),(73,74),(95,82),(116,78),(141,88),
               (160,87),(188,96),(211,93),(235,99),(269,89),(285,91),
               (314,82),(328,84),(363,73),(377,78),(399,74),(399,140),(0,140)], distant)
    for x,y in ((73,74),(116,78),(160,87),(211,93),(269,89),(314,82),(363,73)):
        d.polygon([(x,y),(x-14,y+10),(x-11,y+10),(x-45,y+20),(x-20,y+7)],sun)
    d.polygon([(0,87),(40,95),(58,92),(97,102),(135,96),(169,107),(211,114),
               (252,105),(299,98),(334,88),(369,94),(399,88),(399,140),(0,140)],
              65 if night else 118)
    # Far hillside planted on the contour, behind a belt of trees.
    d.polygon([(0,104),(36,99),(114,115),(165,119),(221,116),(327,98),
               (399,110),(399,148),(0,148)],sun)
    for i in range(24):
        x = 223+i*5
        y = 117-min(i,21)*.84
        d.line([(x,y),(x+9+i*.6,y+4),(x+12+i*1.7,y+9),(x+i*3,y+23)],0)
    for x in range(0,402,4):
        y = round(119+4*sin(x*.036)+rng.uniform(-2,2))
        _grove(d,rng,x,y,6,rng.randint(2,5),distant)
    d.polygon([(0,117),(94,124),(188,126),(268,120),(399,125),(399,150),(0,150)],sun)
    for i in range(10):
        d.line((198+9*i,126,243+12*i,133),0)


def _estate(d, rng, night):
    wall, shade = (113,55) if night else (255,155)
    trim = 209 if night else 255
    # Three ranks of narrow cypress flank the bell tower.
    for x,h in ((50,37),(61,46),(72,30),(166,32),(186,46),(195,36),
                (212,27),(290,22),(298,30),(304,20)):
        base = 134 if x<220 else 129
        w = h//10
        top = base-h
        d.line((x,base,x,top),0,2)
        d.polygon([(x,top),(x+w,top+h//2),(x+w-1,base-7),(x,base-3),
                   (x-w,base-8),(x-w,top+h//2)],0)
        for j in range(4,h-7,2):
            a = x-min(w,j//4)+rng.randrange(2)
            d.line((a,top+j,a-1,top+j+1),trim)
            d.point((2*x-a+1,top+j+1),0)

    def roof(x,y,end,rise):
        d.polygon([(x,y),(x+rise+1,y-rise),(end-rise-1,y-rise),(end,y)],0)
        d.line((x+rise,y-rise+1,end-rise,y-rise+1),trim)
        for a in range(x+rise+2,end-rise,4):
            d.line((a,y-rise+3,a-3,y-2),shade)
        d.line((x,y+1,end,y+1),trim)
        d.line((x,y+2,end,y+2),0)

    def arch(a,y,w,h,lit):
        d.rounded_rectangle((a-1,y-1,a+w+1,y+h+4),w//2+1,trim)
        d.rounded_rectangle((a,y,a+w,y+h+4),w//2,0)
        if lit:
            d.rounded_rectangle((a+1,y+1,a+w-1,y+h-1),w//2,255)
            d.line((a,y+4,a+w,y+4),0)

    d.rectangle((79,111,175,136),0)
    d.rectangle((81,111,164,133),wall)
    d.rectangle((165,111,174,133),shade)
    roof(75,111,179,10)
    for a in range(84,160,10):
        arch(a,117,6,14,night and a%4)
    for a in (166,171):
        d.line((a,117,a,129),255 if night else 0,2)
    # Campanile in three-quarter view with louver, clock and vaulted entry.
    d.rectangle((105,88,133,136),0)
    d.rectangle((107,88,124,133),wall)
    d.rectangle((125,88,131,132),shade)
    d.polygon([(101,89),(117,77),(136,89)],0)
    d.line([(103,89),(117,78),(129,89)],trim)
    d.line((117,73,117,80),0)
    d.line((102,90,135,90),trim)
    d.line((104,91,133,91),0)
    for a in (109,117,126):
        arch(a,94,4,8,night)
    d.rectangle((104,103,134,105),0)
    d.line((106,104,132,104),trim)
    d.ellipse((111,107,119,115),255,0)
    d.line([(115,109),(115,111),(117,112)],0)
    arch(110,118,10,15,night)
    d.line((115,123,115,134),shade)
    d.line((126,109,126,130),0)
    d.rectangle((72,133,183,136),0)
    d.line((106,134,124,134),trim)
    for x in (2,11,24,37,52,60,69,76,93,148,159,171,184,193,206,218,225,235,275,284,293,307):
        _grove(d,rng,x,132,9,rng.randrange(3,7),trim)
    # Sunlit live oak and a smaller neighbour.
    for x,y,s in ((355,134,1),(322,132,.55),(17,135,.7)):
        joint = (x+2,y-round(14*s))
        d.polygon([(x-4,y),joint,(x+6,y)],0)
        for u,v,w in ((-23,21,13),(19,19,13),(4,27,16),(-10,30,12),(27,27,9),(-1,37,11)):
            a,b = x+round(u*s),y-round(v*s)
            d.line([joint,((x+a)//2,b+9),(a,b)],0,3)
            _grove(d,rng,a,b,round(w*s),round(8*s),trim)


def _vines(d, rng, night):
    # Foreshortened vine walls. Narrow gaps open onto a light farm lane.
    soil = 141 if night else 220
    sun = 193 if night else 255
    d.polygon([(0,131),(87,136),(174,135),(264,129),(399,127),(399,239),(0,239)],soil)
    for i in range(370):
        x,y = rng.randrange(400),rng.randrange(138,240)
        d.line((x,y,x+rng.randrange(5),y),0 if i%3 else sun)
    def vine(i,y):
        return round(162+(i*17+(-2 if i<0 else 2))*(1+(y-133)*.038)+.43*(y-133))
    rows = range(-11,17)
    for i in rows:
        y = round(133+3*cos(i*.22))
        a,b = vine(i,y),vine(i,252)
        d.polygon([(a-3,y),(a+4,y),(b+27,252),(b-17,252)],0)
        d.line((a-4,y,b-23,252),sun)
    for i in sorted(rows,key=abs,reverse=True):
        y = round(133+3*cos(i*.22))
        while y<258:
            r = 2+(y-132)//8
            a = vine(i,y)
            if -35<a<435:
                _grove(d,rng,a,y,r,max(1,r-2),sun)
            y += max(1, round(r/(1+abs(i)*.16)))
        for y in (140,155,181,224):
            x = vine(i,y)
            h = 5+(y-134)//4
            w = 1+h//8
            d.rectangle((x-w,y-h,x+w,y+3),0)
            d.line((x-w,y-h,x-w,y+2),sun)
            d.line((x-w,y-h,x+w,y-h),sun)


def _balloon(d, t, dark):
    x = round(190+6*sin(.44*t))
    y = round(18+4*sin(.63*t)+3*cos(.29*t))
    # Meridians taper to the skirt. An alternating belt wraps the envelope.
    profile = [(0,5),(2,11),(6,16),(12,20),(18,21),(23,21),(29,19),
               (35,15),(43,8),(48,5)]
    def gore(left,right,band,ink):
        d.polygon([(x+round(u*r),y+v) for u,rows in ((left,band),(right,band[::-1]))
                   for v,r in rows],ink)
    edges = (-1,-.83,-.53,-.19,.19,.53,.83,1)
    for i,(a,b) in enumerate(zip(edges,edges[1:])):
        gore(a,b,profile,0 if i%2==0 else (176 if i==5 else 255))
        for j in (3,4):
            gore(a,b,profile[j:j+2],255 if (i+j)%2 else 0)
    outline = [(x+u*r,y+v) for u,rows in ((-1,profile),(1,profile[::-1])) for v,r in rows]
    d.line(outline+[outline[0]],255 if dark else 0)
    for u in (-1,1):
        d.line((x+5*u,y+48,x+3*u,y+55),255 if dark else 0)
    d.rectangle((x-5,y+47,x+5,y+49),0)
    d.rectangle((x-4,y+54,x+4,y+59),0,255 if dark else 0)
    d.line((x-3,y+55,x+2,y+55),255)
    if dark and t%5<1.5:
        d.polygon([(x,y+53),(x-3,y+42),(x,y+38),(x+3,y+43)],255)


def _dipper(d, dark):
    # Wooden trestle bents follow the lift hill and first drop.
    profile = [(-5,116),(20,114),(76,90),(86,88),(94,89),(101,92),(109,100),
               (123,118),(129,121),(136,122),(146,116),(159,106),(166,104),
               (174,106),(183,115),(201,130)]
    heights = {}
    for (x,y),(a,b) in zip(profile,profile[1:]):
        for j in range(x,a+1):
            heights[j] = round(y+(b-y)*(j-x)/(a-x))
    for x in range(0,194,9):
        y = heights[x]
        d.line((x,y,x,141),0,2)
        d.line((x+1,y,x+1,140),255)
        for j in range(132,max(y,heights[x+9])+5,-12):
            d.line((x,j,x+9,j-12),0)
            d.line((x+9,j,x,j-12),0)
            d.line((x,j,x+9,j),0)
    for dy,width,ink in ((3,3,0),(2,1,255),(-2,1,0),(0,1,0),(-1,1,255)):
        d.line([(x,y+dy) for x,y in profile],ink,width)
    for x in range(0,196,4):
        y = heights[x]
        d.line((x,y-2,x,y+1),0)
        if dark:
            d.point((x,y-3),255)
    # Pennants and a train just cresting the first hill.
    for x in (52,72,120,161):
        y = heights[x]-14
        d.line((x,y,x,y+14),0)
        d.polygon([(x,y),(x+9,y+2),(x,y+5)],255 if dark else 0)
    for x in (78,86,94,102):
        y,b = heights[x]-3,heights[x+7]-3
        d.polygon([(x,y),(x,y-5),(x+6,b-5),(x+6,b)],0)
        d.line((x+1,y-2,x+5,b-2),255,2)
        if dark:
            d.line((x,y-5,x+5,b-5),255)
        d.ellipse((x,y-9,x+3,y-6),0)
        d.line((x+2,y-7,x+5,y-10),0)


def _palm(d,x,y,h):
    d.line([(x+4,y),(x+1,y+18),(x,142)],0,3)
    d.line((x+2,y+8,x-1,141),220)
    for u,v in ((-16,3),(-10,-6),(-5,11),(5,-7),(14,-3),(19,7),(10,12)):
        tip = (x+4+u,y+v)
        a,b = x+4+u//2,y+v//2-h
        d.polygon([(x+4,y),(a,b),tip,(a,b+4)],0)
        for j in range(1,8,2):
            k = a+(tip[0]-a)*j//8
            l = b+(tip[1]-b)*j//8
            d.line((k,l,k-1,l+3),0)


def _boardwalk(d, dark):
    _dipper(d,dark)
    for x,y in ((10,97),(284,90),(369,96),(384,89)):
        _palm(d,x,y,7)
    # The Casino's dome and twin cupolas beyond the midway.
    for x,w,y in ((302,7,112),(349,7,112),(326,16,102)):
        d.line((x,y-w-10,x,y),0)
        d.ellipse((x-2,y-w-4,x+2,y-w),0)
        d.ellipse((x-w,y-w,x+w,y+w),0)
        d.arc((x-w+2,y-w+2,x+3,y+w),181,300,255)
        d.arc((x-5,y-w+2,x+5,y+w),185,342,255)
        d.rectangle((x-w-1,y,x+w+1,139),0)
        d.line((x-w-2,y,x+w+2,y),255)
        for a in range(x-w+1,x+w-1,5):
            d.rounded_rectangle((a,y+3,a+2,y+13),1,255)
    d.rectangle((0,133,399,148),0)
    for x in (28,65,102,139,176,276,313,350,387):
        y = 111 if x in (28,276,387) else 120
        d.polygon([(x-19,132),(x,y),(x+19,132)],0)
        for a in (-14,-4,6):
            d.polygon([(x+a,131),(x,y+2),(x+a+5,131)],255)
        d.line((x-17,134,x+17,134),255)
        for a in range(x-15,x+16,6):
            d.rectangle((a,136,a+3,142),255 if dark else 195)
            d.line((a,139,a+3,139),0)
    d.line((0,144,399,144),255)
    d.rectangle((0,148,399,156),93 if dark else 223)
    d.line((0,149,399,149),0)
    for x in range(0,400,14):
        d.line((x,148,x+4,153),0)
        d.rectangle((x+4,147,x+6,154),0)
        d.line((x+6,153,x+11,148),0)
        d.line((x+2,155,x+9,155),0)
    for x in range(0,400,4):
        d.point((x,146),255)


def _wheel(d,t,dark):
    x,y = 226,94
    ink = 255 if dark else 0
    for r in (43,47):
        d.ellipse((x-r,y-r,x+r,y+r),outline=0,width=3)
        if dark:
            d.ellipse((x-r+1,y-r+1,x+r-1,y+r-1),outline=255)
    cabins = []
    def radial(r,angle):
        return x+round(r*cos(angle)), y+round(r*sin(angle))

    for i in range(16):
        a = i*pi/8 + t*.22
        cx,cy = radial(47,a)
        if dark:
            d.line([(x,y),(cx,cy)],0,3)
        d.line([(x,y),(cx,cy)],ink)
        for side in (-1,1):
            d.line([radial(21,a),radial(43,a+side*pi/8)],ink if dark and cy<y else 0)
        cabins.append((cx,cy))
    for u in (-1,1):
        d.line((x+u*20,143,x,y),0,6)
        d.line((x+u*20,143,x,y),255,2)
    d.ellipse((x-9,y-9,x+9,y+9),0,255)
    d.ellipse((x-6,y-6,x+6,y+6),255)
    d.ellipse((x-3,y-3,x+3,y+3),0)
    for a,b in cabins:
        d.rounded_rectangle((a-5,b-1,a+5,b+8),3,0,255 if dark else 0)
        d.rectangle((a-3,b+1,a+3,b+4),255)
        d.line((a,b+1,a,b+4),0)
        d.line((a-2,b+6,a+2,b+6),255)


@lru_cache(maxsize=6)
def _plate(index,night,storm):
    layer = Image.new('L',_SIZE,_CLEAR)
    d = ImageDraw.Draw(layer)
    if index==18:
        rng = Random(1882)
        _valley(d,rng,night or storm)
        _estate(d,rng,night)
        _vines(d,rng,night)
    elif index==19:
        _boardwalk(d,night or storm)
    else:
        raise ValueError('getaway landscape index must be 18 or 19')
    return layer


_MASK = [0 if i==_CLEAR else 255 for i in range(256)]


def getaway(index,t,night,storm):
    """Return a fresh luminance layer and binary coverage mask at t seconds."""
    layer = _plate(index,night,storm).copy()
    draw = _balloon if index==18 else _wheel
    draw(ImageDraw.Draw(layer), t, night or storm)
    return layer, layer.point(_MASK)


