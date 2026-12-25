"""Powell & Hyde, cut directly at panel resolution. 1 denotes unprinted sky."""
from functools import lru_cache
from math import sin
from random import Random

from PIL import Image, ImageDraw

from daily_motion import flow, lights_out, lit

_SKY = 1


def _street(d, night, dark, off, lamps):
    rng = Random(27)
    # A glimpse of the opposite shore between the buildings.
    d.polygon([(0,105),(28,101),(44,102),(78,94),(100,98),(285,102),
               (322,91),(400,100),(400,145),(0,145)], 70 if night else 176)
    d.rectangle((0,110,399,129), 176 if night else 255)
    for x in range(0,400,4):
        y = rng.randint(111,119)
        d.line((x,y,x+rng.randint(1,7),y), 255 if night else 84)
    for x in range(0,400,6):
        y = rng.randint(115,122) - max(0,x-242)//7
        d.rectangle((x,y,x+7,139),0)
        d.rectangle((x+1,y+1,x+5,134),48 if night else 192)
        for a in (x+2,x+4):
            d.line((a,y+2,a,y+4),255 if night and lit(x,y,off) else 0)
    # Pavement, granite curb, then two rails flanking the cable slot.
    d.polygon([(0,122),(400,138),(400,240),(0,240)],48 if night else 184)
    for i in range(360):
        x,y = rng.randrange(400),rng.randrange(138,240)
        d.line((x,y,x+rng.randrange(6),y+1),rng.choice((0,255)))
    for y in (145,153,163,176,193,217):
        d.line((0,y+11,400,y-25),0)
        d.line((0,y+12,400,y-24),255)
    for y in (49,72,96,146,187,224):
        d.line((8,122,400,122+y),0,5 if y!=72 else 7)
        d.line((8,121,400,121+y),255,2)
        d.line((8,125,400,125+y),255)
    d.polygon([(202,134),(400,133),(400,156),(202,139)],0)
    d.line((202,135,400,152),255,3)
    # Projecting bays with transoms, scalloped cornices and shop awnings.
    for i,(x,w,top,base) in enumerate([(257,22,106,135),(279,24,98,137),
                 (303,27,91,139),(330,34,84,143),(364,42,80,149),(-3,32,85,131),
                 (29,22,96,128)]):
        face = (80,48,104)[i%3] if night else (224,160,255)[i%3]
        end = x+w-1
        d.rectangle((x,top,end,base),0)
        d.rectangle((x+2,top+3,end-4,base-10),face)
        d.rectangle((x-2,top,end+1,top+3),0)
        d.line((x-1,top+1,end,top+1),255)
        for a in range(x+1,end-1,3):
            d.line((a,top+3,a,top+5),0)
        for b in range(base-12,top+14,-13):
            for a in range(x+3,end-5,6):
                d.rectangle((a,b-9,a+4,b-1),0)
                if night and rng.randrange(3) and lit(a,b,off):
                    d.rectangle((a+1,b-8,a+3,b-2),255)
                d.line((a,b-6,a+3,b-6),0 if night else 255)
            d.line((x+1,b,end-3,b),255)
            d.line((x,b+1,end-2,b+1),0)
        for a in range(x+1,end-6,4):
            d.polygon([(a,base-11),(a+2,base-11),(a,base-7),(a-2,base-7)],255)
        for a in range(x+2,end-5,7):
            d.rectangle((a,base-5,a+4,base-1),255 if dark and lit(a,base,off) else (32 if off else 120))
        d.line((x,base,end,base),255)
    # Telegraph lines sag across the hill; porcelain caps catch the light.
    for x,y,b in ((64,91,126),(311,85,143)):
        d.line((x,y-4,x,b),0,3)
        d.line((x-1,y-3,x-1,b),255)
        for h in (y,y+5):
            d.line((x-8,h,x+8,h),0,2)
            for a in (x-7,x-3,x+4,x+7):
                d.line((a,h-2,a,h),0)
                d.point((a,h-2),255)
    for k in (0,5):
        d.line([(0,80+k),(34,87+k),(57,90+k),(114,94+k),(224,88+k),
                (304,84+k),(348,85+k),(400,81+k)],192 if dark else 0)
    d.line([(71,88),(102,87),(137,82),(185,69),(247,47),(258,27),(269,0)],
           208 if dark else 0)
    d.line([(311,85),(295,84),(270,80),(247,71)],160 if dark else 0)
    # Fluted cast-iron street lamp.
    for x,y,b,r in [(349,95,148,5),(282,108,138,3),(43,106,131,3)]:
        d.line((x,y,x,b),0,4)
        d.line((x-1,y,x-1,b),255)
        d.rectangle((x-3,b-8,x+3,b),0)
        d.line((x-2,b-7,x-2,b-2),255)
        d.ellipse((x-r-1,y-r-2,x+r+1,y+r),255,0)
        d.line((x-r,y-r,x+r,y-r),0)
        d.line((x-3,y+r+2,x+3,y+r+2),0,2)
        d.line((x,y-r-4,x,y-r-1),0)
        if lamps:
            for i in range(3):
                w = (3-i)*r
                d.line((x-w,b+3+i*2,x+w,b+3+i*2),218-i*36)


def _rider(d, x, y, r, cap=False):
    d.ellipse((x-r,y-r,x+r,y+r+1),0)
    d.polygon([(x-r,y+r),(x+r,y+r),(x+2*r,y+2*r),(x+2*r,y+4*r),
               (x-2*r,y+4*r),(x-2*r,y+2*r)],0)
    d.line((x+r-1,y,x+r-2,y+r-1),255)
    if cap:
        d.rounded_rectangle((x-r-1,y-r-2,x+r+1,y-2),2,0)
        d.line((x-r,y-3,x+r,y-3),255)
        d.line((x,y-2,x+r+3,y-2),0,2)
        d.line([(x-r,y+r+1),(x,y+2*r+1),(x+r,y+r+1)],255)


def _side(d, night, car):
    # Perspective lines run back to the crest at the left of the street.
    d.polygon([(83,88),(174,57),(179,168),(83,141)],0)
    d.polygon([(86,93),(172,72),(172,126),(86,121)],255 if night else 208)
    for x in (85,95,107,121,138,157):
        y = 92-(x-85)//4
        d.line((x,y,x,120),0,3)
        d.line((x+2,y+2,x+2,119),255)
        d.line((x,y+7,x+6,y-2),0,2)
    for x,y,r in [(101,108,3),(114,105,4),(131,105,4),(153,101,5)]:
        if car == '12' and x == 114:
            continue
        _rider(d,x,y,r,cap=car == '28' and x == 153)
    # Enclosed saloon, open bench, brass grab rails and running board.
    d.polygon([(84,117),(176,122),(176,163),(84,139)],0)
    d.line((85,118,174,123),255,2)
    d.line((85,135,173,154),255)
    d.line((85,139,173,160),255,2)
    for x in range(86,122,3):
        d.line((x,121+(x-86)//16,x,132+(x-86)//5),144)
    d.line((85,132,122,140),255)
    d.line((85,121,122,123),255)
    for x in (124,141,161):
        y = 125+(x-124)//14
        d.line((x,y,x,142+(x-124)//5),255,2)
        d.line((x-2,81-(x-124)//4,x-2,y-4),0,4)
        d.line((x-3,81-(x-124)//4,x-3,y-3),255)
        d.line((x+3,y+2,x+12,y+4),192)
        d.line((x+3,y+5,x+12,y+7),192)
    d.line((80,141,174,166),0,5)
    d.line((80,140,174,165),255)
    for x,y,r in ((96,143,4),(108,146,5),(148,157,7),(163,161,7)):
        d.ellipse((x-r,y-r,x+r,y+r),0)
        d.arc((x-r+2,y-r+2,x+r-2,y+r-2),70,195,208)
    # Raised clerestory and long overhanging eave.
    d.polygon([(79,86),(93,79),(188,43),(210,56),(180,68),(79,94)],0)
    d.line((90,81,188,44),255)
    d.line((80,86,183,49),255)
    d.line((81,91,175,63),255)
    for x in range(91,171,8):
        y = 87-round((x-91)*.34)
        d.line((x,y,x+4,y-1),208,2)


# Five-pixel enamel lettering survives conversion to the one-bit panel.
_GLYPHS = {'P':'75544','O':'75557','E':'74747','L':'44447',
           'H':'55755','Y':'55222','D':'65556','2':'71747','6':'74757',
           '1':'26227','8':'75757','3':'71717'}


def _letter(d,x,y,word,scale=1):
    for c in word:
        if c == 'W':
            d.line([(x,y),(x,y+4),(x+2,y+2),(x+4,y+4),(x+4,y)],255)
            x += 6
            continue
        for i,row in enumerate(_GLYPHS[c]):
            for j in range(3):
                if int(row) & (4>>j):
                    a,b=x+j*scale,y+i*scale
                    d.rectangle((a,b,a+scale-1,b+scale-1),255)
        x += 4*scale+1


def _destination(d, x, y):
    _letter(d,x,y,'POWELL')
    d.rectangle((x+32,y+2,x+34,y+3),255)
    _letter(d,x+38,y,'HYDE')


def _front(d, dark, car):
    # The curved double roof, with a pair of polished gongs.
    d.rounded_rectangle((171,59,257,163),7,0)
    d.polygon([(178,60),(187,45),(237,43),(246,46),(262,61)],0)
    d.line((241,45,259,59),255)
    d.rounded_rectangle((181,43,246,69),10,0)
    d.arc((182,44,245,60),185,355,255,2)
    d.line((183,51,244,51),255)
    for x in range(186,244,8):
        d.rectangle((x,54,x+5,58),255 if dark else 179)
    for x,y in ((194,43),(232,43)):
        d.rectangle((x-3,y-2,x+3,y+4),0)
        d.ellipse((x-5,y-9,x+5,y+1),0)
        d.arc((x-4,y-8,x+4,y),170,332,255,2)
        d.line((x-6,y-1,x+6,y-1),0,3)
        d.line((x-5,y-1,x+5,y-1),255)
        d.line((x,y-11,x,y-8),0,2)
    d.rounded_rectangle((163,59,265,71),5,0)
    d.line((166,61,262,61),255,2)
    d.line((165,67,263,67),255)
    d.rounded_rectangle((181,61,246,76),3,0,255)
    _destination(d,186,66)
    for x in (171,250):
        d.ellipse((x,69,x+6,75),255,0)
        if not dark:
            d.ellipse((x+2,71,x+4,73),0)
    # Varnished sash windows and the gripman's peaked uniform cap.
    d.rectangle((174,78,254,122),255)
    for x in (175,202,229):
        d.rounded_rectangle((x,79,x+24,118),5,0)
        d.rounded_rectangle((x+3,82,x+21,118),4,255 if dark else 163)
        d.line((x+1,86,x+1,116),255)
        d.line((x+2,89,x+22,89),0,2)
        d.line((x+6,86,x+17,86),255)
        if x!=202:
            for k in (0,4):
                d.line((x+6+k,104,x+14+k,92),255,2)
            d.line((x+4,114,x+19,114),0,2)
    _rider(d,213,102,6,True)
    d.line((220,120,223,107),0,2)
    d.line((220,107,225,107),0,2)
    d.line((220,113,223,114),255,2)
    d.line((218,103,219,103),255)
    d.point((214,97),255)
    d.line((172,119,256,119),0,2)
    # Two recessed wooden panels frame the brass headlamp.
    d.rectangle((171,123,257,158),0)
    d.rectangle((174,124,254,154),255,255)
    d.rectangle((175,125,253,153),0)
    for x in (177,231):
        d.rounded_rectangle((x,127,x+20,151),3,0,255)
        if x == 177:
            _letter(d,x+3,134,car,2)
        else:
            d.ellipse((x+4,133,x+16,145),0,255)
            d.line((x+6,139,x+14,139),255)
            d.line((x+8,136,x+12,136),255)
            d.line((x+8,142,x+12,142),255)
    if car in ('12', '23'):
        d.line((176,121,252,121),255)
        d.line((176,155,252,155),255)
        d.line((166,64,180,64),255)
        d.line((247,64,262,64),255)
    for x in range(200,230,4):
        d.line((x,127,x,151),128)
    d.ellipse((201,127,227,153),0)
    d.ellipse((203,128,225,150),0,255,2)
    d.ellipse((207,132,221,146),255 if dark else 192,255)
    d.arc((209,134,219,144),165,303,255,2)
    for x in (168,260):
        d.rounded_rectangle((x-2,99,x+2,151),2,0)
        d.line((x,101,x,149),255)
        for y in (102,148):
            d.line((x-1,y,x+1,y),255)
    d.rounded_rectangle((166,156,262,164),3,0)
    d.line((169,157,259,157),255,2)
    d.line((168,162,260,162),255)
    for x in (176,189,239,252):
        d.point((x,160),255)
    # Slatted lifeguard fender beneath the front platform.
    d.polygon([(177,164),(251,164),(258,174),(184,174)],0)
    for x in range(181,251,5):
        d.line((x,166,x+3,171),255)
    d.line((183,173,256,173),255)


@lru_cache(maxsize=6)
def _plate(night, dark, off, lamps):
    layer = Image.new('L',(400,240),_SKY)
    _street(ImageDraw.Draw(layer),night,dark,off,lamps)
    return layer,layer.point(lambda p: 0 if p==_SKY else 255)


@lru_cache(maxsize=8)
def _coach(night, dark, car):
    layer = Image.new('L',(282,178),_SKY)
    d = ImageDraw.Draw(layer)
    d.polygon([(77,142),(165,173),(257,176),(279,169),(135,137)],0)
    _side(d,night,car)
    _front(d,dark,car)
    return layer,layer.point(lambda p: 0 if p==_SKY else 255)


# Project the whole coach as one rigid engraving. The fender follows the
# rails from (8,122); the long side comes through after the cab passes.
_FLEET = ('26','12','26','28','23')
_INTERVAL = 41
_CONTRAST = [min(255,max(0,2*v-128)) for v in range(256)]


def _approach(layer, mask, age, car, night, dark):
    a = age/1.5
    x = 214+12*a+.014*a**3
    scale = (x+110)/324
    if scale <= 0:
        return
    y = 174+(x-214)*.25
    left, top = x-214*scale, y-174*scale
    x0 = max(0,int(left+75*scale))
    y0 = max(0,int(top+30*scale))
    x1 = min(400,int(left+282*scale)+1)
    y1 = min(240,int(top+178*scale)+1)
    if x1<=x0 or y1<=y0:
        return
    sprite,alpha = _coach(night,dark,car)
    sprite = sprite.copy()
    d = ImageDraw.Draw(sprite)
    # Pixel-hint the tiny route sign while it is near native size. A
    # half-pixel shift would otherwise break up its one-dot letter strokes.
    hint = .9 <= scale <= 1.25
    if hint:
        d.rectangle((185,65,244,72),0)
    for pane in (175,229):
        u = pane+8+round(4*sin(age*.8+pane))
        d.line((u,110,u+8,98),128 if dark else 255,2)
    if age%7 < 1:
        r = round(6*sin((age%7)*3.14))
        d.line((207-r,132,207+r,132),255)
        d.line((207,132-r,207,132+r),255)
    if dark and x>-40:
        street = ImageDraw.Draw(layer)
        for i in range(9):
            u = round(x+scale*(17+6*i+3*sin(age*1.8+i)))
            v = round(y+scale*(4+i*2))
            street.line((u,v,u+round(7*scale),v),255)
    # Keep the fractional origin even as the clipped bounding box changes.
    # Rounding position and size separately makes the roof wobble by a pixel.
    size = x1-x0,y1-y0
    affine = (1/scale,0,(x0-left)/scale,0,1/scale,(y0-top)/scale)
    ink = sprite.transform(size,Image.Transform.AFFINE,affine,
                           Image.Resampling.BILINEAR).point(_CONTRAST)
    if hint:
        _destination(ImageDraw.Draw(ink),round(x)-x0-28,round(top+68.5*scale)-y0-2)
    coverage = alpha.transform(size,Image.Transform.AFFINE,affine)
    layer.paste(ink,(x0,y0),coverage)
    mask.paste(255,(x0,y0,x1,y1),coverage)


def cable_car(t, night, storm, *, when=None, traffic=True):
    """Return independent luminance and coverage plates at time t in seconds."""
    dark = bool(night or storm)
    base,sky_mask = _plate(bool(night),dark,lights_out(when,night),night and when is not None)
    layer,mask = base.copy(),sky_mask.copy()
    # Stagger arrivals so the next car is already climbing the hill when
    # the last one leaves. Change the roster only outside the viewport.
    if not traffic or (when is not None and when.hour < 6):
        _approach(layer,mask,0,_FLEET[0],night,dark)
        return layer,mask
    interval = (50,47,_INTERVAL,38)[flow(when)]
    trip, age = divmod(t,interval)
    for offset in (1,0):
        car = _FLEET[(int(trip)+offset)%len(_FLEET)]
        _approach(layer,mask,age-offset*interval,car,night,dark)
    return layer,mask
