"""Weather close to the viewer, on the twenty native California plates.

All positions are before ambient.camera except for the water on the glass.
No history of rendered frames: previews, dropped frames and revisiting a plate
all use the same traffic clocks, gusts and order of settling snow.
"""
from bisect import bisect_right
from functools import lru_cache
from math import cos, pi, sin

from PIL import Image, ImageChops, ImageDraw

import microclimate
import rain_surfaces
from bridge_art import quad
from daily_motion import flow
from lombard_art import _road, _TRAFFIC, _TURNS
from rainfall import rate_for
from twin_peaks_art import ROAD, MILES


def _unit(x):
    return min(1., max(0., x))


@lru_cache(maxsize=5)
def _channel(i):
    # A meandering channel. The moving head
    # follows it even if the compositor misses a number of frames.
    return tuple(round(2.4*sin(y*.072+i)+1.2*sin(y*.16+3*i)) for y in range(216))


def _glass(d, t, night, amount, tilt, cinematic):
    # Counter the last camera translation. Each head runs quickly, catches,
    # then leaves a narrow trail that drains away at the bottom of the pane.
    dx, dy = tilt
    dx = round(dx - (6*sin(t*.083) if cinematic else 0))
    dy = round(dy)
    light = 204 if night else 245
    for i, start in enumerate((70, 328, 145, 270)):
        if i >= 4*amount:
            break
        age = (t*(.27+.039*i) + .28 + i*.618) % 1
        head = round(300*age + 7*sin(age*39+i))
        tail = max(0,head-83-i%3*11)
        if head < 0 or tail >= 215:
            continue
        xs = _channel(i)
        start -= dx
        trail = [(start+xs[y],y-dy) for y in range(tail,min(216,head),3)]
        x,y = start+xs[min(215,head)], min(215,head)-dy
        trail.append((x,y))
        d.line(trail,42)
        d.line([(x-1,y) for x,y in trail],light)
        if head < 214:
            d.ellipse((x-2,y-4,x+2,y+1),14,light)
            d.line((x-1,y-3,x-1,y-1),255)
            d.point((x+1,y),204)


def _overflow(d, index, t, night, amount, wind):
    # The small individual drops still come from rain_surfaces. A full
    # gutter sheets over its lip, breaks into strands and kicks up spray.
    drains = (rain_surfaces._victorians()[1] if index == 1 else
              rain_surfaces._DRAINS.get(index, ()))
    if index in (3,5,9,10,11,17):  # branch tips, not gutters
        return
    for j,(x,y,base) in enumerate(drains[::2]):
        if j*.34 > amount:
            continue
        strength = amount*(.74+.26*sin(t*3.2+j*5))
        light = 210 if night else 251
        d.line((x-3,y,x+3,y), light)
        length = base-y
        drift = round(max(-.18,min(.18,wind/180))*length)
        stop = round(length*(.28+.55*strength))
        end = x+round(drift*stop/length)
        d.line((x,y+1,end,y+stop), 20, 3)
        d.line((x-1,y+1,end-1,y+stop), light)
        for k in range(4):
            p = (t*2.2+j*.21+k*.25)%1
            a,b = x+round(drift*p), y+round(length*p*p)
            d.line((a,b,a,min(base,b+3)), light if k%2 else 150)
        x += drift
        r = 1+int(4*((t*4+j*.23)%1))
        d.line((x-r,base-1,x,base,x+r,base-2), light)
        d.point((x+r,base-3), 255)


# Exposed tips of near shrubs, ferns, street trees and tufts of grass. The
# canopy masses already sway in microclimate; here the finer growth yields
# further than the trunk. (x, y, reach) in the unshifted engraving.
_TIPS = {
    0: ((30,168,11),(322,178,10),(372,155,13)),
    1: ((23,113,10),(362,97,12),(378,106,9)),
    2: ((22,95,9),(48,102,10),(370,109,11)),
    3: ((211,49,7),(237,51,7),(259,63,5)),
    4: ((124,155,8),(289,151,8),(356,140,9)),
    5: ((55,164,14),(133,151,10),(317,162,15),(363,159,16)),
    6: ((312,206,11),(342,196,10),(378,186,12)),
    7: ((45,150,10),(112,96,9),(298,100,10),(365,136,11)),
    8: ((10,116,9),),
    9: ((36,130,8),(276,146,9),(361,121,9)),
    10: ((27,69,11),(85,108,9),(311,122,9),(373,80,12)),
    11: ((21,123,10),(57,135,8),(353,124,11),(381,114,9)),
    12: ((23,91,8),(66,91,7),(362,88,9)),
    13: ((31,67,11),(61,78,8),(376,94,12)),
    14: ((99,110,6),(281,112,7),(315,122,5)),
    15: ((42,147,11),(371,142,13)),
    16: (),
    17: ((28,152,14),(187,60,9),(242,62,10)),
    18: ((20,115,9),(340,106,9),(369,109,10)),
    19: ((14,97,12),(288,90,10),(383,93,13)),
}


def _gusts(d, index, t, night, speed, sign, seasons):
    force = _unit((speed-16)/25)
    tips = _TIPS[index] if seasons or index not in (8,15) else ()
    light = 198 if night else 245
    for x,y,h in tips:
        phase = 1.65*t - sign*x*.016
        bend = sign*h*force*(.7+.38*sin(phase)+.13*sin(phase*1.73+y))
        for j in (-1,1):
            a = x+2*j
            v = h-1+j
            b = a+round(bend+j*1.6)
            top = y-v+round(abs(bend)*.32)
            d.line((a,y,a+round(bend*.28),y-v//2,b,top), 5, 2)
            d.line((a,y,b,top+1), light)
            if index not in (0,4,6,9,12):
                d.line((b,top,b+sign*3,top+1), 8, 2)
                d.point((b+sign,top), light)
    # Following leaves turn edge-on, then expose the lighter underside.
    # A gust translates the whole group, not independent random particles.
    if speed < 21:
        return
    for k in range(2+round(4*force)):
        x,y,h = tips[k%len(tips)] if tips else (-4 if sign>0 else 403,108,4)
        phase = (t*.32+k*.381)%1
        p = 2*pi*phase
        a = x+round(sign*((112+164*force)*phase + 9*sin(p*2) + 3*sin(p*4+k)))
        b = y-h+round(39*phase-20*sin(p*.6)+7*sin(p*2+k))
        if not (0 <= a < 400 and 2 <= b < 210):
            continue
        v = round(2*sin(p*4+k))
        r = 1+round(2*abs(cos(p*3+k)))
        d.line((a-r,b-v,a+r,b+v), 0, 3)
        d.line((a-r,b-v,a+r,b+v), light if v>=0 else 134)


# Surface layers are deliberately narrow. Never shimmer the entire skyline,
# bridge pylons, the Dragon Gate sign or the lettering on a passing coach.
_HOT = {
    0: ((97,129,169),(149,126,215),(280,118,358)),
    1: ((17,175,102),(153,168,244),(271,163,358)),
    2: ((151,143,198),(188,160,227),(147,174,174)),
    6: ((71,132,131),(154,121,206),(265,107,321)),
    7: ((159,99,205),(203,113,253),(136,132,199),(211,152,279),(125,179,184)),
    8: ((4,128,60),(14,150,85),(35,174,120),(296,157,394),(273,180,362)),
    9: ((145,143,193),(171,158,206),(130,168,169)),
    12: ((127,75,191),(199,75,271)),
    15: ((187,139,235),(176,152,243),(154,162,257),(114,188,212),(216,188,309)),
    18: ((136,133,173),(125,145,187),(114,164,182)),
}


def _shimmer(im, index, t, heat):
    for x,y,end in _HOT.get(index, ()):
        for j in range(3):
            phase = t*4.7 + x*.19 + j*.92
            row = y+3*j
            left = x+round(5*sin(phase*.53))
            u = round(heat*2.4*sin(phase))
            v = round(heat*1.35*cos(phase*1.17))
            if u or v:
                strip = im.crop((left+u,row+v,end+u,row+v+2))
                box = left,row,end,row+2
                im.paste(Image.blend(im.crop(box), strip, .58*heat), box)


# Timetables and projection match cable_car_art._approach. The open bench
# riders, roof line and lamp must travel together even between departures.
def _coaches(t, when, traffic):
    if not traffic or (when and when.hour < 6):
        yield 214,174,1.
        return
    interval = (50,47,41,38)[flow(when)]
    for age in (t%interval-interval, t%interval):
        a = age/1.5
        x = 214+12*a+.014*a**3
        scale = (x+110)/324
        if scale > 0 and x-139*scale < 400:
            yield x,174+(x-214)*.25,scale


# Project the same vehicle slots as the native artists, not a second traffic
# simulation. Each reflection starts just below the tyre contact patch.
def _lamps(index, t, when, dark):
    busy = flow(when)
    if index == 1:
        gap = (61,23,15,10)[busy]
        age = (t+6)%gap
        while age < 15:
            x = round(30*age)-24
            yield x+19,188-round(.053*x),7,2
            age += gap
    elif index == 2 and dark:
        route = ((155,185),(186,174),(225,167),(239,162),(213,154),(157,149),(180,142))
        i,p = divmod(t*.42%6,1)
        x,y = (round(a+(b-a)*p) for a,b in zip(route[int(i)],route[int(i)+1]))
        yield x,y+1,3,2
    elif index == 7:
        gap = (48,19,10,8)[busy]
        trip,age = divmod(t+5.7,gap)
        while age < _TURNS[-1][-1]:
            i = next(i for i,b in enumerate(_TURNS[1:]) if age < b[-1])
            a,b = _TURNS[i:i+2]
            p = (age-a[-1])/(b[-1]-a[-1])
            x,y,w,h = _road(i,p)
            if h >= 4:
                model = _TRAFFIC[int(trip)%len(_TRAFFIC)]
                length = .55 if model in ('van','wagon') else .37 if model=='roadster' else .45
                r = round(w*(.38+length*sin(pi*p)))
                yield x+(r if b[0]>a[0] else -r), y+h//2+2, h, max(2,h//2)
            trip -= 1
            age += gap
    elif index == 8:
        for x,y,s in _coaches(t,when,True):
            if s > .25:
                yield round(x+17*s), round(y+6*s), round(s*10), round(s*21)
    elif index == 9:
        for j in range((1,1,2,3)[busy]):
            p = (t*.045+j*(1/3 if busy==3 else .5))%(2.5 if busy==0 else 1)
            if p >= 1:
                continue
            dist = p*MILES[-1]
            i = bisect_right(MILES,dist)-1
            f = (dist-MILES[i])/(MILES[i+1]-MILES[i])
            x,y = (round(a+(b-a)*f) for a,b in zip(ROAD[i],ROAD[i+1]))
            if y <= 180:
                yield x,y+1,4,2
    elif index == 12:
        for j in range(3):
            sign = -1 if j==1 else 1
            x = round((t*(-16 if j==1 else 19)+j*103)%306)+47
            if 76 < x < 320:
                yield x+9*sign,84,4,2
    elif index in (0,6):
        inbound = 1 if index==0 else -1
        if when and when.hour >= 12:
            inbound = -inbound
        piers = (77,87,239,260) if index == 0 else (58,65,138,148,221,243)
        for sign in (-1,1):
            for j in range((1,3,5,10 if sign==inbound else 6)[busy]):
                x = round((t*(13 if sign==1 else -11)+j*135+87*sign+j*j%9)%440)-20
                x += sign*(4+(x>130)+(x>295))
                if any(abs(x-u)<8 for u in piers):
                    continue
                y = round(143-.061*x if index==0 else 146-.105*x)
                yield x, y+(-1 if sign==-1 else 4 if index==6 else 1),3,2


def _puddles(im, index, t, when, night, dark, wet, traffic):
    # microclimate supplies the broad road glaze. In these deeper pockets
    # the image is sharper and upside down, with a broken silver leading rim.
    if index in microclimate._STREETS:
        _,pools = microclimate._STREETS[index]
    else:
        pools = {5: ((124,171,15,2),(154,160,8,2)),
                 18: ((151,163,8,2),(149,193,14,3))}.get(index, ())
    for x,y,w,h in pools:
        if y > 209 or (index==7 and y<165) or (index==8 and y<170):
            continue
        w,h = max(1,round(w*wet)), max(1,round(h*wet))
        left,right = max(0,x-w),min(400,x+w+1)
        box = left,y-h,right,y+h+1
        mirror = im.crop((left,y-3*h-1,right,y-h)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        m = _pool(right-left,h,round(24*wet))
        if index in (7,8):  # Don't mirror over the fender or rails.
            table = _STREET[bool(night)] if index==8 else _PAVING
            m = ImageChops.multiply(m,im.crop(box).point(table))
        d = ImageDraw.Draw(mirror)
        u = x-left+round(w*.37*sin(2.6*t+x))
        d.line((u-w//3,2*h-1,u+w//2,2*h-1), 252)
        d.line((u-w//3,2*h,u,2*h), 6)
        im.paste(mirror,box,m)
    if not traffic:
        return
    for x,y,w,h in _lamps(index,t,when,dark):
        if not (-w < x < 400+w and y < 211):
            continue
        # Taper and fragment the reflection away from the light. Slight
        # shear along Powell's tracks, almost none on a distant road.
        h = max(1,min(211-y,round(h*(.45+.55*wet))))
        w = max(1,round(w*(.36+.64*wet)))
        if h <= 2:
            im.paste(255, (x-w,y), _glint(w,round(wet*(246 if dark else 166))))
        else:
            mask = Image.new('L',(4*w+1,h+1))
            d = ImageDraw.Draw(mask)
            for j in range(h):
                r = max(1,round(w*(1-.64*j/h)))
                u = w+round(w*(1.8*j/h if index==8 else 0)+sin(t*7+j*5))
                alpha = round(wet*(252 if dark else 185)*(1-.55*j/h))
                d.line((u-r,j,u+r,j),alpha if j%3!=1 else alpha//3)
            im.paste(255,(x-w,y),mask)


@lru_cache(maxsize=48)
def _pool(width,h,level):
    m = Image.new('L',(width,2*h+1))
    d = ImageDraw.Draw(m)
    d.ellipse((0,0,width-1,2*h),5*level)
    d.arc((0,0,width-1,2*h),20,144,8*level)
    return m


@lru_cache(maxsize=32)
def _glint(w,alpha):
    mask = Image.new('L',(2*w+1,2))
    d = ImageDraw.Draw(mask)
    d.line((0,0,w*2,0),alpha)
    d.line((w//2,1,3*w//2,1),alpha//2)
    return mask


_STREET = ([255 if 85<v<216 else 0 for v in range(256)],
           [255 if 20<v<124 else 0 for v in range(256)])
_PAVING = [0]*90 + [255]*166


# Chimney caps of the Victorians, keeper's house, Lombard and Alcatraz.
_FLUES = {
    1: ((84,100),(162,90),(248,80)), 4: ((251,62),),
    7: ((43,70),(132,58),(318,71),(369,58)), 14: ((140,68),(233,68)),
}
# Visitors in coats at a landing, on the boardwalk, beside the viewer,
# and on the near side of the trail. Feet and facing direction.
_VISITORS = {
    4: (338,130,-1), 5: (143,166,1), 9: (44,172,1), 10: (93,181,1),
    11: (124,177,1),
}


@lru_cache(maxsize=96)
def _puff(r, alpha):
    mask = Image.new('L',(2*r+1,2*r+1))
    d = ImageDraw.Draw(mask)
    for i in range(r,0,-1):
        d.ellipse((r-i,r-i,r+i,r+i),round(alpha*(1-i/(r+1))**.6))
    return mask


def _vapour(im, x, y, phase, wind, night, cold, facing=0):
    # Rounded curls with a shaded underside. Breath is released in short
    # pulses, not a steady jet. Eddies widen as they rise and dissipate.
    for j in range(4 if facing else 9):
        if facing:
            p = (phase-j*.12)%3.1
            if p >= 1:
                continue
            a = x+round(facing*(1+8*p)+wind*p*.18)
            b = y-round(p*p*7)
        else:
            p = (phase*.22+j/9)%1
            a = x+round(3*p*sin(phase*2-8*p+x)+wind*p**1.5)
            b = y-round(30*p)
        r = 1+round((3 if facing else 5)*p)
        alpha = round(12*cold*(1-p**2))*16
        if alpha:
            mask = _puff(r,alpha)
            im.paste(40 if night else 54,(a-r+1,b-r+1),mask)
            im.paste(222 if night else 255,(a-r,b-r-1),mask)


def _morning(im, index, t, when, night, cold, wind, traffic):
    wind = max(-38,min(38,wind))
    for x,y in _FLUES.get(index, ()):
        _vapour(im,x,y-1,t+x,wind,night,cold)
    if not traffic:
        return
    if index in _VISITORS:
        x,y,s = _VISITORS[index]
        d = ImageDraw.Draw(im)
        d.line((x-2,y,x-1,y-6,x+1,y-6,x+3,y),0,3)
        d.polygon([(x-3,y-13),(x+3,y-13),(x+5,y-5),(x-4,y-5)],0,195)
        d.ellipse((x-3,y-18,x+3,y-12),0,202)
        d.line((x-3,y-15,x+3,y-15),0)
        d.line((x-2,y-12,x+2,y-12,x+1,y-9),245)
        _vapour(im,x+s*4,y-14,t+x,wind,night,cold,s)
    elif index == 8:
        for x,y,s in _coaches(t,when,traffic):
            if s > .53:
                for a,b in ((135,107),(158,103)):
                    _vapour(im,round(x+(a-214)*s),round(y+(b-174)*s),
                            t+a,wind,night,cold,1)


# Additional upward-facing surfaces not in the existing rain contact map,
# notably the front suspension cables and near evergreen branches.
_BRANCHES = {
    0: ((236,17,242,17),(257,17,263,17),(245,41,255,41)),
    2: ((14,88,34,87),(350,109,386,98)),
    5: ((42,14,79,19),(115,37,148,22),(134,19,187,14),
        (122,89,147,92),(254,22,292,19),(266,61,308,63)),
    6: ((217,24,225,24),(239,24,247,24),(226,50,238,50)),
    10: ((12,30,24,24),(24,24,35,29),(9,53,24,48),(24,48,42,56),
         (38,92,49,87),(51,113,66,107),(75,101,84,95),(84,95,95,103),
         (294,113,306,105),(306,105,319,114),(363,53,372,45),
         (372,45,387,51),(352,79,370,70),(370,70,389,80)),
    11: ((0,78,10,82),(14,123,23,119),(23,119,31,125),(46,146,57,137),
         (57,137,66,143),(340,130,352,121),(352,121,364,130),
         (372,113,381,107),(381,107,391,115),(390,79,399,74)),
    13: ((7,69,36,61),(36,61,66,69),(359,96,379,86)),
    14: ((133,73,209,68),(209,68,227,71),(178,102,216,102)),
    15: ((164,72,260,72),(5,47,53,47),(372,47,398,47)),
    16: ((377,96,389,86),(389,86,399,93)),
    17: ((143,68,181,61),(167,82,180,82),(232,81,258,79),(258,79,281,84)),
    18: ((330,106,353,93),(353,93,380,102)),
    19: ((9,131,28,111),(28,111,47,131),(257,131,276,111),(276,111,295,131)),
}


@lru_cache(maxsize=20)
def _ledges(index):
    # Short stretches with fixed nucleation order. At the bridges follow
    # bridge_art's exact quadratics, stopping short of the towers.
    edges = (rain_surfaces._victorians()[0] if index==1 else
             rain_surfaces._EDGES.get(index, ()))
    spans = {0: ((-17,135,131,77,89),(77,89,148,239,23),(239,23,102,413,113)),
             6: ((138,83,142,221,26),(221,26,127,436,79))}
    pieces = []
    for x,y,u,v in (*edges,*_BRANCHES.get(index, ())):
        for a in range(x,u,6):
            b = min(a+6,u)
            pieces.append((a,round(y+(v-y)*(a-x)/(u-x)),b,round(y+(v-y)*(b-x)/(u-x)),False))
    for x,y,control,u,v in spans.get(index, ()):
        for a in range(max(0,x+5),min(400,u-5),5):
            b = min(a+5,u-5)
            pieces.append((a,quad(y,control,v,(a-x)/(u-x)),b,
                           quad(y,control,v,(b-x)/(u-x)),True))
    return sorted(pieces,key=lambda p:(p[0]*151+p[1]*73+p[0]*p[1])%257)


@lru_cache(maxsize=24)
def _drifts(index, level, night):
    layer = Image.new('LA',(400,200))
    d = ImageDraw.Draw(layer)
    pieces = _ledges(index)
    ice = 219 if night else 255
    for i,(x,y,u,v,cable) in enumerate(pieces[:round(len(pieces)*level/24)]):
        h = 1+int(level>7)+int(not cable and level>13)+int(not cable and level>19 and i%3!=0)
        mid = (x+u)//2,(y+v)//2-h
        d.line((x,y+1,u,v+1),(31,203))
        d.line((x,y,u,v),(120,228))
        d.polygon([(x,y),(x,y-h+1),mid,(u,v-h+1),(u,v)],(ice,255))
    box = layer.getbbox()
    return box,layer.crop(box).split() if box else ()


def _snow_level(index, when, weather, terrain, t, kind):
    # Only the local ground report, never e.g. the Gin Flat high-country
    # gauge at valley level. Depth already includes the latest melt.
    depth = getattr(terrain,'depth',0.) if getattr(terrain,'index',None)==index else 0.
    cover = _unit(max(0.,depth)/14)**.56
    if kind == 'snow':
        # Live t is system uptime, not storm age. Estimate the duration of
        # this snow band from its consecutive hourly rows. Demo clocks start
        # at zero, with no hourly data, and use an accelerated accumulation.
        hourly = getattr(weather,'hourly',())
        if hourly and when:
            minutes = when.minute+when.second/60
            hour = when.replace(minute=0,second=0,microsecond=0)
            for stamp,_,condition,_ in reversed(hourly):
                if stamp >= hour:
                    continue
                gap = (hour-stamp).total_seconds()
                if condition != 'snow' or gap > 3600 or minutes >= 120:
                    break
                minutes += gap/60
                hour = stamp
            progress = minutes/120
        else:
            progress = t/12
        cover = max(cover,.12+.88*_unit(progress))
    return round(24*cover)


def draw(im, index, when, t, night, kind, weather, options, tilt, terrain=None, *, defer_glass=False):
    """Finish native L scenery in place, before camera, precipitation and HUD."""
    if not 0 <= index < 20 or weather is None:
        return
    wind = getattr(weather,'wind',None) or 0.
    speed = max(abs(wind),getattr(weather,'speed',None) or 0.)
    temp = getattr(weather,'temperature',None)
    wet = _unit(getattr(weather,'wet',None) or 0.)
    traffic = getattr(options,'traffic',True)
    raining = kind in ('rain','storm')
    rate = 0.
    if raining:
        if hasattr(weather,'code') and hasattr(weather,'rain'):
            rate = rate_for(weather)
        else:
            rate = getattr(weather,'rain',None) or (6. if kind=='storm' else 1.)
    if speed > 16:
        _gusts(ImageDraw.Draw(im),index,t,night,speed,-1 if wind<0 else 1,
               getattr(options,'seasons',True))
    if not getattr(options,'memory',True):
        terrain = None
    level = _snow_level(index,when,weather,terrain,t,kind)
    if level:
        box,parts = _drifts(index,level,night)
        if box:
            im.paste(parts[0],box,parts[1])
        if index == 8:
            # Snow also rides the moving roof, not the destination sign.
            d = ImageDraw.Draw(im)
            for x,y,s in _coaches(t,when,traffic):
                for a,b,u,v in ((90,81,188,44),(187,43,241,43),(166,60,262,60)):
                    start = round(x+(a-214)*s), round(y+(b-174)*s)
                    end = (round(x+(a-214+(u-a)*level/24)*s),
                           round(y+(b-174+(v-b)*level/24)*s))
                    d.line((*start,*end),219 if night else 255,1+level//10)
    elif wet > .02 and (temp is None or temp>32):
        _puddles(im,index,t,when,night,night or kind=='storm',wet,traffic)
    if not raining and temp is not None:
        if temp < 46 and when and 5 <= when.hour < 11:
            _morning(im,index,t,when,night,_unit((46-temp)/13),wind,traffic)
        elif temp > 85 and not night and kind in ('sun','partly') and wet < .25 and not level:
            _shimmer(im,index,t,_unit((temp-85)/15))
    if rate > 5:
        d = ImageDraw.Draw(im)
        amount = _unit((rate-5)/5)
        _overflow(d,index,t,night,amount*(.5+.5*wet),wind)
        if not defer_glass and getattr(options,'glass',True):
            _glass(d,t,night,amount,tilt,getattr(options,'cinematic',False))
