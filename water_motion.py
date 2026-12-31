"""Near-water pass for the 400×240 luminance paintings, before final camera.

The open sea already has small wind waves. Here the long waves shoal, curl
and collapse; the reflected image breaks up on shorter ripples. All clocks
are analytical, including the age of spray, so seeking costs one frame.
"""
from functools import lru_cache
from math import cos, pi, radians, sin, sqrt

from PIL import Image, ImageDraw, ImageFilter

import marine as coast
import ocean_swell
from rainfall import rate_for
from scene_moments import _pass


_TRAVEL = ('nyc', 'london', 'ahmedabad', 'fuji')
_BOTTOM = 215


def _unit(x):
    return max(0., min(1., x))


def sea_state(key, when, kind, weather, data):
    # Follow marine.draw's provenance and expiry rules; never use a cached
    # reading for another coast or for a travel scene with the same index.
    wind = wave = None
    if key in coast.SCENES and getattr(data, 'index', None) == key:
        wind = data.wind_at(when)
        if key in coast._BUOY:
            wave = coast._fresh(data.wave, when.timestamp(), coast._BUOY_AGE)
    east = getattr(weather, 'wind', None) or 0.
    speed = max(abs(east), getattr(weather, 'speed', None) or 0.)
    if wind:
        speed = wind.knots * 1.852
        if wind.direction is not None:
            east = -sin(radians(wind.direction)) * speed
    rough = _unit(speed / 40)
    if kind == 'storm':
        rough = max(.75, rough)
    elif kind == 'rain':
        rough = max(.28, rough)
    # Offshore significant height sets the size of the *set*, not the
    # height of every crest. Compass bearings are directions FROM.
    size = _unit(wave.feet / 13) if wave else .32 + .56*rough
    period = max(4., min(22., wave.period)) if wave and wave.period else 10 - 3*rough
    along = -sin(radians(wave.direction)) if wave and wave.direction is not None else .72
    return rough, max(-1., min(1., east/32)), size, period, along


@lru_cache(maxsize=20)
def _cover(key, top):
    # Static, cropped occlusion only. Restore the actual lit foreground
    # rather than regenerating a second copy of the landscape every frame.
    if key in _TRAVEL:
        import travel_art
        land = travel_art._plates(key, key, False)[1][1]
    elif key in (3,4):
        import coastal_art
        land = coastal_art._plate(key,False).getchannel(1)
    elif key in (12,17):
        import pacific_art
        land = pacific_art._plate(key,False,False).getchannel(1)
    elif key == 10:
        from tahoe_art import _engraving
        land = _engraving(False, False)[1]  # exclude the moving reflection
    else:
        from night_life import _cover as silhouette
        land = silhouette(key)
    cropped = land.crop((0, top, 400, _BOTTOM))
    if key in (0,6):
        # Wavelets cannot reach the sky, even at the far end of a wake.
        cropped.paste(255,(0,0,400,(158 if key==0 else 162)-top))
    return cropped


def _vessel(key, when, t, night, kind, ferry, dx):
    # Match scene_moments.behind exactly, including crossings suppressed at
    # quiet hours. Only the ships behind the land receive the inner camera.
    if key in (6, 14) and type(ferry) in (int, float) and 0 <= ferry <= 1:
        return round(17 + 366*ferry) + dx, 172 + round(.7*sin(2*t)), 15, 1
    if key in (0, 10):
        quiet = night or when.hour < 6 or when.hour >= 21
        if key == 10:
            if quiet or kind in ('storm', 'snow'):
                return
            event = _pass(t, 51, 51, 32, 9)
        else:
            event = _pass(t, 72, 68, 43, 21, every=3 if quiet else 1)
        if event:
            p, sign, v = event
            x = round(58 + 282*p if key == 10 else -38 + 476*p)
            y = round((155 if key == 10 else 166) + 5*v + .65*sin(2*t))
            return x + dx, y, 11 if key == 10 else 21, sign
    if key in _TRAVEL and key != 'fuji':
        import travel_art
        return round((t*6+135)%484)-42, travel_art._WATER[key]+39+round(sin(t*1.8)), 19, 1


def _wake(d, t, night, rough, x, y, w, sign):
    # A narrow turbulent core and two foreshortened diverging arms. The
    # transverse wavelets move aft in hull coordinates, not with the tide.
    stern = x - sign*w
    foam = 225 if night else 255
    count = 4 if w == 11 else 6
    for side in (-1, 1):
        for j in range(count):
            u = (j + (t*1.3) % 1) / count
            dist = round(w*(.25 + 5*u))
            a = stern - sign*dist
            b = y + 1 + side*round(dist*.135 + (1+rough)*sin(11*u+t+side))
            reach = sign*round(w*(.3+.65*sin(pi*u)))
            d.line((a,b+1,a+reach,b+1-side*2), 22 if not night else 5, 2)
            d.line((a,b,a+reach,b-side*2), round(foam-102*u*u), 2 if u<.38 else 1)
    for j in range(6 if w==11 else 10):
        age = (t*.34+j*.618) % 1
        a = stern - sign*round(age*w*4)
        b = y + 1 + round((1+age*3)*sin(j*4+t*3))
        d.line((a,b,a-sign*(2+j%8),b), foam if j%3 else 35)
    bow = x + sign*w
    d.line((bow+sign*2,y,bow-sign*4,y+2,bow-sign*10,y+3), foam, 2)


def _wash(d, key, t, night, level, size, period, along, gust):
    # Water climbs the seaward face quickly, then drains in long streaks.
    # Match the exposed shelf and high-water cut in marine.shoreline.
    foam = 213 if night else 255
    from living_bay import SEA
    for x,base,w in coast._REEFS.get(key, ()):
        y = base + max(0,round(-5*level))-max(0,round(2*level))
        if key in ocean_swell.COAST:
            depth = y-SEA[key]+round(4*level)
            phase = ocean_swell.contact(ocean_swell.COAST[key],x,depth,t,period,along)
        else:
            phase = (t/period - along*x*.0018 + base*.073) % 1
        rise = max(0., sin(min(1.,phase*2.7)*pi))**2
        run = round((2+size*5)*rise)
        drift = round(4*sin(t*1.45+x))
        d.line((x-w,y+1,x-w//3,y-run,x+drift,y-run+1,x+w,y+1),foam,2)
        for j in range(3):
            a = x - w + (j*17)%(2*w) + drift
            b = y+2+j+round(2*sin(pi*phase))
            d.line((a,b,a+w//2+drift,b-1),18 if j==1 else foam)
        if phase >= .4 or size < .09 or key==14:
            continue
        # Ballistic impact fan, then the finer spindrift advects downwind.
        spray = []
        for j in range(20):
            u = phase*4.2-(j%6)*.065
            if 0 < u < 1:
                h = round((.4+(j*13%23)*.035)*(5+size*19)*4*u*(1-u))
                a = x+round((j-10)*2*u+gust*18*u*u)
                spray.append((a,y-h))
                if j%4 == 0:
                    d.line((a,y-h,x+(a-x)//2,y-h//3),foam)
        if spray:
            if not night:
                d.point([(a+1,b+1) for a,b in spray],37)
            d.point(spray,foam)


def _eddies(d, key, t, night, level):
    foam = 210 if night else 255
    for x,base,w in coast._EDGES[key]:
        y = base-round(level*3)+2
        for j in range(3):
            age = (t*.39+j/3+x*.25)%1
            r = w+round(age*16)
            h = round(2+age*5)
            d.arc((x-r,y-h,x+r,y+h), 18,162, round(foam-89*age))
            d.line((x-r,y,x-r+4,y+2), 25)


def _harbour(d, key, t, night, rough):
    # The rotunda's reflected columns sway in the sheltered lagoon; at the
    # floating docks the ripple bands originate beneath the timber floats.
    anchors = ((160,169,181,188,240,250,260,268) if key==13 else
               (35,72,107,144,205,234,274,350,383))
    for i,x in enumerate(anchors):
        for j in range(3):
            u = (t*(.25+.28*rough)+j/3+i*.153)%1
            a = x + round((3+6*u)*sin(t*1.74+i+u*7))
            y = round((150+u*33 if key==13 else 181+u*21)+2*sin(i+t))
            w = round((3+7*u)*sin(pi*u))
            if w:
                d.line((a-w,y,a+w,y), (222 if night else 17) if j else 148)


@lru_cache(maxsize=1)
def _island():
    from tahoe_art import _Plate, _fannette
    island = _Plate(False,False)
    _fannette(island)
    ink, mask = island.image.crop((94,120,222,162)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).split()
    # Let some ripple highlights through the reflected tree crowns.
    for y in range(3,42,4):
        mask.paste(0,(0,y,128,y+1))
    return ink,mask


def _mirror(im, key, t, rough, night):
    # Compress the actual inverted ridgeline into the available lake rows.
    # Fannette Island lies closer, with its own reflection axis. Reuse its
    # isolated engraving to avoid reflecting the sailboat a second time.
    lake = key == 10
    top, bottom = (127,202) if lake else (151,215)
    x0,x1 = (86,314) if lake else (0,400)
    width = x1-x0
    pitch = width+32
    raw = im.crop((x0-16,18,x1+16,top)).tobytes()
    # Copy rows in bulk rather than making a Pillow image per scanline.
    phase = t*(.94+rough)
    rows = []
    last = top-19
    frequency = 1+2*rough
    for i in range(bottom-top):
        a = sin(i*.74-phase) + .55*sin(i*2.37+phase*1.36)
        scale = (.65+i*.033)*frequency
        dy = round(scale*sin(phase*1.41+i*1.74))
        y = last-(i*3//2 if lake else 2*i)+dy
        if y < 0:
            y = 0
        elif y > last:
            y = last
        start = y*pitch+16+round(a*scale)
        rows.append(raw[start:start+width])
    reflected = Image.frombytes('L',(width,len(rows)),b''.join(rows))
    if lake:
        island, mask = _island()
        reflected.paste(island,(94-x0+round(2*sin(phase)),36),mask)
    area = (x0,top,x1,bottom)
    strength = (.48 if night else .82)*(1-.85*rough)
    im.paste(Image.blend(im.crop(area),reflected,strength),area)


def _moon(d, key, when, weather, t, kind, top, dx, rough):
    from celestial import ephemeris
    from living_bay import CELESTIAL
    from sky_time import _ARCS
    state = ephemeris(int(when.timestamp()//60),getattr(weather,'station',0))
    if not state.moon_up or state.lit < .05 or state.sun.alt >= 0:
        return
    clarity = 1-_unit(getattr(weather,'fog',0.) or 0.)
    vis = getattr(weather,'visibility',None)
    if vis is not None:
        clarity *= _unit(vis/6500)
    if kind=='partly':
        clarity *= .78
    if state.lunar:
        clarity *= 1-.9*_unit(state.lunar.magnitude)
    if clarity < .42:
        return
    # Match sky_time's compressed lunar arc, including the inner camera.
    arc = 11 if key in _TRAVEL else key
    cx = CELESTIAL[arc][0] + dx - round((_ARCS[arc][0]+11)*sin(radians(state.moon.az)))
    high = _unit(sin(radians(state.moon.alt)))
    strength = sqrt(state.lit)*clarity*(.65+.35*sqrt(high))
    # The moon path already has bright shoulders. A broken chain of little
    # specular flashes travels through it as each facet turns into the light.
    for i in range(21):
        depth = (i*.618)%1
        a = i*2.17 + t*(2.4+rough+i%4*.38)
        gate = (.5+.5*cos(a))**2
        y = top+round(depth*(_BOTTOM-top-3))
        x = cx + round((3+depth*(14+18*rough))*sin(i*3.73)+3*cos(a*.72))
        w = round((2+6*depth)*gate)
        v = round((124+171*gate)*strength)
        if w and v>57:
            d.line((x-w,y,x+w,y),min(255,v))
            if v>218 and w>3:
                d.line((x,y-1,x,y+1),245)


def _impacts(d, sample, rate, t, top, night, dx, rough, dy=0):
    # Propagating double rings, flattened in perspective. Keep the impact
    # centres fixed through an entire pulse, even as the rain rate changes.
    def hit(x,y,u,radius,splash):
        if not 0 <= u < 1:
            return
        r = round(1+radius*sqrt(u))
        h = max(1,round(r*.25))
        light = round(235-105*u) if night else 255
        d.arc((x-r,y-h,x+r,y+h), 9,171, light, 2 if splash and u<.38 else 1)
        d.arc((x-r,y-h,x+r,y+h), 198,323, light if night else round(8+132*u))
        if splash and u < .34:
            v = round(6*sin(pi*u/.34))
            d.line((x-1,y-v,x,y),light)
            d.point([(x-r,y-v),(x+r,y-v+1)], light if night else 0)
        if u>.28 and radius>9:
            d.line((x-r+4,y+h-2,x+r-4,y+h-2),light if night else 66)
    n = round(8*sqrt(_unit(rate/11)))
    for i in range(n):
        cycle, u = divmod(t*(1.07+rough*.47)+i*.618,1)
        x = round((cycle*157+i*113+19)%398)
        depth = (i*.33+cycle*.757)%1
        y = top+6+round(depth*(199-top))
        hit(x,y,u,4+depth*10,i%3==0)
    if sample:
        for age,x,size,splash in sample.drops:
            # precipitate() pins these to the screen after camera motion.
            if top+4 <= 206-dy < _BOTTOM:
                hit(x-dx,206-dy,age/(.52+size*.18),10+size*5,splash)


def _creek(d, t, rough):
    # Follow the S bend of the open channel between the stepping stones.
    course = ((223,120),(233,124),(221,132),(247,138),(262,145),
              (255,154),(244,161),(243,169),(226,179))
    for j in range(11):
        i,u = divmod((j*.727+t*(.72+.64*rough))%8,1)
        x,y = course[int(i)]
        a,b = course[int(i)+1]
        x = round(x+(a-x)*u+3*sin(j*5+t))
        y = round(y+(b-y)*u)
        d.line((x-2,y,x+j%5,y), 19 if j%3 else 247)
        d.line((x,y+1,x+3,y+1), 255)


@lru_cache(maxsize=1)
def _vapour():
    puff = Image.new('L',(36,22))
    d = ImageDraw.Draw(puff)
    d.ellipse((4,7,29,17),142)
    d.ellipse((9,4,21,15),160)
    return puff.filter(ImageFilter.GaussianBlur(3))


def _falls(im, t, night, storm, gust, rough):
    # Bridalveil's erosional bowl: use the same centreline as yosemite_art.
    # The mist retains the wind at release, and disperses as it rises.
    d = ImageDraw.Draw(im)
    for i in range(7):
        age = (t*(.37+.18*rough)+i/7)%1
        foot = 310-(9 if storm else 4)-2*sin((t-age*2)*1.7)
        x = round(foot + age*(gust*38+(i-3)*7))
        y = 143-round((12+i%3*3)*sqrt(age))
        strength = round((1-age)*(.73+.24*rough)*16)
        if strength:
            im.paste(169 if night else 246,(x-18,y-11),_wisp(strength))
    for i in range(19):
        u = (t*1.41+i*.618)%1
        x = round(310-(9 if storm else 4)-2*sin(t*1.7)+(i-9)*1.9*u+gust*9*u*u)
        y = 144-round((8+i%5)*4*u*(1-u))
        d.line((x,y,x,y+1),211 if night else 255)


@lru_cache(maxsize=16)
def _wisp(strength):
    return _vapour().point(lambda v: v*strength/16)


def draw(im,index,when,t,night,kind,weather,options,tilt,tide,ferry,marine,sample,view=None,*,pan=(0,0),swell=None):
    """Paint the composed L scene in place; tilt is horizontal pixels."""
    from living_bay import SEA
    if not options.effects or not getattr(options,'water_motion',True):
        return
    if view is not None:
        key = view.key
        if key not in _TRAVEL:
            return
        import travel_art
        top = travel_art._WATER[key]+1
        tide = 0.
    else:
        key = index
        if key not in SEA and key not in (5,11):
            return
        tide = (tide or 0.) if key in coast.SCENES else 0.
        top = max(SEA.get(key,0)+2-round(4*tide), {4:148,13:145,16:178,19:157}.get(key,0))
    state = swell or sea_state(key,when,kind,weather,marine)
    rough, gust, size, period, along = state
    if key == 11:
        _falls(im,t,night,kind=='storm',gust,rough)
        return
    d = ImageDraw.Draw(im)
    if key == 5:
        _creek(d,t,rough)
        return
    drift = sin(t*.083) if options.cinematic else 0.
    dx = round(3*drift-.8*tilt)
    boat = _vessel(key,when,t,night,kind,ferry,dx) if options.traffic else None
    # Save only the strip containing open water. Restore the precise boat,
    # island and pier silhouettes after drawing across their boundaries.
    # Leave enough headroom for the far wake arm.
    edge = {0:146, 6:155, 10:127, 'fuji':151}.get(key,top)
    before = im.crop((0,edge,400,_BOTTOM))
    mask = _cover(key,edge)
    if boat:
        x,y,w,sign = boat
        mask = mask.copy()
        # Keep the reflected ridgeline visible around narrow sails/masts.
        if key==10:
            mask.paste(255,(x-w-1,y-edge-5,x+w+2,y-edge+1))
            ImageDraw.Draw(mask).polygon([(x-1,y-edge-28),(x-12,y-edge-5),
                                          (x+11,y-edge-5),(x+1,y-edge-28)],255)
        else:
            mask.paste(255,(x-w-5,y-edge-27,x+w+5,y-edge+1))
    if key == 13 and options.wildlife:
        mask = mask.copy()
        for i in (0,1):
            x = round((163+t*3.8-i*40)%452)-25
            y = 163+i*7+round(sin(t*1.8+i))-top
            mask.paste(255,(x-18,y-18,x+17,y+3))
    if key in (3,19) and options.traffic and options.seasons and not night and 6<=when.month<=8:
        if 8<=when.hour<19 and kind in ('sun','partly'):
            mask = mask.copy()
            for j in range(4):
                x = round(140+43*j+9*sin(t*.27+j))
                y = round(191+7*(j%2)+2*sin(1.45*t-j*2.7))-top
                mask.paste(255,(x-11,y-10,x+11,y+4))
    if key == 3 and options.wildlife and not night and kind != 'storm':
        whale = _pass(t,197,131,8,-6)
        if whale:
            p,sign,v = whale
            age = p if sign>0 else 1-p
            x = round(59+43*v+sign*(54*age-22))
            y = round(167+3*v)-top
            mask = mask.copy()
            mask.paste(255,(x-27,y-23,x+27,y+1))
    if key in (10,'fuji'):
        _mirror(im,key,t,rough,night)
    if key in (13,16):
        _harbour(d,key,t,night,rough)
    if key in (0,6):
        _eddies(d,key,t,night,tide)
    if key in ocean_swell.COAST and swell is None:
        # Standalone near-water studies lack the composited ocean. In the
        # wallpaper it is already behind terrain, boats, lighting and fog.
        horizon = SEA[key]-round(4*tide)
        water = ocean_swell.surface(ocean_swell.COAST[key],t,night,_BOTTOM-horizon,state)
        im.paste(water.crop((0,top-horizon,400,water.height)),(0,top))
    if night and kind in ('moon','partly','sun','unknown'):
        _moon(d,key,when,weather,t,kind,top,dx,rough)
    if boat:
        _wake(d,t,night,rough,*boat)
    if sample or kind in ('rain','storm'):
        if sample:
            rate = sample.rate
        else:
            rate = getattr(weather,'rain',None)
            if not rate and hasattr(weather,'rain') and hasattr(weather,'code'):
                rate = rate_for(weather)
            rate = rate or (7 if kind=='storm' else 1.)
        if rate > 0:
            _impacts(d,sample,rate,t,top,night,round(tilt-6*drift)+pan[0],rough,pan[1])
    im.paste(before,(0,edge),mask)
    if key in coast._REEFS:
        _wash(d,key,t,night,tide,size,period,along,gust)
