"""Ten California ink landscapes. The host provides the sky, HUD and precipitation."""
from functools import lru_cache
from math import cos, pi, sin
from random import Random

from PIL import Image, ImageDraw

from west_art import _CLEAR, _SIZE, _W, _fir, _granite, _ground, _rough, _tuft


SCENES = (
    ('lakeshasta', 'Lake Shasta'),
    ('sandiego', 'San Diego'),
    ('griffith', 'Griffith Observatory'),
    ('malibu', 'Malibu'),
    ('redwoods', 'Redwood National Park'),
    ('carmel', 'Carmel-by-the-Sea'),
    ('sanjose', 'San Jose'),
    ('oakland', 'Oakland Skyline'),
    ('berkeley', 'Berkeley Hills'),
    ('mammoth', 'Mammoth Lakes'),
)

_WATER = {'lakeshasta': 125, 'sandiego': 133, 'malibu': 118, 'carmel': 126,
          'oakland': 143, 'berkeley': 110, 'mammoth': 146}
_FINE = ('sun', 'partly', 'unknown', 'moon')


def _ridge(d, r, points, tone, trees=0):
    edge = _rough(r, points, 2, 1.3)
    _ground(d, edge, tone)
    if trees:
        for x, y in edge:
            h = r.randint(1, trees)
            d.polygon([(x-2,y+2),(x,y-h),(x+2,y+2)], tone)
    return edge


def _pines(d, r, night, trees):
    for x, y, h in trees:
        _fir(d, r, x, y, h, 0, 131 if night else 218)


def _scrub(d, r, points, night):
    edge = _ridge(d, r, points, 5, 5)
    for x, y in edge:
        for j in range(3):
            v = y+r.randrange(2,64)
            d.line((x,v,x+r.randint(1,6),v-r.randrange(5)),
                   r.choice((0,47,88,132 if night else 206)))


def _palm(d, x, y, h, lean, phase=0):
    u, v = x+lean, y-h
    w = 1+h//29
    mid = (x+lean*.22, y-h*.54)
    d.line([(x,y),mid,(u,v)], 0, w+1)
    if h > 52:
        d.line([(x-w//2,y),(mid[0]-w//2,mid[1]),(u-1,v)], 185)
    for j in range(13):
        s = (-1)**j
        width = h*(.1+.19*sin(j*3.9)**2)
        lift = h*(.21-.033*j+.064*sin(j+phase))
        last = (u,v)
        for i in range(1,10):
            f = i/9
            a = u+s*width*f
            b = v-lift*f-h*.33*f*(1-f)
            d.line([last,(a,b)], 0, max(1,w//2))
            d.line((a,b,a+s*w*.9,b+1+h*.085*sin(f*pi)), 0, max(1,w//3))
            last = (a,b)


def _tower(d, r, night, x, y, w, base, style=0):
    # Stepped parapets, shadow wall, strip glass or a grid of punched windows.
    wall = (72,102,44) if night else (202,238,124)
    pane = 11 if night else 46
    d.rectangle((x+3,y-3,x+w-6,y), wall[style], 0)
    d.rectangle((x,y,x+w,base), wall[style], 0)
    split = x+w*2//3
    d.rectangle((split,y+1,x+w-1,base), 22 if night else 86)
    d.line((x,y,x+w,y), 248)
    for a in range(x+2,x+w-2,4):
        if style == 1:
            d.line((a,y+3,a,base), pane, 2)
        for b in range(y+3,base-1,5):
            lit = night and r.random()<.31
            if style != 1 or lit:
                d.line((a,b,a+2,b), 249 if lit else pane, 2)
    if style == 2:
        for b in range(y+1,base,5):
            d.line((x,b,x+w,b), 118 if night else 245)


def _town(d, r, base, height, night):
    for x in range(0,_W,8):
        y = base-r.randrange(4,height)
        d.rectangle((x,y,x+r.randrange(7,16),base), r.randint(7,60) if night else r.randint(45,130))
        for a in range(x,x+8,3):
            d.line((a,y+2,a+1,y+2), r.choice((0,181,245)))


def _clock(d, x, y, radius):
    d.ellipse((x-radius,y-radius,x+radius,y+radius),255,0)
    d.line([(x-radius+2,y-2),(x,y),(x+1,y-radius+2)],0)


def _shasta(d, m, f, r, night):
    # The Pit River double-decker, with the volcano beyond the reservoir.
    ridge = [(0,110),(83,96),(142,81),(172,63),(191,59),(202,64),(217,61),
             (237,43),(245,39),(255,51),(269,65),(304,86),(351,97),(_W,102)]
    snow = 208 if night else 255
    _ridge(d,r,ridge,snow)
    for x,y in ridge[2:-2]:
        for j in range(4):
            u = x+round((x-226)*.47)+r.randint(-24,16)
            d.polygon(_rough(r,[(x,y+1),(u,109),(u+r.randint(3,24),106)],3,2),
                      r.choice((46,90,142,snow) if night else (60,140,200,snow)))
    d.line(ridge, 229 if night else 25)
    _ridge(d,r,[(0,69),(47,79),(131,103),(220,111),(302,95),(358,92),(_W,61)],
           67 if night else 121,5)
    _ridge(d,r,[(0,89),(79,96),(132,110),(220,121),(289,117),(368,95),(_W,100)],
           28 if night else 62,8)
    d.line([(0,118),(90,116),(147,122),(232,124),(305,119),(386,115),(_W,114)],
           124 if night else 219,4)
    for x in (76,136,223,310,370):
        for y in (146,155,162):
            m.line((x-9,y,x+10,y),78)
        m.polygon([(x-5,102),(x+5,102),(x+9,143),(x-9,143)],16,0)
        m.line((x-4,103,x-7,141),175 if night else 255,3)
        m.rectangle((x-9,139,x+9,143),0)
        m.line((x-11,144,x+12,144),224)
    for x in range(46,385,14):
        m.line([(x,94),(x+7,105),(x+14,94)],0,2)
    for y in (90,93,105):
        m.line((42,y,395,y),0,1 if y==90 else 3)
        m.line((42,y-1,395,y-1),207)
    for i in range(2):
        x, s = (0,1) if i==0 else (_W,-1)
        edge = [(x,87),(x+s*46,91),(x+s*72,113),(x+s*108,141),(x,159)]
        m.polygon(_rough(r,edge),33 if night else 59)
        for j in range(12):
            _fir(m,r,x+s*j*7,93+j*4,r.randint(11,33),0,153)
        m.line(edge[-2:],158 if night else 233,4)
    _scrub(f,r,[(0,153),(64,177),(115,202),(214,224),(320,204),(382,166),(_W,162)],night)
    _pines(f,r,night,[(14,168,125),(52,183,72),(74,191,51),(97,204,29),
                       (346,195,48),(376,185,82),(413,175,121)])


def _san_diego(d, m, f, r, night):
    _ridge(d,r,[(0,100),(58,92),(156,111),(228,92),(278,107),(345,94),(_W,102)],
           72 if night else 163)
    _town(d,r,127,29,night)
    # The matching pointed Manchester Grand Hyatt roofs and the stepped
    # shoulders of One America Plaza above the Embarcadero.
    for x,y,w,style in ((77,87,24,1),(122,74,34,2),(157,90,29,0),(182,77,21,1),
                        (216,62,22,0),(243,68,21,0),(277,84,24,2),(307,80,26,1),
                        (340,65,24,2),(365,88,29,1)):
        _tower(d,r,night,x,y,w,126,style)
    for x,y in ((216,62),(243,68)):
        d.polygon([(x-1,y),(x+11,y-16),(x+22,y)],15,0)
        d.line((x+1,y-1,x+11,y-15,x+11,y),241)
    for i in range(5):
        d.rectangle((340+i*2,65-i*4,364-i*2,66-i*4),219,0)
    d.line((352,50,352,37),0)
    _town(d,r,132,15,night)
    # Receding span of the Coronado Bridge.
    for j in range(7):
        x = 283+13*j+2*j*j
        y = 127-6*j
        d.polygon([(x-5,y),(x+5,y),(x+2,y+8),(x+2,132),(x-2,132),(x-2,y+8)],0)
        d.line((x,y,x,132),204)
    span = [(283+13*j+2*j*j,127-6*j) for j in range(8)]
    d.line(span,0,7)
    d.line([(x,y-2) for x,y in span],246,2)
    # Star of India: black iron hull, three masts, furled square sails and rigging.
    m.polygon([(43,143),(184,143),(167,158),(64,158),(52,153)],0)
    m.line((46,146,177,146),249,2)
    for x in range(60,169,7):
        m.line((x,150,x+2,150),248)
    m.line((174,144,203,134),0,2)
    for x,y,w in ((75,88,12),(112,49,23),(153,61,18)):
        m.line((x,y,x,144),0,3)
        m.line((x-1,y,x-1,142),193)
        for u in (-1,1):
            for h in (0,24):
                m.line((x,y+h,x+u*w,144),0)
        for j in range(4 if x!=75 else 2):
            b = y+14+j*17
            a = w-9+j*4
            m.line((x-a-3,b,x+a+3,b),0,2)
            m.line((x-a,b+3,x+a,b+3),0,4)
            m.line((x-a,b+2,x+a,b+2),246,2)
            m.line((x-a,b,x,b-10,x+a,b),0)
    m.line([(44,144),(75,92),(112,55),(153,67),(203,134)],0)
    m.line((153,85,193,136),0)
    _scrub(f,r,[(0,174),(77,200),(208,217),(354,196),(_W,158)],night)
    _palm(f,394,183,117,-24)
    _palm(f,410,184,91,-7)
    _palm(f,8,190,123,28)


def _dome(d, x, y, w, night):
    for k in range(w,0,-1):
        # Spherical metal panels with a burnished west-facing highlight.
        a = k/w
        h = round(w*(1-a*a)**.5)
        for s in (-1,1):
            ink = round((40 if night else 77)+(68 if night else 96)*(-s*a))
            d.line((x+s*k,y,x+s*k,y-h),max(4,ink))
    d.line((x,y,x,y-w),0)
    for a in (-1,-.85,-.52,0,.52,.85,1):
        arc = [(x+round(w*a*sin(i*pi/32)), y-round(w*cos(i*pi/32))) for i in range(17)]
        d.line(arc,0,2)
        d.line([(u-1,v) for u,v in arc],236 if a<1 else 173)
    d.rectangle((x-w-2,y,x+w+2,y+5),0)
    d.line((x-w-2,y+2,x+w+2,y+2),214)
    d.rectangle((x-3,y-w-3,x+3,y-w),0)


def _griffith(d, m, f, r, night):
    _ridge(d,r,[(0,109),(60,113),(157,130),(286,101),(350,89),(_W,70)],
           68 if night else 155)
    for x,y,w in ((11,105,13),(24,96,11),(39,81,9),(52,90,14),(69,104,9)):
        _tower(d,r,night,x,y,w,138,1)
    _town(d,r,147,22,night)
    _town(d,r,176,32,night)
    light,shade = (207,87) if night else (255,174)
    # Symmetrical Art Deco wings and the recessed, coffered south entrance.
    m.rectangle((69,109,355,152),light,0)
    for a in range(75,350,7):
        m.rectangle((a,118,a+3,139),0)
    for y in (111,115,141,146):
        m.line((67,y,357,y),0,2)
    for x,w,y in ((103,20,97),(321,20,97),(212,42,94)):
        m.rectangle((x-w-8,y,x+w+8,151),shade,0)
        m.rectangle((x-w+2,y,x+w-3,150),light,0)
        for a in range(x-w,x+w,8):
            m.rectangle((a,y+13,a+3,y+29),0)
            if night:
                m.line((a+1,y+15,a+1,y+27),255)
        for b in (y+7,y+10,139,146):
            m.line((x-w-9,b,x+w+9,b),0,2)
        _dome(m,x,y,w,night)
    for x in (149,275):
        m.rectangle((x-11,101,x+11,150),light,0)
        m.rectangle((x-7,96,x+7,101),light,0)
        for a in range(x-7,x+9,4):
            m.line((a,106,a,147),67,2)
    m.rectangle((177,113,247,150),light,0)
    m.rectangle((184,118,240,150),0)
    for x in range(191,238,14):
        m.rectangle((x-3,120,x+2,150),shade)
        m.line((x-3,120,x-3,150),255,2)
    for b in range(151,162,3):
        m.rectangle((148-b//5,b,276+b//5,b+2),light,0)
    _scrub(m,r,[(0,162),(84,146),(136,154),(211,162),(265,162),(344,144),(_W,122)],night)
    _scrub(f,r,[(0,175),(63,195),(140,207),(256,187),(330,162),(_W,141)],night)
    for x in (15,36,77,355,381,411):
        _tuft(f,x,179 if x<100 else 160,r.randint(20,42),-7,195)


def _malibu(d, m, f, r, night):
    # Santa Monica Mountains sweeping down to the point at Surfrider Beach.
    edge = _ridge(d,r,[(0,49),(37,64),(53,62),(97,85),(127,83),(153,97),
                       (172,94),(224,110),(315,117),(_W,118)],109 if night else 187)
    for x,y in edge[:87]:
        d.polygon([(x,y+2),(x+29,116),(x+42,117)],61 if night else 143)
    _ridge(d,r,[(0,79),(53,91),(121,108),(195,116),(252,120),(_W,126)],34 if night else 104,4)
    # White twin towers with pyramidal tile roofs and rooftop vents on the pier.
    for x in range(8,336,17):
        m.line((x,124,x-3,158),0,5)
        m.line((x,125,x+14,146),0,2)
        m.line((x,124,x-14,145),0,2)
        m.line((x-2,125,x-5,156),178)
        m.line((x-8,158,x+7,158),239)
    m.rectangle((0,119,338,127),0)
    for x in range(0,337,7):
        m.line((x,111,x,120),0,2)
    for y in (111,114,120,124):
        m.line((0,y,337,y),229 if y>=120 else 0)
    for x in range(28,160,43):
        m.line((x,118,x,94),0,2)
        m.ellipse((x-3,89,x+3,95),255,0)
    white = 172 if night else 255
    m.rectangle((168,99,316,119),white,0)
    m.polygon([(160,98),(177,87),(303,87),(324,98)],0)
    for x in range(171,315,9):
        m.rectangle((x,102,x+5,116),0)
        m.line((x+2,102,x+2,116),243)
    for x in (190,292):
        m.rectangle((x-17,77,x+18,118),white,0)
        m.rectangle((x+11,77,x+17,117),92)
        m.polygon([(x-22,76),(x,56),(x+22,76)],0)
        m.line((x-20,75,x,57,x+6,75),223,2)
        m.rectangle((x-4,54,x+4,61),white,0)
        m.polygon([(x-6,54),(x,48),(x+6,54)],0)
        m.line((x,42,x,52),0)
        for a in range(x-13,x+8,7):
            m.rectangle((a,81,a+4,91),0)
        m.line((x-20,95,x+21,95),0,3)
        m.rectangle((x-11,101,x+5,118),0)
        m.ellipse((x-11,97,x+5,110),0)
        if night:
            m.rectangle((x-9,103,x+3,118),246)
    # Wet sand and the long diagonal of backwash.
    edge = _rough(r,[(0,169),(78,176),(162,188),(281,193),(_W,220)],4,1)
    _ground(f,edge,97 if night else 220)
    f.line(edge,235 if night else 255,3)
    for x,y in edge:
        b = y+r.randint(6,46)
        f.line((x,b,x+r.randrange(3,12),b+1),r.choice((39,149,230)))
    _palm(f,8,186,135,21)
    _palm(f,51,187,101,27)
    _palm(f,19,189,79,-7)
    for x in (0,20,44,69):
        _tuft(f,x,193,21,-8,198)


def _fern(d, x, y, h, night):
    for j in range(-3,4):
        last = (x,y)
        for i in range(1,10):
            t = i/9
            a = x+j*h*.33*t
            b = y-h*t*(1.36-.09*abs(j)-.24*abs(j)*t)
            ink = 188 if night else 244
            d.line([last,(a,b)],ink)
            d.line((a-3,b-2,a,b+1,a+3,b-2),ink if i%2 else 97)
            last = (a,b)


def _trunk(d, r, x, y, w, night):
    # Buttresses split into twisting roots which grip the banks of the creek.
    for j in range(-4,5):
        u = x+j*w*.49
        v = y+r.randrange(4,23)
        d.polygon([(x-w,y-22),(x+w,y-23),(u+6,v),(u-10,v-3)],7)
        d.line([(x+j*w*.18,y-21),(u-11,y+3),(u,v)],130,2)
    def bark(j,v):
        t = v/y
        a = j*(.73+.28*t+.44*t**10)+w*.3*sin(t*1.8+x)
        return x+round(a),v
    for j in range(-w,w+1,2):
        points = [bark(j,v) for v in range(0,y+3,4)]
        tone = 36+int(53*j/w*(1 if x<212 else -1))+r.randrange(0,68)
        d.line(points,max(3,tone-36 if night else tone),5)
        for _ in range(y//12):
            b = r.randrange(y-13)
            ink = r.choice((0,0,34,72,129 if night else 195))
            d.line([bark(j,b),bark(j+1,b+9),bark(j,b+13)],ink)
    for s in (-1,1):
        for j in range(6):
            u, v = bark(s*w*.8,r.randrange(0,115))
            a,b = u+s*r.randint(8,39),v-r.randrange(4,27)
            d.line([(u,v),(a,b),(a+s*11,b-3)],0,4)
            for k in range(14):
                c,e = a+r.randint(-13,19),b+r.randint(-7,3)
                d.line((a,b,c,e,c+2,e+r.randrange(3,18)),0,2)
                d.line((c,e,c+1,e+3),119)


def _redwoods(d, m, f, r, night):
    # A flood-cut opening in the forest, high mist broken by a stand of spears.
    for i in range(2):
        for x in range(0,_W+1,15):
            h = r.randint(32,74)+abs(x-215)//2
            _fir(d,r,x,148+i*10,h,(101,61)[i] if night else (202,146)[i],155)
    _ridge(d,r,[(0,125),(92,134),(228,150),(304,130),(_W,141)],57 if night else 106,8)
    for x in (37,72,110,134,306,334,381):
        _trunk(d,r,x,144,r.randint(7,15),night)
    # A creek in a stony bed, opening into the grooved reflection of the trees.
    for y in range(148,240):
        d.line((0,y,_W,y),max(33,(158 if night else 232)-(y-148)))
    for _ in range(290):
        x,y = r.randrange(_W), r.randrange(151,240)
        d.line((x,y,x+r.randrange(3,15),y),r.choice((0,88,243)))
    for x,y,w in ((87,155,21),(326,160,24),(373,171,17)):
        _trunk(m,r,x,y,w,night)
    # Rustic footbridge and splayed braces. Leave the span clear under the rail.
    for x in range(114,324,22):
        m.line((x,124,x,144),0,3)
        m.line((x-1,124,x-1,144),211)
    for y in (126,134,143,148):
        m.line((101,y,319,y),0,5 if y>140 else 2)
        m.line((101,y-1,319,y-1),214)
    for x,s in ((162,1),(274,-1)):
        m.line((x,148,x,168),0,7)
        m.line((x,165,x+28*s,149),0,4)
    for x,s in ((0,1),(_W,-1)):
        bank = [(x,129),(x+107*s,135),(x+177*s,153),(x+190*s,172),
                (x+132*s,193),(x+101*s,211),(x+77*s,240),(x,240)]
        m.polygon(_rough(r,bank),11)
        for i in range(16):
            _granite(m,r,x+s*r.randint(88,172),r.randint(159,200),r.randint(15,37),r.randint(6,21),night)
        _trunk(f,r,x+38*s,190,42,night)
        for i in range(12):
            a = r.randrange(141)
            _fern(f,x+s*a,r.randrange(182,242),r.randint(21,53),night)
    for x,y,w,h in ((158,209,29,14),(263,197,42,15),(234,226,51,18)):
        _granite(f,r,x,y,w,h,night)


def _carmel(d, m, f, r, night):
    # Point Lobos drops into the coves south of the white-sand beach.
    _ridge(d,r,[(0,101),(79,76),(158,100),(239,116),(295,128),(_W,128)],
           94 if night else 176)
    _ridge(d,r,[(0,98),(85,103),(148,122),(184,126),(286,135),(_W,135)],
           18 if night else 72,6)
    for x,y,w,h in ((31,143,61,23),(127,145,47,13),(342,151,39,22),(383,146,26,13)):
        _granite(m,r,x,y,w,h,night)
    # Lone Cypress: arched trunk, wind-combed horizontal fans, granite plinth.
    edge = [(61,197),(108,184),(119,152),(145,148),(172,131),(215,127),
            (232,139),(265,145),(283,169),(313,183),(338,204)]
    m.polygon(_rough(r,edge,3,3)+[(117,204)],21)
    for x,y,w,h in ((126,185,51,33),(159,164,51,26),(179,155,39,24),
                    (207,159,52,31),(247,173,53,29),(153,195,69,42),
                    (206,198,65,44),(275,194,71,26),(105,201,64,17)):
        _granite(m,r,x,y,w,h,night)
    for path,w in (([(183,134),(204,116),(223,108),(229,97),(225,84),(242,72)],10),
                   ([(211,111),(197,102),(194,88),(174,79)],6),
                   ([(224,102),(243,97),(264,96),(289,80)],5),
                   ([(226,97),(215,79),(188,64)],5),
                   ([(231,93),(248,86),(257,66)],4),
                   ([(196,100),(175,97),(159,91)],4),
                   ([(204,115),(194,128),(207,136)],5)):
        m.line(path,0,w,joint='curve')
        m.line([(x-1,y-2) for x,y in path],182 if night else 255)
    for x,y,w in ((151,87,21),(167,75,24),(192,64,38),(223,78,21),
                  (231,57,39),(259,61,32),(280,69,29),(301,79,30)):
        for j in range(33):
            a,b = r.randint(-w,w),r.randint(-6,4)
            u,v = x+a,y+b+round(4*a*a/w**2)
            m.line((x,y+8,u,v),0,2)
            m.ellipse((u-8,v-4,u+9,v+3),0)
            if b<0:
                m.line((u-6,v-4,u+4,v-4),143 if night else 207)
    _scrub(f,r,[(0,155),(76,186),(170,221),(238,226),(349,204),(_W,170)],night)
    for x in range(0,_W,13):
        if abs(x-200)>106:
            _tuft(f,x,238-abs(x-200)//4,r.randint(9,33),11,162 if night else 242)


def _san_jose(d, m, f, r, night):
    _ridge(d,r,[(0,83),(53,94),(86,86),(147,107),(258,91),(304,103),
                (345,74),(376,65),(_W,81)],93 if night else 186)
    # The Lick Observatory dots on Mount Hamilton.
    for x,y in ((363,68),(375,65),(387,69)):
        d.ellipse((x-5,y-7,x+5,y+3),225,24)
    _town(d,r,135,27,night)
    for x,y,w,s in ((15,97,30,1),(42,87,39,2),(84,80,30,0),(121,93,30,2),
                    (308,86,40,1),(346,97,39,2),(381,81,36,0)):
        _tower(d,r,night,x,y,w,132,s)
    _town(d,r,147,24,night)
    d.rectangle((0,147,_W,240),33 if night else 138)
    for y in (151,155,170,174,185,186,199,231):
        d.line((0,y,_W,y),0,3)
        d.line((0,y,_W,y),218)
    # Richard Meier's City Hall: gently bent screen wall behind the ribbed
    # glass rotunda, supported on a double row of narrow columns.
    _tower(m,r,night,224,52,80,145,2)
    for j in range(13):
        x = 218+j*6
        y = 48+j*j//14
        m.rectangle((x,y,x+6,138),66 if night else 132,0)
        for b in range(y+3,138,5):
            m.line((x+1,b,x+5,b),240 if not night or r.random()<.43 else 21,2)
        m.line((x,y,x,145),234,2)
        m.line((x,y-1,x+6,y-1),0,3)
    m.rectangle((114,117,330,148),206,0)
    m.rectangle((117,123,327,146),0)
    for x in range(121,330,13):
        m.line((x,122,x,147),249,3)
    glass = 57 if night else 147
    m.ellipse((128,72,251,161),glass,0,3)
    m.rectangle((130,112,249,143),glass,0)
    m.rectangle((128,144,251,163),34 if night else 162)
    for w in (11,29,44,54,59):
        m.arc((190-w,75,190+w,162),180,360,0,2)
        for x in (190-w,190+w):
            m.line((x,118,x,143),0,3)
            m.line((x-1,118,x-1,143),228)
    for y in range(91,144,9):
        w = min(60,47+(y-91)//2)
        m.line((190-w,y,190+w,y),237,3)
        m.line((190-w,y,190+w,y),0)
    m.polygon([(119,92),(191,75),(259,90),(228,95),(177,94)],230,0)
    m.line((119,93,260,91),0,3)
    m.rectangle((173,121,206,145),0,228)
    for x in range(176,206,6):
        m.line((x,122,x,144),229,2)
    for y in (146,149,152):
        m.line((115,y,262,y),215,2)
    for x,y,h,lean in ((77,156,57,0),(107,156,87,7),(276,151,63,5),(322,153,86,-9)):
        _palm(m,x,y,h,lean)
    for x in (52,359):
        f.line((x,116,x,195),0,4)
        f.line((x-2,115,x-2,194),211)
    f.line((0,126,_W,126),0)
    _scrub(f,r,[(0,166),(82,199),(185,212),(318,208),(_W,175)],night)
    _palm(f,14,185,126,17)
    _palm(f,399,190,109,-15)


def _oakland(d, m, f, r, night):
    _ridge(d,r,[(0,95),(88,91),(162,107),(230,97),(335,112),(_W,82)],
           69 if night else 176,3)
    _town(d,r,136,33,night)
    for x,y,w,s in ((12,84,28,0),(52,74,41,2),(103,89,20,0),(136,61,27,1),
                    (163,73,30,2),(190,95,49,0),(250,88,29,0),(279,59,47,2),
                    (324,76,25,1),(359,95,49,2)):
        _tower(d,r,night,x,y,w,138,s)
    # Cathedral of Christ the Light, a pair of curved glass sails by the lake.
    d.polygon([(64,133),(56,87),(80,95),(113,83),(105,133)],65,0)
    for j in range(12):
        x = 58+5*j
        y = 86+min(j,11-j)*2
        d.line([(x,y),(x+2,112),(66+3*j,135)],244,2)
    # Tribune clock tower, pierced crown and rooftop mast.
    _tower(d,r,night,207,72,32,136,1)
    for x,y,w in ((202,119,42),(210,65,26),(214,56,18),(218,49,10)):
        d.rectangle((x,y,x+w,y+10),198 if night else 236,0)
        for u in range(x+3,x+w,5):
            d.line((u,y+2,u,y+7),0,2)
        d.line((x-2,y,x+w+2,y),0,2)
    d.line((223,36,223,49),0,2)
    d.rectangle((204,71,242,95),224,0,2)
    _clock(d,223,83,11)
    d.rectangle((207,95,239,106),0)
    # Hand-letter the rooftop sign at native scale.
    letters = ('72222','65655','72227','65656','55557','57775','74647')
    for i,letter in enumerate(letters):
        for j,row in enumerate(letter):
            for a in range(3):
                if int(row) & (4>>a):
                    d.point((210+i*4+a,98+j),255)
    _town(d,r,142,15,night)
    for x in range(7,_W,19):
        _palm(d,x,142,r.randrange(11,24),r.randint(-4,4))
    # The Necklace of Lights hangs between ornamental standards.
    for x in range(0,_W+1,42):
        m.line((x,119,x,143),0,3)
        m.ellipse((x-3,115,x+3,121),255,0)
        for j in range(7):
            y = 120+round(6*sin(pi*j/7))
            m.line((x+6*j,y,x+6*j+6,120+round(6*sin(pi*(j+1)/7))),0)
            m.ellipse((x+6*j-1,y,x+6*j+1,y+2),255)
    _scrub(f,r,[(0,163),(58,179),(186,217),(243,225),(353,196),(_W,160)],night)
    for x,y in ((19,178),(40,180),(380,184),(405,182)):
        _palm(f,x,y,102 if x in (19,405) else 64,10 if x<200 else -10)


def _berkeley(d, m, f, r, night):
    # Across the bay to the Golden Gate, with the Berkeley campus below.
    _ridge(d,r,[(0,88),(44,100),(117,106),(156,111),(231,114),(267,97),
                (323,72),(375,77),(_W,62)],65 if night else 147)
    for x in (57,119):
        d.rectangle((x-2,72,x+2,109),19)
        for b in (78,85,92,100):
            d.line((x-1,b,x+1,b),206)
    d.line((0,98,181,98),0,2)
    for x in (-5,57,119):
        for j in range(32):
            if x==57:
                y = 93-round(20*(j/15.5-1)**2)
            else:
                distance = j if x==119 else 31-j
                y = 73+round(25*sin(distance*pi/62))
            d.line((x+j*2,y,x+j*2+1,y),0)
            if j%2:
                d.line((x+j*2,y,x+j*2,98),54)
    _ridge(m,r,[(0,137),(81,132),(192,141),(298,123),(_W,103)],32 if night else 99,7)
    for y in range(0,96,16):
        for x in range(r.randrange(-42,0),_W,32):
            b = 143+y-x*x//5400+r.randrange(6)
            if 180<x<249 and y<32:
                continue
            wall = 84 if night else 221
            m.rectangle((x,b,x+31,b+12),wall,0)
            m.polygon([(x-4,b),(x+8,b-7),(x+22,b-7),(x+33,b)],0)
            m.line((x-3,b,x+8,b-7,x+22,b-7),179)
            for a in range(x+3,x+29,6):
                m.rectangle((a,b+3,a+3,b+8),255 if night and r.random()<.42 else 0)
    # Sather Tower's narrow granite shaft, paired belfry and pyramidal cap.
    wall = 179 if night else 255
    m.rectangle((203,76,231,170),wall,0,2)
    m.rectangle((224,77,230,166),68)
    for x in (207,220,226):
        m.line((x,110,x,165),53)
    for y in range(113,164,11):
        m.rectangle((213,y,216,y+5),0)
    m.rectangle((201,70,233,89),wall,0,2)
    for x in range(204,233,7):
        m.rectangle((x,75,x+4,86),0)
        m.ellipse((x,73,x+4,78),0)
    _clock(m,214,99,9)
    m.polygon([(201,70),(217,34),(233,70)],24,0)
    m.polygon([(204,68),(217,37),(220,68)],199)
    for y in (70,89,163):
        m.line((199,y,235,y),0,3)
        m.line((199,y,235,y),228)
    m.line((217,26,217,38),0)
    for x,y in ((147,167),(167,179),(255,181),(278,161),(319,166),(337,158)):
        m.ellipse((x-5,y-r.randrange(28,54),x+5,y),0)
    _scrub(f,r,[(0,141),(77,165),(171,195),(235,167),(313,144),(_W,103)],night)
    for x,y in ((19,155),(51,162),(371,140),(415,128)):
        f.line((x,y,x-14,y-56,x+5,y-95),0,6)
        for _ in range(31):
            u,v = x+r.randrange(-48,40),y-r.randrange(66,106)
            f.line((x-12,y-56,u,v),0,2)
            f.ellipse((u-9,v-5,u+12,v+7),0)
            f.line((u-6,v-4,u+3,v-5),150)


def _mammoth(d, m, f, r, night):
    # The Minarets' broken teeth cut across the snowfield above Twin Falls.
    ridge = [(0,92),(52,79),(87,89),(132,65),(144,79),(167,60),(175,67),
             (196,39),(201,55),(211,48),(216,68),(234,34),(242,48),(249,42),
             (251,63),(264,47),(270,73),(289,51),(302,84),(325,68),(_W,92)]
    snow = 190 if night else 255
    _ridge(d,r,ridge,snow)
    for x,y in ridge:
        a = x+r.randrange(-26,13)
        d.polygon(_rough(r,[(x,y),(a+26,128),(a-17,129)],2,3),95 if night else 174)
        for j in range(6):
            b = r.randint(y+10,124)
            u = x+r.randint(-16,10)
            d.polygon(_rough(r,[(x,y+1),(u,b),(u+8,b+3)],2,2),
                      r.choice((0,39,108,snow) if night else (0,45,95,snow)))
    d.line(ridge,207 if night else 0)
    _ridge(d,r,[(0,74),(89,91),(169,109),(239,98),(282,112),(358,79),(_W,96)],
           64 if night else 117,11)
    for x in range(0,_W,7):
        if not 171<x<228:
            _fir(d,r,x,144,r.randrange(10,39)+abs(x-200)//6,14,160)
    d.line((0,145,_W,145),206)
    # Lichen-stained boulders and outcrops, with dark pines at the near shore.
    for x,s in ((0,1),(_W,-1)):
        m.polygon([(x,117),(x+59*s,136),(x+119*s,157),(x,161)],0)
        for j in range(11):
            _fir(m,r,x+s*9*j,147+j,r.randrange(21,77),0,171)
        for j in range(8):
            _granite(m,r,x+s*15*j,159,r.randrange(15,37),r.randrange(5,19),night)
    _scrub(f,r,[(0,168),(76,196),(160,223),(237,235),(323,210),(369,196),(_W,178)],night)
    _pines(f,r,night,[(33,186,139),(76,204,119),(114,212,61),(353,205,94),
                       (395,190,170),(416,183,115)])
    for x in range(0,_W,24):
        _granite(f,r,x,230-abs(200-x)//6,r.randint(28,59),r.randint(16,46),night)


_PAINTERS = {'lakeshasta': _shasta, 'sandiego': _san_diego, 'griffith': _griffith,
             'malibu': _malibu, 'redwoods': _redwoods, 'carmel': _carmel,
             'sanjose': _san_jose, 'oakland': _oakland, 'berkeley': _berkeley,
             'mammoth': _mammoth}


def _reservoir(back, horizon, r, night):
    # Bake a broken mirror into the far plate, never reflecting the cutout
    # color. The moving surface and local highlights go on top at runtime.
    lake = Image.new('L', (_W,240-horizon))
    reflection = list(range(256))
    reflection[_CLEAR] = 63 if night else 197
    source = back.point(reflection)
    for i in range(lake.height):
        row = min(horizon-1,horizon-1-i+r.randint(-2,2))
        spread = 1+i//6
        shift = r.randrange(-spread,spread+1)
        lake.paste(source.crop((0,row,_W,row+1)),(shift,i))
    depth = Image.new('L',(1,lake.height))
    depth.putdata([max(25,(108 if night else 171)-i) for i in range(lake.height)])
    lake = Image.blend(lake,depth.resize(lake.size),.5)
    ImageDraw.Draw(lake).line((0,0,_W,0),203 if night else 32)
    back.paste(lake,(0,horizon))


_OPAQUE = [0 if v==_CLEAR else 255 for v in range(256)]


@lru_cache(maxsize=6)
def _plates(key, night):
    layers = [Image.new('L',_SIZE,_CLEAR) for _ in range(3)]
    r = Random(key)
    _PAINTERS[key](*(ImageDraw.Draw(im) for im in layers), r, night)
    if key in _WATER:
        _reservoir(layers[0], _WATER[key], r, night)
    return tuple((im, im.point(_OPAQUE,'1')) for im in layers)


@lru_cache(maxsize=24)
def _atmosphere(kind, night):
    light = {'storm':57, 'rain':97, 'fog':225, 'snow':238}.get(kind,153)
    haze = {'fog':.68,'cloud':.24,'storm':.42}.get(kind,.33)
    if night:
        light *= .55
    return [round(v*(1-haze)+light*haze) for v in range(256)]


def _ripples(d, t, key, night, kind, wind):
    h = _WATER[key]
    depth = 25 if key=='berkeley' else 239-h
    for j in range(68 if key=='berkeley' else 205):
        b = 1+j*53%depth
        a = j+t*wind*(.85+j%3*.22)
        x = j*137%421-15+round((2+b*.065)*cos(a))
        y = h+b
        d.line((x,y,x+2+round((1+sin(a))*(j%7)),y),
               (199 if night else 241) if j%3 else 12)
    if kind in _FINE:
        for b in range(2,depth,2):
            x = round(208+(4+b*.36)*sin(b*1.39+t*wind))
            d.line((x,h+b,x+5+round(4*cos(b+t)),h+b),255)
    if kind in ('storm','rain'):
        for j in range(38):
            x = j*79%403
            y = h+3+j*17%(depth-5)
            w = round(7*((j*.37+t*1.53)%1))
            d.arc((x-w,y-1,x+w,y+1),14,308,224)


def _foam(d,t,night,wind):
    # Successive crests run in parallel, then crumble into windblown flecks.
    for i in range(3):
        a = (i/3+t*.13*wind)%1
        for j in range(95):
            x = j*5-14
            y = round(141+36*a+.057*x+2*sin(x*.047+a*4))
            b = y+round(2*sin(4*t*wind+j))
            d.line((x,b+2,x+7,y+4),22,2)
            d.line((x,b,x+9,y),203 if night else 255,1+int(4*a))
            d.line((x+1,b-3,x+4,y-4),233)


def _falls(d, t, dx, night, kind):
    for j in range(45):
        k = (t*1.08+j*.061)%1
        x = dx+205+(j%11-5)*(1+k)-19*k+6*sin(k*5)
        y = 106+39*k
        d.line((x,y,x-1,y+3),175 if night else 255,2)
        a = dx+186+16*cos(j+2*t)
        d.line((a,147+2*sin(j+4*t),a+5,147),234)
    if kind in ('snow','storm'):
        for j in range(34):
            k = (j*.371+t*.67)%1
            x = dx+234+42*k+j%7
            y = 40+14*k-12*sin(pi*k)+j%9
            d.line((x,y,x+4,y-1),242)


def _forest(d, t, night, wind, kind):
    for i in range(97):
        x = round(216+((77*i)%113-56)*(1+i%5*.29)+6*sin(t+i))
        y = 151+round((i*31+t*wind*15)%87)
        d.line((x,y,x+3+i%11,y+1),243 if i%2 else 0)
    for i in range(35):
        x = round(94+i*79%246+7*cos(t+i))
        y = 58+round((i*53+t*wind*5)%91)
        if kind in ('rain','storm'):
            d.line((x,y,x-1,y+6),246)
        else:
            d.line((x,y,x+2,y-1),251 if night or i%2 else 0)


def _haze(d, t, key, night, wind):
    heights = {'mammoth':88, 'griffith':111, 'lakeshasta':84, 'redwoods':100,
               'sanjose':114, 'berkeley':95}
    for j in range(39):
        x = round((j*153+7*t*wind)%467)-67
        y = heights.get(key,104)+round(j*17%23+3*sin(.5*t+j))
        d.line((x,y,x+12+j%45,y-1),137 if night else 238,1+j%2)


def _lights(d, t, night, kind, key, dx):
    # Sparkle on the Los Angeles basin, or trains of light on wet rails.
    for i in range(46):
        x = (i*119)%424+dx
        y = (130+i*17%30) if key=='griffith' else (155+i*13%33)
        a = sin(i+t*(1+i%3))
        w = 1+round(3*(1+a))
        d.line((x,y,x+w,y),255 if night or i%2 else 0)
        if kind in ('storm','rain'):
            d.line((x,y+3,x+w+6,y+3),182)


def _birdsong(d, t, key):
    # Birds pass behind the skyline; a smaller, quicker flock under the canopy.
    forest = key=='redwoods'
    for j in range(3):
        x = (202+round(22*sin(t*.4+j)) if forest else round((t*8+128+j*21)%450)-20)
        y = round((89 if forest else 42)+j*5+sin(t*.8+j)*5)
        wing = round(4*sin(t*(7 if forest else 3.2)+j))
        w = 4 if forest else 7
        d.line([(x-w,y+wing),(x-2,y-1),(x,y+1),(x+2,y-1),(x+w,y+wing)],0)
        d.point((x,y+2),0)


def _boat(d,t,key,night,wind):
    x = round((t*6+270)%490)-44
    y = _WATER[key]+29+round(1.4*sin(t*wind*1.8))
    if key=='berkeley':
        x = round((t*3+140)%444)-22
        y = 123
    if key=='malibu':
        x = 361+round(12*sin(t*.31))
    if key=='carmel':
        x = 60+round(24*sin(t*.19))
        y += 7
    if key=='mammoth':
        x = 212+round(57*sin(t*.14))
    size = 10 if key=='berkeley' else 21
    for j in range(4):
        a = x+round(4*sin(t+j))
        d.line((a-size,y+5+j*2,a+size-j*3,y+5+j*2),168 if j%2 else 31)
    d.polygon([(x-size,y-5),(x+size,y-5),(x+size-6,y+1),(x-size+6,y+1)],0)
    d.line((x-size,y-4,x+size,y-4),249)
    if key=='lakeshasta':
        d.rectangle((x-19,y-18,x+13,y-6),247,0)
        for a in range(x-16,x+14,7):
            d.rectangle((a,y-16,a+4,y-11),12)
        d.line((x-21,y-19,x+15,y-19),0,2)
        d.line((x-16,y-20,x-16,y-26,x+5,y-26,x+5,y-20),0)
    elif key=='mammoth':
        for a in (x-9,x+8):
            d.ellipse((a-2,y-16,a+2,y-12),0)
            d.line((a,y-11,a+2,y-6),0,5)
            u = a+round(9*cos(2*t))
            d.line((a-4,y-12,u,y+3),225,2)
            d.line((u,y+2,u,y+5),0,3)
    else:
        top = y-size*2
        d.polygon([(x-1,top),(x-1,y-7),(x-size+4,y-9)],206 if night else 255,0)
        d.polygon([(x+2,top+6),(x+size-4,y-7),(x+3,y-8)],219,0)
        d.line((x,top-3,x,y-5),0,2)
        d.line((x,top-2,x-6,top+sin(t*3)),0)


def _shutter(d, t, dx, night, kind):
    # The Zeiss refractor's slot slowly turns across the small east dome.
    x = 321+dx+round(13*sin(t*.23))
    d.line([(321+dx,78),(x,86),(x,95)],0,5)
    d.line([(321+dx,78),(x-2,86),(x-2,95)],245)
    # Broken searchlight glints catch on the large dome's copper ribs.
    for i in range(4):
        angle = .78+.52*sin(t*.6)+i*.074
        x = 212+dx-round(29*sin(angle))
        y = 94-round(40*cos(angle))
        d.line((x-2,y+2,x+2,y-2),205 if kind=='storm' else 255,2)
    for j in range(29):
        a = dx+j*131%421
        b = 164+j*19%14
        d.line((a,b,a+2+round(2*cos(j+t)),b),248 if night else 169)


def _coast(d, t, key, dx, night, wind):
    if key=='carmel':
        # Spray curls around each sea stack before the next swell breaks.
        for x,y in ((31,144),(127,146),(342,152),(383,147),(263,188)):
            for j in range(17):
                u = (t*.45*wind+j*.37)%1
                a = x+dx+round((24+u*8)*cos(j*1.14))
                b = y+round(3*cos(j)-6*wind*sin(pi*u))
                d.line((a,b,a+3,b-1),219 if night else 255,2)
    elif key=='oakland':
        # Wind tears the Necklace of Lights into vertical threads on Lake Merritt.
        for x in range(0,_W+1,42):
            for j in range(11):
                a = x+dx+round((2+j*.56)*sin(j*7+x+t*wind))
                y = 147+j*2
                d.line((a-2,y,a+2,y),255 if night or j%3 else 0)
    elif key=='sandiego':
        # Star of India's masthead pennants.
        for x,y in ((112,49),(153,61)):
            for i in range(12):
                a = dx+x-i
                b = y+round(i*.25*sin(i*.46-t*wind*3))
                d.line((a,b,a,b+5-i//3),0)
                d.point((a,b+1),245)
    elif key=='lakeshasta':
        for x in (76,136,223,310,370):
            for j in range(12):
                a = dx+x+round(j*.47*sin(j*2.38+t*wind+x))
                y = 145+2*j
                d.line((a-7,y,a+6,y),0 if j%3 else 170)
                d.line((a-6,y,a-3,y),211)


def _fountains(d,t,dx,night,wind):
    # Jets flanking City Hall. In gusts the tops feather sideways into spray.
    for x in (92,121,273,298):
        h = round(17+11*sin(t*1.2+x))
        for j in range(14):
            u = (j/14+t*1.1)%1
            a = dx+x+round(u*u*wind*7+2*sin(5*j+3*t))
            b = 147-round(h*u)
            d.line((a-1,b,a-1,b+2),0)
            d.line((a,b,a,b+2),211 if night else 255)
        d.line((dx+x-8,148,dx+x+10,148),248,2)


def _traffic(d,t,key,night,dx):
    if key=='sanjose':
        # A low-floor light rail set with a spring-loaded pantograph.
        x = round((t*22+273)%618)-160+dx
        d.line([(x+54,161),(x+46,137),(x+57,127)],0,2)
        d.line((x+50,126,x+65,126),0,2)
        for a in (x,x+60):
            d.rounded_rectangle((a,149,a+58,172),4,225,0,2)
            for u in range(a+4,a+56,9):
                d.rectangle((u,153,u+6,161),0)
                if night:
                    d.rectangle((u+1,154,u+5,159),255)
            d.line((a,165,a+58,165),0,3)
            for u in (a+10,a+46):
                d.ellipse((u-3,169,u+3,174),0)
    elif key=='griffith':
        x = round((t*12+95)%476)-38
        y = round(61-11*sin(t*.1))
        d.polygon([(x-14,y),(x-19,y-7),(x-15,y-7),(x-8,y-2),(x+13,y-2),
                   (x+17,y+1),(x+3,y+2),(x-9,y+9),(x-12,y+9),(x-6,y+2)],0)
        d.line((x-10,y,x+11,y),254)
        d.point((x-16,y-7),255)
    elif key=='redwoods':
        x = 216+dx+round(68*sin(t*.21))
        stride = round(3*cos(t*5))
        d.line([(x-stride,140),(x,133),(x+stride,140)],0,3)
        d.rectangle((x-4,124,x+3,134),0,255)
        d.ellipse((x-3,117,x+2,123),0)
        d.line((x-5,120,x+4,120),0,2)
        d.line((x-6,128,x-8,141),0,2)


def draw(im, key, t, night, kind, options, tilt=0):
    """Composite onto a caller-owned L sky. Time in seconds, camera lean in px."""
    key = key.strip().casefold()
    (back,mask), (middle,mid_mask), (front,near_mask) = _plates(key,bool(night))
    lean = max(-28,min(28,tilt))
    far, mid, near = -12-round(.38*lean), -12, -12+round(.42*lean)
    if not getattr(options,'motion',True):
        t = 0
    traffic = getattr(options,'traffic',True)
    wind = {'storm':1.87,'rain':1.44,'snow':.83,'fog':.58}.get(kind,1.)
    if kind not in _FINE:
        back = back.point(_atmosphere(kind,night))
    d = ImageDraw.Draw(im)
    if not night and kind in _FINE and getattr(options,'wildlife',True):
        _birdsong(d,t,key)
    im.paste(back,(far,0),mask)
    rolling = False
    if key in ('malibu','carmel'):
        from ocean_swell import coast_view
        rolling = coast_view(im,key,t,night,kind,_WATER[key],options)
    if key in _WATER:
        if not rolling:
            _ripples(d,t,key,night,kind,wind)
        if key=='mammoth':
            _falls(d,t,far,night,kind)
    elif key=='redwoods':
        _forest(d,t,night,wind,kind)
    else:
        _lights(d,t,night,kind,key,far)
    if kind=='fog':
        _haze(d,t,key,night,wind)
    if traffic and key=='berkeley':
        _boat(d,t,key,night,wind)
    elif traffic and key=='griffith':
        _traffic(d,t,key,night,mid)
    im.paste(middle,(mid,0),mid_mask)
    if key=='griffith':
        _shutter(d,t,mid,night,kind)
    elif key=='malibu' and not rolling:
        _foam(d,t,night,wind)
    elif key=='sanjose':
        _fountains(d,t,mid,night,wind)
    elif key in ('carmel','oakland','sandiego','lakeshasta'):
        _coast(d,t,key,mid,night,wind)
    if traffic:
        if key in _WATER and key!='berkeley':
            _boat(d,t,key,night,wind)
        elif key in ('sanjose','redwoods'):
            _traffic(d,t,key,night,mid)
    im.paste(front,(near,0),near_mask)
