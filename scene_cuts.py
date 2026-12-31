"""Six short, reversible scene changes for the monochrome compositor.

The moving edge covers the cut; neither exposure nor the palette is inverted.
All geometry is derived from elapsed time and fixed scene IDs.
"""
from functools import lru_cache
from math import sin, cos
from PIL import Image, ImageChops, ImageDraw
from wallpaper import SIZE
from weather_effects import SCREEN

SHORE={0,3,4,6,10,12,14,16,17,19,'mumbai','nyc','sydney','iceland','halfmoon',
       'mendocino','goa','sealink','somnath','maldives','malibu','carmel','sandiego','fjords','ushuaia','valdes'}
CITY={1,6,7,8,15,'nyc','london','tokyo','dubai','oldcity','paris','bigben',
      'singapore','amsterdam','hongkong','bengaluru','sanjose','oakland',
      'obelisco','colon','puertomadero'}


def choose(old,new,conditions,opts):
    a,b=(getattr(v,'key',v) for v in (old,new))
    kind=conditions[0] if isinstance(conditions,tuple) else conditions
    if kind in ('rain','storm') and opts.effects:
        return 'rain'
    if kind=='fog' and opts.effects:
        return 'fog'
    if a in SHORE and b in SHORE:
        return 'ocean'
    if opts.traffic and (a in CITY or b in CITY):
        return 'train'
    if opts.wildlife and kind in ('sun','partly') and not sum(map(ord,str(b)))%2:
        return 'flock'
    return 'clouds'


@lru_cache(maxsize=10)
def _bank(style,sign):
    # Pin *both* ends of every scanline to the viewport. Only the inner
    # control points bend. No waiting for an off-screen edge, nor a pile of
    # pixels clamped to the first/last threshold. Upsample in Pillow, not in
    # a Python pixel loop.
    vertical=style=='clouds'
    w,h=SIZE[::-1] if vertical else SIZE
    rows=bytearray()
    largest=0
    for y in range(h):
        if style=='rain':
            bend=.15*(y-120)
        elif style=='flock':
            bend=15-.25*abs(y-90)
        else:
            bend=8*sin(.041*y)+4*sin(.119*y)+2*cos(.17*y)
        largest=max(largest,abs(bend))
        rows.extend((0,round(64+.71*bend),round(127.5+bend),round(191+.71*bend),255))
    strip=Image.frombytes('L',(5,h),bytes(rows))
    bank=strip.resize((w,h),Image.Resampling.BILINEAR,box=(.5,0,4.5,h))
    if sign<0:
        bank=bank.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if vertical:
        bank=bank.transpose(Image.Transpose.TRANSPOSE)
    # Two extra levels cover interpolation and pixel-center rounding.
    return bank,round(largest)+2


@lru_cache(maxsize=4)
def _carriage(night,mode):
    car=Image.new(mode,(524,102))
    silhouette=Image.new('1',car.size)
    shape=ImageDraw.Draw(silhouette)
    d=ImageDraw.Draw(car)
    for x in range(0,520,130):
        shape.rounded_rectangle((x,7,x+127,89),8,fill=255)
        d.rounded_rectangle((x,7,x+127,89),8,outline=255,width=2)
        d.line((x+4,13,x+123,13),255)
        d.line((x+2,67,x+125,67),255,2)
        d.line((x+2,71,x+125,71),255)
        for i in range(4):
            a=x+6+i*24
            d.rounded_rectangle((a,24,a+18,53),3,fill=255)
            d.line((a,32,a+18,32),0)
            if (i+x//130)%3:
                d.ellipse((a+4,37,a+11,45),0)
                d.ellipse((a+2,45,a+14,55),0)
            if not night:
                d.line((a+14,26,a+11,30),0)
        d.rounded_rectangle((x+103,19,x+121,85),2,fill=0,outline=255)
        d.rectangle((x+107,25,x+117,47),255)
        for a in (x+20,x+96):
            shape.ellipse((a-6,86,a+6,98),255)
            d.ellipse((a-6,86,a+6,98),0,255)
            d.ellipse((a-2,90,a+2,94),255)
    return car,silhouette


def _ocean(old,new,u,sign):
    # One continuous pan: no independently rounded 4px strips that tear
    # near the shore or leave a trail at the trailing edge.
    w=SIZE[0]
    x=round(w*u)
    out=Image.new(old.mode,SIZE)
    out.paste(old,(-sign*x,0))
    out.paste(new,(sign*(w-x),0))
    return out


def _wipe(old,new,style,u,sign,night):
    bank,pad=_bank(style,sign)
    # The feather opens with the cut and closes symmetrically. Keep the
    # leading and trailing boundaries moving forward at all times.
    center=255*u
    mist=style in ('clouds','fog')
    radius=(31 if mist else 15)*4*u*(1-u)
    lo,hi=round(center-radius),round(center+radius)
    ramp=[]
    for i in range(lo,hi+1):
        t=.5+(center-i)/(2*radius+1)
        ramp.append(round(255*t*t*(3-2*t)))
    # Only blend near the moving edge; copy the solid area at native depth.
    vertical=style=='clouds'
    w,h=SIZE[::-1] if vertical else SIZE
    left=max(0,(lo-pad)*w//255)
    right=min(w,1+(hi+pad)*w//255)
    if sign<0:
        left,right=w-right,w-left
    start,end=(0,left) if sign>0 else (right,w)
    solid=(0,start,h,end) if vertical else (start,0,end,h)
    edge=(0,left,h,right) if vertical else (left,0,right,h)
    out=old.copy()
    if start<end:
        out.paste(new.crop(solid),solid)
    bank=bank.crop(edge)
    mask=bank.point([255]*lo+ramp+[0]*(255-hi))
    a,b=old.crop(edge),new.crop(edge)
    if old.mode=='1':
        a,b=a.convert('L'),b.convert('L')
    band=Image.composite(b,a,mask)
    if mist:
        # A translucent bank rather than a hard-edged wash. The two
        # inputs retain their exact ink levels outside the feather.
        veil=bank.point([0]*lo+[round(1.6*v*(255-v)/255) for v in ramp]+[0]*(255-hi))
        band.paste(52 if night else 164,(0,0,*band.size),veil)
    if old.mode=='1':
        # Screen once, in fixed panel coordinates so the dots don't swim.
        band=ImageChops.subtract(band,SCREEN.crop(edge)).point([0]+[255]*255,'1')
    out.paste(band,edge)
    return out


def _hud(out,old,new,p,hud):
    # Legacy precomposed inputs: keep type stationary, but dissolve the
    # scenery beneath it rather than pasting half the destination at t=0.
    boxes=[(209,6,394,98)]
    if hud in ('full','idle'):
        boxes.extend(((6,6,182,79),(9,180,391 if hud=='full' else 265,209)))
    if p>=.45:
        for box in boxes:
            out.paste(new.crop(box),box)
        return
    t=p/.45
    alpha=round(255*t*t*(3-2*t))
    if old.mode=='1':
        mask=SCREEN.point([255]*alpha+[0]*(256-alpha))
    for box in boxes:
        a,b=old.crop(box),new.crop(box)
        piece=Image.composite(b,a,mask.crop(box)) if old.mode=='1' else Image.blend(a,b,alpha/255)
        out.paste(piece,box)


def render(old,new,style,p,sign,night,hud):
    """Composite a pair of 1-bit or grayscale frames; 'photo' has no HUD."""
    if p<=0 or p>=1:
        return old if p<=0 else new
    # Immediate takeoff, modest acceleration and a soft landing.
    u=p*(.56+.44*p*(3-2*p))
    if style=='ocean':
        out=_ocean(old,new,u,sign)
    else:
        out=_wipe(old,new,style,u,sign,night)
        if style=='train':
            x=round(-524+924*u)
            car,shape=_carriage(night,out.mode)
            out.paste(car,(x if sign>0 else -124-x,105),shape)
        elif style=='rain':
            d=ImageDraw.Draw(out)
            for j in range(104):
                x=round(-116+522*u+(j*31%117))
                y=round((j*53+p*365)%273)-30
                if sign<0:
                    x=399-x
                length=10+j%17
                d.line((x,y,x-sign*round(length*.22),y+length),255 if j%4 else 0)
        elif style=='flock':
            d=ImageDraw.Draw(out)
            for j in range(17):
                x=round(-8+560*u-9*j)
                y=round(88+(-1)**j*j*3+10*sin(4*u+.57*j))
                if sign<0:
                    x=399-x
                wing=round((2+j%3)*sin(14*p+j*.8))
                span=4+j%4
                d.line([(x-span,y-wing),(x-2,y),(x,y+2),(x+2,y),(x+span,y-wing)],0,2)
    if hud!='photo':
        _hud(out,old,new,p,hud)
    return out
