"""Russian Hill, looking uphill from Leavenworth. Pixel-scale ink plate."""
from functools import lru_cache
from math import cos, pi, sin
from random import Random

from PIL import Image, ImageDraw

from daily_motion import flow, lamp, lights_out, lit

_SIZE = 400, 240
_SKY = 1
# Center of each bend, projected paving radii and relative driving time.
_TURNS = ((213, 79, 5, 2, 0), (181, 86, 6, 2, 1.8), (229, 95, 8, 3, 4),
          (159, 107, 10, 4, 7), (253, 122, 13, 5, 10.5),
          (132, 142, 16, 6, 14), (282, 167, 20, 8, 18),
          (95, 199, 25, 10, 22.5), (303, 234, 31, 12, 27),
          (174, 284, 42, 18, 30))


def _road(i, u):
    # Ease horizontally through a turn, keeping the vertical descent steady.
    a, b = _TURNS[i:i+2]
    v = .5 - .5*cos(u*pi)
    return tuple(round(x+(y-x)*f) for x,y,f in zip(a,b,(v,u,u,u)))


def _facade(d, x, y, w, height, face, style, night, off):
    """Front gable with a projecting three-sided bay and a recessed side wing."""
    mid = x+w//2
    end = x+w
    side = end if face>0 else x
    far = side + face*(w//2)
    peak = y-w//2
    base = y+height
    wall = (240,180,255)[style%3] if not night else (80,64,106)[style%3]
    light = 255 if not night else 178
    # Receding clapboard return, including shadow under the eaves.
    d.polygon([(side,y),(far,y-8),(far,base-15),(side,base)],0)
    for j in range(3,w//2-3,6):
        a = side+j*face
        for k in range(y+5,base-12,18):
            b = k-14*j//w
            d.line((a,b,a,b+9),light)
            d.line((a,b,a+face*3,b),light)
            if night and (j+k)%4 and lit(a,b,off):
                d.rectangle((min(a,a+face*2),b,max(a,a+face*2),b+7),255)
            else:
                d.line((a,b+3,a+face*3,b+3),light)
                d.line((a,b+9,a+face*3,b+9),light)
                d.line((a+face*3,b,a+face*3,b+9),light)
    d.rectangle((x,y,end,base),0)
    d.rectangle((x+2,y+1,end-2,base-5),wall)
    chimney = mid+face*w//3
    d.rectangle((chimney-2,peak-4,chimney+2,y),0)
    d.line((chimney-3,peak-5,chimney+3,peak-5),0)
    d.line((chimney-1,peak-2,chimney-1,peak+4),light)
    d.polygon([(mid,peak),(mid+face*w//2,peak-8),(far,y-8),(side,y)],0)
    d.line((far,y-9,side,y-1),light)
    d.line((mid+face*w//2,peak-8,far,y-8),light)
    for j in range(5,w//2-2,5):
        d.line((mid+face*j,peak-8*j//(w//2)+2,mid+face*(j+4),peak-8*j//(w//2)+5),128)
    if style%3 == 1:
        # False front with brackets and a stepped pediment.
        d.rectangle((x-1,y-11,end+1,y),0)
        d.rectangle((x+1,y-9,end-1,y-4),wall)
        d.line((x-1,y-12,end+1,y-12),light)
        for a in range(x+3,end-1,4):
            d.line((a,y-8,a,y-3),0,2)
        d.rectangle((mid-7,y-15,mid+7,y-9),0)
        d.line((mid-5,y-13,mid+5,y-13),light)
    else:
        d.polygon([(x-2,y),(mid,peak-2),(end+2,y)],0)
        d.polygon([(x+4,y-1),(mid,peak+3),(end-4,y-1)],wall)
        d.line([(x-1,y),(mid,peak),(end+1,y)],light)
        d.line((mid,peak-5,mid,peak),0)
        d.point((mid,peak-4),255)
        if w>=29:
            d.ellipse((mid-4,y-11,mid+4,y-3),0,light)
            d.line((mid,y-10,mid,y-4),light)
            d.line((mid-3,y-7,mid+3,y-7),light)
            for a in range(7,w//2-5,3):
                for u in (x+a,end-a):
                    d.line((u,y-a+5,u,y-2),0)
    d.line((x-2,y,end+2,y),0,3)
    d.line((x-1,y,end+1,y),light)
    for a in range(x+2,end,4):
        d.line((a,y+2,a,y+3),0)
    depth = max(14, w//2)
    for floor,top in enumerate(range(y+5,base-10,depth)):
        sill = top+depth-4
        left,right = x+3,end-3
        d.rectangle((left,top,right,sill),light,0)
        p = w//4
        for j,(a,b) in enumerate(((left+2,left+p-2),(left+p+1,right-p-1),
                                  (right-p+2,right-2))):
            d.rectangle((a,top+2,b,sill-2),0)
            if night and (style+floor*3+j*2)%5<3 and lit(x,top,off):
                d.rectangle((a+1,top+3,b-1,sill-3),255)
            d.line((a,top+5,b,top+5),0 if night else 255)
            if j==1:
                d.line((mid,top+2,mid,sill-2),0 if night else 255)
                if not night and w>28:
                    d.line((a+1,top+7,a+1,sill-3),136)
        d.line((x+1,sill+1,end-1,sill+1),light)
        d.line((x,sill+2,end,sill+2),0)


def _tree(d, rng, x, base, h, w, light):
    # Slender Italian cypresses, a ragged rim on the west-facing side.
    d.line((x,base-h+3,x,base),0,3)
    d.line((x-1,base-8,x-1,base),light)
    for j in range(h-6):
        b = base-h+j
        r = round(w*sin(pi*(j/(h-6))**1.45)**.55)
        a = x-r-rng.randrange(3)
        d.line((a,b,x+r+rng.randrange(3),b),0)
        if rng.randrange(3):
            d.line((a,b,a+rng.randrange(1+r//2),b),light)
        if r>4 and rng.randrange(4)==0:
            u = rng.randrange(a+2,x+1)
            d.line((u,b,u+1,b-2),light)


def _hydrangea(d, rng, x, y, r, light):
    d.ellipse((x-r,y-r,x+r,y+r),0)
    for _ in range(r+2):
        a,b = x+rng.randint(-r,r), y+rng.randint(-r,1)
        s = rng.randint(1,max(2,r//2))
        d.ellipse((a-s,b-s,a+s,b+s),0)
        d.line((a-s,b,a-s+1,b-1),light)
        if rng.randrange(4)==0:
            d.point((a+1,b-1),light)
    for _ in range((r+2)//3):
        a,b = x+rng.randint(-r,r),y-rng.randint(0,r)
        d.line((a-1,b,a+1,b),255)
        d.line((a,b-1,a,b+1),255)
        if r>7:
            d.point((a,b),0)
            d.point((a+2,b-2),light)


def _gardens(d,rng,night):
    light = 176 if night else 255
    d.polygon([(150,81),(250,81),(399,204),(399,239),(0,239),(0,204)],0)
    # The two public stairways climb straight up either side of the gardens.
    for s in (-1,1):
        for y in range(89,203,3):
            a = 200+s*(63+9*(y-89)//10)
            d.line((a,y,a+s*(6+(y-88)//9),y),light)
        for j in (0,3):
            d.line((200+64*s+j,83,200+167*s+j,197),light)
        for y in range(89,198,11):
            a = 200+s*(64+9*(y-89)//10)
            d.line((a,y-5,a,y+6),255)
    for s in (-1,1):
        for y in range(88,216,10):
            _hydrangea(d,rng,200+s*(44+7*(y-88)//10),y,4+(y-88)//13,light)
            _hydrangea(d,rng,200+s*(88+(y-88)),y+6,5+(y-88)//11,light)
    for x,base,h,w in ((164,91,30,4),(245,91,35,5),(255,96,28,4),
            (145,103,48,7),(130,110,38,5),(276,115,54,7),(113,131,47,7),
            (298,146,59,9),(310,152,43,6),(90,167,68,10),(43,187,50,8),
            (365,195,76,10)):
        _tree(d,rng,x,base,h,w,light)
    # Banks of blossoms set back from the inner edge of each turn.
    for i,(x,y,w,h,_) in enumerate(_TURNS[1:-1],1):
        s = 1 if i%2 else -1
        reach = abs(x-200)+w
        for a in range(-reach//4,reach,4+i):
            _hydrangea(d,rng,200+s*a,y+rng.randint(-1,1),2+i,light)


    # Clusters of pale florets on the slopes facing the viewer.
    for i,(x,y,w,h,_) in enumerate(_TURNS[3:9],3):
        s = 1 if i%2 else -1
        for a in range(5,w*5,8):
            u,v = 200+s*a,y+rng.randint(-1,max(2,h-2))
            for dx,dy in ((-2,-1),(1,-2),(2,1),(-1,2)):
                if rng.randrange(5):
                    d.line((u+dx,v+dy,u+dx+1,v+dy),255)
                    d.point((u+dx,v+dy+1),light)
    for side in (1,-1):
        for y in (219,238):
            for x in range(0,92 if side<0 else 80,16):
                _hydrangea(d,rng,x if side<0 else 399-x,y+rng.randrange(9),14,light)


def _paving(d,rng,night):
    # Sweep elliptical footprints to preserve a broad, rounded outside curb
    # and the sharp, tapering ends of the planted islands inside the bends.
    ribbon = [_road(i,u/120) for i in range(len(_TURNS)-1) for u in range(121)]
    for dx,dy,offset,ink in ((3,2,1,0),(2,1,1,255),(1,1,0,0),(0,0,0,174 if night else 255)):
        for x,y,w,h in ribbon:
            rise = offset * (1 + h//6)
            d.ellipse((x-w-dx,y-h-dy+rise,x+w+dx,y+h+dy+rise),ink)
    # Short broken courses of the brick surface instead of a continuous hatch.
    for x,y,w,h in ribbon[::6]:
        if h>3 and rng.randrange(3):
            b = y+rng.randint(-h+2,h-2)
            a = x+rng.randint(-w//2,w//2)
            ink = 120 if not night else 255
            width = max(2,w//4)
            d.line((a,b,a+width,b),ink)
            if h>6 and rng.randrange(3)==0:
                d.line((a+width//2,b,a+width//2,b+2),ink)
                d.line((a+width//2,b+2,a+width,b+2),ink)


@lru_cache(maxsize=5)
def _plate(night, off, lamps):
    im = Image.new('L',_SIZE,_SKY)
    d = ImageDraw.Draw(im)
    rng = Random(440)
    d.rectangle((0,81,399,239),0)
    # Small houses along Hyde crest the hill behind the start of the road.
    for x,y,w,h,s,k in [(163,82,24,22,1,1),(222,84,26,25,-1,0),
                        (142,76,28,28,1,2),(237,73,33,32,-1,1),
                        (100,82,39,43,1,0),(272,87,34,42,-1,2),
                        (56,93,40,57,1,1),(311,98,45,64,-1,0),
                        (3,99,49,89,1,2),(361,89,52,112,-1,1)]:
        _facade(d,x,y,w,h,s,k,night,off)
    _gardens(d,rng,night)
    _paving(d,rng,night)
    if lamps:
        for x,y,h in ((127,106,14),(288,122,17),(84,154,22),(344,184,29),(34,207,32)):
            lamp(d,x,y,h)
    return im, im.point(lambda v: 0 if v==_SKY else 255)


# The fleet is ordered by departure, not by position on the hill. Each
# driver keeps the same silhouette all the way down the switchbacks.
_TRAFFIC = ('coupe', 'van', 'taxi', 'roadster', 'wagon', 'taxi', 'van', 'roadster')


def _car(d,phase,dark,model):
    for i,b in enumerate(_TURNS[1:]):
        if phase<b[-1]:
            break
    a = _TURNS[i]
    u = (phase-a[-1])/(b[-1]-a[-1])
    x,y,w,h = _road(i,u)
    s = 1 if b[0]>a[0] else -1
    angle = sin(pi*u)
    van = model == 'van'
    wagon = model == 'wagon'
    taxi = model == 'taxi'
    convertible = model == 'roadster'
    length = .55 if van or wagon else .37 if convertible else .45
    r = round(w*(.38+length*angle))
    y += h//2
    belt = y-h
    roof = belt-round(h*(1.4 if van else .8 if convertible else 1))
    paint = 0 if wagon or convertible else 255
    d.ellipse((x-r-1,y-2,x+r+1,y+1),0)
    d.rounded_rectangle((x-r,y-h-1,x+r,y),min(3,h//2),paint,0)
    # The front narrows to a sliver as the car turns broadside.
    nose = x+s*round(r*(2*angle-1))
    back = x-s*round(r*(.84 if van or wagon else .71))
    rear_post = back+s*round(r*(.07 if van or wagon else .32)*angle)
    post = x+s*round(r*(.62-(.09 if van else .34)*angle))
    front = x+s*round(r*(.85 if van or wagon else .7))
    if convertible:
        # Open cockpit with a driver, scarf and a raked windscreen.
        head = x-s*round(r*.22*angle)
        size = max(1,h//3)
        d.ellipse((head-size,roof+1,head+size,roof+1+2*size),0)
        d.line((head-size,roof+size,head+size,roof+size),255)
        d.line((post,roof,front,belt),0,2)
        d.line((head,belt-2,back,belt-3),0)
        if angle<.5:
            d.line((x-r//2,roof,x+r//2,roof),0)
    else:
        d.polygon([(back,belt),(rear_post,roof),(post,roof),(front,belt)],0,255)
        if h>=5:
            d.line((rear_post,roof+1,post,roof+1),0)
            if h>=7:
                # Sky glancing off the forward glass.
                d.line((post,roof+2,post-s*3,belt-2),176)
            if angle>.27:
                d.line((x,roof+1,x,belt),255)
                if van or wagon:
                    m = (x+rear_post)//2
                    d.line((m,roof+1,m,belt),255)
            if taxi:
                d.rectangle((x-3,roof-3,x+3,roof),255,0)
            if wagon:
                # Roof rack.
                d.line((x-r//2,roof-2,x+r//4,roof-2),0,2)
    d.line((x-r+1,belt,x+r-1,belt),0)
    d.line((x-r+1,belt+1,x+r-1,belt+1),255)
    d.line((x-r+1,y-2,x+r-1,y-2),255-paint)
    if h>=5 and angle>.35:
        if taxi:
            for k in range(x-r+2,x+r-2,4):
                d.rectangle((k,belt+2,k+1,belt+3),0)
                d.rectangle((k+2,belt+4,k+3,belt+5),0)
        elif van:
            d.line((back,belt+2,front,belt+2),0,2)
            d.line((x,belt+2,x,y-2),0)
        else:
            d.line((x-2,belt+3,x,belt+3),255-paint)
    for j in (-1,1):
        k = x+j*(r*2//3)
        radius = max(1,h//3)
        d.ellipse((k-radius,y-1-radius,k+radius,y-1+radius),0)
        if radius>2:
            d.ellipse((k-1,y-2,k+1,y),255)
        else:
            d.point((k,y-1),255)
    if h>=4:
        d.line((nose,belt+1,nose,y-2),0)
        d.line((nose,belt+2,x+s*r,belt+2),0,2)
        for k in (nose,x+s*(r-1)):
            d.line((k,belt+2,k-s,belt+2),255)
        if dark:
            d.line((x+s*r,belt+2,x+s*round(r+h*angle),y-1),255,2)


def lombard(t, night, storm, *, when=None, traffic=True):
    """Return independent L luminance and binary L coverage at t seconds."""
    base,mask = _plate(bool(night), lights_out(when,night), night and when is not None)
    if not traffic:
        return base.copy(),mask.copy()
    im = base.copy()
    d = ImageDraw.Draw(im)
    # Leave several bends between cars. Start at the crest, remove only
    # below the bottom edge; paint the nearest vehicle last.
    gap = (48,19,10,8)[flow(when)]
    trip,phase = divmod(t+5.7,gap)
    for i in range(4):
        age = phase+gap*i
        if age >= _TURNS[-1][-1]:
            break
        _car(d,age,night or storm,_TRAFFIC[(int(trip)-i)%len(_TRAFFIC)])
    if phase<2:
        return im,im.point(lambda v: 0 if v==_SKY else 255)
    return im,mask.copy()
