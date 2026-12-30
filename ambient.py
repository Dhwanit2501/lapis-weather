"""Ambient display details independent of the screen and LED grants."""
from datetime import datetime
from functools import lru_cache
from math import cos,sin,pi,exp
from pathlib import Path
import json
from PIL import Image
import units

ROOM = Path.home()/'.local/state/bay-area-weather/room.json'


def read_room(when, path=ROOM):
    """Optional user-supplied sensor bridge. Do not infer room air from board heat."""
    try:
        record=json.loads(path.read_text())
        observed=datetime.fromisoformat(record['timestamp'])
        temp=float(record['fahrenheit'])
        if observed.tzinfo and 0 <= when.timestamp()-observed.timestamp() < 900 and -40<=temp<=150:
            return f'Room {units.degrees(temp, unit=True)}'
    except (OSError,TypeError,ValueError,KeyError,OverflowError):
        pass
    return ''


def light_level(options, when, rise, low):
    level=30 if options.bedtime(when.hour) else 88
    delta=(when-rise).total_seconds()/60
    if options.sunrise_light and options.dim and options.bed!=options.wake and -35 <= delta < 45:
        # Ramp out of quiet hours; never override a later custom bedtime end.
        wake = when.replace(hour=options.wake,minute=0,second=0,microsecond=0)
        if abs((wake-rise).total_seconds()) <= 35*60 and when >= wake:
            p=(when-wake).total_seconds()/((rise-wake).total_seconds()+45*60)
            level=min(level,round(30+29*(1-cos(pi*p))))
    if low:
        level=min(level,20)
    return level


def reflections(pixels,kind,period,scene,t,traffic):
    if kind in ('rain','storm'):
        return pixels
    night=period in ('night','twilight')
    result=[]
    for i,rgb in enumerate(pixels):
        glow=(.88+.12*sin(t*.5-.2*i)) if night else 1
        # Short traveling highlights across the strip, not full-strip flashes.
        sweep=0
        if night and traffic and scene in (0,6,7,8,9,12):
            x=(t*1.65+scene*2)%24-5
            sweep=exp(-((x-i)*1.25)**2)*.36
        result.append([min(255,round(glow*v+sweep*extra)) for v,extra in zip(rgb,(102,63,16))])
    return result


def pitch_camera(im, dy):
    """Shift the picture vertically without wrapping or duplicating the horizon."""
    dy=round(dy)
    if not dy:
        return im
    out=Image.new('L',im.size)
    out.paste(im,(0,dy))
    # Use the actual lower rows as overscan; only pad the part behind the
    # system toolbar. Do not distort foreground objects in the visible area.
    edge=10 if dy>0 else 1
    y=0 if dy>0 else im.height-edge
    height=edge+abs(dy)
    strip=im.crop((0,y,im.width,y+edge)).resize((im.width,height),Image.Resampling.NEAREST)
    out.paste(strip,(0,0 if dy>0 else im.height-height))
    return out


def camera(im, t, distance, tilt=0):
    # Move sky and ground separately. At stronger angles stretch the outer
    # margin rather than smearing one edge column across a whole strip.
    dx=round(distance*sin(t*.083)+tilt)
    if not dx:
        return im
    output=Image.new('L',im.size)
    output.paste(im,(dx,0))
    edge=1 if abs(dx)<=6 else min(56,im.width-abs(dx))
    x=0 if dx>0 else im.width-edge
    width=edge+abs(dx)
    strip=im.crop((x,0,x+edge,im.height)).resize((width,im.height),Image.Resampling.NEAREST)
    output.paste(strip,(0 if dx>0 else im.width-width,0))
    return output


@lru_cache(maxsize=36)
def _season(quarter):
    # Vary the brightness of the lower woodland and meadow slopes gradually
    # through the year, strongest in spring, deepest in the fall.
    amount=round(12*cos(2*pi*(quarter-11)/36))
    return [max(0,min(255,i+round(amount*sin(pi*i/255)))) for i in range(256)]


def season(im,index,when):
    if index in (2,3,4,5,7,9,10,11,12,17,18):
        box=(0,110,400,215)
        im.paste(im.crop(box).point(_season((when.timetuple().tm_yday-1)*36//366)),box)


@lru_cache(maxsize=30)
def _fade_mask(step):
    from wallpaper_motion import grain
    return grain().point(lambda v: 255 if v>=step*255//30 else 0,mode='1')


def fade_text(frame,clean,step):
    return Image.composite(frame,clean,_fade_mask(step))
