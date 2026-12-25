"""Looking down Market Street from the Twin Peaks overlook."""
from functools import lru_cache
from math import sin, pi, dist
from itertools import accumulate
from bisect import bisect_right
from random import Random
from PIL import Image, ImageDraw

from daily_motion import flow, lights_out, lit

SIZE = (400,240)
ROAD = [(106,196),(124,181),(167,170),(207,162),(214,157),(207,153),
        (173,150),(139,148),(128,145),(130,142),(146,138),(181,134),(208,132)]
MILES = list(accumulate((dist(a,b) for a,b in zip(ROAD,ROAD[1:])), initial=0))


def _panorama(d,rng,night,off):
    # Oakland Hills on the far side of the bay.
    ridge=[(0,91),(26,85),(44,86),(50,83),(65,85),(99,79),(111,82),
           (119,81),(139,86),(157,82),(174,87),(198,83),(216,86),
           (249,84),(267,90),(302,86),(322,82),(345,85),(373,80),(399,86)]
    d.polygon(ridge+[(399,239),(0,239)],75 if night else 163)
    d.line(ridge,184 if night else 0)
    d.rectangle((0,94,399,111),105 if night else 255)
    for j in range(70):
        x,y=rng.randrange(400),rng.randrange(95,106)
        d.line((x,y,x+rng.randrange(1,10),y),238 if night else 93)
    # Tiny Bay Bridge disappearing into the East Bay.
    for x in (271,304,337,370):
        d.line((x,85,x,103),0,2)
        d.line((x,85,x,92),237)
        d.line([(x+i,86+round(8*sin(pi*i/33))) for i in range(34)],0)
        for i in range(4,32,5):
            d.line((x+i,86+round(8*sin(pi*i/33)),x+i,95),0)
    d.line((264,96,399,96),0,2)
    d.line((264,95,399,95),255)
    # The Financial District, with a tapering pyramid and the rounded crown
    # of Salesforce Tower. The long diagonal cuts in the grid form Market St.
    for x in range(68,299,6):
        y = rng.randint(92,104)-int(11*max(0,1-abs(x-211)/55))
        d.rectangle((x,y,x+5,110),0)
        d.line((x+1,y+1,x+1,106),118 if night else 255)
    d.polygon([(182,103),(190,57),(198,103)],0)
    d.polygon([(184,100),(190,65),(190,100)],255)
    if night:
        d.line([(182,103),(190,57),(197,101)],255)
    d.line((190,54,190,64),224 if night else 0)
    d.rectangle((184,80,195,85),0)
    d.line((185,80,190,80),255)
    for x,w,y in [(145,10,81),(158,11,76),(171,9,83),(198,8,77),(208,12,68),
                  (223,16,53),(240,9,80),(251,12,72),(268,10,83),(280,9,91),
                  (179,10,89),(193,10,86),(215,12,87),(237,10,91),(260,11,87)]:
        if x==223:
            d.rounded_rectangle((x,y-8,x+w,108),radius=8,fill=0,outline=255 if night else 0)
            d.arc((x+2,y-6,x+w-2,y+5),181,355,255)
            d.line((x+3,y-1,x+w-3,y-1),255)
        else:
            d.rectangle((x+2,y-2,x+w-2,y),0)
        d.rectangle((x,y,x+w,108),0)
        d.line((x+1,y,x+w-2,y),255)
        if night:
            d.line((x,y,x,105),190 if x==223 else 131)
            d.line((x+w,y,x+w,105),65)
        if not night:
            d.rectangle((x+1,y+1,x+w-4,108),244)
        for j in range(y+3,106,3):
            if night:
                for i in range(x+2,x+w-1,3):
                    if rng.random()<.72 and lit(x,j,off):
                        d.line((i,j,i+1,j),255)
            else:
                d.line((x+1,j,x+w-3,j),0)
                d.point((x+w-2,j),255)
    # Terraced rows of sunlit roofs and paired windows on the residential hills.
    for row in range(7):
        x=-8
        while x<400:
            y=104+row*5+round(2.5*sin(x*.049+row*.48))+rng.randint(-2,1)
            w=rng.randrange(4+row//2,9+row)
            d.rectangle((x,y,x+w,y+9),0)
            d.line((x,y,x+w-2,y),rng.choice((111,211,255)) if night else 255)
            if not night:
                d.rectangle((x+1,y+1,x+w-3,y+4),rng.choice((118,190,238)))
            for i in range(x+2,x+w-1,3):
                if not night or (rng.randrange(3) and lit(x,y,off)):
                    d.line((i,y+2,i,y+3),255 if night else 0)
            x+=w
    for x in range(0,460,43):
        d.line((x-59,138,213+(x-213)*.36,106),0,2)
    d.polygon([(133,141),(215,103),(218,103),(148,141)],0)
    for x in (137,147):
        d.line((x,141,216,104),255)
    d.line((154,137,216,104),255)


def _hills(d,rng,night):
    def slope(path,shade):
        d.polygon(path+[(399,239),(0,239)],shade)
    slope([(0,111),(27,118),(46,120),(70,118),(87,120),(120,133),(144,134),
           (170,130),(200,129),(231,134),(256,136),(303,122),(344,113),
           (373,112),(399,117)],0)
    grass=90 if night else 169
    d.polygon([(0,116),(48,121),(80,121),(139,138),(166,132),(201,131),(131,147),
               (104,139),(76,136),(21,137)],grass)
    d.polygon([(191,184),(240,157),(280,146),(327,122),(352,117),(399,117),
               (399,125),(337,130),(311,149),(271,154)],grass)
    for j in range(120):
        x=rng.randrange(246,400)
        y=round(147-0.25*(x-246)+rng.randrange(2,17))
        d.line((x,y,x+rng.randrange(1,7),y-1),rng.choice((0,0,0,216)))
    for j in range(25):
        x=245+j*7
        y=round(141-0.22*(x-245)+5*sin(x*.047))
        r=rng.randrange(2,6)
        d.ellipse((x-r,y-r,x+r,y+r),0)
        d.arc((x-r,y-r,x+r,y+r),206,300,203)
    # Thin contour cuts along the saddle make the pass legible at night.
    for path in ([(149,140),(188,135),(213,134),(227,135),(248,139)],
                 [(217,152),(241,150),(257,143),(285,140),(292,135)],
                 [(214,170),(235,164),(265,159),(277,153)],
                 [(96,151),(114,155),(134,154),(165,157),(176,159)],
                 [(219,176),(259,165),(290,162),(319,150)]):
        d.line(path,180 if night else 236)
    # The near switchback: dark asphalt, two bright edges and a dashed center.
    for pen in range(3):
        for j,(a,b) in enumerate(zip(ROAD,ROAD[1:])):
            width=max(3,15-j*2) if j<6 else max(2,8-j//2)
            d.line([a,b],(0,245,0)[pen],width+3-pen*2,joint='curve')
    for x,y in [(162,163),(187,159),(204,155),(147,137),(131,140)]:
        d.line((x,y-3,x,y+1),0,3)
        d.line((x,y-3,x,y+1),255)
    for j in range(3):
        (x,y),(u,v)=ROAD[j:j+2]
        for k in range(0,8,3):
            d.line([(x+(u-x)*s/8,y+(v-y)*s/8) for s in (k,k+1)],255)
    slope([(0,137),(39,140),(93,155),(129,173),(147,182),(179,186),
           (225,174),(253,165),(293,160),(334,142),(399,138)],0)
    for j in range(85):
        x=rng.randrange(400)
        if 116<x<240: continue
        y=round(148+min(x,400-x)*.20+rng.randrange(13))
        d.line((x,y,x+rng.randint(1,5),y-rng.randrange(2,6)),rng.choice((100,190,253)))


def _lookout(d):
    # Cast-metal binocular viewer and the overlook railing.
    for x in (14,57,100,337,379):
        y=139+x//6 if x<120 else 159-(x-337)//6
        d.rectangle((x,y,x+3,y+36),0)
        d.line((x,y,x,y+25),255)
    for x,y,u,v in [(0,137,116,156),(312,162,399,148)]:
        for k in (0,11):
            d.line((x,y+k,u,v+k),0,5)
            d.line((x,y+k-1,u,v+k-1),255)
    d.rectangle((70,126,81,176),0)
    d.line((72,130,72,173),255)
    d.rounded_rectangle((67,125,84,140),radius=4,fill=0,outline=255)
    d.rounded_rectangle((61,92,89,126),radius=11,fill=0,outline=255)
    d.polygon([(64,94),(75,88),(90,91),(96,97),(97,109),(89,113),(70,108)],0,255)
    d.ellipse((85,94,99,108),0,255)
    d.arc((88,97,96,105),190,320,255,2)
    for k in (0,10):
        d.ellipse((57+k,97,67+k,108),0,255)
        d.arc((59+k,99,65+k,106),205,335,255)
    d.line((65,113,68,119,78,121),255,2)
    d.rectangle((71,111,79,115),255)
    d.line((73,113,77,113),0)
    d.ellipse((83,113,90,120),0,255)
    d.line((87,120,92,128),255,2)


@lru_cache(maxsize=5)
def _view(night,off):
    im=Image.new('L',SIZE,1)
    d=ImageDraw.Draw(im)
    rng=Random(3027)
    _panorama(d,rng,night,off)
    _hills(d,rng,night)
    _lookout(d)
    return im,im.point([255,0]+[255]*254)


def twin_peaks(t,night,storm,*,when=None,traffic=True):
    base,mask=_view(night,lights_out(when,night))
    if not traffic:
        return base.copy(),mask.copy()
    busy=flow(when)
    im=base.copy()
    d=ImageDraw.Draw(im)
    for n in range((1,2,3,6)[busy]):
        u=(t*.025+n*(.165 if busy==3 else .33))%1
        x=round(214-63*u)
        y=round(105+31*u)
        d.point((x,y),255 if night else 0)
    for j in range((1,1,2,3)[busy]):
        u=(t*.045+j*(1/3 if busy==3 else .5))%(2.5 if busy==0 else 1)
        if u>=1: continue
        s=u*MILES[-1]
        i=bisect_right(MILES,s)-1
        progress=(s-MILES[i])/(MILES[i+1]-MILES[i])
        x,y=(round(a+(b-a)*progress) for a,b in zip(ROAD[i],ROAD[i+1]))
        if y>180: continue
        d.rectangle((x-3,y-3,x+3,y),0)
        d.line((x-2,y-3,x+2,y-3),191 if night or storm else 255)
        if night or storm:
            dx=1 if ROAD[i+1][0]>ROAD[i][0] else -1
            d.line((x+dx*4,y-1,x+dx*7,y-1),128)
        d.line((x-2,y-1,x-1,y-1),255)
        d.line((x+1,y-1,x+2,y-1),255)
    return im,mask.copy()
