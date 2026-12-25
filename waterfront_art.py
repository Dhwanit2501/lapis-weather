"""Bay-front woodcuts. Static scenery is cached; water and sky belong to living_bay."""
from functools import lru_cache
from math import sin, cos, pi
from random import Random

from PIL import Image, ImageDraw

K, S, M, L, W = ((v, 255) for v in (0, 60, 140, 204, 255))


def _lines(d, *paths, ink=W):
    for path in paths:
        d.line(path, ink)


def _trees(d, x, y, w, h):
    rng = Random(x)
    for i in range(0, w, 3):
        a = x+i
        b = y-rng.randint(h//2, h)
        d.line((a,y,a-2,b), K, 2)
        d.line((a,y-2,a+3,b+1), K)
        for j in range(3):
            u, v = a+rng.randint(-4,2), b+rng.randint(-2,3)
            d.ellipse((u-3,v-2,u+4,v+3), K)
        if i%2:
            d.line((u-3,v-2,u,v-3), L)


def _tank(d):
    # Riveted tank on an open truss, scarred with the old occupation graffiti.
    for x in (73, 82, 91):
        d.line((x,93,x,125), K, 2)
    for y in (96, 106, 116):
        for x in (73,82):
            _lines(d, (x,y,x+9,y+10), (x+9,y,x,y+10), ink=K)
        d.line((72,y,93,y), K)
    d.ellipse((71,87,93,98), K)
    d.rectangle((70,78,94,93), W, K)
    d.rectangle((89,79,93,92), S)
    d.polygon([(68,78),(79,74),(85,74),(96,78)], K)
    d.rectangle((79,72,85,74), K)
    _lines(d, (71,80,91,80),(70,92,94,92),(72,83,72,88),(74,89,75,84,76,88),
           (78,83,78,88,80,87,80,84,78,83),(82,84,82,89),(84,88,85,83,86,88),
           (88,89,88,84,90,88,90,83), ink=K)
    _lines(d, (70,94,93,94),(91,81,91,89))


def _cellhouse(d, night):
    # The long cell block: clerestory, heavy end pavilions and deep window bays.
    for x in (139,155,176,210,232):
        d.rectangle((x,68,x+3,78), K)
        d.line((x-1,68,x+4,68), K)
    d.polygon([(120,80),(133,73),(209,68),(227,71),(228,80)], K)
    d.line((131,75,209,70), W)
    d.polygon([(107,81),(205,73),(205,113),(107,118)], L if night else W, K)
    d.polygon([(205,73),(239,78),(239,113),(205,113)], S, K)
    for x in range(112,201,6):
        y = 86-(x-107)//12
        d.rectangle((x,y,x+2,y+18), K)
        d.line((x,y+6,x+2,y+6), M)
        d.line((x,y+12,x+2,y+12), M)
        d.line((x+3,y,x+3,y+19), M)
        if night and x%5 in (0,1):
            d.rectangle((x,y+7,x+1,y+10), W)
    for x in range(209,237,5):
        y = 78+(x-207)//6
        d.rectangle((x,y,x+2,y+19), K)
        d.line((x-1,y,x-1,y+19), L)
        if night and x%3:
            d.rectangle((x,y+3,x+1,y+6), W)
    for dy in (0,3,26):
        p = [(105,80+dy),(205,72+dy),(240,77+dy)]
        d.line(p, K, 2)
        d.line([(x,y+1) for x,y in p], W)
    for x,y in ((105,79),(128,77),(185,72),(201,70),(234,75)):
        d.rectangle((x,y,x+5,y+29), W, K)
        d.line((x-1,y,x+6,y), K, 2)
        d.line((x+4,y+4,x+4,y+27), M)
        d.line((x+2,y+6,x+2,y+21), K)


def _light(d, night, storm):
    # Tapered concrete octagon, dark gallery, panes, domed copper roof.
    d.polygon([(239,107),(244,54),(257,54),(262,107)], W, K)
    d.polygon([(254,56),(257,56),(261,106),(256,106)], S)
    d.polygon([(250,58),(253,58),(255,104),(250,104)], L)
    d.polygon([(244,55),(257,55),(257,61),(244,59)], K)
    for y in (64,76,88):
        d.rectangle((247,y,249,y+4), K)
        d.line((246,y+5,250,y+5), S)
    d.line((250,28,250,40), K)
    d.ellipse((248,33,252,37), K)
    d.rectangle((243,41,257,52), K)
    d.polygon([(241,42),(245,38),(250,36),(256,38),(259,42)], K)
    for x in (245,249,253):
        d.rectangle((x,43,x+2,49), W if x!=253 else M)
    d.rectangle((239,47,261,54), outline=K)
    for x in range(239,262,4):
        d.line((x,48,x,54), K)
    d.line((238,54,262,54), K, 3)
    _lines(d, (245,40,249,38),(244,51,256,51),(241,54,258,54))
    if night or storm:
        _lines(d, (241,41,247,37,249,37,250,29),(243,42,243,46),
               (239,53,239,47,242,47),(258,47,261,47,261,53),(243,56,241,78))


def _barracks(d, x, y, w, rows, night):
    h = 6*rows+4
    d.rectangle((x,y,x+w,y+h), L if night else W, K)
    d.polygon([(x+w,y),(x+w+8,y+3),(x+w+8,y+h),(x+w,y+h)], S, K)
    d.polygon([(x-1,y),(x+4,y-3),(x+w-2,y-3),(x+w+9,y+3),(x+w,y+1),(x-1,y+1)], K)
    d.line((x,y-1,x+w-2,y-1), L)
    for j in range(rows):
        top = y+3+j*6
        for i in range(x+3,x+w-2,5):
            d.rectangle((i,top,i+1,top+3), K)
            if night and (i+j)%3:
                d.line((i,top,i,top+2), W)
        d.line((x+w+4,top+1,x+w+4,top+4), W if night else K, 2)


def _island(d, night, storm):
    _tank(d)
    _trees(d, 91,119,28,21)
    _cellhouse(d, night)
    _light(d, night, storm)
    # Ramparts and terraced gardens descending toward the landing.
    d.polygon([(21,147),(29,139),(43,135),(54,120),(88,115),(132,106),
               (194,102),(238,104),(264,101),(280,112),(313,118),(335,133),
               (366,144),(314,149),(177,153),(108,152),(65,149)], K)
    _barracks(d, 46,119,48,2,night)
    _barracks(d, 178,104,39,2,night)
    _barracks(d, 230,100,32,2,night)
    _trees(d, 104,123,45,12)
    _trees(d, 270,124,32,20)
    _trees(d, 309,130,16,14)
    d.polygon([(85,142),(99,128),(127,123),(141,116),(160,114),(170,109),
               (178,106),(174,116),(169,119),(162,128),(142,134),(124,144)], L)
    _lines(d, (101,134,123,130,137,124,156,118,166,116), (100,138,126,133,137,128),
           (150,128,158,121,169,118), (114,127,129,125), ink=K)
    _lines(d, (77,144,100,127,139,116,153,110,181,105), (147,116,160,112),
           (167,126,182,119,231,119), (180,125,198,122,221,122),
           (60,137,92,137), (68,140,78,140),(270,123,290,119,317,127))
    # Shattered sandstone planes; leave a dark seam at the waterline.
    for x,y,w,h in ((24,146,24,9),(39,147,21,14),(56,148,26,8),(74,148,26,10),
                    (93,149,33,10),(118,150,24,13),(135,150,32,20),(154,151,33,22),
                    (183,151,33,20),(206,150,29,16),(311,146,32,13),(335,144,23,7)):
        d.polygon([(x,y),(x+5,y-h//2),(x+9,y-h+2),(x+w,y-h),(x+w-8,y-4),
                   (x+w-13,y-8),(x+w-16,y-3)], M)
        _lines(d, (x,y,x+8,y-h+3,x+w-5,y-h),(x+11,y-3,x+14,y-h+4))
        d.line((x+6,y,x+15,y-h+1), K)
    d.polygon([(135,151),(144,148),(149,141),(156,139),(162,127),
               (171,125),(160,140),(155,144),(154,150)], K)
    d.polygon([(183,149),(193,138),(190,134),(194,130),(202,126),
               (215,125),(207,131),(200,131),(198,140)], W)
    _lines(d,(145,150,153,141,160,139,168,130),(169,146,178,135,183,134),
           (174,149,181,141,187,140),(119,146,125,139,131,137),
           (60,145,68,144,72,141),(97,148,114,145,120,142))
    _lines(d,(180,152,188,143,189,138,197,130),(134,146,150,135),
           (105,150,111,144,117,142,120,137),ink=K)
    _trees(d, 217,135,18,9)
    _barracks(d, 242,122,55,3,night)
    _barracks(d, 293,130,25,2,night)
    d.line((228,144,341,144), W)
    for x in range(239,367,6):
        d.line((x,143,x,150), K, 2)
    d.line((225,146,369,146), K, 2)
    # Watch box on stilts at the end of the dock.
    for x in (347,355):
        d.line((x,129,x,145), K, 2)
    _lines(d,(347,130,355,143),(355,130,347,143),ink=K)
    d.rectangle((345,120,357,130), W, K)
    d.polygon([(342,121),(351,116),(360,121)], K)
    for x in (347,351,355):
        d.line((x,122,x,125), K, 2)
    d.line((343,130,359,130), K, 2)
    _lines(d, (16,148,47,148,64,150,99,150,123,152,174,153,201,152,250,151),
           (192,154,220,154), (71,152,90,152), (294,150,330,150),(345,151,372,151))


def _yacht(d, x, y, h, night):
    # Furled mainsail, forestay and lifelines.
    top = y-h
    d.line((x,top,x,y-7), K, 2)
    _lines(d, (x-28,y-10,x,top+3,x+22,y-11), (x-14,y-11,x,top+17),
           (x-6,top+15,x+7,top+15),(x-4,top+24,x+6,top+24), ink=K)
    d.line((x+1,top+1,x+1,y-18), W if night else L)
    d.polygon([(x+2,top+2),(x+11,top+4),(x+2,top+7)], K)
    d.line((x,y-19,x+18,y-19), K, 3)
    d.line((x+3,y-20,x+15,y-20), W)
    d.polygon([(x-32,y-10),(x+25,y-10),(x+19,y-1),(x-21,y-1)], K)
    d.polygon([(x-30,y-9),(x+23,y-9),(x+20,y-5),(x-24,y-4)], W)
    for dx in range(-23,19,8):
        d.line((x+dx,y-7,x+dx+2,y-7), K)
    d.polygon([(x-13,y-10),(x-7,y-16),(x+12,y-16),(x+16,y-10)], W, K)
    for dx in (-6,0,6):
        d.line((x+dx,y-13,x+dx+3,y-13), K, 2)
    d.line((x-26,y,x+19,y), W)


def _pier(d, night):
    # Rows of gabled storefronts, balcony, awnings and an enamel pier sign.
    for x,y,w in ((274,111,30),(299,105,38),(367,100,44),(323,94,53)):
        mid = x+w//2
        d.polygon([(x,131),(x,y+4),(mid,y-12),(x+w,y+4),(x+w,131)], W, K)
        d.line([(x-2,y+3),(mid,y-13),(x+w+2,y+3)], K, 4)
        d.line([(x-2,y+2),(mid,y-14),(x+w+2,y+2)], L)
        d.ellipse((mid-3,y-6,mid+3,y), K)
        d.line((mid,y-5,mid,y-1), L)
        for i in range(x+3,x+w-4,7):
            d.rectangle((i,117,i+4,130), K)
            d.rectangle((i,118,i+3,123), W if night else S)
            d.line((i+2,118,i+2,125), K)
        d.polygon([(x-2,116),(x+1,110),(x+w-1,110),(x+w+2,116)], K)
        for i in range(x+2,x+w-1,6):
            d.line((i,111,i-2,115), W, 2)
    d.rectangle((327,96,372,109), K)
    d.rectangle((328,97,371,108), outline=W)
    sign = ['11110 111 11111 11110    11110 01110',
            '10001 010 10000 10001        1 10001',
            '10001 010 10000 10001        1 10001',
            '11110 010 11110 11110     1110 01111',
            '10000 010 10000 10100        1 00001',
            '10000 010 10000 10010        1 00001',
            '10000 111 11111 10001    11110 01110']
    for j,row in enumerate(sign):
        for i,v in enumerate(row):
            if v=='1':
                d.point((332+i,99+j), W)
    d.rectangle((270,129,400,134), K)
    _lines(d, (271,130,400,130),(271,124,400,124))
    for x in range(272,400,5):
        d.line((x,124,x,129), W)
    for x in range(274,400,12):
        d.line((x,133,x,140), K, 4)
        _lines(d,(x,134,x+12,139),(x+12,134,x,139),ink=K)
    for x in (292,319,381):
        d.rectangle((x,114,x+3,143), K)
        d.line((x+1,114,x+1,136), W)
        d.line((x-1,113,x+4,113), K)


def _marina(d, night):
    # Russian Hill and Telegraph Hill beyond the forest of masts.
    d.polygon([(0,109),(43,108),(62,101),(86,101),(115,109),(145,114),
               (176,120),(199,118),(219,121),(246,113),(262,104),(277,103),
               (299,112),(313,121),(313,132),(0,132)], L)
    d.polygon([(257,109),(258,89),(257,86),(264,86),(263,109)], W, S)
    d.line((260,89,260,93), K)
    d.line((262,91,262,104), M)
    rng = Random(391)
    for x in range(0,291,5):
        y = min(121,102+abs(x-78)//4,105+abs(x-266)//3)+rng.randrange(-2,5)
        d.rectangle((x,y,x+5,131), rng.choice((M,L,W)))
        d.line((x+4,y,x+4,131), S)
        d.line((x,y,x+3,y), M)
        d.point((x+1,y+3), K)
    for x,h in ((6,47),(29,66),(71,48),(93,55),(121,36),(163,48),(176,30),(249,45)):
        d.line((x,130-h,x,130), S)
        _lines(d, (x-3,149-h,x+4,149-h),(x-16,129,x,133-h,x+10,130), ink=S)
    _yacht(d, 17,134,54,night)
    _yacht(d, 143,135,57,night)
    _yacht(d, 84,135,73,night)
    _yacht(d, 45,144,69,night)
    _yacht(d, 108,143,58,night)
    _pier(d,night)
    for x,h in ((19,32),(75,23),(305,23),(388,37)):
        d.rectangle((x,155-h,x+7,155), K)
        d.line((x+1,156-h,x+1,149), W)
        d.line((x,155-h,x+7,155-h), W)
        for j in range(3):
            d.line((x-1,159-h+j*2,x+8,158-h+j*2), L)


def _float(d, x, y, w, night):
    d.polygon([(x,y),(x+5,y-10),(x+w-5,y-10),(x+w,y),
               (x+w,y+5),(x,y+5)], K)
    d.polygon([(x+2,y-1),(x+6,y-9),(x+w-6,y-9),(x+w-2,y-1)], W)
    for i in range(x+8,x+w-4,8):
        d.line((i,y-1,i+round(8*(.5-(i-x)/w)),y-9), M)
    _lines(d, (x+1,y+1,x+w-1,y+1),(x+2,y+6,x+w-4,y+6))
    for i in range(x+5,x+w-4,17):
        d.line((i,y+2,i,y+4), W if night else L)
        d.point((i+2,y+3), W)


def _lion(d, x, y, facing, scale, lift, breath):
    # The neck stretches and the muzzle tips skyward independently of the flippers.
    def p(a,b):
        return x+round(facing*a*scale), y+round(b*scale)

    def shape(*points, ink=K):
        d.polygon([p(*v) for v in points], ink)

    def cut(*points, ink=W):
        d.line([p(*v) for v in points], ink)

    b = -11-breath
    h = round(-10-24*lift)
    a = round(15-12*lift)
    u = round(5*lift)
    outline = [(-54,-2),(-48,-5),(-41,-5),(-32,-9),(-24,b),(-16,b),
               (-10,b+1),(a-12,h+6),(a-9,h-2),(a-6,h-5),(a-2,h-6),
               (a+3,h-4),(a+9,h-3-u),(a+11,h-u),(a+10,h+3-u),
               (a+5,h+6-u),(a+3,h+10-u),(11,-10),(10,-6),(6,-2),(2,-1),
               (-15,-1),(-36,-2),(-43,-1),(-49,0),(-47,-2)]
    rim = [p(*v) for v in outline]
    d.line(rim, W, 3)
    d.polygon(rim,K)
    shape((-41,-4),(-29,b+3),(-22,b+1),(-15,b+1),(-7,-7),(-17,-8),(-29,-6),ink=S)
    cut((-34,-7),(-25,b+1),(-20,b+1),(-16,b+2),ink=L)
    cut((a-10,h+5),(a-8,h),(a-5,h-3),(a-2,h-4),ink=L)
    cut((a+4,h-2),(a+8,h-2-u),ink=L)
    cut((a+5,h+2-u),(a+9,h+1-u),ink=W)
    d.point(p(a+1,h-2),W)
    if scale>.75:
        shape((-8,-8),(-6,-12),(a-10,h+11),(-3,-12),(2,-9),(-2,-5),ink=S)
        cut((-8,-8),(-6,-12),(a-10,h+12),ink=M)
        cut((a+6,h+1-u),(a+13,h+4-u),ink=L)
        cut((a+7,h+1-u),(a+13,h+1-u),ink=L)
        cut((a-5,h+1),(a-6,h+3),ink=L)
        if lift>.35:
            cut((a+2,h+6-u),(a-1,h+7-u),(a-5,h+6-u),ink=M)
            cut((a-10,h+9),(-9,-10),(-13,-8),ink=S)
    shape((-11,-6),(-6,-7),(-4,-3),(3,2),(1,3),(-5,2),(-11,-2))
    cut((-12,-5),(-10,-7),(-7,-7),(-5,-5),(-4,-3),(3,2),ink=L)
    cut((-45,-3),(-41,-3),(-36,-4),ink=M)


def _colony(d, t, night, storm, wildlife=True):
    swell = t*(2.8 if storm else 1.5)
    for i,(x,y,w,group) in enumerate((
        (26,158,99,[(22,-1,.66,.17),(73,1,.78,.72)]),
        (279,155,108,[(35,-1,.61,.66),(57,-1,.5,.03),(88,1,.73,.17)]),
        (110,166,86,[(58,1,1.08,.97)]),
        (201,166,92,[(70,1,.63,.12),(26,-1,1.13,.91)]))):
        y += round((2 if storm else 1)*sin(swell+i*2))
        _float(d,x,y,w,night)
        for j,(dx,facing,scale,lift) in enumerate(group if wildlife else ()):
            phase = t*1.6 + i*3.9 + j
            pose = lift*(.96+.07*sin(phase)-.4*max(0,cos(.39*phase))**6)
            _lion(d,x+dx,y-4+j,facing,scale,pose,round(sin(phase*.87)))
        for j in range(4):
            a = x+round(5*sin(swell+j))+j*19
            d.line((a,y+8+j%2,a+12,y+8+j%2), W if night else K)


@lru_cache(maxsize=8)
def _plate(index, night, storm):
    plate = Image.new('LA',(400,240))
    d = ImageDraw.Draw(plate)
    if index == 14:
        _island(d,night,storm)
    elif index == 16:
        _marina(d,night)
    else:
        raise ValueError('waterfront expects 14 (Alcatraz) or 16 (Pier 39)')
    return plate


def waterfront(index, t, night, storm, wildlife=True):
    """Return independent luminance and binary L coverage for the compositor."""
    plate = _plate(index,night,storm).copy()
    d = ImageDraw.Draw(plate)
    if index == 16:
        _colony(d,t,night,storm,wildlife)
    else:
        # Flag above the parade ground and glints along the lee of the rock.
        d.line((168,56,168,71), L if night else K)
        wave = t*(7 if storm else 4)
        for x in range(17):
            y = 57+round(sin(wave-x*.42)*(1+x/13))
            d.line((169+x,y,169+x,y+8), K)
            for j in ((5,7) if x<7 else (1,3,5,7)):
                d.point((169+x,y+j), W)
        for k in range(19):
            x = 28+17*k+round(6*sin(t*1.8+k))
            y = 153+k%5+round(3*sin(k*.18))
            d.line((x,y,x+7+k%9,y), W if night or k%3==0 else K)
        if night or storm:
            strength = max(0,cos(t*2*pi/5))**6
            r = round(14*strength)
            d.line((250-r,46,250+r,46), W)
            if r>3:
                d.line((250,46-r//2,250,46+r//2), W)
                d.rectangle((247,44,253,48), W)
    return plate.split()

