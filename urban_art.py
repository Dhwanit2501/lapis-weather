"""Ink plates at the display's pixel pitch. Sky and weather are separate passes."""

from functools import lru_cache
from random import Random

from PIL import Image, ImageDraw

_SIZE = 400, 240
_SKY = 1  # reserved value; keep the alpha cut independent of the halftone screen


def _foliage(d, rng, x, y, w, h, light=0):
    """An uneven canopy with a few cut highlights on its sunward edge."""
    d.ellipse((x-w, y-h, x+w, y+h), 0)
    for _ in range(w+4):
        u = rng.randint(-w, w)
        v = round(h * (1 - (u/w)**2)**.5)
        a, b = x+u, y+rng.randint(-v, v)
        r = rng.randint(1, max(2, h//2))
        d.ellipse((a-r, b-r, a+r, b+r), 0)
        if light and b <= y:
            d.line((a-r, b-r+1, a, b-r), light)
            d.point((a-r-1, b-r+2), light)


def _cypress(d, rng, x, base, top, lean, light):
    # Bent trunk splitting into wind-combed, horizontal fans.
    joint = (x+lean//3, (base+top)//2+6)
    d.polygon([(x-5,base), (x,base-12), joint, (x+lean,top+5),
               (joint[0]+4,joint[1]), (x+5,base)], 0)
    for dx, dy, w in [(-26,27,12), (24,22,14), (-15,13,18), (6,5,21),
                       (25,11,10), (-5,21,15), (-9,3,9)]:
        a, b = x+lean+dx, top+dy
        d.line([joint, (x+lean+dx//2,b+12), (a,b)], 0, 3)
        d.line((x+lean+dx//2,b+12,a-6,b-1), 0)
        _foliage(d, rng, a, b, w, 6, light)


def _skyline(d, night):
    """Three planes of downtown against the eastern hills."""
    rng = Random(47)
    d.polygon([(0,97), (48,92), (62,93), (104,86), (122,87), (168,78),
               (196,83), (243,72), (290,88), (334,86), (400,96),
               (400,160), (0,160)], 112 if night else 208)
    for x in range(0, 400, 5):
        y = 85 + min(13, abs(x-207)//9) - rng.randrange(7,21)
        d.rectangle((x,y,x+rng.randint(5,12),130), 72 if night else 160)
    for x, y, w in [(34,94,16), (53,85,12), (69,90,20), (90,81,11), (107,86,9),
                    (120,78,13), (132,83,13), (144,67,10), (155,73,11),
                    (181,62,12), (195,68,11), (208,54,12), (219,70,11),
                    (248,60,10), (259,69,13), (274,77,9), (287,81,15),
                    (307,83,11), (322,86,20), (344,82,9), (354,91,14)]:
        wall = rng.choice((128,176,208))
        face = 32 if night else wall
        d.rectangle((x+2,y-2,x+w-3,y), 0)
        d.rectangle((x,y,x+w,122), 0)
        d.rectangle((x+1,y+1,x+w-3,122), face)
        if w%3 == 0 and not night:
            for a in range(x+2,x+w-3,3):
                d.line((a,y+2,a,111), 0)
        else:
            for b in range(y+3,108,3):
                for a in range(x+2,x+w-1,3):
                    if rng.random() < (.35 if night else .8):
                        d.line((a,b,a+1,b), 255 if night else 0)
    # Transamerica's projecting elevator shafts and the rounded glass crown
    # of Salesforce Tower flank the lower office blocks.
    d.polygon([(164,98), (173,49), (182,98)], 0)
    d.polygon([(166,98), (173,55), (173,98)], 255 if not night else 128)
    if night:
        d.line((173,51,165,95),255)
        d.line((173,51,180,91),192)
    d.line((173,46,173,56),0)
    for x in (168,178):
        d.line((x,65,x,89),0,2)
    d.rounded_rectangle((229,36,245,104),8,0)
    d.rounded_rectangle((230,38,242,99),6,64 if night else 224)
    for y in range(45,99,3):
        d.line((230,y,243,y),0)
        if night:
            d.line((232,y,235+rng.randrange(5),y),255)
    d.line((231,44,231,96),255)
    if night:
        d.arc((230,37,244,51),182,357,255,2)
        d.point((173,46),255)
    for x in range(0,400,8):
        y = 83 + abs(x-219)//9 + rng.randint(-5,9)
        d.rectangle((x,y,x+8,133),16 if night else 64)
        d.line((x,y,x+5,y),255)
        for b in range(y+3,119,4):
            d.point((x+2,b),255)
            if rng.randrange(3):
                d.point((x+5,b),255)


def _victorian(d, x, y, w, style, night):
    """An individual front on Steiner Street; y is the level of the curb."""
    end = x+w-1
    mid = x+w//2
    eave = y-51-style*2
    peak = eave-w//2+1
    wall = (208,255,176,255,160,240,208)[style] if not night else (64,96,48)[style%3]
    trim = 192 if night else 255
    # Chimney, slate roof receding to the left and ornamented bargeboard.
    d.rectangle((x+1,peak-1,x+5,eave),0)
    d.line((x,peak-2,x+6,peak-2),0)
    d.line((x+2,peak+1,x+2,peak+5),trim)
    d.polygon([(x-12,eave), (x+2,peak), (mid,peak), (end,eave)],0)
    d.rectangle((x,eave,end,y),0)
    d.rectangle((x+2,eave+2,end-3,y-13),wall)
    if style:
        d.polygon([(x,eave), (mid,peak), (end,eave)],0)
        d.polygon([(x+4,eave-1), (mid,peak+4), (end-4,eave-1)],wall)
        d.line([(x+1,eave-1), (mid,peak+2), (end-1,eave-1)],255)
        d.line((mid,peak-3,mid,peak+3),0)
        d.point((mid,peak-2),255)
        for a in range(6, w//2-4, 3):
            d.line((x+a,eave-2,x+a,peak+w//2-a+5),0)
            d.line((end-a,eave-2,end-a,peak+w//2-a+5),0)
    else:
        # The hip-roofed corner house at the foot of the row.
        d.polygon([(x-2,eave),(mid-4,peak),(mid+5,peak),(end+1,eave)],0)
        d.line((mid,peak-6,mid,peak+2),0)
        d.line((mid-3,peak+3,x+7,eave-1),trim)
    # Attic lights, a dentil band, and two stacked projecting window bays.
    n = 2 if style in (0,3,5,6) else 1
    for a in (mid-4,mid+1) if n==2 else (mid-2,):
        d.rectangle((a-1,eave-10,a+4,eave-2),trim)
        d.rectangle((a,eave-9,a+3,eave-3),0)
        if night and style%2:
            d.rectangle((a+1,eave-8,a+2,eave-4),255)
        d.line((a,eave-7,a+3,eave-7),trim)
    d.line((x,eave,end,eave),255)
    d.line((x,eave+2,end,eave+2),0)
    for a in range(x+2,end,3):
        d.point((a,eave+1),trim)
        d.line((a,eave+3,a,eave+4),0)
    left = x+w//3
    right = end-3
    sill = (eave+y-12)//2
    for floor,(top,bot) in enumerate(((eave+5,sill),(sill+3,y-12))):
        d.rectangle((left,top,right,bot),255 if not night else 80,0)
        for i,(a,b) in enumerate(((left+2,left+5),(left+8,right-8),(right-5,right-2))):
            d.rectangle((a,top+2,b,bot-3),0)
            if night and (style*7 + floor*3 + i)%5 < 3:
                d.rectangle((a+1,top+3,b-1,bot-4),255)
            d.line((a,top+5,b,top+5),0 if night else 255)
            if i == 1:
                d.line(((a+b)//2,top+2,(a+b)//2,bot-3),0 if night else 255)
                if not night:
                    d.line((a+1,top+7,a+1,bot-4),128)
        d.line((left-2,bot+1,right+2,bot+1),255)
        d.line((left-1,bot+2,right+1,bot+2),0)
    # Recessed porch, fanlight, columns, staircase and basement.
    for a in range(x+4,left-2,4):
        d.rectangle((a,eave+7,a+2,sill-4),0)
        d.line((a,eave+10,a+2,eave+10),trim)
    d.line((x,sill,end,sill),0)
    d.line((x,sill+1,end,sill+1),255)
    d.rounded_rectangle((x+3,sill+3,left-1,y-10),5,0)
    d.arc((x+4,sill+5,left-2,sill+14),180,360,255)
    d.line((x+3,sill+4,x+3,y-10),255)
    d.rectangle((x+6,sill+10,left-4,y-13),255 if night and style%2 else 96)
    for j in range(5):
        d.line((x+3-j,y-10+2*j,left-j,y-10+2*j),trim)
    d.line((left+1,y-12,left-2,y-2),255)
    d.rectangle((left+3,y-8,right-3,y-2),64 if night else 144)
    d.line((left+5,y-6,right-5,y-6),0)


def _alamo(d, night):
    _skyline(d,night)
    rng = Random(832)
    light = 80 if night else 208
    trim = 160 if night else 255
    d.rectangle((0,139,399,239),0)
    for x in range(0,416,9):
        _foliage(d,rng,x,130+rng.randint(-6,9),11,13,light)
    x = 45
    widths = (36,38,40,42,44,46,48)
    for i,w in enumerate(widths):
        y = 175-i*2
        _victorian(d,x,y,w,i,night)
        x += w
    # Street trees alternate with the stoops, just above the curb.
    x = 45
    for i,w in enumerate(widths):
        a, b = x+3*w//4, 175-i*2
        d.line((a,b,a,b-15),0,2)
        d.line((a+2,b,a+2,b-12),trim)
        d.ellipse((a-10-i%3,b-19,a+10+i%3,b-6),trim)
        _foliage(d,rng,a,b-12,8+i%3,5,trim)
        x += w
    _cypress(d,rng,369,168,91,-12,light)
    _cypress(d,rng,12,182,109,2,light)
    d.polygon([(0,177),(399,159),(399,166),(0,189)],64 if night else 176)
    d.line((0,178,399,160),255)
    d.line((0,181,399,163),0)
    d.line((0,190,399,167),trim)
    for a, b in [(14,177), (351,162)]:
        d.polygon([(a,b),(a,b-5),(a+6,b-7),(a+11,b-12),(a+20,b-12),
                   (a+25,b-7),(a+30,b-6),(a+30,b-1)],trim,0)
        d.polygon([(a+8,b-7),(a+12,b-11),(a+19,b-11),(a+23,b-7)],0)
        d.line([(a+6,b-7),(a+11,b-12),(a+20,b-12),(a+25,b-7)],255)
        d.line((a+16,b-11,a+16,b-7),trim)
        d.line((a+3,b-3,a+28,b-4),0)
        for u in (6,24):
            d.ellipse((a+u-2,b-4,a+u+2,b),0)
            d.point((a+u,b-2),255)
    for x in range(400):
        y = 190-x//18+rng.randint(0,4)
        d.line((x,y,x+2,y-3),0)
        if rng.randrange(5)==0:
            d.line((x,y+3,x+4,y+2),light)


_MASTS = ((184,23), (202,28), (220,20))


def _tower(d, dark):
    # Tripod section through each service deck. Leave actual sky between
    # the legs; the outline picks up the light on dark skies.
    decks = [(181,223,49), (188,216,64), (192,212,80),
             (189,215,101), (186,218,121), (184,220,137)]
    for x,y in _MASTS:
        a = 202+(x-202)*5//6
        if dark:
            d.line((x-1,y,x-1,49),255)
        d.line((x,y,x,50),0)
        d.line((x,y+9,a,49),200 if dark else 0)
        d.rectangle((x-1,y+10,x+1,48),0)
        d.line((x-1,y+12,x-1,47),255)
        for b in range(y+13,48,4):
            d.line((x-2,b,x+1,b),192 if dark else 0)
        d.line((x-1,y,x+1,y),0)
    for i,((l,r,y),(a,b,v)) in enumerate(zip(decks,decks[1:])):
        for start,end in ((l+2,a+1),(r-2,b-1),(202,202)):
            if start != 202:
                cable = 224 if dark and y<80 else 0
                d.line((start,y+2,202,v),cable)
                d.line((202,y+2,end,v),cable)
            d.line((start,y,end,v),0,3)
            d.line((start-1,y,end-1,v),255)
            for j in range(y+2,v-1,4):
                x = start+round((end-start)*(j-y)/(v-y))
                d.line((x-1,j,x+1,j),255 if dark and j<80 else 0)
        if i in (0,1):
            d.line((l-3,y-3,l,y+1),255 if dark else 0)
            d.line((r+3,y-3,r,y+1),255 if dark else 0)
    for i,(l,r,y) in enumerate(decks[:-1]):
        if i == 0:
            l -= 4
            r += 4
        d.rectangle((l,y-1,r,y+2),0)
        d.line((l+1,y,r-1,y),255)
        for x in range(l+1,r,4):
            d.line((x,y-2,x,y),255 if dark else 0)
        d.line([(l+3,y+2),(202,y+5),(r-3,y+2)],255 if dark and y<80 else 0)
    d.rectangle((187,132,215,140),0)
    d.line((188,133,214,133),255)
    for a in range(191,213,5):
        d.line((a,135,a+2,135),255)


def _ridge(d, coords, shade):
    d.polygon([*coords,(399,239),(0,239)],shade)


def _panorama(d, rng, night):
    # East Bay escarpment, a sliver of water, then the little downtown
    # skyline peeping above the eastern shoulder of Twin Peaks.
    _ridge(d, [(0,102),(15,99),(34,104),(55,103),(85,113),(108,110),
               (135,118),(174,116),(223,109),(243,111),(278,99),(294,100),
               (326,107),(353,103),(370,106),(389,101),(399,102)],
           88 if night else 178)
    _ridge(d, [(0,117),(40,114),(62,117),(129,121),(154,117),(202,124),
               (250,119),(279,111),(310,118),(328,116),(354,111),(399,116)],
           60 if night else 128)
    d.rectangle((0,124,399,154),160 if night else 255)
    for a in range(0,400,5):
        y = rng.randrange(124,134)
        d.line((a,y,a+rng.randrange(2,10),y),0 if not night else 255)
    for x, y, w in [(27,118,8),(38,123,11),(50,115,8),(59,118,6),(69,110,7),
                    (77,114,9),(89,97,9),(100,117,7),(110,105,8),(121,112,7),
                    (130,119,6),(139,115,8),(149,121,10),(161,123,6)]:
        d.rectangle((x,y,x+w,145),0)
        if x==89:
            d.ellipse((x,y-5,x+w,y+4),0)
            d.line((x+2,y-2,x+6,y-2),255)
        else:
            d.rectangle((x+1,y-2,x+w-2,y),0)
        if night:
            for b in range(y+2,133,3):
                d.point((x+2,b),255)
                if rng.randrange(2):
                    d.point((x+5,b),255)
        else:
            d.rectangle((x+1,y+1,x+w-2,145),176)
            for b in range(y+3,133,3):
                d.line((x+2,b,x+w-3,b),0)
    d.polygon([(61,135),(66,101),(71,135)],0)
    d.line((66,108,64,133),255)
    for x in range(0,400,3):
        y = rng.randint(124,135) if x<180 else rng.randint(131,139)
        d.rectangle((x,y,x+4,161),0 if night else 80)
        d.line((x,y,x+2,y),255)
        d.point((x+1,y+3),255)
    # The far residential ridge. Stagger little groups of flat-roofed homes.
    for row in range(4):
        for x in range(-3,402,8):
            y = 132+row*6+rng.randrange(5) - max(0,x-333)//6
            d.rectangle((x,y,x+8,y+10),0)
            d.rectangle((x+1,y+1,x+6,y+7),32 if night else rng.choice((144,224)))
            d.line((x,y,x+6,y),160 if night else 255)
            for a in (x+2,x+5):
                if not night or rng.randrange(3):
                    d.line((a,y+2,a,y+4),255 if night else 0)


def _twin_peaks(d, night, storm=False):
    rng = Random(967)
    _panorama(d,rng,night)
    _tower(d,night or storm)
    light = 112 if night else 224
    # A windbreak around the transmitter, broken up into individual groves.
    for x,y,w,h in [(127,143,15,5),(148,136,13,7),(160,130,9,9),
                    (172,132,8,6),(182,137,7,4),(223,131,9,7),
                    (239,128,10,9),(254,121,8,10),(264,124,7,8),
                    (270,132,14,7),(285,138,13,9),(305,148,13,5)]:
        _foliage(d,rng,x,y,w,h,light)
    _ridge(d,[(0,161),(64,159),(98,154),(141,139),(173,135),(207,137),
              (234,132),(265,130),(294,144),(335,155),(399,162)],0)
    # Slivers of grass and a switchback just below the crest.
    grass = 96 if night else 150
    d.polygon([(31,168),(99,151),(131,148),(169,139),(212,138),
               (173,142),(152,147),(110,155),(82,163)],grass)
    d.polygon([(162,161),(224,143),(248,141),(282,144),(310,158),
               (273,147),(238,146),(210,150)],grass)
    for i in range(48):
        a = 244+(i*37)%56
        b = 148+((a-244)**2)//270+(i*17)%14
        d.line((a,b,a+3,b+1),grass)
    d.polygon([(209,137),(177,141),(153,148),(153,150),(213,155),
               (236,161),(222,165),(168,170),(119,193),(152,194),
               (184,177),(227,169),(242,163),(242,160),(215,153),
               (161,149),(178,142)],128 if night else 255)
    d.line([(150,187),(184,174),(225,167),(239,162)],0)
    for a in range(0,401,5):
        y = 152+min(a,400-a)//6+rng.randint(-4,4)
        if 145<a<254:
            continue
        _foliage(d,rng,a,y,8,5,light)
    _ridge(d,[(0,147),(82,160),(132,172),(143,183),(124,194),
              (152,194),(187,181),(245,172),
              (298,164),(332,146),(399,138)],0)
    _cypress(d,rng,19,174,87,10,light)
    _cypress(d,rng,389,151,98,-12,light)
    for x in (6,28,47,327,339,363,397):
        _foliage(d,rng,x,141+rng.randint(-6,10),14,12,light)
    for x in range(2,399,4):
        y = 162 + min(x,400-x)//8 + rng.randrange(8)
        if abs(x-190)>41 and rng.randrange(3):
            d.line((x,y,x+5,y-1),light)
            d.line((x+1,y,x+3,y-3),light)


@lru_cache(maxsize=6)
def _plate(index, night, storm):
    layer = Image.new('L',_SIZE,_SKY)
    d = ImageDraw.Draw(layer)
    if index == 1:
        _alamo(d,night)
    elif index == 2:
        _twin_peaks(d,night,storm)
    else:
        raise ValueError('urban landscape index must be 1 or 2')
    mask = layer.point(lambda v: 0 if v == _SKY else 255)
    return layer, mask


def urban(index, t, night, storm, wildlife=True, traffic=True):
    """Return a luminance plate and its binary coverage mask at time t seconds."""
    dark = night or storm
    # A storm needs the bright edge on the mast even during the day.
    base, mask = _plate(index, bool(night), bool(index == 2 and storm and not night))
    layer, mask = base.copy(), mask.copy()
    d = ImageDraw.Draw(layer)
    if index==2:
        if dark and t%3.0 < .65:
            for x,y in _MASTS:
                d.line((x-1,y,x+1,y),255)
                d.line((x,y,x,y+3),255)
        # A pair of gulls banks above downtown in fair weather.
        if not dark and wildlife:
            m = ImageDraw.Draw(mask)
            for i in range(2):
                a = round((t*5+i*13)%198)
                if 58 <= a <= 165:
                    b = 89-(a-58)**2//900+i*6
                    wing = (1,2,2,1,0,0,1,2)[int(t*4+i*2)%8]
                    shape = [(a-4,b-wing),(a-2,b-1),(a,b+1),(a+2,b-1),(a+4,b-wing)]
                    d.line(shape,0)
                    m.line(shape,255)
        # Headlamps trace the hairpin on the approach to the summit.
        if dark and traffic:
            route = [(155,185),(186,174),(225,167),(239,162),(213,154),(157,149),(180,142)]
            u = t*.42 % (len(route)-1)
            i = int(u)
            x,y = (round(a+(b-a)*(u-i)) for a,b in zip(route[i],route[i+1]))
            d.rectangle((x-2,y-2,x+2,y),0)
            d.point((x-1,y),255)
            d.point((x+1,y),255)
    elif dark:
        for i,(x,y) in enumerate(((124,82),(185,67),(211,63),(261,81),(149,71))):
            if (t+i*1.9)%8 < 5:
                d.line((x,y,x+1,y),255)
    else:
        # A band of sun slides down the curtain wall.
        y = 45 + int(t*5)%56
        if y < 77:
            d.line((232,y,239,y+1),255,2)
            d.line((233,y+3,239,y+4),255)
    return layer,mask
