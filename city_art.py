"""Two San Francisco engravings. Open sky and water are painted downstream."""
from functools import lru_cache
from math import sin, sqrt
from random import Random

from PIL import Image, ImageDraw

from urban_art import _cypress, _foliage


_CLEAR = 1


def _column(d, x, top, base, light):
    # Flutes set into a tapered shaft; stepped plinth and Ionic scrolls.
    d.rectangle((x-4,top,x+4,base),0)
    d.polygon([(x-2,top+4),(x+1,top+4),(x+2,base-5),(x-3,base-5)],light)
    d.line((x,top+5,x,base-5),0)
    d.line((x-2,top+5,x-3,base-5),255)
    d.rectangle((x-6,top,x+6,top+2),0)
    for u in (x-4,x+4):
        d.ellipse((u-2,top,u+2,top+4),light,0)
        d.point((u,top+2),0)
    d.line((x-3,top+3,x+2,top+3),255)
    d.rectangle((x-5,base-4,x+5,base),0)
    for offset in (4,2):
        d.line((x-4,base-offset,x+3,base-offset),light)


def _gallery(d, side, light):
    # Compress the bays as the wings turn behind the rotunda.
    xs = [214+side*u for u in (48,65,85,108,133,161,192,223)]
    ys = (99,98,95,91,86,81,76,71)
    for x,y in zip(xs,ys):
        _column(d,x-side*6,y+11,134,118)
        _column(d,x,y+10,136,light)
        # Flower boxes and pairs of bowed figures along the parapet.
        d.rectangle((x-6,y-4,x+6,y+2),0)
        d.line((x-6,y-3,x+5,y-3),255)
        for s in (-1,1):
            u=x+4*s
            d.ellipse((u-1,y-9,u+1,y-6),0)
            d.line((u,y-6,u+s,y-2),0,3)
            d.line((u-1,y-6,u+s-1,y-3),light)
    for a,b,y,z in zip(xs,xs[1:],ys,ys[1:]):
        d.polygon([(a,y),(b,z),(b,z+10),(a,y+10)],0)
        for h in (1,4,5,8):
            d.line((a,y+h,b,z+h),light if h!=1 else 255)
        for i in range(0,abs(b-a),4):
            x=a+side*i
            v=y+round((z-y)*i/abs(b-a))
            d.line((x,v+3,x,v+6),0)
            d.point((x,v+7),255)


def _rotunda(d, night, storm):
    light = 219 if night else 255
    stone = 113 if night else 169 if storm else 219
    # Low copper dome, curved seams and the little stepped crown.
    d.ellipse((169,38,259,108),0)
    for y in range(40,72):
        w=round(43*sqrt(1-((y-74)/35)**2))
        d.line((214-w,y,214+w,y),72 if night else 111)
        d.line((215-w,y,214+w//3,y),129 if night else 172)
        for u in (-.94,-.73,-.42,-.05,.36,.70,.93):
            a=214+round(w*u)
            d.point((a,y),0)
            d.point((a-1,y),light)
    d.arc((169,38,259,108),186,354,255 if night or storm else 0)
    for w,y in ((12,38),(9,36),(6,34)):
        d.rectangle((214-w,y,214+w,y+2),0)
        d.line((215-w,y+1,212+w,y+1),light)
    # Recessed drum and projecting ring of coffers.
    d.rectangle((165,69,263,91),0)
    for x in range(168,262,6):
        d.rectangle((x,69,x+3,75),stone)
        d.line((x+1,71,x+1,73),0)
    for h,w in ((67,46),(76,51),(79,49),(89,47)):
        d.rectangle((214-w,h,214+w,h+2),0)
        d.line((215-w,h+1,213+w,h+1),light)
    for x in range(168,262,4):
        d.line((x,82,x+1,83),light)
        d.point((x,86),light)
    # An arch within the arch: a dark vaulted soffit against the far garden.
    for x,r,y,c in ((214,29,112,stone),(214,26,112,0),(211,20,116,125),
                    (211,18,117,0),(211,16,117,231 if not night else 174)):
        d.pieslice((x-r,y-r,x+r,y+r),180,360,c)
        d.rectangle((x-r,y,x+r,134),c)
    d.arc((186,84,242,140),180,360,255)
    d.arc((190,88,238,136),180,360,light)
    for a in range(194,238,5):
        h=round(sqrt(24**2-(a-214)**2))
        d.line((a,113-h,a-1-(a-214)//6,117-h+h//8),106)
    d.polygon([(210,84),(218,84),(216,94),(212,94)],light,0)
    d.line((214,86,214,90),0)
    # A second ring of columns lies in shade beyond the arch.
    for x in (199,224):
        d.rectangle((x-3,111,x+3,135),0)
        d.line((x-2,112,x-2,133),light)
        d.line((x-3,114,x+2,114),light)
        d.line((x+1,117,x+1,133),115)
    for x in (169,179,188,240,249,259):
        d.rectangle((x-5,89,x+5,103),0)
        d.ellipse((x-4,91,x+3,99),stone)
        d.ellipse((x-2,93,x+1,97),0)
        d.line((x-5,101,x+4,101),255)
        _column(d,x,102,136,stone if x in (169,249) else light)
    for x in (160,234):
        d.rectangle((x,136,x+34,139),0)
        d.line((x+1,137,x+32,137),light)


def _palace(d, night, storm):
    rng=Random(1515)
    light=159 if night else 216 if storm else 255
    for x in range(0,410,9):
        _foliage(d,rng,x,124+rng.randrange(-7,4),13,rng.randint(9,18),125)
    d.rectangle((0,132,399,144),0)
    for s in (-1,1):
        _gallery(d,s,light)
    _rotunda(d,night,storm)
    for x,top in ((109,91),(300,86),(335,77),(87,73),(32,84),(372,70)):
        skew=rng.randint(-4,4)
        d.polygon([(x-6,136),(x-4,top+10),(x+skew,top),(x+5,top+16),(x+6,136)],0)
        for y in range(top+4,130,5):
            _foliage(d,rng,x+round(skew*(130-y)/50),y,min(4,(y-top)//4),5,121)
    for x in range(0,405,7):
        y=136 if 162<x<265 else rng.randint(128,137)
        _foliage(d,rng,x,y,8,3 if y==136 else 7,light)
    _cypress(d,rng,16,141,61,20,light)
    _cypress(d,rng,392,138,86,-12,light)
    for x in range(0,400,9):
        d.line((x,141,x+rng.randrange(4,10),141),light)
        d.line((x+4,143,x+7,143),128)


def _lagoon(d,t,night,storm,wildlife=True):
    # Broken reflections; leave most of the lagoon for the common sea pass.
    for x in (8,22,53,81,106,129,149,169,180,188,240,249,259,279,299,322,347,375,392):
        for j in range(4+x%6):
            y=145+j*2+(j*x%3)
            u=x+round((2+j*.6)*sin(j*9+x+t*(2.7 if storm else 1.35)))
            w=6-j//2
            d.line((u-w,y,u+w,y),236 if night and 150<x<277 else 0)
    if not wildlife:
        return
    # Two mute swans, necks bobbing out of phase, with trailing wakes.
    for k in range(2):
        x=round((163+t*3.8-k*40)%452)-25
        y=163+k*7+round(sin(t*1.8+k))
        # Brief glassy patch of water cut out by the bow wave.
        d.ellipse((x-17,y-7,x+14,y+2),0)
        d.line((x-18,y-4,x-12,y-4),255)
        d.line((x+10,y-2,x+16,y-2),255)
        for i in range(3):
            u=x-11-i*6+round(2*sin(t*3+i))
            d.line((u-6,y+2+i,u+5,y+2+i),255 if night else 0)
        d.line((x-12,y+1,x+10,y+1),0)
        d.polygon([(x-11,y-6),(x-6,y-5),(x-2,y-7),(x+5,y-5),(x+8,y-2),
                   (x+4,y),(x-6,y),(x-9,y-2)],255,0)
        d.line([(x-7,y-4),(x-4,y-3),(x+1,y-4)],0)
        h=y-14+round(sin(t*1.2+k))
        neck=[(x+5,y-3),(x+8,y-6),(x+6,h+4),(x+7,h+1),(x+10,h+1)]
        d.line(neck,0,5,joint='curve')
        d.line(neck,255,3,joint='curve')
        d.point((x+9,h+1),0)
        d.line((x+11,h+1,x+14,h+3),0,2)
        d.line((x-6,y+3,x+5,y+3),255)
        d.line((x-3,y+4,x+4,y+4),0)


# The four characters of the Grant Avenue dedication, read from the right.
_PLAQUE = (
    ('   #  #  ', '  #   #  ', '  #    # ', ' #  #   #', '#  #     ', '   #  #  ', '  #    # ', ' #  #### ', ' ####  # '),
    (' #  #    ', '  # #    ', ' ######  ', '   #  #  ', '  ###### ', '  #    # ', ' ########', '# # # # #', '  # # # #'),
    ('#########', '   #     ', '   #     ', '   # #   ', '   #  #  ', '   #   # ', '   #     ', '   #     ', '   #     '),
    (' ####### ', '    #    ', '    #    ', '#########', '    #    ', '   # #   ', '  #   #  ', ' #     # ', '#       #'),
)


def _roof(d,x,y,w,h,light,major=False):
    # Flared tiled eaves. The ridge is shorter than the eaves; the ribs fan
    # outward and kick up at the corners. y is the lowest drip edge.
    ridge=w//2
    def edge(u):
        return y-round(h*.62*(abs(u)/w)**5)
    points=[(x+u,edge(u)) for u in range(-w,w+1)]
    d.polygon(points+[(x+ridge,y-h),(x-ridge,y-h)],0)
    for u in range(-w,w+1,4):
        a=round(u*.5)
        d.line([(x+a,y-h+2),(x+round(u*.67),y-h//2),
                (x+u,edge(u)-2)],light if abs(u)<w*.74 else 0)
    d.line([(a,b+1) for a,b in points],0,3)
    d.line(points,255)
    d.line((x-ridge-3,y-h,x+ridge+3,y-h),0,4)
    d.line((x-ridge-3,y-h-1,x+ridge+3,y-h-1),light)
    for s in (-1,1):
        a=x+s*w
        b=edge(w)
        d.line([(a+s*3,b-6),(a,b-1),(a-s*5,b+3),(a-s*13,b+6)],0,3)
        d.line([(a+s*2,b-6),(a,b-2),(a-s*6,b+2),(a-s*12,b+4)],light)
        d.line([(a,b-1),(a-s*9,b-1),(x+s*ridge,y-h)],0,3)
        d.line([(a,b-2),(a-s*9,b-2),(x+s*ridge,y-h-1)],light)
        d.line((x+s*(ridge+3),y-h,x+s*(ridge+5),y-h-4),0,3)
        if major:
            # Two dragons facing a pearl of wisdom on the ridge.
            v=y-h-2
            def crest(coords,c=0,width=1):
                d.line([(x+s*dx,v+dy) for dx,dy in coords],c,width)
            crest([(39,-7),(36,-2),(27,-6),(21,-2),(14,-8),(7,-8)],0,5)
            crest([(9,-7),(16,-6),(21,-1),(27,-5),(36,-1),(40,-6)],255)
            crest([(12,-8),(17,-13),(16,-8),(21,-10)],0,2)
            crest([(6,-6),(10,-5),(12,-7)],0,2)
            crest([(26,-6),(23,-10),(30,-6),(31,-8)])
            d.point((x+s*10,v-9),255)
    if major:
        d.ellipse((x-4,y-h-13,x+4,y-h-5),0)
        d.ellipse((x-2,y-h-12,x+2,y-h-8),255)
        d.line([(x-3,y-h-12),(x,y-h-17),(x+3,y-h-12)],0,2)


def _streetscape(d,night,storm):
    rng=Random(1907)
    light=201 if night else 255
    # A distant hillside of shops behind the archway.
    for x in range(88,345,7):
        y=122+rng.randint(-5,6)
        d.rectangle((x,y,x+6,142),77 if night else 175)
        d.line((x,y,x+6,y),light)
        for b in range(y+3,142,4):
            for a in (x+1,x+4):
                d.point((a,b),255 if night else 0)
    pavement=62 if night else 116 if storm else 162
    d.rectangle((0,142,399,239),pavement)
    for x in (0,399):
        d.polygon([(x,142),(213,142),(x,216)],0)
        d.line((x,217,213,142),light,2)
        d.line((x,209,213,142),light)
    # Lamplight broken up on wet pavement, then a striped crosswalk and
    # the center line, widening toward the viewer down Grant Avenue.
    if night or storm:
        for k in range(48):
            y=151+(k*13)%77
            offset=round((y-142)*.83+5*sin(k*3))
            x=213+(-offset if k%2 else offset)
            w=2+k%6
            d.line((x-w,y,x+w,y),light if k%3 else 0)
    for i in range(-5,6):
        x=213+10*i
        d.polygon([(x-3,165),(x+3,165),(x+4+i*3,172),(x-4+i*3,172)],
                  146 if night else 239)
    for i in range(4):
        y=144+i*i*6
        d.line((213,y,213,y+i*i*2+1),light,1+i//2)
    for s in (-1,1):
        # Staggered bay windows, balcony rails, awnings and shadowed stores.
        for i,(u,w,y) in enumerate(((10,11,120),(21,17,107),(38,20,83),
                                    (58,25,93),(83,35,67),(118,40,88),
                                    (158,47,48),(205,24,27))):
            x=213+s*u
            z=x+s*w
            a,b=sorted((x,z))
            base=142+u//5
            face=71 if night else 138 if storm else (224,178,245)[i%3]
            d.rectangle((a,y,b,base),0)
            d.rectangle((a+1,y+2,b-3,base-11),face)
            d.line((a-2,y-1,b+1,y-1),light)
            d.line((a-2,y,b+1,y),0)
            floor=8+2*i
            for v in range(y+5,base-floor-9,floor):
                for p in range(a+3,b-5,4+i):
                    d.rectangle((p,v,p+i+1,v+floor-6),0)
                    if night and rng.randrange(3):
                        d.rectangle((p+1,v+1,p+i,v+floor-7),255)
                    d.line((p,v+3,p+i+1,v+3),0 if night else face)
                d.rectangle((a-2,v+floor-4,b+2,v+floor-2),0)
                d.line((a-2,v+floor-3,b+2,v+floor-3),light)
                if i>3:
                    d.line((a-2,v+floor-10,b+2,v+floor-10),0,2)
                    for p in range(a,b,3):
                        d.line((p,v+floor-10,p,v+floor-4),0)
            for p in range(a+3,b-4,6):
                d.rectangle((p,base-10,p+3,base-2),light if night else 115)
            d.polygon([(a,base-18),(b,base-18),(b+4,base-11),(a-4,base-11)],0)
            for p in range(a,b,5):
                d.line((p,base-17,p+s*3,base-12),light,2)
            d.line((a-3,base-11,b+3,base-11),light)
        # Stacked pagoda galleries, set back from the gate itself.
        x=213+s*152
        y=104 if s<0 else 100
        d.line((x,y-62,x,y-30),0,2)
        for k in range(3):
            r=11+k*4
            v=y-35+k*19
            d.rectangle((x-r,v,x+r,v+19),0)
            for u in range(x-r+2,x+r-1,5):
                d.rectangle((u,v+3,u+2,v+12),light)
                d.line((u,v+7,u+2,v+7),0)
            _roof(d,x,v,r+10,13,light)


def _beam(d,x,y,w,h,light):
    d.rectangle((x-w,y-4,x+w,y+h),0)
    d.line((x-w,y+2,x+w,y+2),light)
    for u in range(x-w+2,x+w-1,5):
        d.line((u,y+4,u+2,y+4),255)
        d.point((u+1,y+5),light)
    for v in (7,h-2):
        d.line((x-w,y+v,x+w,y+v),light)
    for s in (-1,1):
        u=x+s*(w-4)
        for j in range(3):
            a=u-j*s*4
            b=y+h-4+j*4
            d.rectangle((a-5,b,a+5,b+3),0)
            d.line((a-4,b+1,a+4,b+1),light)


def _lion(d,x,s,light):
    # Inward-facing stone guardian with a curled mane and raised forepaw.
    d.rectangle((x-10,160,x+10,169),0)
    d.rectangle((x-8,162,x+8,167),light)
    d.line((x-6,164,x+6,164),0)
    d.ellipse((x-7,148,x+7,160),light,0)
    for a,b in ((0,144),(-4,142),(0,141),(4,142),(-5,146),(-5,150)):
        u=x+a*s
        d.ellipse((u-3,b-3,u+3,b+3),0)
        d.arc((u-2,b-2,u+2,b+2),190,350,light)
    d.ellipse((x-4,143,x+6,151),light,0)
    d.line((x+2*s,146,x+4*s,146),0,2)
    d.line((x,149,x+6*s,149),0)
    d.line((x-2*s,151,x+s,158),0,2)
    u=x+6*s
    d.ellipse((u-3,154,u+3,160),light,0)
    d.point((u,157),0)


def _gate(d,night,storm):
    _streetscape(d,night,storm)
    light=212 if night else 255
    stone=119 if night else 171 if storm else 241
    def pillar(x,top):
        d.rectangle((x-6,top,x+6,164),0)
        d.rectangle((x-5,top,x+1,161),stone)
        d.line((x-4,top,x-4,162),255)
        d.line((x+4,top,x+4,157),light)
        for y in (top+6,top+11,top+17,150,155,161):
            d.rectangle((x-8,y,x+8,y+3),0)
            d.line((x-7,y+1,x+6,y+1),light)

    for s in (-1,1):
        x=213+s*71
        pillar(213+s*94,111)
        _beam(d,x,103,33,13,light)
        _roof(d,x,103,41,17,light)
        _lion(d,213+s*106,-s,stone)
        pillar(213+s*48,98)
    _beam(d,213,73,61,26,light)
    for a in (162,245):
        d.rectangle((a,84,a+19,94),light)
        d.rectangle((a+1,85,a+18,93),0)
        for x in (a+5,a+14):
            d.polygon([(x,86),(x+4,89),(x,92),(x-4,89)],light)
            d.ellipse((x-1,88,x+1,90),0)
    _roof(d,213,73,72,21,light,True)
    d.rectangle((185,76,241,97),0)
    d.rectangle((186,77,240,96),outline=255)
    d.rectangle((188,79,238,94),outline=light)
    for k,glyph in enumerate(_PLAQUE):
        for j,row in enumerate(glyph):
            for i,pixel in enumerate(row):
                if pixel=='#':
                    d.point((191+k*12+i,82+j),255)


def _lantern(d,x,y,r,dx,dark):
    h=r+2
    d.line((x,y,x+dx,y+r),0,2)
    x+=dx
    y+=2*r+1
    d.rectangle((x-r//2,y-h-1,x+r//2,y+h+1),0)
    d.ellipse((x-r,y-h,x+r,y+h),255 if dark else 172,0,2)
    d.line((x-1,y-h+2,x-1,y+h-2),255,2)
    if r>=6:
        for u in (-1,1):
            d.arc((x-3,y-h+1,x+3,y+h-1),65+u*90,115+u*90,0)
        d.line((x-3,y+h+1,x+3,y+h+1),255)
        d.line((x-3,y-h-1,x+3,y-h-1),255)
    d.line((x,y+h+2,x+dx,y+h+r),255 if dark else 0,2)
    d.point((x+dx,y+h+r+1),0)


def _festival(d,t,night,storm):
    for s in (-1,1):
        # Sagging cords along either side of the gate. Wind reaches the
        # nearest silk globes first, then travels towards Grant Avenue.
        def position(u):
            return 213+s*(82+u),round(66+u*.10+23*sin(u*.021))
        pts=[position(u) for u in range(140)]
        if night:
            d.line(pts,255,3)
        d.line(pts,0)
        for i,u in enumerate((17,43,74,108,137)):
            x,y=position(u)
            dx=round((4 if storm else 1.8)*sin(t*(2.7 if storm else 1.5)+.55*i+s))
            _lantern(d,x,y,5+i,dx,night or storm)
    for i,x in enumerate((185,241)):
        dx=round((3 if storm else 1.4)*sin(t*1.8+i))
        _lantern(d,x,99,7,dx,night or storm)


@lru_cache(maxsize=8)
def _plate(index,night,storm):
    image=Image.new('L',(400,240),_CLEAR)
    if index==13:
        _palace(ImageDraw.Draw(image),night,storm)
    elif index==15:
        _gate(ImageDraw.Draw(image),night,storm)
    else:
        raise ValueError('city index must be 13 or 15')
    return image


def city(index,t,night,storm,wildlife=True):
    """Return a fresh luminance layer and binary L coverage at time t (seconds)."""
    image=_plate(index,bool(night),bool(storm)).copy()
    if index==13:
        _lagoon(ImageDraw.Draw(image),t,night,storm,wildlife)
    else:
        _festival(ImageDraw.Draw(image),t,night,storm)
    return image,image.point(lambda v: 0 if v==_CLEAR else 255)

