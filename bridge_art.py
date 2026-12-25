"""Native-resolution ink plates for both suspension bridges and distant hills."""
from functools import lru_cache
import math
import random
from PIL import Image, ImageDraw, ImageFilter

SIZE = (400, 240)

def field(seed, size, octaves):
    rng = random.Random(seed)
    out = None
    for w,h,amount in octaves:
        layer = Image.frombytes('L', (w,h), rng.randbytes(w*h)).resize(size, Image.Resampling.BICUBIC)
        out = layer if out is None else Image.blend(out,layer,amount)
    return out


@lru_cache(None)
def terrain():
    img=Image.new('L',SIZE,255)
    d=ImageDraw.Draw(img)
    rng=random.Random(16)
    for j,(height,shade) in enumerate([(131,179),(141,94),(148,38)]):
        pts=[]
        for x in range(400):
            val=math.sin(x*.035+j*2)*4+math.sin(x*.116+j*3)*1.8+math.sin(x*.013+j)*9
            y=height+val+rng.random()*1.7-max(0,82-x)*.21-max(0,x-310)*.15
            pts.append((x,round(y)))
        d.polygon(pts+[(400,159),(0,159)],fill=shade)
    for x in range(103,230,3):
        y=rng.randrange(136,146)
        d.rectangle((x,y,x+rng.randrange(1,4),153),fill=103)
    d.polygon([(174,143),(178,126),(180,143)],fill=85)
    return img


def quad(a,b,c,t):
    return round((1-t)**2*a+2*(1-t)*t*b+t*t*c)


@lru_cache(None)
def bridge():
    im=Image.new('RGBA',SIZE,(0,0,0,0))
    d=ImageDraw.Draw(im)
    ink=(0,0,0,255); light=(255,255,255,255)
    def ydeck(x):return round(143-.061*x)
    for shift in (0,1):
        for ax,ay,bx,by,control in [(-17,135,77,89,131),(77,89,239,23,148),(239,23,413,113,102)]:
            nodes=[]
            for u in range(bx-ax+1):
                f=u/(bx-ax)
                x=ax+u+round(shift*(5+(ax+u)*.067))
                y=quad(ay,control,by,f)+shift*2
                nodes.append((x,y))
                step=5 if x<155 else 9
                if x%step==0 and y<ydeck(x)-1 and (not shift or x>200):
                    d.line((x,y,x,ydeck(x)),fill=ink)
            d.line(nodes,fill=ink,width=1 if ax<0 or shift else 2)
    d.polygon([(0,142),(399,116),(399,132),(0,147)],fill=ink)
    for x in range(0,399,7):
        y=ydeck(x)
        d.line((x,y+2,x+3,y+5),fill=light)
        d.line((x+4,y+5,x+6,y+2),fill=light)
    d.line((0,142,399,117),fill=light)
    d.line((0,140,399,114),fill=ink,width=1)
    for x in range(0,400,9):
        y=round(140-.065*x)
        d.line((x,y,x,y+3),fill=ink)
    for x,y,w,bottom in [(77,87,10,155),(239,20,21,175)]:
        near=w>15
        r=4 if near else 2
        for col in (x,x+w):
            d.polygon([(col-r+1,y),(col+r-1,y),(col+r+1,bottom),(col-r-1,bottom)],fill=ink)
            d.line((col-r+1,y-3,col+r-1,y-3),fill=ink)
            d.rectangle((col-r+1,y-2,col+r-1,y+4),fill=ink)
            if near:
                d.line((col-r+2,y+1,col-r+1,bottom-5),fill=light)
                d.line((col+r-1,y+1,col+r-1,y+52),fill=light)
                d.line((col+1,y-2,col+1,y+8),fill=light)
                d.line((col-1,y-6,col-1,y-2),fill=ink)
        beams=(4,22,45,71,96,119,139) if near else (3,12,24,37,51)
        for n,off in enumerate(beams):
            yy=y+off
            h=5 if near else 2
            d.rectangle((x,yy,x+w,yy+h),fill=ink)
            if near:
                d.line((x+4,yy+1,x+w-4,yy+1),fill=light)
                if n < 2:d.line((x+4,yy+h,x+w-4,yy+h),fill=light)
                d.polygon([(x+2,yy+h),(x+7,yy+h),(x+2,yy+h+5)],fill=ink)
                d.polygon([(x+w-2,yy+h),(x+w-7,yy+h),(x+w-2,yy+h+5)],fill=ink)
        d.rectangle((x-r-2,bottom-6,x+w+r+2,bottom),fill=ink)
        d.line((x-r-1,bottom-5,x+w+r+1,bottom-5),fill=light)
        d.rectangle((x-r-6,bottom-2,x+w+r+7,bottom+2),fill=ink)
    return im.convert('L'),im.getchannel('A')


@lru_cache(None)
def shore():
    layer=Image.new('L',SIZE,255);d=ImageDraw.Draw(layer)
    rng=random.Random(7)
    d.polygon([(400,134),(388,136),(378,141),(375,147),(367,146),(359,150),(352,159),(345,162),
               (330,167),(325,173),(314,176),(307,185),(289,187),(278,197),(261,203),(248,215),(183,240),(400,240)],fill=0)
    for x in range(275,404,4):
        y=round(136+(400-x)*.498)+rng.randint(-4,4)
        d.ellipse((x-4,y-3,x+4,y+5),fill=0)
        if x>307 and rng.random()<.48:
            tall=rng.randint(4,17)
            d.line((x,y,x+2,y-tall),fill=0)
            for k in range(6):
                bx=x+rng.randint(-8,7);by=y-tall+rng.randint(-3,3)
                d.ellipse((bx-4,by-2,bx+4,by+2),fill=0)
    d.polygon([(0,155),(16,159),(27,161),(54,176),(65,178),(76,187),(95,189),(115,204),(143,221),(189,239),(0,240)],fill=0)
    for x in range(0,120,2):
        y=int(155+x*.42)+rng.randint(-4,3)
        d.ellipse((x-5,y-2,x+5,y+5),fill=0)
    return layer


def bolt_points(a,b,seed):
    rng=random.Random(seed); points=[a,b]
    for _ in range(4):
        out=[]
        for l,r in zip(points,points[1:]):
            x0,y0=l;x1,y1=r
            out.extend([l,(round((x0+x1)*.5+rng.uniform(-.44,.44)*(y1-y0)),round((y0+y1)*.5))])
        points=out+[points[-1]]
    return points


@lru_cache(None)
def strike(pos):
    pts=bolt_points((pos+15,35),(pos,151),pos)
    im=Image.new('L',SIZE);d=ImageDraw.Draw(im)
    for i,s in [(3,1),(6,-1),(9,1),(11,-1)]:
        x,y=pts[i]; end=(x+s*(37-i),y+32-i)
        branch=bolt_points((x,y),end,i)
        d.line(branch,fill=255,width=1)
        xx,yy=branch[8];d.line([(xx,yy),(xx+s*6,yy+2),(xx+s*11,yy+11)],fill=255)
    d.line(pts,fill=255,width=2)
    return im,im.filter(ImageFilter.MaxFilter(3)),im.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(9))



@lru_cache(maxsize=2)
def western_span(night):
    """A view west along the double-deck span toward downtown San Francisco."""
    im = Image.new('LA', SIZE, (0,0))
    d = ImageDraw.Draw(im)
    ink, key = (0,255), (255,255)
    r = random.Random(201)
    # A stepped skyline with landmark silhouettes, set back behind the piers.
    for level in range(2):
        x = -3
        while x < 400:
            w = r.randint(4,12)
            h = 16 + int(47 * math.exp(-((x-122)/64)**2))
            y = 153-r.randint(h//2,h)+level*13
            gray = ((37,7) if night else (149,57))[level]
            d.rectangle((x,y,x+w,158),fill=(gray,255),outline=ink)
            if r.random()<.4:
                d.line((x+2,y-4,x+2,y),fill=ink)
            for yy in range(y+3,154,4):
                for xx in range(x+2,x+w-1,3):
                    if r.random() < (.34 if night else .17):
                        d.point((xx,yy), fill=key)
            x+=w+1
    d.polygon([(132,153),(141,74),(147,152)],fill=ink)
    d.line((141,84,141,135),fill=key)
    d.rounded_rectangle((95,77,110,151),radius=8,fill=ink)
    for y in range(84,131,4):
        d.line((98,y,104,y),fill=key)
    d.line((0,155,400,155),fill=key)
    d.rectangle((0,156,399,158),fill=ink)
    # Far to near: rising piers and elliptical hanging cables.
    def deck(x):
        return round(146 - x*.105)
    piers=[(-21,118,5,154),(58,101,7,159),(138,81,10,162),
           (221,24,22,179),(436,77,28,188)]
    for a,b in zip(piers,piers[1:]):
        x0,y0,w0,_=a; x1,y1,w1,_=b
        for side in (0,1):
            left=x0+w0*side; right=x1+w1*side
            cable=[]
            for x in range(left,right+1):
                y=quad(y0+2,deck((left+right)/2)+15,y1+2,(x-left)/(right-left))
                cable.append((x,y))
                if not side and x%7==0:
                    d.line((x,y,x,deck(x)),fill=ink)
            d.line(cable,fill=ink,width=2 if x0>=138 and not side else 1)
    d.polygon([(0,144),(400,100),(400,119),(0,150)],fill=ink)
    for x in range(0,400,9):
        y=deck(x)
        d.line([(x,y+1),(x+4,y+5),(x+8,y+1)],fill=key)
        d.line((x,y-2,x,y-5),fill=ink)
        d.point((x,y-5),fill=key if night else ink)
    d.line((0,145,400,101),fill=key)
    d.line((0,150,400,115),fill=key)
    for x,y,w,bottom in piers[1:-1]:
        thick=4 if w>=20 else 2
        for col in (x,x+w):
            d.rectangle((col-thick,y,col+thick,bottom),fill=ink)
            d.line((col-thick+1,y+1,col-thick+1,bottom-2),fill=key)
            d.line((col,y-4,col,y),fill=ink)
            if night:d.point((col,y-4),fill=key)
        for yy in range(y+2,bottom-7,w+3):
            e=min(yy+w+3,bottom-2)
            d.line((x,yy,x+w,yy),fill=ink,width=thick)
            d.line((x,yy,x+w,e),fill=ink,width=thick-1)
            d.line((x+w,yy,x,e),fill=ink,width=thick-1)
            d.line((x+2,yy,x+w-2,yy),fill=key)
        d.rectangle((x-thick-4,bottom-5,x+w+thick+4,bottom+2),fill=ink)
        d.line((x-thick-2,bottom-4,x+w+thick+2,bottom-4),fill=key)
    # Timber pilings on the Embarcadero.
    for x in (304,318,332,352,375,392):
        y=184-round((x-304)*.27)
        d.rectangle((x,y,x+6,y+20),fill=ink)
        d.line((x,y,x+5,y),fill=key)
        d.line((x+1,y+3,x+1,y+12),fill=key)
    d.polygon([(259,215),(399,174),(399,239),(208,239)],fill=ink)
    d.line((260,215,399,174),fill=key)
    return im.split()
