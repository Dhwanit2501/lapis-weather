"""Local street timetables and small figures for the original California plates.

The local clock sets occupancy, never speed. Motion comes from elapsed seconds
so skipping a frame or returning to a scene requires no simulation state.
"""
from functools import lru_cache
from math import sin

from PIL import Image, ImageDraw


# Midnight through midnight. Two commuter peaks versus a late brunch, a long
# afternoon and a slightly later last service. Interpolate across the hour.
_WORK = (.06,.04,.02,.02,.04,.17,.46,.84,1.,.85,.59,.56,.66,.62,.56,.68,
         .85,1.,.92,.66,.48,.33,.20,.10,.06)
_WEEKEND = (.06,.05,.02,.02,.03,.06,.12,.20,.34,.51,.66,.77,.83,.85,.84,.81,
            .77,.74,.70,.64,.57,.47,.30,.14,.06)


def activity(when, kind):
    """Illustrative 0..1 traffic density, not a live traffic measurement."""
    if when is None:
        level = .6
    else:
        curve = _WEEKEND if when.weekday() >= 5 else _WORK
        h = when.hour
        level = curve[h] + (curve[h+1]-curve[h]) * when.minute/60
    return level * {'storm':.55, 'snow':.48, 'fog':.8, 'rain':.84}.get(kind, 1.)


@lru_cache(maxsize=96)
def _walker(small, stride, facing, coat, rain, lean):
    # A single white keyline keeps the silhouette legible against both dark
    # stairwells and bright paving after the 1-bit screen. Feet at (8, 18).
    layer = Image.new('L', (17, 20), 1)
    d = ImageDraw.Draw(layer)
    x, y = 8, 18
    h = 8 if small else 13
    top = y-h
    hip = y-h//3
    for width, tone in ((3,255), (1,0)):
        for offset in (-stride,stride):
            d.line((x,hip,x+offset,y),tone,width)
        d.line((x,top+3,x,hip),tone,width+2)
        d.line((x,top,x,top+2),tone,width+1)
        if not small:
            d.line((x,top+4,x-facing*(1+stride),hip-1),tone,width)
            d.line((x,top+3,x+facing*2,top+6),tone,width)
    if coat:
        d.line((x,top+3,x,hip-1),255)
    if not small:
        d.point((x+facing,top+1),255)
        if not rain and not coat:
            d.rectangle((x-2*facing-1,top+5,x-2*facing+1,top+7),0)
    if rain:
        a = x+lean
        r = 4 if small else 6
        d.line((x+facing,top+5,a,top-2),0)
        d.pieslice((a-r-1,top-5,a+r+1,top+3),180,360,255)
        d.pieslice((a-r,top-4,a+r,top+2),180,360,0)
        d.line((a-1,top-3,a-3,top-1),255)
        d.point((a,top-5),0)
    return layer, layer.point([255,0]+[255]*254)


def _person(im, x, y, t, j, facing, rain, lean, small=False):
    stride = round(abs(sin(t*5+j)) * (1 if small else 2))
    ink, mask = _walker(small, stride, facing, j%2, rain, lean if rain else 0)
    im.paste(ink, (x-8,y-18), mask)


def _bus(d, x, y, dark):
    # Low-floor coach with a destination box, folded doors and passengers.
    # It replaces a Steiner Street car in its own lane and timetable slot.
    d.rounded_rectangle((x-24,y-20,x+22,y-2),3,235 if not dark else 137,0)
    d.rectangle((x-18,y-22,x-7,y-20),0)
    d.line((x-22,y-6,x+21,y-6),0,2)
    for j in range(5):
        a = x-22+j*6
        d.rectangle((a,y-16,a+4,y-10),0)
        if dark:
            d.rectangle((a,y-15,a+3,y-11),255)
            if j%3:
                d.line((a+1,y-12,a+1,y-10),0,2)
        else:
            d.line((a,y-14,a+1,y-15),168)
    d.rectangle((x+9,y-17,x+15,y-3),0)
    for a in (x+10,x+13):
        d.rectangle((a,y-14,a+1,y-6),255 if dark else 155)
    d.rectangle((x+16,y-18,x+21,y-9),0)
    d.line((x+16,y-16,x+20,y-16),255)
    d.rectangle((x-19,y-2,x+17,y-1),0)
    for a in (x-15,x+6):
        d.ellipse((a-3,y-6,a+3,y),0)
        d.point((a,y-3),255)
    if dark:
        d.line((x+19,y-6,x+27,y-5),255,2)
        d.line((x-23,y-6,x-21,y-6),255)


def _traffic(d, index, t, when, night, fog, level):
    # Reuse the tyre-contact projections that weather_detail reflects, down
    # to the gaps behind bridge piers. No second set of vehicle clocks.
    from weather_detail import _lamps
    cars = []
    for x,y,w,h in _lamps(index,t,when,True):
        if index == 1:
            # Keep the bakery's early delivery van. Slot number is derived
            # from elapsed time at entry, not the car's present position.
            start = t-(x+5)/30
            bus = level >= .2 and (when is None or when.hour >= 8) and round(start+6)%37 < 10
            cars.append((x-19, 25 if bus else 16))
            if bus:
                _bus(d,x-19,y-1,night or fog)
        if not fog:
            continue
        if index == 1:
            d.line((x-5,y-7,x+7,y-5),255,2)
            d.line((x-5,y-8,x-2,y-8),0)
        elif index == 7:
            d.line((x-1,y-w,x+1,y-w),255,2)
        elif index in (2,9):
            d.rectangle((x-2,y-3,x+2,y-1),0)
            d.line((x-2,y-2,x+2,y-2),255)
            d.point((x,y-2),0)
        else:
            d.line((x-2,y-2,x+2,y-2),255,2)
            d.line((x-1,y-3,x+1,y-3),0)
    return cars


# Coordinates are the recessed lower panes, never the striped awnings or
# residential windows. Opening hour, last service, and pane width differ by
# storefront. The boardwalk stalls frame, but never touch, the moving wheel.
_SHOPS = {
    15: ((11,163,7,6,7,22), (58,155,6,6,10,20), (334,155,5,6,9,21),
         (374,163,4,6,6,23)),
    16: ((277,118,2,7,8,20), (326,118,7,7,10,22), (377,118,1,7,9,21)),
    19: tuple((x-15,136,6,6,10+i%2,20+i%3) for i,x in
              enumerate((28,65,102,139,313,350,387))),
}


@lru_cache(maxsize=12)
def _shops(index, hour, weekend, dark):
    # Cache just the thin strip beneath the awnings. Keep the spaces between
    # panes transparent for the original rails, doorways and street lighting.
    top = {15:155,16:118,19:136}[index]
    layer = Image.new('L',(400,31 if index == 15 else 7),1)
    d = ImageDraw.Draw(layer)
    for x,y,n,step,opens,closes in _SHOPS[index]:
        y -= top
        serving = opens <= hour < closes + int(weekend and closes < 23)
        for j in range(n):
            a = x+j*step
            if not serving:
                d.rectangle((a,y,a+3,y+5),28 if dark else 82)
                d.line((a,y+3,a+3,y+3),0)
                continue
            d.rectangle((a,y,a+3,y+5),255 if dark else 185)
            d.line((a,y+4,a+3,y+4),0)
            d.line((a+1,y+2+j%2,a+1,y+4),0)
            if j%2:
                d.point((a+3,y+3),0)
        if index == 15 and serving and y+top == 163:
            # Little chalkboards out on the sidewalk for the dinner trade.
            a = x+9
            d.polygon([(a-4,30),(a-2,20),(a+3,20),(a+5,30)],0,255)
            d.line((a-1,23,a+2,23),255)
            d.line((a-1,25,a+1,25),255)
    return layer,(0,top),layer.point([255,0]+[255]*254)


def _coast(im, index, t, crowd, summer, rain, lean):
    # Pacifica's ridge trail and the near path on the Monterey headland, not
    # the open water. The woodcuts have no continuous strip of dry beach.
    for j in range(round(crowd*(5 if summer else 2))):
        face = 1 if j%2 else -1
        u = (face*t*4 + 33*j + 13) % 149
        if index == 3:
            x = 157+round(u)
            y = round(84+max(0,240-x)*.26+max(0,x-262)*.14)
        else:
            x = 5+round(u)
            y = round(153+.21*x)
        _person(im,x,y,t,j,face,rain,lean,index == 3)


def _surfers(d, t, count):
    # A summer lineup just beyond the break. Each rider rises with the same
    # swell a little later; stagger the boards so their outlines never meet.
    for j in range(count):
        wave = 1.45*t-j*2.7
        x = round(140+43*j+9*sin(t*.27+j))
        y = round(191+7*(j%2)+2*sin(wave))
        dy = round(sin(wave+1.4))
        board = (x-10,y+dy,x-7,y+1,x+6,y+1,x+9,y-dy)
        d.line(board,255,4)
        d.line(board,0,2)
        d.ellipse((x-2,y-9,x+2,y-5),0,255)
        d.line((x,y-5,x+1,y),0,3)
        d.line((x,y-5,x-4,y,x-5,y),0)
        d.line((x+1,y-4,x+4,y-1),0)


def draw(im, index, when, t, night, kind, weather, options, tilt):
    """Draw in place on the unshifted L plate. The camera applies tilt once."""
    if not getattr(options,'traffic',True):
        return
    if index not in (0,1,2,3,6,7,8,9,12,13,15,16,17,19):
        return
    effects = getattr(options,'effects',True)
    if not effects:
        kind = 'moon' if night else 'sun'
    fog = kind == 'fog' or (effects and (getattr(weather,'fog',0) or 0) > .25)
    rain = kind in ('rain','storm')
    wind = getattr(weather,'wind',0) or 0
    lean = -1 if wind > 8 else 1 if wind < -8 else 0
    hour = when.hour if when else 12
    weekend = when is not None and when.weekday() >= 5
    summer = when is not None and 6 <= when.month <= 8 and getattr(options,'seasons',True)
    level = activity(when,kind)
    d = ImageDraw.Draw(im)
    cars = ()
    if index == 1 or (fog and index in (0,2,6,7,9,12)):
        cars = _traffic(d,index,t,when,night,fog,level)
    if index in _SHOPS:
        im.paste(*_shops(index,hour,weekend,night or rain or fog))
    if index in (0,2,6,9,12):
        return
    if index in (3,19) and summer and not night and 8 <= hour < 19 and kind in ('sun','partly'):
        _surfers(d,t,round(level*(4 if weekend else 3)))
    crowd = level * (.64 if rain else 1.)
    if index in (3,17):
        if not night and 7 <= hour < 20 and kind not in ('snow','storm'):
            _coast(im,index,t,crowd,summer,rain,lean)
        return
    if index == 8:
        # Keep the entire moving cable car in front of the footpath.
        from weather_detail import _coaches
        coaches = list(_coaches(t,when,True))
        if fog:
            for x,y,s in coaches:
                a,b = round(x),round(y-35*s)
                r = max(1,round(7*s))
                d.ellipse((a-r,b-r,a+r,b+r),255)
    if level < .12 or hour < 5 or hour >= 23:
        return
    if index in (13,16,19):
        if hour < 8 or hour >= 22:
            return
        crowd *= 1.3 if weekend else .85
        if summer and index in (16,19):
            crowd *= 1.55
    count = {1:5,7:4,8:4,13:5,15:7,16:4,19:6}[index]
    for j in range(round(crowd*count)):
        face = 1 if j%2 == 0 else -1
        if index == 1:
            x = round((65+face*7*t+91*j)%424)-12
            y = 177-round(.045*x)
            if any(abs(x-a)<r+5 for a,r in cars):
                continue
        elif index == 7:
            y = 94+round((face*t*4+31*j+19)%102)
            x = 200+face*(67+round(.95*(y-89)))
        elif index == 8:
            x = 288+round((face*5*t+j*39+14)%123)
            y = 139+round((x-285)*.125)
            if any(a-147*s-6 < x < a+68*s+6 for a,_,s in coaches):
                continue
        elif index == 13:
            x = round((t*face*5+62+j*81)%416)-8
            y = 141
        elif index == 15:
            x = round((face*9*t+j*53+203)%420)-10
            y = 173+round(max(0,abs(x-213)-49)*.23)
            if 91 < x < 134 or 149 < x < 181 or 245 < x < 277 or 292 < x < 336:
                continue  # behind the lions and gateposts
        elif index == 16:
            x = 278+round((face*5*t+j*37+21)%129)
            if 288 < x < 298 or 315 < x < 325 or 377 < x < 386 or x >= 387:
                continue
            y = 129
        else:  # Boardwalk, on the midway behind the railing
            x = round((face*5*t+49+j*73)%420)-10
            if 163 < x < 289:
                continue
            y = 146
        _person(im,x,y,t,j,face,rain,lean,index in (8,13,16,19) or (index == 7 and y < 140))
