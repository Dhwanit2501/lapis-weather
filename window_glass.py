"""Screen-space weather on the glass and around the large HUD glyphs.

Both passes are stateless. The glass sees the grayscale landscape; the type
pass sees an already screened frame in L, with the actual white ink in mask.
"""
from functools import lru_cache
from math import cos, sin, pi
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from rainfall import intensity, rate_for
from wallpaper import HEADER_OFFSET


# The bottom 25 rows are under the desktop toolbar.
PANE = (400, 215)


def _unit(x):
    return max(0., min(1., x))


def _smooth(x):
    u = _unit(x)
    return u*u*(3-2*u)


@lru_cache(maxsize=1)
def _sites():
    # A mix of pinned micro-beads and pairs gathering enough water to run.
    # Don't rain on the small print (the pane is also used without a HUD).
    rng = Random(2427)
    sites = []
    while len(sites) < 23:
        x, y = rng.randrange(7,393), rng.randrange(14,184)
        if (x < 170 or x > 265) and (y < 85 or y > 163):
            continue
        if all(abs(x-a) > 18 or abs(y-b) > 39 for a,b,*_ in sites):
            sites.append((x,y,rng.random(),rng.uniform(8,21),rng.choice((-1,1))))
    return tuple(sites)


def _pair(x, y, phase, side, dx, dy):
    """A pinned bead, a smaller one creeping into it, then one heavier lens."""
    # At contact the two surfaces touch; the joined drop departs slowly
    # before gravity takes over. Pitch changes the descent, roll the route.
    gather = _smooth((phase-.19)/.37)
    run = _unit((phase-.56)/.44)
    x += dx*(.08+.08*gather+.88*run)
    y += dy*(.08+.08*gather) + run*run*(239-y+dy*1.05)
    if phase < .56:
        r = 1 + (phase > .07) + (phase > .28)
        yield round(x), round(y), r
        if phase > .13:
            gap = 1-gather
            yield round(x+gap*(side*6-dx*.18)), round(y-4-13*gap), 1+(phase>.32)
    else:
        yield round(x+1.7*sin(run*11)*run), round(y), 4 if run < .55 else 3


def _lens(p, x, y, r):
    # A small inverted sample of the actual scene inside a dark meniscus;
    # the bottom catches a second, weaker reflection of the light above.
    if not (r < x < 399-r and r < y < 214-r):
        return
    if r == 1:
        p[x,y] = 240
        p[x,y+1] = 24
        return
    if r >= 3:
        upper = p[x,max(0,y-r*2)]
        lower = p[x,min(214,y+r*2)]
        for j in range(1-r,r):
            width = r-1 if abs(j) < r-1 else r-2
            # Dark contact band above the refracted lower crescent.
            tone = 32+lower//3 if j < 0 else 66+upper//2
            for i in range(-width,width+1):
                p[x+i,y+j] = tone
            p[x-width-1,y+j] = p[x+width+1,y+j] = 13
        p[x-1,y-r+1] = p[x-2,y-r+2] = p[x-1,y-r+2] = 255
        p[x+1,y+r-1] = p[x,y+r-1] = p[x+2,y+r-2] = 215
        p[x-1,y+r] = p[x+1,y+r] = 22
    else:
        p[x-1,y] = p[x+1,y] = 25
        p[x-1,y-1] = 255
        p[x,y+1] = 213
        p[x-1,y+1] = p[x+1,y+1] = 47
    p[x,y-r] = p[x,y+r] = 14


@lru_cache(maxsize=2)
def _edge(frozen):
    """Lacy, patchy condensation; the denser frozen edge grows fern tips."""
    rng = Random(4871)
    w,h = PANE
    film = Image.new('L', PANE)
    d = ImageDraw.Draw(film)
    for v in range(16):
        d.rectangle((v,v,w-1-v,h-1-v),outline=round(202*(1-v/16)**2))
    # Combine fine grain with patches of clearer glass. Generate the two
    # noise fields in bulk rather than drawing thousands of individual dots.
    grain = Image.frombytes('L',PANE,rng.randbytes(w*h))
    patches = Image.frombytes('L',(24,13),rng.randbytes(24*13)).resize(PANE)
    film = ImageChops.multiply(film,ImageChops.add(grain,patches,offset=-86))
    if not frozen:
        return film
    d = ImageDraw.Draw(film)
    for side, length in enumerate((w,h,w,h)):
        # Frame coordinates: u along a side, v inward from that side.
        def pos(u,v):
            return ((u,v),(w-1-v,u),(u,h-1-v),(v,u))[side]
        for u in range(4,length,rng.randrange(26,39)):
            u += rng.randint(-9,9)
            size, slope = rng.randint(9,23), rng.uniform(-.8,.8)
            d.line([pos(u,0),pos(round(u+size*slope),size)],215)
            for v in range(2,size-1,3):
                a = round(u+v*slope)
                for sign in (-1,1):
                    n = round((size-v)*rng.uniform(.18,.52))
                    d.line([pos(a,v),pos(round(a+n*(sign+slope)),v+n)],rng.randint(118,232))
    return film


@lru_cache(maxsize=8)
def _film(frozen, opacity):
    return _edge(frozen).point(lambda v: v*opacity/64)


def _cold(weather, kind):
    temp = getattr(weather,'temperature',None)
    if kind == 'snow' or (temp is not None and temp <= 32):
        return True, 1.
    humidity = getattr(weather,'humidity',None)
    damp = .7 if humidity is None else _unit((humidity-45)/45)
    cold = 0. if temp is None else _unit((50-temp)/14)
    return False, max(.54 if kind == 'fog' else 0., cold*(.45+.55*damp))


def _sweep(im, dry, age, direction):
    # A bowed wet front takes just under a second to cross the pane.
    # Restore *only* the pane, never erase the sky, scenery or heavy streams.
    w,h = PANE
    x = round((w+70)*_smooth(age/.78))-35
    if direction < 0:
        x = w-x
    line = [(x+direction*round(20*sin(pi*y/h)+2*sin(y*.18)),y) for y in range(0,h+1,5)]
    edge = -1 if direction > 0 else w
    mask = Image.new('L',PANE)
    ImageDraw.Draw(mask).polygon([(edge,0),*line,(edge,h)],255)
    im.paste(dry,(0,0),mask)
    d = ImageDraw.Draw(im)
    for i in range(2,len(line)-1,6):
        d.line(line[i:i+3],184)


def draw(im, t, when, kind, weather, sample, tilt, wipe, *, night=False):
    """Weather on the stationary pane, after the camera and before grading."""
    gain = 0.
    if sample is not None:
        gain = sample.gain
    elif kind in ('rain','storm'):
        rate = getattr(weather,'rain',None)
        if not rate and hasattr(weather,'rain') and hasattr(weather,'code'):
            rate = rate_for(weather)
        gain = intensity(rate or (7. if kind=='storm' else 1.))
    frozen, fog = _cold(weather,kind)
    if not (gain or fog):
        return
    age, direction = wipe if wipe is not None else (-1.,1)
    sweeping = 0 <= age < .78
    if sweeping:
        dry = im.crop((0,0,*PANE))
    elif age >= 0:
        # Hold clear, then individual drops reappear before frost reforms.
        gain *= _smooth((age-2)/13)
        fog *= _smooth((age-3)/(42 if frozen else 22))
    if fog:
        im.paste(231 if frozen else 192,(0,0),_film(frozen,round(fog*64)))
    if gain:
        # Include heavy streams in the same wipe as individual beads. The
        # landscape, falling rain, and roof runoff are behind the pane.
        if kind in ('rain','storm') and weather is not None:
            rate = sample.rate if sample is not None else rate_for(weather)
            if rate > 5:
                from weather_detail import _glass
                restore = _smooth((age-3)/12) if age >= .78 else 1.
                _glass(ImageDraw.Draw(im),t,night,_unit((rate-5)/5)*restore,(0,0),False)
        p = im.load()
        dx,dy = tilt
        sites = _sites()
        for i,(x,y,offset,period,side) in enumerate(sites[:round(gain*len(sites))]):
            phase = (t/period+offset)%1
            if i%3 == 0:
                for bead in _pair(x,y,phase,side,dx,dy):
                    _lens(p,*bead)
            else:
                _lens(p,x,y,1+(i%2 and .12<phase<.86))
    if sweeping:
        _sweep(im,dry,age,direction)


# Only the clock and temperature have room for glints. Include a margin for
# the ornaments, but not the date, caption, hint, progress bar or toolbar.
_CLOCK = (0,HEADER_OFFSET,180,60+HEADER_OFFSET)
_READING = (267,HEADER_OFFSET,400,46+HEADER_OFFSET)


@lru_cache(maxsize=8)
def _glyphs(size, data):
    """Keep broad strokes and find their exposed tops and drip points."""
    ink = Image.frombytes('L',size,data)
    h = size[1]
    # Opening removes small print and thin icon strokes. Keep the original
    # ink separately as the occluder, including the colon and AM/PM.
    broad = ink.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    p = broad.load()
    tops, feet = [], []
    # One drip per numeral, even for very wide and narrow strokes (4, 1).
    # Ignore the colon, degree sign and small letters on either side.
    start = 0
    for end,occupied in enumerate(broad.getprojection()[0]+[0]):
        if occupied:
            continue
        if end > start:
            box = (start,0,end,h)
            _,y0,_,y1 = broad.crop(box).getbbox()
            if end-start < 9 or y1-y0 < 19:
                broad.paste(0,box)
            else:
                foot = [x for x in range(start,end) if p[x,y1-1]]
                feet.append((foot[len(foot)//2],y1-1))
                for x in range(start,end):
                    y = next(y for y in range(y0,y1) if p[x,y])
                    if y-y0 <= 6:
                        tops.append((x,y))
        start = end+1
    # A narrow black gutter keeps moving objects visually behind the type.
    guard = ink.filter(ImageFilter.MaxFilter(3))
    return ink,guard,broad,tops,feet


@lru_cache(maxsize=6)
def _caps(size, data, step):
    ink,_,_,tops,_ = _glyphs(size,data)
    light = Image.new('L',size)
    d = ImageDraw.Draw(light)
    t = step/4
    # Uneven wind-packed crowns sitting *on* each curved shoulder. A fine
    # stippled seam separates the snow from the white stroke below it.
    for x,y in tops:
        depth = round(2.1 + .9*sin(.28*x) + .52*sin(x*1.77) + .65*sin(t*.49+x*.08))
        if depth > 0:
            d.line((x,y-depth,x,y-1), 242)
            if x%3:
                d.point((x,y-1),41)
            if depth >= 3 and x%5 == 2:
                d.point((x,y-depth-1),164)
    return ImageChops.subtract(light,ink)


def _drips(d, feet, t, storm):
    for i,(x,y) in enumerate(feet):
        phase = (t/(2.8+i*.54)+i*.29+.26)%1
        if i%2 and not storm:
            continue
        length = round(2+3*phase)
        if phase > .78:
            y += round(1+7*((phase-.78)/.22)**2)
            length = 3
        d.line((x,y+1,x,y+length),235)
        if length>2:
            d.point((x-1,y+length-1),251)
            d.point((x+1,y+length-1),182)


def _mist(d, w, t, wind):
    # A few thin, raised veils pass *through* the gaps between the strokes.
    for i in range(6):
        x = round((wind*t*(4+i*.59) + 73*i+18)%(w+47))-47
        y = 17+(i*13)%24+round(2*sin(.4*t+i))
        d.line((x,y,x+38,y),51)
        d.line((x+7,y-1,x+30,y-1),79)
        d.line((x+4,y+2,x+17,y+2),98)


def _birds(d, t):
    # Leave the clock in peace between passes. Draw in the same temporary
    # layer as the light, so even the moving wing tips disappear behind ink.
    lead = round((t*14+29)%512)-12
    for i in range(2):
        x = lead-i*17
        y = round(25+4*sin(t*.87+i)+6*i)
        wing = round(2*sin(t*5.3+.64*i))
        span = 5-i
        d.line([(x-span,y-wing),(x-2,y-1),(x,y+1),(x+2,y-1),(x+span,y-wing)],211)


def _sun_offset(when, weather):
    sun = getattr(weather,'sun',{}).get(when.date())
    if sun and sun[0] and sun[1] and sun[1] > sun[0]:
        progress = (when-sun[0])/(sun[1]-sun[0])
    else:
        progress = (when.hour+when.minute/60-6)/12
    return round(5*cos(pi*_unit(progress)))


@lru_cache(maxsize=12)
def _lighting(size, data, shift):
    _,guard,broad,_,_ = _glyphs(size,data)
    light = Image.new('L',size)
    if shift is None:
        # A broken silver border above and to one side.
        light.paste(broad,(1,-2))
        outside = light.filter(ImageFilter.MaxFilter(3))
        light = ImageChops.subtract(outside,light).point(lambda v: v*.34)
    else:
        light.paste(broad,(shift,3+abs(shift)//3))
    return ImageChops.subtract(light,guard)


def lettering(im, mask, t, when, kind, weather, night, options):
    """Add restrained weather accents behind the HUD; never repaint its ink."""
    if not getattr(options,'lettering',True) or not getattr(options,'effects',True):
        return
    sun = not night and kind in ('sun','partly')
    moon = night and kind in ('moon','partly','sun')
    if not sun and not moon and kind not in ('snow','rain','storm','fog','cloud'):
        return
    for box in (_CLOCK,_READING):
        mask_part = mask.crop(box)
        if not mask_part.getbbox():
            continue
        key = mask_part.size,mask_part.tobytes()
        ink,guard,_,tops,feet = _glyphs(*key)
        if not tops:
            continue
        if moon:
            im.paste(255,box,_lighting(*key,None))
            continue
        if sun or kind == 'cloud':
            if getattr(options,'shadows',True):
                shift = _sun_offset(when,weather) if sun else 0
                # A cast shadow on a light scene; on the black HUD it reads
                # as a faint screened reflection on the glass instead.
                im.paste(34 if sun else 21,box,_lighting(*key,shift))
            if not (box == _CLOCK and sun and getattr(options,'wildlife',True)):
                continue
        if kind == 'snow':
            im.paste(255,box,_caps(*key,round(t*4)))
            continue
        light = Image.new('L',mask_part.size)
        d = ImageDraw.Draw(light)
        if kind in ('rain','storm'):
            _drips(d,feet,t,kind=='storm')
        elif kind == 'fog':
            _mist(d,light.width,t,-1 if (getattr(weather,'wind',0) or 0)<0 else 1)
        else:
            _birds(d,t)
        # Caps and pendant drops meet the strokes; all other effects stay
        # at least a pixel away from every mark, including small lettering.
        protect = ink if kind in ('rain','storm') else guard
        im.paste(255,box,ImageChops.subtract(light,protect))
