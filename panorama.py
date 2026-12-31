"""Native-pixel overscan for the living wallpaper, after ambient's two cameras.

The original exposure occupies [0,400) x [0,240) in world coordinates. Each
wing is drawn from the outside in; its shore, road or roof can extend a little
way *into* the old composition. Only the right wing reverses on the way in.
Sky and foreground run across the whole width, including diagonal views.
"""
from functools import lru_cache
from math import sin, cos, pi
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

from bridge_art import field
import argentina_art
import ocean_swell
from travel_art import _buildings, _grove
from west_art import _granite, _rough


WING = 144                 # includes six pixels of cinematic drift
WIDTH = 400 + 2*WING
JOIN = 22
CLEAR = 1                  # same transparent ink as the destination artists

# Local plates and travel plates have independent indices. Keep the keys (not
# the book positions) stable when destinations move between collections.
_LOCAL = ('gate', 'alamo', 'sutro', 'pacifica', 'reyes', 'muir', 'bay',
          'lombard', 'cable', 'peaks', 'tahoe', 'yosemite', 'bixby', 'palace',
          'rock', 'chinatown', 'wharf', 'monterey', 'napa', 'boardwalk')
_HORIZON = dict(gate=154, pacifica=142, reyes=142, bay=158, tahoe=127,
                bixby=135, palace=145, rock=132, wharf=132, monterey=135,
                boardwalk=157, nyc=157, london=157, mumbai=135, ahmedabad=158,
                fuji=151, river=154, paris=157, venice=146, sydney=155,
                iceland=139, dubai=154, gateway=166, unity=161, udaipur=146,
                halfmoon=111, mendocino=119, shasta=151,
                centralpark=142, bigben=157, santorini=132, singapore=155,
                fjords=151, hongkong=155, rockies=149, amsterdam=152, maldives=124,
                amritsar=147, varanasi=159, kerala=143, goa=131, kashmir=139,
                sealink=154, somnath=148, lakeshasta=125, sandiego=133, malibu=118,
                carmel=126, oakland=143, berkeley=110, mammoth=146,
                **argentina_art.WATER)
_FOREST = {'sequoia', 'redwoods', 'muir'}
_ALPINE = {'tahoe', 'yosemite', 'shasta', 'alps', 'iceland', 'fuji',
           'rockies', 'mammoth', 'fjords', 'kashmir', 'lakeshasta'}
_COAST = {'pacifica', 'reyes', 'monterey', 'bixby', 'mendocino', 'halfmoon',
          'malibu', 'carmel', 'somnath'}
_DESERT = {'deathvalley', 'joshua', 'kutch'}
# Argentine plates are painted elsewhere; these only choose the lower bank.
_LAKES = _ALPINE | {'lanin', 'aconcagua', 'peritomoreno', 'bariloche'}
_SHORES = _COAST | {'ushuaia', 'valdes'}
_ARID = _DESERT | {'cardones', 'ischigualasto', 'laslenas'}
_STREET = {'cable', 'chinatown', 'tokyo', 'oldcity', 'kyoto'}
_GARDEN = {'alamo', 'lombard', 'sutro', 'peaks', 'hills', 'napa', 'gir',
           'griffith', 'berkeley', 'centralpark'}


_PALMS = {'dubai', 'mumbai', 'maldives', 'goa', 'kerala', 'oakland', 'sandiego',
          'singapore', 'boardwalk', 'sanjose'}
_PALACES = {'amritsar', 'udaipur', 'jaipur', 'bengaluru', 'gateway', 'varanasi', 'taj'}
_BRIDGES = {'bay', 'nyc', 'london', 'sealink', 'river', 'ahmedabad', 'bigben', 'paris'}


_WET_SKY = {'storm','rain','cloud','snow','partly','fog'}
_INLET = _HORIZON.keys() - {'berkeley','centralpark','goa','maldives','malibu'}
_PAVED = _STREET | {'jaipur','bengaluru','sanjose','city','obelisco','colon'}


def _scene(index, view):
    if view is None:
        return _LOCAL[index % len(_LOCAL)]
    return view.key.casefold().partition(':')[0]


@lru_cache(maxsize=12)
def _wash(width, height, night):
    # Broken, nearly horizontal streaks like the bay in living_bay.sea.
    fog = field(741, (width, height), [(width//10, height//5, 1),
                                      (width//5, height//2, .54), (width//3, height, .43)])
    return fog.point(lambda v: (v-128)*.8 + (38 if night else 190))


def _water(d, start, end, top, bottom, t, night, rough, origin=0):
    for i in range(origin,origin+(end-start)*(bottom-top)//165):
        y = top + (i*73 + i//7*13) % (bottom-top)
        x = start + (i*97 + i//9*17) % (end-start) + round((5+rough*4)*sin(t*1.6+i))
        w = 3 + i % 15 + round(2*sin(t*1.1+i))
        d.line((x, y, x+w, y), 255 if (i%3 if night else i%3 == 0) else 0)


def _stone(d, x, y, w, h, night):
    rim = [(x+w*u, y-h*v) for u, v in ((-.6,0),(-.44,.27),(-.4,.51),(-.22,.6),
            (-.12,.96),(.06,1),(.21,.93),(.34,.56),(.48,.44),(.56,0))]
    d.polygon(rim, 0)
    d.polygon(rim[1:6] + [(x-w*.21,y-h*.16),(x-w*.24,y-h*.4)], 94 if night else 167)
    d.line(rim[1:7], 199 if night else 255)
    d.line([(x+w*.25,y-h*.75),(x+w*.11,y-h*.58),(x,y-h*.2)], 120)


def _surf(d, x, y, w, phase, night, rough):
    """A crest runs along a reef and breaks into falling spray."""
    ink = 211 if night else 255
    for j in range(4):
        a = x-w+round(sin(phase+j)*8) + j*w//4
        b = y+j*2+round(2*sin(phase*.7+j))
        d.line([(a,b),(a+w//3,b-1),(a+w,b+1),(a+w*5//4,b)], ink if j != 2 else 0)
    for j in range(34):
        f = (phase*.21+j*.006) % 1
        a = x+(j*13 % w)-w//2+f*13
        b = y-(3+j%12)*(1.8 if rough else 1)*sin(pi*f)+j%4
        d.line((a,b,a+1+j%4,b+1), ink, 1+(j%4 == 0))


def _bluff(d, r, ridge, foot, night):
    rim = _rough(r, ridge, 4, 1.4)
    d.polygon(rim+[(rim[-1][0],foot),(rim[0][0],foot)], 0)
    for (x,y),(u,v) in zip(rim, rim[1:]):
        s = r.uniform(.2,.9)
        a = x-(foot-y)*s
        d.polygon([(x,y),(u,v),(a+3,foot-4),(x-6,y+12)],
                  r.choice((9,38,89) if night else (34,86,147)))
        if r.random() < .48:
            d.line((u,v,u-(foot-y)*s*.45,v+(foot-y)*.42), 169 if night else 246)
    d.line(rim, 0, 2)


def _cypress(d, r, x, y, h, night):
    a, b = x-h//6, y-h*3//4
    d.line([(x,y),(a,b+h//4),(a+3,b)], 0, max(2,h//9))
    for i in range(8):
        u = x+h*(i-3)//6
        v = b+round(abs(i-3)*h*.07)+r.randrange(-3,4)
        d.line([(a,b+h//4),(u,v+4),(u,v)],0,2)
        _grove(d,r,u,v,max(5,h//4),night)


def _marin(d, f, r, night):
    # A low saddle on the ocean side, then the facets of the headlands and
    # the bright arch of the tunnel over the north approach to the bridge.
    d.polygon([(0,69),(23,81),(52,70),(87,96),(112,92),(152,123),(152,154),(0,154)],
              57 if night else 162)
    _bluff(d,r,[(0,73),(21,80),(42,98),(67,100),(86,116),(109,119),(145,132)],154,night)
    d.polygon([(0,78),(22,85),(44,101),(65,110),(84,128),(39,144),(0,143)],0)
    for j in range(13):
        x, y = j*5, 84+j*3
        _grove(d,r,x,y,7,night)
    _cypress(d,r,14,88,32,night)
    d.rounded_rectangle((41,110,65,143),12,170 if night else 243,0,2)
    d.rounded_rectangle((45,114,61,144),8,0)
    d.line((48,123,48,129),255)
    d.line((58,123,58,129),255)
    # The hairpin widens in perspective; the tangent meets the old deck.
    bend = [(47,130),(59,130),(72,134),(80,134),(94,139),(122,141),(149,142),
            (149,147),(118,149),(93,148),(69,141),(56,137)]
    d.polygon(bend, 88 if night else 165,0)
    d.line(bend[:7],255)
    d.line(bend[7:],0,3)
    d.line(bend[7:],255)
    for j in range(10):
        a = 55+j*9
        b = 144-round(13*max(0,(102-a)/47)**1.4)
        d.line((a,b,a+4,b+(a<91)),255)
    for a in range(98,149,6):
        d.line((a,146,a,149),0)
    d.line((117,136,146,132),0)
    d.line((117,138,146,134),0)
    d.polygon([(112,143),(115,134),(120,134),(127,143)],0)
    f.polygon([(0,121),(16,129),(37,130),(68,147),(109,149),(151,155),
               (157,240),(90,240),(77,200),(61,192),(0,173)],0)
    _bluff(f,r,[(0,123),(18,135),(37,137),(60,148),(96,151),(128,154)],174,night)
    for x in range(4,141,9):
        _grove(f,r,x,129+round(26*sin(x/93)),7,night)
    for a,b,w,h in ((12,187,42,21),(91,211,47,28),(66,202,22,12),(130,204,77,36)):
        _stone(f,a,b,w,h,night)


def _bay_city(d, f, r, night):
    # Skyline viewed across open water. The right wing is reversed at paste,
    # so the pyramid sits north of the rounded glass tower.
    _buildings(d,r,night,150,47,59,76,0,145,True)
    d.rounded_rectangle((25,66,38,149),7,0)
    for y in range(72,139,4):
        d.line((28,y,36,y),255 if night else 205)
    d.polygon([(48,144),(58,63),(66,144)],0)
    d.line((58,80,60,126),255)
    d.rectangle((49,106,65,110),0)
    _buildings(d,r,night,152,42,37,78,0,140)
    d.line((0,153,144,153),0,2)
    # Alcatraz: parade ground, long cellhouse, water tank and lighthouse.
    d.polygon([(14,171),(22,165),(24,160),(37,158),(41,154),(67,151),(82,157),
               (88,164),(101,169),(102,171)],0)
    d.polygon([(31,164),(39,158),(62,158),(48,161),(39,168)],154)
    d.rectangle((38,144,72,156),255,0)
    d.rectangle((42,142,68,144),0)
    for a in range(40,71,4):
        d.line((a,147,a,153),0,2)
    d.rectangle((27,150,33,155),0)
    for x in (27,33):
        d.line((x,155,x,162),0)
    d.polygon([(72,158),(75,137),(78,137),(80,158)],255,0)
    d.rectangle((73,134,80,139),0)
    d.rectangle((75,135,78,137),255)
    d.line((29,166,31,151),255)
    d.line((16,171,101,171),255)
    # The south anchorage and the wooded bluff drop steeply out of the way.
    f.polygon([(62,222),(89,183),(91,164),(105,131),(144,130),(163,144),
               (163,240),(44,240)],0)
    _bluff(f,r,[(92,169),(104,137),(118,129),(145,133)],188,night)
    f.polygon([(103,112),(151,116),(151,132),(100,133)],0)
    f.line((103,114,151,117),255)
    for x in range(108,151,7):
        y = 119+round(.06*(x-144))
        f.line([(x,y+2),(x+3,y+5),(x+6,y+2)],255)
    f.rectangle((99,103,112,138),0)
    f.line((104,106,104,131),255,2)
    for y in (106,111):
        f.line((111,y,147,y+5),0,2)
    for a,b in ((91,156),(104,140),(118,140),(134,137),(147,143)):
        _grove(f,r,a,b,10,night)
    _cypress(f,r,129,140,48,night)
    for a,b,w,h in ((116,208,60,34),(73,218,45,23),(58,228,37,20)):
        _stone(f,a,b,w,h,night)


def _chalet(d, x, base, w, night):
    y = base-w*3//5
    d.rectangle((x-w,y,x+w,base),47 if night else 210,0)
    d.rectangle((x+w//2,y-w//2,x+w//2+3,y),0)
    d.polygon([(x-w-3,y),(x-w//2,y-w//2),(x+w//2,y-w//2),(x+w+3,y)],0)
    d.line([(x-w-3,y),(x-w//2,y-w//2),(x+w//2,y-w//2)],255,2)
    for u in range(x-w+3,x+w-4,7):
        d.rectangle((u,y+3,u+3,base-2),255 if night else 0)


def _artist(key):
    if key in argentina_art.KEYS:
        return argentina_art
    if key=='gate' or key in _COAST:
        import pano_coast as artist
    elif key in _ALPINE or key in _DESERT or key in _GARDEN or key in _FOREST:
        import pano_land as artist
    else:
        import pano_city as artist
    return artist


@lru_cache(maxsize=12)
def _plates(key, seed, right, night):
    if key in argentina_art.KEYS:
        # One wide engraving supplies both the resting view and its overscan.
        return argentina_art.wing(key,right,night)
    r = Random(seed+str(right))
    back = Image.new('L',(WING+JOIN,240),CLEAR)
    front = back.copy()
    _artist(key).paint(ImageDraw.Draw(back),ImageDraw.Draw(front),r,key,right,night,_HORIZON.get(key))
    # Reflect the new shore's own architecture. Retain bridge footings and
    # masonry below the horizon; open water still gets live ripples later.
    if key in (_BRIDGES | _PALACES | {'venice','sydney','singapore','amsterdam','hongkong',
                                     'kerala','kashmir','dubai','mumbai','fuji','rockies','fjords'}) and key in _HORIZON:
        y=_HORIZON[key]
        h=240-y
        tone=48 if night else 193
        shore=ImageOps.flip(back.crop((0,y-h,back.width,y)))
        shore=shore.point([tone if v==CLEAR else round(.61*v+.39*tone) for v in range(256)])
        water=Image.new('L',shore.size,tone)
        for i in range(h):
            k=1+i//9
            j=max(0,min(h-1,i+r.randint(-k,k)))
            water.paste(shore.crop((0,j,shore.width,j+1)),(r.randint(-k,k),i))
        keep=back.crop((0,y,back.width,240)).point([0,255]+[0]*254,'1')
        back.paste(water,(0,y),keep)
    opaque = [255]*256
    opaque[CLEAR] = 0
    return back,back.point(opaque,'1'),front,front.point(opaque,'1')


def _breeze(d, start, stop, y, t, night):
    for x in range(start,stop,3):
        b = y-round(8+7*sin(x*13)+5*cos(x*7))
        a = x+round(3*sin(t*1.4+x*.08)+2*sin(x*21))
        d.line((x,y+4,a,b),0,2)
        d.line((a,b,a-1,b+4),148 if night else 235)


@lru_cache(maxsize=12)
def _join(reveal=12):
    # Full opacity up to the contact line, then a short irregular overlap
    # onto native ink. No reflection, edge stretch or out-of-bounds sampling.
    mask=Image.new('L',(WING+JOIN,240),255)
    d=ImageDraw.Draw(mask)
    for y in range(240):
        x=WING+6+round(2*sin(.07*y)+2*sin(.19*y))
        d.line((x,y,WING+JOIN,y),0)
    mask=mask.filter(ImageFilter.GaussianBlur(1.45))
    if reveal<12:
        # Fade in the overlap as the camera leaves rest. Always fully own
        # newly exposed columns, even for a one-pixel nudge.
        mask.paste(mask.crop((WING,0,WING+JOIN,240)).point(lambda v:v*reveal/12),(WING,0))
    return mask


@lru_cache(maxsize=12)
def _stars(index, minute, station, offset):
    import celestial
    sky=Image.new('L',(400,108))
    d=ImageDraw.Draw(sky)
    alt=celestial.ephemeris(minute,station).sun.alt
    for _,pos,mag in celestial.stars(minute,station):
        x,y=celestial.project(index,pos)
        if not 0<=x<400 and 0<=y<98 and alt<=-3-mag*1.7:
            x-=offset
            if mag<1.4:
                d.line((x-1,y,x+1,y),208)
                d.line((x,y-1,x,y+1),208)
            d.point((x,y),255 if mag<3 else 201)
    return sky


def outsky(host,right,index,t,night,kind,when,period,wind,story,station,view,volume,demo):
    """Another portion of the SAME moving field, before land or water.

    Retain 30px of sky camera travel on both sides. The adjacent window
    overlaps the host so an object near a boundary can move across it.
    """
    offset=174 if right else -174
    width=400-abs(offset)
    src=host.crop((400-width if right else 0,0,400 if right else width,240))
    # Median-ish low-pass along the far edge rejects sparse stars. No cliffs
    # or trees have been composited yet, so this is pure atmospheric light.
    a=width-12 if right else 0
    edge=src.crop((a,0,a+12,240))
    # Reject sparse stars, fine birds and meteors rather than dragging a
    # single point into a bright or dark line across the entire horizon.
    row=edge.filter(ImageFilter.MedianFilter(3)).resize((1,240),Image.Resampling.BOX)
    sky=row.resize((400,240),Image.Resampling.NEAREST)
    if night and not demo:
        stars=_stars(index,int(when.timestamp()//60),station,offset)
        sky.paste(stars,(0,0),stars)
    sky.paste(src,(0 if right else -offset,0))
    if volume:
        import cloud_volume
        cloud_volume.sky(sky,index,kind,night,t,when,period,wind,story,station,view,offset=offset)
    elif kind in _WET_SKY:
        from living_bay import drift
        phase=t*wind+(story.drift(t) if story else 0.)
        if kind in ('partly','fog'):
            m=drift(2,phase,7,offset)
            sky.paste(122 if night else 61,(0,0),m)
            sky.paste(81 if night else 249,(0,-4),m)
            if kind=='fog':
                sky.paste(125 if night else 198,(0,0),drift(3,phase,4,offset))
        else:
            bank=ImageChops.darker(drift(0,phase,3,offset),drift(1,phase,8,offset))
            delta=-19 if night else 24 if kind in ('cloud','snow') else 0
            if delta:
                bank=bank.point(lambda v:max(0,v-19) if night else min(245,v+24))
            if story and story.arriving<1 and kind in ('rain','storm'):
                bank=Image.blend(sky.crop((0,0,400,150)),bank,story.arriving)
            sky.paste(bank)
    if not volume and story and story.cloud:
        import weather_story
        from dataclasses import replace
        from living_bay import drift
        phase=t*wind+story.drift(t)
        bank=ImageChops.darker(drift(0,phase,3,offset),drift(1,phase,8,offset))
        weather_story.clouds(sky,replace(story,rainbow=0.),bank,period in ('afternoon','sunset'),night)
    return sky


@lru_cache(maxsize=16)
def _plantings(key,right,night,month,green):
    """Continue the seasonal overlays, using the main plate's moisture."""
    from seasonal_landscape import _grass, _vineyard
    light=178 if night else 252
    w=WING+JOIN
    if key=='napa':
        # Native rows are defined in west-to-east coordinates. Crop only
        # after projecting the trellises and their seasonal wires and fruit.
        field=Image.new('LA',(WIDTH,240))
        _vineyard(ImageDraw.Draw(field),Random(1828),month,light,green,margin=WING)
        layer=ImageOps.mirror(field.crop((WIDTH-w,0,WIDTH,240))) if right else field.crop((0,0,w,240))
    else:
        layer=Image.new('LA',(w,240))
        d=ImageDraw.Draw(layer)
        coast = key=='gate'
        if coast:
            path=([(84,162),(113,153),(144,158),(165,165),(165,194),(144,189),(105,175)],
                  [(92,167),(122,147),(144,144),(165,152),(165,178),(144,179),(108,187)])[right]
            bank=(104,155,60,17,9) if not right else (108,163,57,-12,12)
        elif key=='alamo':
            y=173 if right else 195
            b=y-6 if right else y+7
            path=[(0,b),(144,y),(165,y),(165,y+27),(144,y+27),(0,b+27)]
            bank=(0,b+8,166,y-b,9)
        else:
            y=159 if right else 163
            path=[(28,y+38),(77,y+16),(144,y),(165,y+5),(165,y+29),(144,y+27),(77,y+31)]
            bank=(66,y+21,100,-16,10)
        d.polygon(path,(light-12-green*26,144))
        layer=layer.filter(ImageFilter.GaussianBlur(2))
        _grass(ImageDraw.Draw(layer),Random(key+str(right)),bank,month in (3,4,5),green,light)
    return layer.split()


def _wing(im,key,seed,right,dx,dy,t,night,kind,options,extension=None,waterline=None,sx=0,sy=0):
    x=400+dx if right else dx
    w=WING+JOIN
    if extension and extension['right']==right:
        # Sky moves more slowly than the bridge. Crop in increasing world X.
        a=(400-JOIN-174 if right else 174-WING)-sx
        sky=extension['sky']
        wing=sky.crop((a,-sy,a+w,240-sy))
        if sy>0:
            wing.paste(sky.crop((a,0,a+w,1)).resize((w,sy)),(0,0))
        elif sy<0:
            wing.paste(sky.crop((a,239,a+w,240)).resize((w,-sy)),(0,240+sy))
    else:
        # Standalone plate studies do not have a live exposure.
        wing=Image.linear_gradient('L').resize((w,240)).point(lambda v:v*.68+(7 if night else 101))
    sea=waterline if waterline is not None else _HORIZON.get(key)
    rolling = sea and key in ocean_swell.EXPOSED and (
        ocean_swell.coast_view(wing,key,t,night,kind,sea,options,
                               origin=400-JOIN if right else -WING,
                               state=extension.get('swell') if extension else None))
    if sea and not rolling:
        # Two non-overlapping intervals from a single 688px sea, animated
        # in world coordinates before mapping the artist's local coordinates.
        origin=WIDTH-w if right else 0
        water=_wash(WIDTH,240-sea,night).crop((origin,0,origin+w,240-sea))
        wing.paste(water,(0,sea))
        d=ImageDraw.Draw(wing)
        _water(d,0,w,sea,240,t,night,kind in ('rain','storm'),origin)
    # Only the coordinate convention of the separately engraved eastern
    # plate is outside-in. Never reuse the western plate or its motion.
    if right:
        wing=ImageOps.mirror(wing)
    back,mask,front,close=_plates(key,seed,right,night)
    wing.paste(back,mask=mask)
    if sea and not rolling and key not in _LOCAL and key not in _COAST:
        d=ImageDraw.Draw(wing)
        for j in range(42):
            a=(j*71+right*43)%w+round(3*sin(t*1.5+j))
            b=sea+2+(j*37)%(237-sea)
            d.line((a,b,a+2+j%11,b),239 if j%3 else 0)
    if kind=='fog':
        wing.paste(110 if night else 192,mask=_mist())
    wing.paste(front,mask=close)
    growth=extension.get('growth') if extension else None
    if growth and not growth[2] and key in ('napa','alamo','sutro','gate'):
        ink,alpha=_plantings(key,right,night,*growth[:2])
        wing.paste(ink,mask=alpha)
    _artist(key).life(ImageDraw.Draw(wing),key,right,t,night,kind,options)
    join=_join(min(12,abs(dx)))
    if right:
        im.paste(ImageOps.mirror(wing),(x-JOIN,dy),ImageOps.mirror(join))
    else:
        im.paste(wing,(x-WING,dy),join)


@lru_cache(maxsize=1)
def _cirrus():
    # A two-dimensional, looping wind field. Shift the repeat to the centre
    # of the tile and blend the join once, not on every animation frame.
    cloud = field(869,(800,146),[(15,6,1),(44,19,.4),(88,47,.25),(200,89,.17)])
    cloud = ImageChops.offset(cloud,400,0)
    cloud.paste(cloud.crop((388,0,389,146)).resize((24,146)),(388,0))
    cloud.paste(cloud.crop((412,0,413,146)).resize((24,146)),(388,0),
                Image.linear_gradient('L').rotate(90).resize((24,146)))
    tile = Image.new('L',(800+WIDTH,146))
    tile.paste(cloud)
    tile.paste(cloud,(800,0))
    return tile


def _clouds(im, t, kind, night):
    # Shared light response with the host's cloud banks.
    from cloud_volume import _profile
    alpha, light = _profile(kind,night)
    x = round(-t*5)%800
    layer = _cirrus().crop((x,0,x+im.width,im.height))
    im.paste(layer.point(light),mask=layer.point(alpha))


def _air(im, t, night, kind, seed):
    """Wind-streaked high clouds or small islands of twinkling starlight."""
    w,h = im.size
    d = ImageDraw.Draw(im)
    r = Random(seed)
    if kind in _WET_SKY:
        _clouds(im,t,kind,night)
    elif night:
        for i in range(w*h//375):
            x,y = r.randrange(w),r.randrange(h)
            if im.getpixel((x,y)) < 105:
                if i%11 == 0:
                    d.line((x-1,y,x+1,y),205)
                    d.line((x,y-1,x,y+1),205)
                d.point((x,y),round(211+44*sin(t*1.75+i)))
    else:
        for j in range(2+w//120):
            x = round((r.randrange(w+100)+t*(3+j%4))%(w+100))-89
            y = r.randrange(3,h-2)
            for i in range(12):
                a = x+r.randrange(0,48)
                b = y+r.randrange(-3,4)
                d.line((a,b,a+r.randrange(8,39),b-1),
                       (127 if night else 244) if i%4 else (40 if night else 130))


@lru_cache(maxsize=1)
def _mist():
    return Image.frombytes('L',(1,240),bytes(max(0,149-abs(y-121)*2) for y in range(240))).resize((WING+JOIN,240))


@lru_cache(maxsize=4)
def _edge_mask(gate, water):
    mask = Image.new('L',(WIDTH,106))
    d = ImageDraw.Draw(mask)
    for x in range(WIDTH):
        b = 24+round(sin(x*.07)*3+cos(x*.14)*2)
        if gate:
            # Reach back into the V between the two existing black banks;
            # those banks now end on either side of a narrow inlet.
            b = min(22, round(4+abs(x-WING-191)*.18))
        elif not water:
            b = 20+round(5*cos(x*.048)+2*sin(.11*x))
        d.line((x,b,x,106),255)
    return mask.filter(ImageFilter.GaussianBlur(3))


@lru_cache(maxsize=8)
def _foreshore(key, seed, night):
    bed = Image.new('L',(WIDTH,106),CLEAR)
    d = ImageDraw.Draw(bed)
    r = Random(seed)
    if key == 'gate':
        # Near banks plunge into the strait; leave the water in the middle
        # open, with a few isolated teeth of rock and a white tideline.
        for x in range(0,WIDTH,14):
            b = round(60-abs(x-WING-191)*.28)+r.randrange(5)
            if abs(x-WING-191) > 65:
                d.ellipse((x-20,-70,x+20,max(-55,b)),32)
                _stone(d,x,b+15,r.randint(35,77),r.randint(19,47),night)
        for x,y,w,h in ((119,54,102,42),(177,49,57,34),(233,60,67,38),(260,64,33,22),
                        (372,58,52,23),(406,60,33,17),(506,37,66,46),(571,55,48,34),
                        (630,54,105,47),(282,97,109,38),(455,94,132,49)):
            _stone(d,x,y,w,h,night)
    elif key == 'amritsar':
        # Continue the two triangular marble steps below the chain. The
        # central gap stays open for the temple reflection, not a quay.
        for side in (-1,1):
            x = WING+200+200*side
            stone = 90 if night else 254
            path = [(x+side*173,0),(x-side*30,0),(x-side*238,106),(x+side*173,106)]
            d.polygon(path,stone)
            d.line(path[1:3],0,2)
            for j in range(4):
                y = j*20+39
                a = x-side*2*(y+15)
                d.line((a,y,x+side*156,y),0,2)
                d.line((a,y+2,x+side*156,y+2),170)
                for u in range(8,300,62):
                    d.line((a+side*u,y,a+side*(u+7),y+18),190 if not night else 47)
    elif key in _INLET:
        if key in _LAKES:
            # Lake views have a continuous dark embankment at the foot of
            # the trees, not an ocean surf break or a row of pier pilings.
            d.rectangle((0,0,WIDTH,106),0)
            for x in range(-9,WIDTH,23):
                _granite(d,r,x,r.randint(50,87),r.randrange(34,81),r.randrange(15,42),night)
        elif key in _SHORES:
            for x in range(-10,WIDTH,38):
                _stone(d,x,round(84+15*sin(x*.029)),r.randrange(36,92),r.randrange(29,57),night)
        elif key in ('wharf','boardwalk','london','nyc','oakland','sandiego','mumbai','bay','puertomadero'):
            # Receding piles on just one side, not a shared fence across
            # every lake, canal, river, reflecting pool and open sea.
            east=key in ('nyc','bay','mumbai','oakland')
            posts=[]
            for i in range(6):
                x=18+43*i+4*i*i
                if east:
                    x=WIDTH-x
                y=31+i*7+r.randint(-3,3)
                posts.append((x,y))
                d.rectangle((x-6,y,x+6,106),12)
                d.line((x-4,y+2,x-4,104),191,2)
                d.ellipse((x-7,y-3,x+7,y+3),180,0)
            for (x,y),(a,b) in zip(posts,posts[1:]):
                d.line([(x,y+7),((x+a)//2,b+17),(a,b+7)],0,2)
        elif key in ('kerala','palace','udaipur','centralpark','ibera'):
            for i in range(77):
                a=r.randrange(WIDTH)
                b=r.randrange(35,106)+round(20*sin(a*.019))
                d.ellipse((a-9,b-2,a+9,b+3),0,186)
                if i%6==0:
                    d.polygon([(a-6,b-8),(a-2,b-4),(a,b-13),(a+3,b-4),(a+6,b-8),(a,b)],234,0)
    elif key in _PAVED:
        d.rectangle((0,0,WIDTH,106),55 if night else 169)
        for y in range(9,108,16):
            d.line((0,y,WIDTH,y),0)
            d.line((0,y+1,WIDTH,y+1),206)
        for x in range(0,WIDTH,53):
            d.line((x,0,x+(x-344)//2,108),55)
        if key == 'cable':
            for x in (374,446):
                d.line((x-33,0,x+148,106),0,6)
                d.line((x-33,0,x+148,106),255,2)
    elif key in _ARID or key in ('maldives','malibu','goa','alps'):
        d.rectangle((0,0,WIDTH,106),97 if night else 218)
        for x in range(-15,WIDTH,27):
            _granite(d,r,x,r.randrange(39,109),r.randrange(23,52),r.randrange(9,25),night)
    else:
        for x in range(-6,WIDTH,11):
            _grove(d,r,x,r.randrange(25,66),21,night)
            if key in _FOREST and x%5 == 0:
                _granite(d,r,x,71,47,31,night)
    return bed


def _down(im, key, seed, dx, dy, t, night, kind):
    bank = _foreshore(key,seed,night)
    water = key in _INLET
    if water:
        strip = _wash(WIDTH,106,night).copy()
        d = ImageDraw.Draw(strip)
        rough = kind in ('rain','storm')
        _water(d,0,WIDTH,0,106,t,night,rough)
        strip.paste(bank,mask=bank.point([255,0]+[255]*254,'1'))
        if key == 'gate':
            for i,(x,y) in enumerate(((90,55),(178,48),(234,59),(370,59),(456,43),(608,49))):
                _surf(d,x,y,63,t*2+i,night,rough)
        elif key in _LAKES:
            _breeze(d,0,WIDTH,80,t,night)
        elif key in _SHORES:
            for x in range(41,WIDTH,116):
                _surf(d,x,67,54,t*2+x,night,rough)
    else:
        strip = bank.copy()
        d = ImageDraw.Draw(strip)
        if key in _PAVED:
            for i in range(84):
                x = round(18+i*43%657+sin(t+i)*4)
                y = 32+i*73%57
                d.line((x,y,x+8+i%17,y-1),255 if i%2 else 0)
        else:
            _breeze(d,0,WIDTH,63,t,night)
    mask = _edge_mask(key=='gate',water)
    # At the very first pixel of tilt only bring in the exposed lip. Blend
    # the overlap in progressively, without popping the bank into existence.
    if dy > -25:
        mask = mask.point(lambda v: v*(-dy)/25)
        ImageDraw.Draw(mask).rectangle((0,36,WIDTH,106),255)
    im.paste(strip,(dx-WING,204+dy),mask)


@lru_cache(maxsize=1)
def _contact():
    return Image.linear_gradient('L').resize((400,11))


@lru_cache(maxsize=1)
def _zenith():
    return Image.linear_gradient('L').resize((400,70)).point(lambda v:(255-v)*.14)


def _up(im, key, seed, dx, lift, t, night, kind):
    # Only fill *new* rows. The host has already painted the catalog above
    # the horizon in the first few rows, and the sun, moon, spires and tree
    # crowns can also reach the top. Do not paint over any of that artwork.
    # Coarse low-pass metering rejects individual stars and thin sun rays;
    # interpolate towards a shared zenith rather than extending any columns.
    edge = im.crop((0,lift,400,lift+12))
    light = edge.resize((11,1),Image.Resampling.BOX)
    mean = sorted(light.tobytes())[5]
    control = Image.new('L',(11,3),mean)
    control.paste(Image.blend(control.crop((0,0,11,1)),light,.38),(0,1))
    control.paste(light,(0,2))
    strip = ImageChops.subtract(control.resize((400,70),Image.Resampling.BILINEAR),_zenith())
    sky = Image.new('L',(WIDTH,70),mean)
    sky.paste(strip,(WING-dx,0))
    _air(sky,t,night,kind,seed+'zenith')
    strip = sky.crop((WING-dx,0,WING-dx+400,70))
    # Restrict contact detail to a shallow atmospheric transition. Narrow
    # occluders disappear into the gradient instead of extruding vertically.
    if key not in _FOREST:
        soft = edge.resize((90,3),Image.Resampling.BOX).resize((400,11))
        strip.paste(ImageOps.flip(soft),(0,59),_contact())
    else:
        d = ImageDraw.Draw(strip)
        r = Random(seed)
        for x in range(-WING,400+WING,17):
            _grove(d,r,x+dx,r.randrange(0,54),23,night)
        for x in range(-WING,400+WING,18):
            _grove(d,r,x+dx,r.randrange(51,64),17,night)
        # Bring the grain of the old trunks into a low branch, at their
        # actual screen positions rather than a flat, clipped canopy line.
        bark = ImageOps.flip(edge)
        strip.paste(bark,(0,58),Image.linear_gradient('L').resize((400,12)))
    im.paste(strip,(0,lift-70))


def displacement(tilt, pitch):
    """Additional (x, y) pixels, beyond both ambient cameras."""
    tilt = max(-1,min(1,tilt))
    pitch = max(-1,min(1,pitch))
    # The IMU spring already smooths the angle. Ease in on top of its small
    # parallax near rest and roll into a longer tracking move at full tilt.
    pan = round(106*tilt*(.55+.45*abs(tilt)))
    lift = round(48*pitch*(.55+.45*abs(pitch)))
    return pan,lift


def draw(im, index, view, tilt, pitch, t, night, kind, options, *, raw=False, extension=None, waterline=None):
    """Extend a composed L frame in place. Inputs are normalized, not pixels.

    Keep the ambient depth offsets on all layers. Only take out the stretched
    margin of the *last* camera; preserve native pixels everywhere else.
    """
    pan,lift = displacement(tilt,pitch)
    if not (pan or lift) or not getattr(options,'panorama',True):
        return
    tilt = max(-1,min(1,tilt))
    pitch = max(-1,min(1,pitch))
    drift = -6*sin(t*.083) if getattr(options,'cinematic',False) else 0
    old_x = round(round(28*tilt)+drift)
    old_y = round(19*pitch)
    dx,dy = pan+old_x,lift+old_y
    key = _scene(index,view)
    seed = view.key if view is not None else key
    # Near rest cinematic drift may move the whole frame against this pan.
    # Its overscan is on the opposite side; don't uncover that hidden side.
    if not raw and pan*old_x < 0:
        dx = pan
    if not raw and pan*old_x > 0:
        edge = 1 if abs(old_x)<=6 else 56
        x = 0 if old_x>0 else 400-edge+old_x
        # This is the inverse of ambient.camera's NEAREST edge enlargement.
        strip = im.crop((x,0,x+edge+abs(old_x),240)).resize((edge,240),Image.Resampling.NEAREST)
        im.paste(strip,(max(x,old_x),0))
    im.paste(im.copy(),(dx if raw and pan else pan,lift))
    if pan and dx:
        sx=round(-round(28*tilt)*.8-drift/2)
        _wing(im,key,seed,dx<0,dx,dy,t,night,kind,options,extension,waterline,sx,round(-old_y*.58))
        if old_y > 0:
            # The new wing begins at the world horizon's vertical offset,
            # below the existing host's overhead. Fill that small corner
            # with its *own* sky, never the unshifted old pixels underneath.
            x = 400+dx if dx<0 else 0
            w = abs(dx)
            patch = im.crop((x,dy,x+w,dy+old_y))
            im.paste(ImageOps.flip(patch).filter(ImageFilter.GaussianBlur(2)),(x,lift))
    if lift > 0:
        _up(im,key,seed,dx,lift,t,night,kind)
    elif lift < 0:
        _down(im,key,seed,dx,dy,t,night,kind)
