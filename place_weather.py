"""Weather accents registered to the original travel plates, before camera/HUD.

Only illustrative cues: seasonal high water isn't a tide gauge, and the
Icelandic lights aren't an aurora forecast. No fetching or wall clock here.
"""
from math import cos, pi, sin

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import ambient
import argentina_life
import global_art
import india_art
import west_art
from travel_art import _drive


def _bank(im, t, y, h, tone, strength, drift):
    """Two ragged, soft-edged ribbons. Work at quarter resolution."""
    mask = Image.new('L', (100, h))
    d = ImageDraw.Draw(mask)
    for x in range(100):
        a = x*.09 - t*drift*.028
        mid = h*(.52 + .09*sin(a) + .05*cos(3*a+t*.62))
        r = h*(.22 + .07*sin(2*a) + .05*cos(4*a))
        alpha = round(strength*(.76+.24*cos(a*.83+t*.2)))
        d.line((x, mid-r, x, mid+r), alpha//2)
        d.line((x, mid-r*.56, x, mid+r*.53), alpha)
    mask = mask.filter(ImageFilter.BoxBlur(h*.085)).resize((400, h*4), Image.Resampling.BILINEAR)
    im.paste(tone, (0, y-2*h), mask)


def _spray(d, t, x, y, height, drift):
    # Stagger impacts along the sea wall. Backwash slides down after the
    # fan of whitewater; only detached flecks reach the top of the plume.
    crest = (t*.48+x*.147) % 1
    h = height*(.17+.83*sin(pi*crest)**3)
    for i in range(42):
        p = (i*.382 + t*.97) % 1
        u = x + (i%11-5)*1.8 + p*((i*13%35-17)*height/27 + drift)
        v = y - h*(.4+i%7*.11)*4*p*(1-p) + i%3
        w = 1+int(p<.4)
        d.line((u, v, u+2, v+round(4*p-2)), 255 if i%5 else 68, w)
        if i%4 == 0:
            d.line((x-9-i*p, y+i%6, x-1-i*p, y+i%6), 244, w)


def _drips(d, t, x, y, drop, drift, phase):
    p = (t*1.63+phase*.618) % 1
    u, v = x+p*drift*.26, y+drop*p*p
    d.line((x-2, y, x+2, y), 255)
    d.line((u, v-1, u, v+3), 0, 3)
    d.line((u, v-1, u, v+2), 255)
    if p < .45:
        r = p*14
        a, b = x+drift*.26, y+drop
        d.ellipse((a-r, b-r*.25, a+r, b+r*.25), outline=255)


def _brooklyn(d, t, snow):
    # Beads converge at the low point of each Brooklyn Bridge cable span.
    for x, y, width, rise, sag in ((41,91,189,-40,42), (230,51,216,16,35)):
        for i in range(15):
            p = (t*.14+i*.37) % 1
            trough = .5+rise/(8*sag)
            q = (1-p)*(i%2)+p*trough
            a = round(x+q*width)
            b = round(y+q*rise+4*sag*q*(1-q))
            if 63 < a < 210 or a > 282:
                d.ellipse((a-2,b-4 if snow else b,a+2,b+3), 255, 0)
                if snow:
                    d.line((a-5,b-3,a+5,b-3),255,2)


def _kites(d, t, wind):
    # Uttarayan: a cut-paper patang, a bowed spar and a little knotted tail.
    for i, (x,y,w) in enumerate(((53,58,5),(120,29,8),(166,51,6),(204,22,12),
                                  (245,46,9),(280,18,6),(339,50,6))):
        phase = t*(.77+.015*abs(wind))+i*2.7
        x += round(9*sin(phase))
        y += round(6*cos(phase*1.3))
        a = round(w*.38*sin(phase*.83))
        top, foot = (x+a,y-w), (x-a,y+w)
        left, right = (x-w,y-a), (x+w,y+a)
        d.polygon([top,left,foot,right],255,0,2)
        d.polygon([top,left if i%2 else right,foot],0)
        d.line([left,(x,y-w//3),right],0)
        d.line([(x-a+round(j*.32*sin(j*.54-t*3)-wind*j*.024), y+w+j)
                for j in range(w+1)],0)
        d.polygon([(x-a,y+w),(x-a-3,y+w+4),(x-a+3,y+w+4)],0)


def _dust(im, t, y, night, speed, wind):
    drift = (-1 if wind < 0 else 1)*min(46,10+speed)
    _bank(im,t,y,30,112 if night else 193, min(206,round(96+speed*3)),drift)
    d = ImageDraw.Draw(im)
    for i in range(59):
        x = (i*97+t*drift*(.74+.12*(i%5)))%430-20
        b = y+19*sin(i*37+t*.56)+9*cos(i*1.37+t*.74)
        d.line((x,b,x+1+i%13,b-1), 229 if night or i%3 else 56)


def _fuji(d, t, night, snow):
    if snow:
        # Snow packs on the four exposed swept roofs; the fifth is in the boughs.
        for i in range(4):
            h, w = 50+i*27, 39+i*5
            d.line([(310-w-3,h+11),(315-w,h+14),(294,h+7),(303,h),
                    (317,h),(326,h+7),(305+w,h+14),(313+w,h+11)],226 if night else 255,5)
            for x in (312-w,307+w):
                d.polygon([(x-2,h+14),(x+2,h+14),(x,h+20+i)],255)
                p = (t*.47+x*.17)%1
                d.line((x,h+20+21*p*p,x+1,h+22+21*p*p),255,2)
        return
    # The plate already sheds petals. A nearer branch unfurls from the left.
    for i,(x,y) in enumerate(((2,158),(29,139),(55,132),(74,109),(89,96))):
        dx = round((i+1)*sin(.94*t+i*.3))
        if i:
            d.line((a,b,x+dx,y),0,7-i)
        a,b = x+dx,y
        for j in (-1,1):
            u, v = a+16*j, b-16+round(3*sin(t+i+j))
            d.line((a,b,u,v),0,2)
            for k in range(3):
                cx, cy = u+k*8, v+round(6*cos(i*4+k*2))
                for petal in range(5):
                    angle = petal*2*pi/5+t*.13
                    px, py = cx+4*cos(angle), cy+4*sin(angle)
                    d.ellipse((px-3,py-3,px+3,py+3),255,0)
                d.ellipse((cx-1,cy-1,cx+1,cy+1),0)


def _tokyo(im, t, night, wet, traffic, rain, wind):
    # Segmented neon edging on the four existing shop awnings. Shop lights
    # and train windows trail separately on the rain-slick pedestrian crossing.
    d = ImageDraw.Draw(im)
    for side in (-1,1):
        for i, (a,b) in enumerate(((31,52),(52,83),(83,137),(137,228))):
            level = round(189+64*sin(1.75*t+side+i*2)) if night else 136
            x = 196+side*a
            d.line((x-side*7,140,196+side*b,132),level,2)
            for j in range(0,b-a,6):
                d.line((x+side*j,148,x+side*j,152+i*2), level if j%12 else 0,2)
            if wet:
                for j in range(14):
                    y = 162+a//3+j*2
                    u = x+round(side*.86*j+5*sin(2.7*t+.9*j+i))
                    d.line((u-4,y,u+4+j//3,y),level if j%4 else 0,1+j%2)
    if not wet:
        return
    if traffic:
        # Match travel_art's three-car train: only the center opening is visible.
        start = round((t*24+260)%562)-155
        for car in (start,start+50,start+100):
            for x in range(car+4,car+47,6):
                if 166 <= x <= 225:
                    for j in range(10):
                        u = x+round(2*sin(j+t*3)+j*(x-196)*.04)
                        d.line((u-1,164+j*2,u+2,164+j*2),255 if night else 0)
    if rain:
        for i,x in enumerate((85,117,130,145,151,244,251,263,277,307)):
            _drips(d,t,x,142,43,wind,i)


def _alps(im, t, night, snow, speed, wind, far, near, traffic):
    if snow:
        # Ground spindrift, not a second screen of falling snow.
        drift = (-1 if wind<0 else 1)*min(60,16+speed)
        _bank(im,t,117,48,187 if night else 248,min(198,round(92+3*speed)),drift)
        d = ImageDraw.Draw(im)
        for i in range(76):
            x = (i*117+t*drift*(1+i%4*.4))%460-32
            y = 99+i*43%99+5*sin(t*2+i)
            d.line((x,y,x+7+i%21,y-2),255 if i%4 else 126,1+i%2)
    if not traffic:
        return
    # Add warning lamps and frosted caps to the existing cabins, preserving
    # the trees that hide the lower lift; never run another car on the line.
    layer = im.copy()
    d = ImageDraw.Draw(layer)
    for i in range(2):
        x = round((99+i*152+t*6)%304)-26
        y = global_art._cable(x)+4*i+11
        x += far
        if snow:
            d.rounded_rectangle((x-14,y-3,x+14,y+2),2,255,0)
        light = round(135+120*sin(t*4+i))
        for a in (x-12,x+12):
            d.ellipse((a-2,y+15,a+2,y+19),light,0)
    # Keep drifting snow over the foreground as well as the mountains.
    mask = global_art._plates('alps',night)[1][1]
    im.paste(layer, mask=ImageChops.invert(ambient.camera(mask,0,0,near)))


def _venice(im, t, night, near, rise):
    # Back up over the palace steps and shorten the striped bricole. The
    # middle of the canal belongs to the gondola, so leave that lane alone.
    d = ImageDraw.Draw(im)
    for side in (-1,1):
        for a in range(78,213,3):
            x = 196+near+side*a
            depth = (a-78)/130
            foot = 145+round(42*depth**2)
            y = foot-round(rise*(.54+depth)+2*sin(t*1.5+a*.13))
            d.line((x,y,x,foot+6), (82 if night else 169)+round(43*sin(a*.35+t)),4)
            d.line((x,y,x+side*3,y),255 if a%5 else 0)
            for j in range(6):
                v = y+3+j*4+round(3*sin(a+j+t))
                d.line((x,v,x+side*(4+a%9),v),255 if j%2 else 43)
        # Reinstate the tops of mooring poles where they cross the waterline.
        for j in range(3):
            x = 196+near+side*(86+j*31)
            y = 159+j*22-round(rise*(.44+.21*j)+sin(t*2+j)*2)
            w = 3+j*2
            top = 133+j*2
            d.rectangle((x-w,top,x+w,y),0)
            for b in range(top+2,y-w,2*w):
                d.line((x-w+1,b+w,x+w-1,b),255,w-1)
            for b in range(y,161+j*22):
                a = x+round(2*sin(t*2+b*.91))
                d.line((a-w,b,a+w,b),220 if b%4 else 69)
            d.ellipse((x-w-3,y-2,x+w+3,y+2),outline=255)


def _iceland(im, t, near):
    # Use the existing curtain itself, not a second sky. Cast the light
    # from its luminous parts onto the open fjord, up to the sloping bank.
    glow = im.crop((0,6,240,47)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    glow = glow.filter(ImageFilter.BoxBlur(2)).point(lambda v: max(0,min(168,3*v-84)))
    area = (0,144,240,198)
    light = Image.new('L',(240,54))
    for j in range(54):
        width = min(228,228+near-max(0,j-20)*3)
        x = round(5*sin(t*2+j*1.25)+3*sin(j*.35+t))
        row = round(j*.70+2*sin(j+t))
        light.paste(glow.crop((0,row,width,row+1)),(x,j))
    im.paste(ImageChops.screen(im.crop(area),light),area)


def _spillway(d, t, dx, heavy):
    # Flow starts below the gate and fans out into turbulent white water.
    for i in range(2,13,1 if heavy else 2):
        x = 9+11*i+dx
        y = 120+i
        d.polygon([(x-2,y),(x+2,y),(x+9,149),(x-1,149)],207)
        for j in range(4):
            p = (t*.95+j*.25+i*.17)%1
            u = x+round(p*5+j-2)
            v = y+round((146-y)*p*p)
            d.line((u,v,u+1,v+2),255 if j%2 else 70)
            d.ellipse((u-4,145-p*5,u+2,150),outline=255)


def _taj(d, t, x, wind):
    # Pair of expanding wave fronts around each jet. Keep the central
    # fountain and the marble coping intact as the basin narrows.
    for i,y in enumerate((175,191,213,236)):
        for j in (0,.5):
            p = (t*.45+j+i*.26)%1
            w = round((i+2)*(3+6*p))
            h = max(1,round(w*.19))
            a = x+round(wind*.19*p)
            box = (a-w,y-h,a+w,y+h)
            for start in (-46,134):
                d.arc(box,start,start+92,0,2)
                d.arc(box,start,start+92,255)


def _palace(im, t, night, dx, near, traffic, speed):
    # Mirror the lit arches rather than adding generic glitter to the lake.
    # Calm water resolves individual openings. Chop breaks them into shards.
    boat = round((t*5.4+284)%542)-70+near
    mirror = im.crop((47+dx,81,350+dx,145)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    alpha = max(.24,.72-speed*.012)
    # Keep the original railing, flowers and boat on top at both tilt limits.
    area = (0,148,400,207)
    lake = im.crop(area)
    cover = india_art._plates('udaipur',night)[1][1].crop((12-near,148,412-near,207))
    if traffic:
        cover.paste(255,(boat-39,0,boat+39,29))
    for j in range(lake.height):
        phase = t*1.54+j*1.31
        shift = round((1+j*.06+speed*.08)*sin(phase))
        x = 47+dx+shift
        row = j+round(2*cos(phase)) if j>2 else j
        line = mirror.crop((0,row,mirror.width,row+1))
        original = lake.crop((x,j,x+line.width,j+1))
        reflected = Image.blend(original,line,alpha*(.81+.19*cos(phase*1.7)))
        lake.paste(reflected,(x,j))
    im.paste(lake,area,ImageChops.invert(cover))


def _mirage(im, t, y, intensity, caravan=False):
    # A thin, inverted copy of the foothills wavers at the hot horizon.
    area = (0,y,400,y+12)
    original = im.crop(area)
    shimmer = original.copy()
    for j in range(12):
        v = y-1-round((1.7+.45*cos(1.7*t+j))*j)
        dx = round(4*sin(j+t*2.8))
        strip = im.crop((0,v,400,v+1))
        shimmer.paste(Image.blend(original.crop((0,j,400,j+1)),strip,
                                  intensity*(1-j/12)),(dx,j))
    # The dark hut details and camels are between us and the shimmering air.
    mask = original.point([0]*160+[255]*96) if caravan else None
    im.paste(shimmer,area,mask)


def _rann(im, t, night, rain):
    # Submerge the salt seams beneath shallow sheets of water. Reflect the
    # actual caravan, if present; the front camel's feet end at row 169.
    y = 170
    mirror = im.crop((0,87,400,y)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    water = Image.new('L',(400,70),71 if night else 167)
    for j in range(70):
        v = round(j*1.13)
        dx = round((1+j*.076)*sin(j*.84+2*t))
        water.paste(mirror.crop((0,v,400,v+1)),(dx,j))
    water = Image.blend(water,Image.new('L',water.size,51 if night else 118),.38)
    d = ImageDraw.Draw(water)
    for i in range(157):
        x = (i*137)%400+round(7*sin(i+t))
        b = i*13%70
        d.line((x,b,x+2+i%16,b),255 if i%3 else 57)
    # An irregular waterline; smooth out the boundary with the drier flats.
    mask = Image.new('L',water.size,223 if rain else 186)
    d = ImageDraw.Draw(mask)
    for x in range(0,400,3):
        b = round(6+3*sin(x*.085+t)+3*cos(x*.21))
        d.line((x,0,x,b),46,3)
    im.paste(water,(0,y),mask.filter(ImageFilter.BoxBlur(1)))


def _shasta(im, t, night, dx):
    # Layered standing lenticular, tethered to the summit even as the rim
    # curls. The cap grows to leeward, not a drifting fair-weather cloud.
    mask = Image.new('L',(144,42))
    d = ImageDraw.Draw(mask)
    for i in range(3):
        w = round(29+12*i+5*sin(t*.89+i))
        x, y = 72+round(4*cos(t*.57+i)), 10+8*i
        d.ellipse((x-w,y-6,x+w,y+6),235)
        d.arc((x-w,y-6,x+w,y+6),0,180,67,3)
    box = (177+dx,11,321+dx,53)
    cloud = im.crop(box)
    cloud.paste(155 if night else 250,(0,0),mask.filter(ImageFilter.BoxBlur(1)))
    d = ImageDraw.Draw(cloud)
    d.arc((x-w,y-6,x+w,y+6),0,180,86 if night else 142,2)
    im.paste(cloud,box)


def _sequoia(im, t, night, wind, near, shafts, needles):
    if shafts:
        # Filtered light ends at the foreground trunks, not on their faces.
        mask = Image.new('L',(200,120))
        d = ImageDraw.Draw(mask)
        for i,top in enumerate((103,108,121,129)):
            x = top+round(2*sin(.41*t+i))
            a = x-49
            w = 4+i%3*3
            d.polygon([(x,0),(x+2,0),(a+w,98),(a-w,98)],round(104+31*sin(t*.54+i)))
        mask = mask.filter(ImageFilter.BoxBlur(1.4)).resize(im.size,Image.Resampling.BILINEAR)
        front = west_art._plates('sequoia',night)[3]
        mask.paste(0,(near,0),front)
        im.paste(255,(0,0),mask)
    if needles:
        d = ImageDraw.Draw(im)
        for j in range(13):
            p = (t*(.08+.012*(j%4))+j*.382)%1
            a = t*1.7+j
            x = round((j*109+sin(a)*13+wind*p*2)%424)+near
            y = round(p*222+4*sin(a*.7))
            u,v = x+round(6*sin(a)), y+round(6*cos(a))
            d.line((x,y,u,v),0,2)
            d.line((x,y,u+2,v-2),233)
            d.line((x,y,u-2,v+2),0)


def _dawn(when, weather):
    sun = (getattr(weather,'sun',None) or {}).get(when.date())
    if sun and sun[0]:
        # Both times refer to the destination. Use wall minutes so a caller
        # can also provide a naive local clock in an offline preview.
        rise = sun[0]
        return -40 <= (when.hour-rise.hour)*60+when.minute-rise.minute <= 85
    return 5 <= when.hour < 8


def draw(im, key, when, t, night, kind, weather, options, tilt=0):
    """Finish travel.draw's L frame. Caller supplies destination time and weather."""
    if not getattr(options,'effects',True):
        return
    key = key.strip().casefold()
    tilt = max(-28,min(28,tilt))
    month = when.month if getattr(options,'seasons',True) else 0
    water = getattr(options,'water_motion',True)
    traffic = getattr(options,'traffic',True)
    fog = getattr(options,'deep_fog',True)
    wind = max(-50,min(50,getattr(weather,'wind',None) or 0))
    speed = min(80,max(abs(wind),getattr(weather,'speed',None) or 0))
    temp = getattr(weather,'temperature',None)
    rain = kind in ('rain','storm')
    heavy = kind == 'storm' or rain and (getattr(weather,'rain',0) or 0) >= 5
    wet = rain or getattr(options,'memory',True) and (getattr(weather,'wet',0) or 0) > .24
    dry = not wet and kind in ('sun','partly','moon','cloud')
    sun = not night and kind in ('sun','partly')
    hot = sun and dry and temp is not None and temp >= 90
    monsoon = 6 <= month <= 9
    if key in argentina_life.SITES:
        argentina_life.season(im,key,when,t,night,kind,weather,options,tilt,_bank,_dust,_spray,_dawn)
        return
    d = ImageDraw.Draw(im)

    # The original six plates are flat; the later books have different
    # parallax ratios. Don't apply the outer camera translation a second time.
    if key == 'nyc' and (rain or kind == 'snow'):
        _brooklyn(d,t,kind=='snow')
    elif key == 'london':
        if fog and kind == 'fog':
            _bank(im,t,139,31,128 if night else 221,192,wind or 7)
        if rain:
            for i,x in enumerate((15,42,70,163,182,201,216,312,346,377)):
                _drips(d,t,x,143,27,wind,i)
    elif key == 'mumbai' and water and (rain or speed >= 24 or monsoon and speed >= 12):
        for x in (249,274,304,331,352):
            h = (x-173)*(.10+.05*monsoon+.06*heavy+speed*.0014)
            _spray(d,t,x,_drive(x)+3,h,wind*.35)
    elif key in ('ahmedabad','oldcity'):
        # Old City already has two kites; launch the festival crowd only
        # over the river. In the pol, rain drips from the carved balconies.
        if (key=='ahmedabad' and month==1 and 7 <= when.day <= 16 and not night
                and dry and speed < 36 and getattr(options,'seasonal',True)):
            _kites(d,t,wind)
        elif dry and (speed >= 22 or hot and speed >= 12):
            _dust(im,t,121 if key=='ahmedabad' else 161,night,speed,wind)
        elif key=='oldcity' and rain:
            for i in range(10):
                x = (-1 if i%2 else 1)*(97+17*(i//2))
                _drips(d,t,200+x+round(.42*tilt),145-round(abs(x)*.29),
                       round(abs(x)*.72),wind,i)
    elif key == 'fuji':
        if kind == 'snow' or month in (12,1,2) and temp is not None and temp <= 32:
            _fuji(d,t,night,True)
        elif month in (3,4) and (month==4 or when.day>=20) and not heavy:
            _fuji(d,t,night,False)
    elif key == 'tokyo' and (night or wet):
        _tokyo(im,t,night,wet,traffic,rain,wind)

    far, near = round(-.42*tilt), round(.39*tilt)
    if key == 'alps':
        _alps(im,t,night,kind=='snow',speed,wind,far,near,traffic)
    elif key == 'paris' and night:
        # The hourly sparkle radiates from the lacy edges of the tower.
        if when.minute < 5 and getattr(options,'rare_moments',True):
            for i in range(51):
                y = 31+i*43%98
                x = 233+far+(1 if i%2 else -1)*round(2+((y-28)/18)**2)
                r = round(3*sin(i*13+t*3.5))
                if r>0:
                    d.line((x-r,y,x+r,y),255)
                    d.line((x,y-r,x,y+r),255)
    elif key == 'venice' and water and (heavy or month in (10,11,12,1) and (rain or speed>=25)):
        _venice(im,t,night,near,12+5*heavy+min(4,speed//10))
    elif key == 'sydney' and (rain or sun):
        # Water sluices off the shell tips; glazed tiles sparkle in sun.
        for i,x in enumerate((182,198,249,286,320,356)):
            if rain:
                _drips(d,t,x+far,140,19,wind,i)
            elif getattr(options,'shadows',True):
                p = (t*.21+i*.35)%1
                a = x+far+round((226-x)*p*.52)
                y = 131-round(54*p)
                w = round(4*sin(p*pi))
                d.line((a-w,y,a+w,y),255)
                d.line((a,y-w,a,y+w),255)
    elif key == 'iceland' and water and night and kind in ('moon','partly','sun'):
        if getattr(options,'sky_events',True) and month not in (5,6,7):
            _iceland(im,t,near)
    elif key == 'dubai' and dry:
        visibility = getattr(weather,'visibility',None)
        if speed >= 21 or speed >= 10 and (hot or visibility is not None and visibility < 5000):
            _dust(im,t,118,night,speed,wind)

    far, near = round(-.38*tilt), round(.42*tilt)
    if key == 'gateway' and water and (rain or speed >= 25):
        for x in (102,138,263,315):
            _spray(d,t,x+far,165,9+6*monsoon+5*heavy,wind*.3)
    elif key == 'unity' and water and (rain or monsoon and wet):
        _spillway(d,t,far,monsoon or heavy)
    elif key == 'taj':
        if fog and (kind == 'fog' or _dawn(when,weather) and not rain and speed < 21):
            _bank(im,t,142,22,150 if night else 235,190 if kind=='fog' else 139,wind or 5)
        if water:
            _taj(d,t,200+far,wind)
    elif key == 'udaipur' and water:
        _palace(im,t,night,far,near,traffic,speed)
    elif key == 'kutch':
        if water and (heavy or monsoon and (wet or month in (7,8,9))):
            _rann(im,t,night,rain)
        elif hot:
            _mirage(im,t,120,.68,caravan=True)

    far, near = -round(.31*tilt), round(.42*tilt)-12
    if key == 'joshua' and month in (3,4,5) and kind != 'snow':
        # Dense cream yucca flower panicles rise above the spiky rosettes.
        for x,y in ((258,65),(216,97),(294,77),(322,88)):
            a = x+near+round((2+speed*.05)*sin(t+x))
            d.line((x+near,y,a,y-22),0,3)
            for j in range(14):
                u = a+round((6-j*.35)*sin(2.5*j))
                v = y-13-j
                d.ellipse((u-2,v-3,u+2,v+2),255,0)
    elif key == 'deathvalley' and hot:
        _mirage(im,t,125,min(.88,.36+(temp-90)*.02))
    elif key == 'shasta' and kind in ('partly','cloud','snow') and speed>=16:
        if getattr(options,'cloud_depth',True):
            _shasta(im,t,night,far)
    elif key in ('halfmoon','mendocino'):
        if fog and (kind=='fog' or (getattr(weather,'fog',0) or 0) > .25):
            _bank(im,t,88 if key=='halfmoon' else 110,26,129 if night else 226,177,wind or 7)
        if water and (speed >= 24 or heavy):
            for x,y in (((34,198),(71,187)) if key=='halfmoon' else ((141,159),(225,162))):
                _spray(d,t,x+near,y,13+speed*.36,wind*.58)
    elif key == 'sequoia':
        shafts = sun and getattr(options,'shadows',True)
        needles = kind!='snow' and (month in (8,9,10,11) or speed>=15)
        _sequoia(im,t,night,wind,near,shafts,needles)
