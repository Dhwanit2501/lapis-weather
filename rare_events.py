"""Short, local-time cameos on the original California plates, before screening.

Offline: python3 -B rare_events.py whale /tmp/whale.png --age .63
Run with -h for names. Age is normalized over the entire shot.
"""
from functools import lru_cache
from math import atan2, cos, pi, sin, tau
from random import Random
from typing import NamedTuple

from PIL import Image, ImageChops, ImageDraw


# Launch points on the actual rooftop, tree line, lagoon and pier engravings.
_ROOST = {1:(132,76), 2:(290,113), 4:(82,142), 6:(104,76), 7:(147,60),
          8:(116,96), 9:(150,88), 12:(182,81), 13:(99,149), 14:(306,111),
          15:(140,64), 16:(284,103), 19:(136,94)}
# Gaps between towers and above the skyline (x, y, maximum radius).
_BURSTS = {0:(188,44,24), 1:(210,24,15), 6:(196,41,21), 9:(194,26,17),
           14:(198,37,23), 16:(226,48,26), 19:(203,23,16)}
# Hours are local; night/visibility checks below use the actual sky, not a
# fixed approximation to sunrise. Duration varies slightly from shot to shot.
_SHOTS = {
    0: ('helicopter', 8, 18, 18), 3: ('dolphins', 7, 19, 7),
    5: ('deer', 6, 20, 16), 10: ('meteor', 0, 24, 2.4),
    11: ('rainbow', 8, 18, 21), 14: ('ship', 6, 20, 27),
    17: ('whale', 7, 19, 10), 18: ('balloon', 6, 11, 36),
}


class Shot(NamedTuple):
    name: str
    start: float  # seconds since local midnight, civil not UTC
    duration: float
    direction: int
    variation: float


@lru_cache(maxsize=48)
def schedule(index, day):
    """Candidate shots for a local date, independent of frame cadence/weather."""
    if not 0 <= index < 20:
        return ()
    rng = Random(day.toordinal()*101 + index)
    shots = []

    def window(name, start, end, length, chance=.46, interval=1800):
        for slot in range(start, end, interval):
            if rng.random() < chance:
                duration = length*rng.uniform(.89, 1.12)
                offset = rng.uniform(30, interval-duration-30)
                shots.append(Shot(name, slot+offset, duration,
                                  rng.choice((-1, 1)), rng.random()))

    if index in _SHOTS:
        name, first, last, length = _SHOTS[index]
        if name == 'deer':
            window(name, first*3600, 9*3600, length)
            window(name, 16*3600, last*3600, length)
        elif name == 'meteor':
            window(name, 0, 6*3600, length)
            window(name, 20*3600, 24*3600, length)
        else:
            window(name, first*3600, last*3600, length)
    if index in _ROOST:
        window('flock', 6*3600, 10*3600, 9)
        window('flock', 16*3600, 20*3600, 9)
    if index in _BURSTS:
        # Same celebrations as seasonal_art, confined to the show itself.
        date = day.month, day.day
        if date == (7, 4):
            window('fireworks', 21*3600+15*60, 22*3600, 10, .8, 540)
        elif date in ((12, 31), (1, 1)):
            start = 24*3600-900 if date == (12, 31) else 0
            window('fireworks', start, start+900, 10, .9, 300)
    return tuple(sorted(shots, key=lambda s: s.start))


def _allowed(name, night, kind, weather, options):
    if kind in ('storm', 'rain', 'snow') or (getattr(weather, 'rain', 0) or 0) > 0:
        return False
    if night != (name in ('meteor', 'fireworks')):
        return False
    if name in ('deer', 'whale', 'dolphins', 'flock') and not options.wildlife:
        return False
    if name in ('ship', 'balloon', 'helicopter') and not options.traffic:
        return False
    if name == 'fireworks' and not options.seasonal:
        return False
    fog = kind == 'fog' or (getattr(weather, 'fog', 0) or 0) >= .35
    if name == 'ship':
        return fog and options.effects
    visibility = getattr(weather, 'visibility', None)
    if fog or (visibility is not None and visibility < 3000):
        return False
    speed = getattr(weather, 'speed', None)
    if speed is None:
        speed = abs(getattr(weather, 'wind', None) or 0)
    if speed > (15 if name == 'balloon' else 42):
        return False
    if name in ('rainbow', 'balloon'):
        return kind in ('sun', 'partly') and (name != 'rainbow' or options.effects)
    if name == 'meteor':
        return kind in ('moon', 'partly', 'unknown')
    return True


def _ease(x):
    x = min(1, max(0, x))
    return x*x*(3-2*x)


def _whale(im, u, sign, v, index):
    # Reuse the engraved humpback (blow, rolling back, flukes and wake),
    # in the pocket of open water to the right of Lone Cypress.
    from PIL import ImageFilter
    from wildlife import whale
    # wildlife.whale expects x=59, y=167 and moves 54 px. Register it on
    # a shorter track in the channel, ahead of the reef at y=162.
    x = round(357 + 6*(v-.5) + sign*(u-.5)*19)
    dx = x-round(59+sign*(54*u-22))
    dy = round(178+2*v)-167
    # Keyline the dark flukes where they pass the offshore rocks.
    plate = Image.new('L',(130,176),128)
    whale(plate,u,sign,0)
    body = plate.crop((0,138,130,176))
    ink = body.point([255]+[0]*255)
    im.paste(246,(dx,dy+138),ink.filter(ImageFilter.MaxFilter(3)))
    im.paste(body,(dx,dy+138),body.point([255]*128+[0]+[255]*127))


def _dolphins(im, u, sign, v, index):
    # Staggered leaps in the Mori Point shallows left of the near stack.
    d = ImageDraw.Draw(im)
    for j, delay in enumerate((0, .17, .43, .64)):
        p = (u-delay)/.36
        if not 0 < p < 1:
            continue
        q = (p-.1)/.68
        y = round(175-j%2*5+2*v)
        x0 = 79+sign*(j*13-21)
        x = x0+sign*round(61*(q-.5))
        height = 18 + 4*v - (j%2)*4
        a = atan2(height*4*(2*q-1), 61)
        def pt(b,c):
            return (x+sign*round(b*cos(a)-c*sin(a)),
                    y+min(0,round(5-4*height*q*(1-q)+b*sin(a)+c*cos(a))))
        if 0 < q < 1:
            body = [(-13,3),(-10,4),(-5,0),(-3,-2),(-4,-5),(0,-3),
                    (5,-3),(9,-2),(11,0),(14,1),(10,2),(5,2),(1,5),
                    (2,2),(-3,2),(-9,5),(-13,7),(-11,5)]
            pts = [pt(*b) for b in body]
            d.line(pts+[pts[0]], 248, 3)
            d.polygon(pts, 0)
            d.line([pt(4,1),pt(8,1)],235)
        for start, pos in ((0,-27),(.69,29)):
            age = (p-start)/.31
            if 0 < age < 1:
                cx = x0+sign*pos
                r = round(13*sin(pi*age)**.5)
                d.line((cx-r,y+1,cx+r,y+1),0)
                d.line((cx-r,y,cx+r,y),255)
                for i in range(-3,4):
                    dx = round(i*age*4)
                    h = round((5+i%3)*4*age*(1-age))
                    d.line((cx+dx,y-h,cx+dx,y-h+2),255)


def _meteor(im, u, sign, v, index):
    # Persistent train fading from the rear; always above the Sierra crest.
    px = im.load()
    for j in range(108):
        age = u*1.5-j/108
        if 0 <= age < .5:
            x = 218+sign*(j-54)
            y = round(8 + 6*v + j*(.27-.06*v))
            level = round(255*_ease(j/12)*_ease((108-j)/21)*(1-2*age)**.82)
            for dy, value in ((0,level),(1,level*.78),(-1,level*.52)):
                px[x,y+dy] = max(px[x,y+dy],round(value))


@lru_cache(maxsize=1)
def _bow():
    # Short concentric light/dark bands cut into the waterfall mist, with
    # a feathered base at each end. No tint or wash over the rest of the sky.
    ink = Image.new('L',(90,52))
    mask = Image.new('L',ink.size)
    for dst, tones in ((ink,(239,96,255,155,246)),(mask,(132,139,194,162,135))):
        d = ImageDraw.Draw(dst)
        for i, tone in enumerate(tones):
            r = 41-2*i
            d.arc((45-r,45-r,45+r,45+r),180,360,tone,2)
    fade = Image.frombytes('L',(1,52),bytes(round(255*_ease((46-y)/16)) for y in range(52)))
    return ink, ImageChops.multiply(mask,fade.resize(mask.size))


def _rainbow(im, u, sign, v, index):
    # Tunnel View's existing waterfall is Bridalveil (x=310, lip y=93).
    ink, mask = _bow()
    opacity = _ease(u*4)*_ease((1-u)*4)*(.91+.09*sin(13*u))
    im.paste(ink,(round(250+v*9+sign*u*4),103),mask.point(lambda k:k*opacity))


def _flock(im, u, sign, v, index):
    x0,y0 = _ROOST[index]
    # Fan toward the central sky before banking away from the roofline.
    spread = 158+sign*22
    sign = 1 if x0 < 190 else -1
    d = ImageDraw.Draw(im)
    for j in range(9):
        p = (u-j*.021)/.83
        if not 0 < p < 1:
            continue
        x = x0+sign*round(spread*p**1.25+(j%3-1)*(10+32*p)+8*sin(j*4+5*p))
        y = round(y0*(1-p)**1.48 - 20*p + (j%4)*7*p + 3*sin(14*p+j))
        w = round((5.5-2*p)*_ease(p*18)*_ease((1-p)*6))
        if w:
            flap = round(w*(.28+.61*cos(64*p+3*j+v)))
            pts = [(x-w,y-flap),(x-w//2,y-1),(x,y+1),(x+w//2,y-1),(x+w,y-flap)]
            d.line(pts,231,3)
            d.line(pts,0)
            d.point((x,y),0)


def _balloon(im, u, sign, v, index):
    # A smaller, more distant companion rises from behind the east ridge.
    # The large foreground balloon is part of the original Napa plate.
    x = round(270+sign*25*(u-.5)+4*v)
    y = round(99-140*u+2*sin(u*11))
    tile = im.crop((x-13,y,x+14,y+36))
    d = ImageDraw.Draw(tile)
    profile = ((0,3),(2,7),(6,11),(10,12),(15,11),(20,8),(26,3))
    def edge(f):
        return [(13+round(f*r),b) for b,r in profile]
    outline = edge(1)+edge(-1)[::-1]
    d.polygon(outline,250)
    for left,right in ((-1,-.7),(-.39,.05),(.46,.81)):
        d.polygon(edge(left)+edge(right)[::-1],0)
    d.line(outline+outline[:1],0)
    d.line((10,26,11,31,15,31,16,26),0)
    d.rectangle((11,31,15,34),0)
    d.line((12,32,14,32),255)
    h = min(36,89-y)
    if h > 0:
        im.paste(tile.crop((0,0,27,h)),(x-13,y))


def _helicopter(im, u, sign, v, index):
    from bridge_art import bridge
    x = round(200+sign*452*(u-.5))
    y = round(68 + 11*v - 34*u + 4*sin(u*9))
    box = (x-23,y-10,x+24,y+11)
    tile = im.crop(box)
    d = ImageDraw.Draw(tile)
    def pt(a,b):
        return 23+sign*a,10+b
    def line(*pairs, ink=0):
        d.line([pt(*pair) for pair in pairs],ink)
    hull = [(-18,-5),(-16,-5),(-14,-2),(-5,-2),(-2,-4),(5,-4),
            (9,-2),(12,2),(10,4),(0,4),(-5,0),(-16,-1)]
    d.polygon([pt(*p) for p in hull],0)
    d.polygon([pt(5,-3),pt(8,-1),pt(10,1),pt(5,1)],255)
    line((0,-2),(3,-2),(3,0),(0,0),(0,-2),ink=245)
    for a in (0,7):
        line((a,3),(a-1,6))
    line((-4,6),(10,6),(12,5))
    line((2,-4),(2,-7))
    span = round(15+2*sin(113*u))
    line((2-span,-7),(2+span,-7))
    a,b = round(3*cos(87*u)),round(3*sin(87*u))
    line((-17-a,-3-b),(-17+a,-3+b))
    # Keep even the single-pixel suspension cables in front of the cabin.
    im.paste(tile,box[:2],ImageChops.invert(bridge()[1].crop(box)))


def _deer(im, u, sign, v, index):
    # Relay the existing walk cycle onto the fern bank left of Redwood Creek.
    # Keep the hooves on the near bank and the muzzle clear of the split rail.
    from wildlife import deer
    walk = .5*(_ease(u/.35)+_ease((u-.64)/.36))
    x = round(239 + 10*v + sign*100*(walk-.5))
    ground = round(187-.12*(x-203))
    left = round(104+sign*62*(walk-.5))
    foot = round(148-5*walk)
    dx,dy = left+35-x,foot-ground
    plate = im.crop((dx,dy,dx+340,dy+210))
    deer(plate,u,sign,v)
    im.paste(plate,(dx,dy))


def _ship(im, u, sign, v, index):
    # Alcatraz shipping channel. The bow meets the bank first; the wheelhouse
    # and a diminishing wake disappear last, leaving the original sea intact.
    x = round(200+sign*(345*u-232))
    y = round(171+3*v-5*u)
    box = (x-49,y-21,x+50,y+8)
    tile = im.crop(box)
    d = ImageDraw.Draw(tile)
    def pt(a,b):
        return 49+sign*a,21+b
    def line(a,b,h,ink):
        d.line((pt(a,h),pt(b,h)),ink)
    d.polygon([pt(-28,-5),pt(29,-6),pt(24,0),pt(-24,0)],16)
    line(-22,20,-2,209)
    for j in range(5):
        a = j*7-11
        for b in range(-10-(j%3)*2,-5):
            line(a,a+5,b,49 if b%4 else 118)
    for b in range(-14,-5):
        line(-22,-15,b,32)
    line(-24,-13,-15,30)
    line(-21,-16,-13,239)
    d.line((pt(-19,-15),pt(-19,-19)),32)
    for j in range(4):
        k = round(2*sin(u*48+j*3))
        line(-48+k+j*4,-18+k,1+j,240 if j%2 else 73)
        line(-19+k+j*3,22-j*4,2+j,220 if j%2 else 53)
    row = bytes(round(228*_ease((.84-u-(i-49)*sign/345)/.32)) for i in range(99))
    im.paste(tile,box[:2],Image.frombytes('L',tile.size,row*tile.height))


def _fireworks(im, u, sign, v, index):
    # Sparse willow trails, not pulses: no sky illumination or bright core.
    x,y,r = _BURSTS[index]
    px = im.load()
    for j, start in enumerate((0,.27,.56)):
        p = (u-start)/.44
        if not 0 < p < 1:
            continue
        cx = x+sign*(j-1)*16
        strength = 235*_ease(p*8)*_ease((1-p)*2)
        trail = []
        for h in range(10):
            q = p-h*.025
            if q <= 0:
                break
            trail.append((cx+sign*4*q, y+r*.76*q*q, 1-(1-q)**3,
                          round(strength*(1-h*.069))))
        for k in range(18):
            a = tau*(k/18+v+j*.18)
            reach = r*(.73+.23*sin(7*k+j))
            dx,dy = cos(a)*reach,sin(a)*reach
            for x0,y0,radius,value in trail:
                pos = round(x0+dx*radius),round(y0+dy*radius)
                px[pos] = max(px[pos],value)


_ART = {'whale':_whale, 'dolphins':_dolphins, 'meteor':_meteor, 'rainbow':_rainbow,
        'flock':_flock, 'balloon':_balloon, 'helicopter':_helicopter, 'deer':_deer,
        'ship':_ship, 'fireworks':_fireworks}


def draw(im,index,when,t,night,kind,weather,options,tilt,wall=None):
    """Draw in place. Pass full local datetime wall if when has minute precision.

    The clock owns both start and progress, so skipping frames, seeking, or
    resuming the display changes no trajectories. Ground subjects are in plate
    coordinates: the compositor applies camera movement after this pass.
    """
    if not 0 <= index < 20 or not getattr(options,'rare_moments',True):
        return
    now = wall or when
    if now.fold:  # do not replay the repeated civil hour at the fall transition
        return
    second = now.second + now.microsecond*1e-6
    elapsed = now.hour*3600 + now.minute*60 + second
    for shot in schedule(index,now.date()):
        if shot.start > elapsed:
            break
        age = elapsed-shot.start
        if age < shot.duration and _allowed(shot.name,night,kind,weather,options):
            paint = _ART[shot.name]
            if shot.name == 'meteor':
                # Register the distant train to the same parallax as the stars.
                dx,dy = tilt if isinstance(tilt,tuple) else (tilt,0)
                dx = round(-.8*dx + (3*sin(t*.083) if options.cinematic else 0))
                dy = round(-.58*dy)
                from night_life import _cover
                box = (dx,dy,300+dx,55+dy)
                sky = im.crop(box)
                paint(sky,age/shot.duration,shot.direction,shot.variation,index)
                ridge = _cover(10).crop(box)
                im.paste(sky,(dx,dy),ImageChops.invert(ridge))
            else:
                paint(im,age/shot.duration,shot.direction,shot.variation,index)
            return


# Use the real schedule and live compositor offline, including weather, the
# one-bit screen and each original plate's existing animation and occlusion.
_EXAMPLES = {'whale':(17,.63), 'dolphins':(3,.2), 'meteor':(10,.49),
             'rainbow':(11,.5), 'flock':(13,.43), 'balloon':(18,.37),
             'helicopter':(0,.58), 'deer':(5,.33), 'ship':(14,.57),
             'fireworks':(16,.42)}


def preview(name, age=None):
    """Return a screened offline frame, without contacting any services."""
    from datetime import datetime, timedelta
    from california import SF, Weather, conditions, landscape_station
    from living_bay import draw as landscape
    from weather_atlas import Layers
    index, default = _EXAMPLES[name]
    age = default if age is None else age
    if not 0 <= age <= 1:
        raise ValueError('age must be between 0 and 1')
    midnight = datetime(2026,7,4,tzinfo=SF)
    for _ in range(7):
        shot = next((s for s in schedule(index,midnight.date()) if s.name == name),None)
        if shot:
            break
        midnight += timedelta(days=1)
    else:
        raise ValueError('No preview shot found for '+name)
    wall = midnight + timedelta(seconds=shot.start+age*shot.duration)
    when = wall.replace(second=0,microsecond=0)
    night = name in ('meteor','fireworks')
    code = 45 if name == 'ship' else 0
    weather = Weather(60,code,not night,when,{},station=landscape_station(index),
                      fog=.55 if code else 0)
    return landscape(index,when,(60,*conditions(code,not night)),'',20,'photo',None,
                     14+age*shot.duration,night,weather=weather,seasonal=False,
                     layers=Layers(weather,wall=wall))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name',choices=_EXAMPLES)
    parser.add_argument('output',help='output PNG path')
    parser.add_argument('--age',type=float,help='shot progress, 0 to 1')
    args = parser.parse_args()
    preview(args.name,args.age).save(args.output)
