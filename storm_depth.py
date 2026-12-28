"""Illustrative lightning distances; geometry and warmth share the same cue."""
from functools import lru_cache
from math import exp, sin
from PIL import Image, ImageChops, ImageDraw, ImageFilter


# Use the established strike positions & timing. No new flashes, no inversions.
def depth(x):
    return { .34:'far', .39:'middle' }.get(x,'near')


def pulse(age,x):
    level={'near':1.,'middle':.74,'far':.36}[depth(x)]
    return level * exp(-max(0.,age-.11)*8.8)


@lru_cache(maxsize=4)
def _bank(x):
    mask=Image.new('L',(400,150))
    d=ImageDraw.Draw(mask)
    for j in range(6):
        cx=x-52+21*j
        top=21+int(12*sin(j*4))
        d.ellipse((cx-27,top,cx+28,top+61),fill=98-j*4)
    return mask.filter(ImageFilter.GaussianBlur(14))


@lru_cache(maxsize=4)
def _mist(end):
    # Diffuse the channel into a bank rather than clipping it on a scanline.
    return Image.frombytes('L',(1,240),bytes(min(255,max(0,(end-y)*9)) for y in range(240))).resize((400,240))


def sky(im,flash,bolt,rim,glow):
    age,x=flash
    mode=depth(x)
    a=pulse(age,x)
    pos=round(400*x)
    # Light behind clouds for the far event, cloud-obscured forks at mid
    # distance, and a fully resolved channel for the nearest event.
    mask=_bank(pos).point(lambda v:round(v*a*(2 if mode=='far' else .77)))
    im.paste(239,(0,0),mask)
    if mode=='far':
        return
    if mode=='middle':
        mist=_mist(round(20+bolt.getbbox()[3]*.59))
        bolt,rim,glow=(ImageChops.multiply(layer,mist) for layer in (bolt,rim,glow))
    im.paste(250,(0,0),glow.point(lambda v:round(v*a*.80)))
    if age<.39:
        im.paste(14,(0,0),rim.point(lambda v:round(v*a*.87)))
        im.paste(255,(0,0),bolt.point(lambda v:round(v*a)))


@lru_cache(maxsize=4)
def _pool(x):
    # Broad, low-amplitude reflected light. Keep the black silhouettes intact.
    light=Image.new('L',(100,60))
    ImageDraw.Draw(light).ellipse((x-21,13,x+21,47),fill=48)
    return light.filter(ImageFilter.GaussianBlur(8)).resize((400,240),Image.Resampling.BILINEAR)


def illuminate(im,flash):
    age,x=flash
    strength=pulse(age,x)
    if strength<.13 or depth(x)=='far':
        return
    mask=ImageChops.multiply(_pool(round(x*100)),im.point(lambda v:min(255,round(v*3*strength))))
    im.paste(255,mask=mask)


def reflect(im, index, t, flash):
    from microclimate import _STREETS, _asphalt
    if index not in _STREETS:
        return
    age,x=flash
    strength=pulse(age,x)
    if strength<.05:
        return
    # Restrict reflections to actual road surfaces. No flash painted through
    # the moving cable car; its road shader handles the reflection instead.
    if index==8:
        return
    mask=Image.new('L',im.size)
    d=ImageDraw.Draw(mask)
    for cx,y,w,h in _STREETS[index][1]:
        falloff=1/(1+((cx-x*400)/95)**2)
        for j in range(-h,h+1,2):
            dx=round(w*.24*sin(3.3*j+t*3))
            half=round(w*(.19+.22*abs(sin(j*2.8+y))))
            d.line((cx+dx-half,y+j,cx+dx+half,y+j),fill=round(198*strength*falloff))
    im.paste(248,mask=ImageChops.multiply(mask,_asphalt(index)))
