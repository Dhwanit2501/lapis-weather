"""Projected, travelling swell for the one-bit seascapes. No frame history.

A column in the painting is a ray out to sea. Equal distances on that ray
occupy fewer rows near the horizon. Two waves fit into one wrapping byte;
Pillow can therefore move an entire field in phase without a Python pixel
loop. Interpolate light *before* the panel's fixed threshold screen.
"""
from functools import lru_cache
from math import exp, floor, log1p, sin, tau

from PIL import Image, ImageChops as C
from bridge_art import field


# Stable IDs, not positions within the user's selected collection.
COAST = {3:'pacifica', 4:'reyes', 12:'bixby', 17:'monterey', 19:'boardwalk'}
BEACHES = frozenset(('goa','somnath','malibu','carmel','mendocino','halfmoon'))
EXPOSED = BEACHES.union(COAST.values())
# Inclination of the beach, phase offset, relative length of the swell.
_SHELF = {'pacifica':(.036,.32,1.), 'reyes':(-.052,.65,.9),
          'bixby':(-.026,.03,1.12), 'monterey':(-.039,.49,.95),
          'boardwalk':(.016,.75,.85), 'goa':(-.03,.41,1.14),
          'somnath':(-.02,.35,1.), 'malibu':(.079,.72,.93),
          'carmel':(.046,.87,1.18), 'mendocino':(.033,.15,1.12),
          'halfmoon':(.012,.2,1.35)}
_MARGIN = 144
_WIDTH = 400+2*_MARGIN
_DEPTH = 136


def _byte(x):
    return max(0,min(255,round(x)))


@lru_cache(maxsize=1)
def _grain():
    # Fixed material coordinates, not fresh noise at each exposure. Larger
    # lobes mark shoals; streaks are channels in the draining foam.
    shape = (_WIDTH,_DEPTH)
    bars = field(604,shape,[(11,6,1),(29,17,.39),(72,36,.24)])
    lace = field(825,shape,[(71,45,1),(149,101,.59),(275,136,.39)])
    chop = field(967,shape,[(45,46,1),(113,104,.48),(193,136,.24)])
    return bars,lace,chop


@lru_cache(maxsize=12)
def _projection(key, bearing):
    slope,offset,scale = _SHELF[key]
    # Integrate the reciprocal of apparent wavelength. Incoming crests
    # separate as they approach; bend them toward the beach in shallow water.
    x = Image.frombytes('L',(_WIDTH,1),bytes(
        round(128*(offset-(slope+.023*bearing/8)*(i-344)/28+
                   .046*sin(i*.036+offset*7)+.014*sin(i*.103)))%256
        for i in range(_WIDTH)))
    y = Image.frombytes('L',(1,_DEPTH),bytes(
        round(128*(2.46*log1p(j/16)/scale))%256 for j in range(_DEPTH)))
    size = (_WIDTH,_DEPTH)
    plane = C.add_modulo(x.resize(size,0),y.resize(size,0))
    bars = _grain()[0]
    warp = bars.point([round((v-128)*.19)%256 for v in range(256)])
    return C.add_modulo(plane,warp)


@lru_cache(maxsize=24)
def _shelf(key,bearing,origin,width,height):
    x = _MARGIN+origin
    box = x,0,x+width,height
    phase = _projection(key,bearing).crop(box)
    bars = _grain()[0].crop(box)
    # Outside the surf zone the waves have dark backs but do not break.
    start = 24 if key!='malibu' else 20
    depth = Image.frombytes('L',(1,height),bytes(
        _byte(min(167,91+(j-start)*2.2)) for j in range(height))).resize(phase.size,0)
    breaker = C.add(bars,depth,1,-136)
    # The very far rows blend into the atmospheric horizon.
    haze = Image.frombytes('L',(1,height),bytes(
        _byte(32+200*(1-exp(-j/16))) for j in range(height))).resize(phase.size,0)
    return phase,breaker,haze


def contact(key,x,depth,t,period,along):
    """Fraction of a wave period since the incident crest reached a reef."""
    phase = _projection(key,round(along*8)).getpixel((_MARGIN+x,max(0,depth)))
    return (t/period-phase/128)%1


def _advect(layer,box,distance,vertical=False):
    """Sample fractional offsets in the same coordinates on both camera wings."""
    x,y,w,h = box
    i = floor(distance)
    def get(n):
        a,b = (x,y-n) if vertical else (x-n,y)
        a %= layer.width
        b %= layer.height
        if a+w<=layer.width and b+h<=layer.height:
            return layer.crop((a,b,a+w,b+h))
        return C.offset(layer,-a,-b).crop((0,0,w,h))
    return Image.blend(get(i),get(i+1),distance-i)


@lru_cache(maxsize=24)
def _profile(night,energy):
    # Face steepens toward the curling lip; a second, weaker wave follows.
    # Smooth tails meet at both ends so no front blinks on at the horizon.
    body,foam = [],[]
    for i in range(256):
        u = ((i+64)%128-64)/128
        power = (.76 if 64<=i<192 else 1.)*(.73+.48*energy/12)
        shine = exp(-((u+.087)/.142)**2)
        hollow = exp(-((u-.105)/.136)**2)
        ridge = exp(-((u+.012)/.042)**2)
        body.append(_byte((66 if night else 149)+power*(46*shine-119*hollow+73*ridge)+
                          16*sin(tau*(u*2+.41))))
        white = exp(-((u+.005)/(.047 if u>0 else .095))**2)
        trailing = .59*exp(-((u+.16)/.155)**2)
        foam.append(_byte(power*(222*white+132*trailing)))
    return bytes(body)*2,bytes(foam)*2


def _sample(layer,table,phase):
    # Rotate the periodic response, not the pixel coordinates. Fractional
    # phases include the last -> first interval of the table.
    i = floor(phase)
    j = (-i)%256
    a = layer.point(table[j:j+256])
    j = (j-1)%256
    return Image.blend(a,layer.point(table[j:j+256]),phase-i)


def surface(key,t,night,height,state,*,origin=0,width=400):
    """Return native luminance, from the local waterline down. Seconds in, no dt."""
    rough,gust,size,period,along = state
    base,shoal,haze = _shelf(key,round(along*8),origin,width,height)
    # The side sea turns the smooth advancing ridge into a peeling lip.
    # Slow groups alter each breaker without restarting the carrier.
    phase = 128*t/period
    bars,lace,chop = _grain()
    box = _MARGIN+origin,0,width,height
    cross = _advect(chop,box,t*(2.9*along+3.6*gust))
    ripple = _advect(lace,box,t*(1.75+rough),True)
    # A slower crossing swell opens and closes the gaps between fronts.
    group = _advect(bars,box,t*(4*along+1.8*gust))
    warp = C.add(group,cross,1.7,-22).point(_BEND)
    front = C.add_modulo(base,warp)
    body,white = _profile(night,round(size*12))
    sea = _sample(front,body,phase)
    glints = C.add(cross,ripple,1.85,-11)
    sea = C.add(sea,glints,1,-127)
    # The shoal reaches breaking depth in patches, then air entrains in
    # the face. Thin, stretched gaps appear as the spent foam drains.
    comb = _sample(front,white,phase)
    drive = 128-35*size-13*sin(.017*phase)
    rim = C.add(comb,Image.blend(shoal,group,.32),1,-round(drive))
    foam = C.add(rim,ripple,1,-132).point(_FROTH)
    sea.paste(228 if night else 255,mask=foam)
    far = Image.new('L',sea.size,94 if night else 179)
    far.paste(sea,mask=haze)
    return far


_BEND = bytes(round((v-128)*.16)%256 for v in range(256))
_FROTH = bytes(_byte((i-112)*2.1) for i in range(256))


def coast_view(im,key,t,night,kind,top,options,*,origin=0,state=None):
    """Ocean below the land/boat plates. No Bay observations at travel sites."""
    if not (getattr(options,'water_motion',True) and getattr(options,'effects',True)):
        return False
    if state is None:
        rough = {'storm':.94,'rain':.55,'fog':.12,'snow':.27}.get(kind,.26)
        state = (rough,.4,.31+rough*.6,9-rough*3,.65)
    moving = t if getattr(options,'motion',True) else 0.
    water = surface(key,moving,night,im.height-top,state,origin=origin,width=im.width)
    im.paste(water,(0,top))
    return True
