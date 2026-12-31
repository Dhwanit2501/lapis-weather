"""California in six ink studies. The host supplies sky, atmosphere and type."""
from functools import lru_cache
from math import cos, exp, pi, sin
from random import Random

from PIL import Image, ImageDraw


SCENES = (
    ('joshua', 'Joshua Tree'),
    ('deathvalley', 'Death Valley'),
    ('shasta', 'Mount Shasta'),
    ('halfmoon', 'Half Moon Bay'),
    ('mendocino', 'Mendocino'),
    ('sequoia', 'Sequoia National Park'),
)

# Draw with a twelve-pixel bleed on both sides for the handheld camera.
_W = 424
_SIZE = (_W, 240)
_CLEAR = 1


def _rough(r, points, step=3, jitter=1.5):
    """A broken edge with the major landmarks pinned in place."""
    path = [points[0]]
    for (x, y), (u, v) in zip(points, points[1:]):
        n = max(1, round(max(abs(u-x), abs(v-y))/step))
        for j in range(1, n):
            path.append((round(x+(u-x)*j/n), round(y+(v-y)*j/n+r.uniform(-jitter, jitter))))
        path.append((u, v))
    return path


def _ground(d, edge, tone):
    d.polygon(edge + [(_W, 240), (0, 240)], tone)


def _range(d, r, points, base, night):
    # Spurs break up the shade on the east side of each summit.
    line = _rough(r, points, 3, 2)
    _ground(d, line, 86 if night else 164)
    for x, y in line:
        h = base-y
        if h < 4:
            continue
        a = x + round(r.uniform(-.2, .85)*h)
        b = y + round(r.uniform(.42, 1)*h)
        w = r.randint(2, 10)
        ink = r.choice((42, 65, 123) if night else (88, 126, 202))
        d.polygon([(x, y+1), (a, b), ((x+a)//2+w, (b+y)//2+3)], ink)
    d.line(line, 167 if night else 66)


def _tuft(d, x, y, h, lean, light):
    for j in range(-4, 5):
        a = x + j*h*.22 + lean
        b = y - h*(.95-.09*abs(j)+.17*sin(j*9+x))
        d.polygon([(x-2, y), (a, b), (x+2, y)], 0)
        if j%2:
            d.line((a, b, x+j, y-2), light)


def _granite(d, r, x, y, w, h, night):
    # Jointed blocks weather into overlapping rounded knuckles.
    rim = [(x+w*u, y-h*v) for u, v in ((-.54,.14),(-.47,.58),(-.3,.9),(-.1,1),
                                       (.21,.95),(.42,.72),(.54,.27),(.47,.03),(-.2,0))]
    d.polygon(rim, 72 if night else 178, 0)
    d.polygon(rim[4:]+[(x-w*.21,y-h*.16),(x+w*.12,y-h*.32),(x+w*.28,y-h*.63)], 13 if night else 60)
    d.line(rim[1:5], 198 if night else 250, 2)
    for _ in range(w//2):
        u = r.uniform(-.36,.32)
        a, b = x+int(u*w), y-h*r.uniform(.21,.74)
        d.line((a,b,a+1,b-1), r.choice((0, 104, 213 if not night else 118)))
    d.line([(x-w*.18, y-h*.97), (x-w*.12, y-h*.7), (x-w*.24, y-h*.39)], 0)


def _yucca(d, r, x, y, scale, night):
    def p(u, v):
        return round(x+scale*u), round(y-scale*v)

    # Separate elbows, dead spurs, and a beard of dry leaves below each rosette.
    paths = (
        [(0,0,18), (-4,38,15), (1,68,12), (-6,94,10), (-4,122,6)],
        [(-1,48,13), (-27,64,10), (-40,68,9), (-46,90,6)],
        [(-26,64,8), (-25,78,6), (-29,84,4)],
        [(0,65,11), (24,78,9), (34,95,7), (32,110,5)],
        [(25,79,8), (49,82,7), (60,99,5)],
        [(-5,94,9), (-20,104,6), (-22,112,4)],
        [(-5,86,10), (8,95,7), (13,106,4)],
    )
    light = 168 if night else 236
    for branch in paths:
        for (u,v,w), (a,b,z) in zip(branch, branch[1:]):
            d.line([p(u,v),p(a,b)], 0, max(1,round(w*scale)))
            if scale > .5:
                d.line([p(u-w*.36,v),p(a-z*.4,b)], light)
                for k in range(8):
                    f = k/8
                    s, h = u+(a-u)*f, v+(b-v)*f
                    d.line([p(s,h),p(s+r.uniform(-.6,.6)*w,h-8)], r.choice((0, 0, 69, 109)))
    for branch in paths:
        a,b,_ = branch[-1]
        for k in range(31):
            ang = k*.202
            size = r.uniform(8,17)
            tip = p(a+size*cos(ang), b+size*sin(ang))
            d.polygon([p(a-3,b-3),tip,p(a+3,b-1),p(a,b+4)], 0)
            if k%5 == 0:
                d.line([tip,p(a+3*cos(ang),b+3*sin(ang))], light)
        for k in range(-5,6):
            d.line([p(a+k,b),p(a+1.5*k,b-r.randint(9,18))], 0 if k%3 else 101)


def _joshua(d, f, r, night):
    _range(d, r, [(0,123),(52,97),(83,113),(108,109),(148,129),(200,110),
                  (249,116),(280,128),(364,94),(_W,118)], 150, night)
    d.rectangle((0,139,_W,240), 92 if night else 210)
    for i in range(340):
        x, y = r.randrange(_W),r.randrange(140,210)
        d.line((x,y,x+r.randrange(2,12),y), r.choice((45, 113, 138 if night else 248)))
    for x,y,w,h in ((26,144,79,52),(69,138,49,39),(85,116,45,29),(119,139,55,35),
                    (96,149,56,29),(137,151,38,25),(344,141,70,32),(390,127,77,39),
                    (416,149,90,47),(357,148,53,29)):
        _granite(d,r,x,y,w,h,night)
    for x, y, s in ((181,147,.18),(310,153,.24),(94,164,.38),(373,176,.56)):
        _yucca(d,r,x,y,s,night)
    _ground(f, _rough(r,[(0,173),(78,190),(168,201),(243,187),(313,192),(_W,178)]), 41 if night else 113)
    f.polygon([(251,188),(272,186),(355,201),(283,194)], 0)
    _yucca(f,r,262,187,1,night)
    for x,y in ((20,189),(62,196),(141,208),(213,201),(329,208),(389,194),(411,204)):
        _tuft(f,x,y,r.randint(12,30),0,110 if night else 211)
    for x,y,w,h in ((18,212,78,37),(64,211,49,22),(274,210,44,14),(399,212,61,25),
                    (131,236,57,19),(186,231,39,13),(355,239,70,30)):
        _granite(f,r,x,y,w,h,night)
    for _ in range(120):
        x,y = r.randrange(_W),r.randrange(208,240)
        f.line((x,y,x+r.randrange(1,8),y-1), r.choice((0,93,156)))


def _sand(d, t, night, wind, front):
    for j in range(28):
        x = round((j*79+t*(10+3*(j%4))*wind)%454)-28
        y = round(153+j*13%31+3*sin(t*1.7+j))
        d.line((x,y,x+2+j%15,y), 240 if night or j%2 else 91)
    for x,y,h in ((119,192,31),(163,203,18),(289,198,23),(353,201,29)):
        _tuft(d,x+front,y,h,round(3*wind*sin(t*1.8+x)), 158 if night else 248)


def _salt(d, f, r, night):
    _range(d, r, [(0,72),(30,85),(50,78),(88,94),(104,91),(148,108),(194,84),
                  (215,88),(266,69),(291,82),(336,59),(372,76),(_W,58)], 126, night)
    # Alluvial fans converging on the low point of the valley.
    for points in ([(0,82),(36,97),(60,100),(80,109),(91,108),(148,121),(199,127)],
                   [(424,78),(381,93),(363,91),(323,108),(275,112),(226,124),(151,128)]):
        crest = _rough(r, points, 4, 1.4)
        d.polygon(crest+[(points[0][0],130)], 27 if night else 85)
        for x,y in crest[:-6]:
            a = x+(1 if not points[0][0] else -1)*r.randint(20,57)
            d.polygon([(x,y),(a,127),(a+14,127)], r.choice((12,58,90) if night else (41,112,156)))
    for y in range(125,240):
        shade = (185 if night else 255)-min(74,(y-125))
        d.line((0,y,_W,y),shade)
    for j in range(110):
        x,y = r.randrange(_W),r.randrange(125,136)
        d.line((x,y,x+r.randrange(2,57),y),r.choice((85,131,188) if night else (140,192,220)))
    # Raised salt crusts: shared zig-zag seams grow coarser towards the viewer.
    prev = None
    for j, (y,w,h) in enumerate(((137,19,2),(141,28,3),(148,41,5),(160,57,8),
                                (180,80,12),(209,103,18),(245,124,23))):
        edge = [(210+(i-12)*w//2+r.randint(-w//8,w//8), y+((i+j)%2)*h+r.randint(-h//5,h//5))
                for i in range(25)]
        def seam(a, b):
            path = _rough(r,[a,b],3,1+j*.22)
            f.line(path, 12 if night else 69, 1+j//2)
            f.line([(x,y-1-j//4) for x,y in path], 209 if night else 254, 1+j//3)
            for x,v in path:
                if r.random() < .6:
                    f.point((x,v+r.randint(1,4)), 80 if night else 118)
        for i in range(1,len(edge)):
            seam(edge[i-1],edge[i])
            if prev and i%2 == j%2:
                seam(prev[i],edge[i])
        prev = edge


def _dust(d, t, night, wind, back):
    # The fine end of the twisting column follows its wider, wind-sheared top.
    x = 205+back+85*sin(t*.093)
    for i in range(51):
        h = (i*17+t*12*wind)%54
        a = i*2.4+t*4
        w = 2+h*.25
        u = round(x+h*.34+5*sin(h*.1+t)+w*cos(a))
        y = round(139-h+sin(a)*w*.23)
        d.line((u,y,u+round(w*.65),y-1), (208 if night else 255) if i%3 else 56)
    for i in range(31):
        u = (i*83+round(7*t*wind))%421-17
        y = 128+i%8
        d.line((u,y,u+5+i%9,y), 248 if night or i%2 else 163)


def _fir(d, r, x, y, h, ink, rim):
    d.line((x,y-h,x,y), ink, 1+h//42)
    for j in range(2,h-h//8,2):
        w = 1+j*.25
        for s in (-1,1):
            a = x+s*r.uniform(.4,1)*w
            b = y-h+j
            d.polygon([(x,b-w*.54),(a,b+2),(x,b+1)], ink)
            if s < 0 and j%6 == 0:
                d.line((a,b+1,a+w*.35,b-w*.25), rim)


def _shasta(d, f, r, night):
    # Shastina sits just west of the higher, craggy summit. Snow pours
    # through the saddles, broken by exposed ribs of volcanic rock.
    _range(d,r,[(0,104),(26,96),(52,105),(91,101),(120,92),(176,119),
                (270,98),(319,107),(363,88),(_W,104)],135,night)
    ridge = _rough(r,[(0,139),(82,109),(128,88),(153,68),(166,64),(184,69),
                      (220,65),(241,49),(253,43),(261,32),(269,37),(273,44),
                      (280,49),(292,64),(319,91),(333,99),(367,119),(_W,134)],3,1.7)
    snow = 193 if night else 255
    _ground(d,ridge,snow)
    for a,b,h,w in ((155,69,64,-94),(172,73,62,18),(253,45,80,-91),(270,41,94,-10),
                   (278,48,69,44),(298,72,59,77)):
        d.polygon(_rough(r, [(a,b),(a+w//3+8,b+h//3),(a+w,b+h),
                            (a+w-37,b+h),(a+w//3-5,b+h//2)], 4, 3), 97 if night else 165)
    for x,y in ridge:
        if x<84 or x>351:
            continue
        length = 136-y
        direction = (x-(164 if x<184 else 257))*.014
        for j in range(2):
            h = round(r.uniform(.32,.96)*length)
            a = x+round(direction*h+r.uniform(-13,13))
            b = min(135,y+h+r.randint(0,14))
            ink = r.choice((17, 62, 119, snow) if night else (48, 99, 166, snow))
            u = round(x*.6+a*.4)+r.randint(-7,5)
            v = y+h//2
            d.polygon(_rough(r,[(x,y+2+j*10),(u,v),(a,b),(u+5,v+4)], 4, 2),ink)
    d.line(ridge, 235 if night else 40)
    for j in range(2):
        edge = [(x,round(123+12*j+8*sin(x*.032+j)+4*cos(x*.078))) for x in range(0,_W+1,2)]
        tone = (80,58)[j] if night else (133,70)[j]
        _ground(d,edge,tone)
        for x,y in edge:
            d.line((x,y-r.randrange(6),x,y+1),tone)
    for x,h in ((26,81),(61,53),(82,34),(102,33),(119,13),(329,29),(349,47),
                (362,31),(381,89),(418,133)):
        _fir(f,r,x,183+abs(x-212)//9,h,0,153 if night else 204)
    _ground(f, _rough(r,[(0,180),(77,188),(148,197),(177,208),(260,217),
                        (312,197),(354,188),(_W,186)]), 0)
    for _ in range(89):
        x = r.randrange(_W)
        y = 213-abs(x-212)//7+r.randrange(2,10)
        f.line((x,y,x+r.randrange(2,9),y-1),r.choice((58,117,161)))


def _reflection(im, t, wind):
    # Ripple just the lake rows. Stagger the start of each wave train.
    # The forested near bank covers all lower rows.
    for y in range(151,218):
        h = y-151
        spread = 1+h*.12
        shift = round(spread*(.7*sin(h*2.37+t*1.36*wind)+.5*sin(h*.71-t*wind)))
        row = 149-h+round(spread*sin(h*1.45+t*.8))
        im.paste(im.crop((0,row,im.width,row+1)), (shift,y))


def _ocean(d, night, horizon):
    for y in range(horizon,240):
        tone = max(15, (88 if night else 166)-(y-horizon))
        d.line((0,y,_W,y),tone)
    d.line((0,horizon,_W,horizon),179 if night else 61)


def _waves(d, t, night, wind, horizon, shine):
    height = 239-horizon
    for j in range(246):
        h = 1+j*41%height
        x = j*167%427-13+round((2+h*.08)*sin(j+t*wind))
        y = horizon+h
        d.line((x,y,x+2+j%11,y), (181 if night else 233) if j%3 else 0)
    if shine:
        for h in range(2,height,2):
            x = 205+round((6+h*.33)*sin(3*h+t*wind))
            y = horizon+h
            d.line((x,y,x+5+round(5*sin(h+t)),y),255)


def _halfmoon(d, f, r, night):
    _ocean(d,night,111)
    # Pillar Point Air Force Station above the cliffs at Mavericks.
    edge = _rough(r,[(0,76),(54,84),(100,87),(131,95),(152,98),(172,109)])
    d.polygon(edge+[(172,114),(0,114)], 22 if night else 90)
    for x,y in edge:
        d.line((x,y+2,x-8,y+r.randint(6,12)), 63 if night else 147)
    for x,y,w in ((40,83,9),(68,85,14),(91,87,8)):
        d.rectangle((x-w,y-9,x+w,y+2),178 if night else 234,0)
        d.ellipse((x-w,y-9-w*2,x+w,y-9),182 if night else 251,0)
        d.arc((x-w+2,y-10-w*2,x+w-2,y-10),-54,94,101,3)
        for a in range(x-w+2,x+w-1,4):
            d.line((a,y-7,a,y-1), 0)
    for i in range(7):
        _granite(f,r,8+i*11,211-i*2,41,18+i%3*8,night)


def _breaker(im, t, night, wind, back):
    # Mavericks is the one camera at wave level. Draw at twice the panel
    # resolution so a moving lip never forces a whole row to change at once.
    region = (0,44,400,205)
    paint = im.crop(region).resize((800,322),Image.Resampling.NEAREST)
    d = ImageDraw.Draw(paint)
    def points(path):
        return [(a*2,(b-44)*2) for a,b in path]
    def line(path, tone, width=1):
        d.line(points(path),tone,round(width*2))
    def fill(path,tone):
        d.polygon(points(path),tone)

    phase = t*(.68+.32*wind)
    x = 243+back+19*sin(.53*phase)+6*cos(.81*phase)
    y = 97+6*cos(.83*phase)+2*sin(.47*phase)
    foam = 216 if night else 255
    face = 38 if night else 96
    def crest(a):
        u = a-x
        return 145-(145-y)*exp(-((u+18)/(118 if u<0 else 93))**2)+2*sin(.038*u-phase)
    def floorline(a):
        return 189-13*exp(-((a-x)/120)**2)+3*sin(a*.031-phase)
    lip = [(a,crest(a)) for a in range(-4,410,8)]
    base = [(a,floorline(a)) for a in range(-4,410,8)]
    fill(lip+base[::-1],face)
    # Nested curves turn upward around the hollow. Banks of streaks move
    # up the face and over the rim, fading before each new streamline.
    last = base
    for j in range(1,9):
        u = j/8
        path = [(a,b+u*(c-b)) for (a,b),(_,c) in zip(base[::2],lip[::2])]
        fill(last+path[::-1],round(face+36*cos(5*u+phase*.41)))
        last = path
    for j in range(42):
        a = x-274+7*j
        h = crest(a)
        u = (phase*.33+j*.618)%1
        run = 26+47*exp(-((a-x+35)/95)**2)
        path = []
        for k in range(4):
            v = min(1,u+.07*k)
            b = a-run*(1-v)**2
            path.append((b,(1-v)*floorline(b)+v*(h+4)))
        line(path,round(face+(52+43*sin(j*1.72))*sin(pi*u)),1.5 if j%4 else .5)
    # The open tube and the falling curtain share one moving tangent.
    curl = 30+7*sin(phase*.95)
    for j in range(4):
        r = 1-.16*j
        arc = [(x-36+curl*r*cos(k*.196-1.57),y+43+35*r*sin(k*.196-1.57))
               for k in range(17)]
        fill(arc+[(x-36-48*r,y+42+29*r),(x-36-25*r,y+43-26*r)],max(2,face-25*(j+1)))
        line(arc,round((143 if night else 198)*(1-j/6)),1.5)
    rim = [(x-44+v*curl*1.62,y+1+v*v*20) for v in (i/16 for i in range(17))]
    fall = [(x+curl*.62+7*sin(pi*u)+u*23,y+21+(157-y)*u) for u in (i/20 for i in range(21))]
    white = [(a,crest(a)-3*sin(.31*a+phase)-2*sin(.71*a-2*phase)) for a in range(round(x),409,3)]
    fill(rim+fall+[(411,185)]+white[::-1],foam)
    line(lip,foam,3.5)
    line(rim+fall,foam,5)
    # Spindrift trails over the back; entrained foam spills down the face.
    for j in range(62):
        u = (j*.618+phase*(.36+.03*(j%4)))%1
        a = x-54+j*79%166+u*(18+wind*9)
        b = crest(a)-(7+j%18)*4*u*(1-u)
        line([(a,b),(a+1+j%4,b-1+2*u)],foam,1 if j%4 else 1.5)
    for j in range(83):
        u = (j*.382+phase*(.49+.03*(j%3)))%1
        a = x+6+j*79%187+u*17+3*sin(phase+j)
        h = crest(a)
        b = h+(floorline(a)-h)*u*u
        w = 2+j%7
        line([(a-w,b-2),(a,b+sin(j+phase)*2),(a+w,b-1)],
             round(foam-(105+82*sin(j*3.1))*sin(pi*u)),1.5)
    for j in range(32):
        a = (j*67+phase*9)%453-25
        b = floorline(a)+3*sin(.041*a+phase)+j%7-3
        line([(a,b),(a+8,b-1),(a+17,b+.5)],foam,1.5)
    # Keep the crouched rider in the pocket, with the spray peeling aft.
    a = x-78+14*sin(.91*t)
    b = 158+6*cos(.91*t)
    line([(a+12,b-1),(a+35,b-8),(a+49,b-20)],foam,2)
    for k in range(15):
        u = (k*.381+phase*.8)%1
        z = a+16+u*(22+k*1.5)
        v = b-4*(7+k)*u*(1-u)
        line([(z,v),(z+3,v-1)],foam,.8)
    line([(a-22,b-4),(a-14,b),(a+17,b)],0,5)
    line([(a-22,b-5),(a-14,b-1),(a+17,b-1)],255,2)
    outline = [(a-10,b-2),(a-11,b-9),(a+1,b-12),(a+10,b-3)]
    arms = [(a-20,b-16),(a-5,b-20),(a+4,b-17),(a+15,b-20)]
    line(outline,foam,6)
    line(arms,foam,5)
    line([(a+2,b-12),(a-5,b-22)],foam,8)
    d.ellipse(points([(a-12,b-30),(a-3,b-21)]),foam)
    line(outline,0,4)
    line([(a+2,b-12),(a-5,b-22)],0,6)
    line(arms,0,3)
    d.ellipse(points([(a-11,b-29),(a-4,b-22)]),0)
    line([(a-10,b-26),(a-8,b-28)],255)
    line([(a-7,b-22),(a,b-13)],255)
    im.paste(paint.reduce(2),region)


def _mendocino(d, f, r, night):
    _ocean(d,night,119)
    # Wind-pruned cypresses, clapboard gables and the timber water towers.
    for x,y in ((252,102),(291,96),(356,87),(388,90),(416,95)):
        f.line([(x,108),(x-3,y-16),(x+9,y-28)],0,4)
        for j in range(26):
            a = x+r.randint(-14,24)
            b = y-r.randint(18,33)
            f.line((x-2,y-12,a,b),0)
            f.ellipse((a-9,b-4,a+10,b+3),0)
            f.line((a-6,b-4,a+3,b-4),130)
    wall = 112 if night else 242
    for x,y,w,h in ((331,96,23,27),(386,99,21,30),(233,106,18,18),
                    (263,107,26,25),(306,104,22,22),(355,104,29,27)):
        roof = y-h
        f.rectangle((x+5,roof-8,x+8,roof+4),0)
        f.rectangle((x-w,roof,x+w,y),wall,0)
        f.polygon([(x-w-2,roof),(x-w//2,roof-14),(x+w//2,roof-14),(x+w+3,roof)],0)
        f.polygon([(x-w,roof),(x-w//2,roof-12),(x,roof),(x,y),(x-w,y)],wall,0)
        for b in range(roof+2,y,4):
            f.line((x+1,b,x+w-1,b),72 if night else 169)
        for a in range(x-w+4,x+w-2,8):
            f.rectangle((a,roof+4,a+4,roof+12),0)
            if night:
                f.rectangle((a+1,roof+5,a+3,roof+10),255)
        f.rectangle((x-w//2-2,roof-5,x-w//2+1,roof-1),0)
        f.line((x-w-2,roof,x-w//2,roof-14,x+1,roof),255,2)
    x = 294
    for s in (-1,1):
        f.line((x+12*s,56,x+17*s,104),0,4)
        for b in (59,78):
            f.line((x+12*s,b,x-12*s,b+18),0,2)
    f.rectangle((x-15,36,x+15,57),48,0)
    for a in range(x-14,x+12,3):
        f.line((a,37,a,56),193 if a < x else 104)
    f.polygon([(x-18,36),(x,23),(x+18,36)],0)
    for b in (39,52,58,77):
        f.line((x-16,b,x+16,b),0,2)
        f.line((x-16,b-1,x+16,b-1),191)
    # A through-arch open to the ocean. No opaque paint in the negative space.
    cliff = [(123,156),(137,133),(145,115),(171,113),(183,107),(235,104),
             (300,98),(360,99),(_W,90)]
    foot = [(424,201),(348,194),(324,187),(278,184),(264,174),(222,167),
            (219,146),(204,135),(191,134),(174,142),(166,159),(138,159)]
    f.polygon(_rough(r,cliff+foot,3,2),9 if night else 55)
    f.line(_rough(r,cliff),111 if night else 191,5)
    for _ in range(143):
        x = r.randrange(148,436)
        y = round(135-x*.09)+r.randrange(-8,16)
        h = r.randint(5,14) if x<244 else r.randint(11,54)
        f.polygon([(x,y),(x+6,y+4),(x-11,y+h)],r.choice((0,56,106) if night else (0,118,194)))
    for x,y in ((43,174),(80,182),(22,194),(262,200),(302,202)):
        _granite(f,r,x,y,r.randint(22,58),r.randint(14,41),night)
    f.polygon([(272,240),(311,209),(424,194),(424,240)],0)
    for x in range(304,442,9):
        _tuft(f,x,211,r.randrange(22,51),-12,148 if night else 237)
        _tuft(f,x,238,r.randrange(22,43),-9,103 if night else 170)


def _swell(d,t,night,wind,front):
    for i in range(7):
        x = (46,83,24,146,232,270,311)[i]+front
        y = (175,183,195,161,169,201,203)[i]
        for j in range(17):
            phase = j*.37+t*1.3*wind+i
            u = x+round((23+5*sin(phase))*cos(j*.4))
            v = y+round(3*sin(j*.4)+2*sin(phase))
            d.line((u,v,u+7,v-1),214 if night else 255,2)


def _giant(d, r, x, y, w, night):
    # Flared buttresses, fluted bark, a dark fire scar at the base.
    def bark(u,v):
        root = max(0, 1-(y-v)/(w*1.9))**3
        return x+round(u*w*(.72+.32*v/y+.72*root)+.5*w*(1-v/y)*sin(x)),v

    for i in range(-w,w,3):
        u = i/w
        hue = (66 if night else 133)+round(54*u*(1 if x<212 else -1))+r.randrange(-44,45)
        hue = max(5,min(hue,222))
        path = [bark(u,v) for v in range(0,y,8)] + [bark(u,y)]
        d.line(path,hue,7)
        for j in range(6):
            h = r.randrange(y)
            end = min(y,h+r.randrange(9,47))
            a = u+r.uniform(-.06,.06)
            d.line([bark(u,h),bark(a,(h+end)//2),bark(u,end)],r.choice((0,18,hue,189)))
    if w>22:
        d.polygon(_rough(r,[(x-25,y),(x-12,y-24),(x-4,y-61),(x+7,y-26),(x+12,y-20),
                             (x+23,y)], 5, 4),0)
        d.line([(x-28,y),(x-13,y-28),(x-9,y-56)],214 if not night else 143,2)
    for s in (-1,1):
        d.line([bark(s,v) for v in range(0,y,4)],0,2)
        for i in range(6):
            v = r.randint(1,61)
            a,b = bark(s*.9,v)
            u = a+s*r.randint(19,53)
            if 182 < u < 247:
                u = 182 if x < 212 else 247
            d.line([(a,b),(u,b-11),(u+6*s,b-23)],0,2+w//12)
            for j in range(16):
                m,n = u+r.randrange(-24,22),b-r.randrange(11,37)
                if 185 < m < 246:
                    continue
                d.ellipse((m-7,n-4,m+6,n+3),0)
                d.line((m-5,n+3,m,n+3),109)


def _sequoia(d, f, r, night):
    for i in range(2):
        for x in range(-4,_W+1,21):
            h = r.randint(47,125)+round(abs(x-210)*.28)
            _fir(d,r,x,158+8*i,h,(103,60)[i] if night else (186,120)[i],146)
    _ground(d,_rough(r,[(0,134),(105,156),(203,149),(315,164),(424,149)]),45 if night else 99)
    for x,y,w in ((61,157,15),(166,156,16),(326,158,19),(393,169,14)):
        _giant(d,r,x,y,w,night)
    # A switchback trail leads past two tiny hikers for scale.
    d.polygon([(216,151),(247,154),(263,162),(239,170),(206,178),(238,185),
               (329,212),(336,240),(135,240),(180,212),(166,185),(182,175),(241,161)],139 if night else 224)
    for _ in range(290):
        a,b = r.randrange(_W),r.randrange(162,240)
        d.line((a,b,a+r.randrange(1,12),b-1),r.choice((0,61,141)))
    for x,y in ((231,170),(220,173)):
        d.ellipse((x-2,y-20,x+2,y-16),0)
        d.rectangle((x-3,y-15,x+3,y-7),0)
        d.line((x-2,y-14,x+2,y-14),255)
        d.line([(x-3,y),(x,y-8),(x+3,y)],0,2)
    for x,y,w in ((95,186,42),(312,193,46),(4,203,35),(416,209,34)):
        _giant(f,r,x,y,w,night)
    for x in range(0,_W,6):
        if x < 165 or x > 302:
            _tuft(f,x,210,r.randint(22,47),r.randint(-10,10),155 if night else 218)
            _tuft(f,x,239,r.randint(32,51),r.randint(-10,10),111 if night else 156)


def _motes(d,t,night,wind):
    for j in range(54):
        phase = t*.68+j
        x = 79+j*97%268+round(sin(phase)*12)
        y = round(35+(j*51+t*wind*(4+j%5))%143)
        d.line((x,y,x+2,y+round(sin(phase*2))),255 if night or j%2 else 0)
        if night and sin(phase) > .63:
            d.line((x+1,y-1,x+1,y+2),235)


_PLATES = {'joshua': _joshua, 'deathvalley': _salt, 'shasta': _shasta,
           'halfmoon': _halfmoon, 'mendocino': _mendocino, 'sequoia': _sequoia}
_HORIZON = {'halfmoon': 111, 'mendocino': 119, 'shasta': 151}


@lru_cache(maxsize=6)
def _plates(key, night):
    back = Image.new('L',_SIZE,_CLEAR)
    front = Image.new('L',_SIZE,_CLEAR)
    _PLATES[key](ImageDraw.Draw(back),ImageDraw.Draw(front),Random(key),night)
    opaque = [255]*256
    opaque[_CLEAR] = 0
    return back, back.point(opaque, '1'), front, front.point(opaque, '1')


def draw(im, key, t, night, kind, options, tilt=0):
    """Draw native gray pixels over the supplied sky; t is elapsed seconds."""
    key = key.strip().casefold()
    back, mask, front, foreground = _plates(key,bool(night))
    lean = max(-28,min(28,tilt))
    far, near = -12-round(.31*lean), -12+round(.42*lean)
    wind = {'storm':1.9,'rain':1.4,'fog':.56,'snow':.72}.get(kind,1)
    clear = kind in ('sun','partly','unknown','moon')
    if not clear:
        # Weather flattens distant relief, not the near silhouette.
        light = {'storm':58,'rain':96,'snow':221,'fog':210}.get(kind,143)
        haze = .54 if kind=='fog' else .27
        if night:
            light = light*.5
        back = back.point([round(v*(1-haze)+light*haze) for v in range(256)])
    if getattr(options,'wildlife',True) and clear and not night:
        d = ImageDraw.Draw(im)
        start = 210 if key == 'sequoia' else 113
        for i in range(3):
            x = round((t*7+start+i*21)%462)-27
            y = round(56+i*5+sin(t*.7+i)*4)
            wing = round(3*cos(t*3.6+i))
            d.line([(x-6,y+wing),(x-3,y-1),(x,y+1),(x+3,y-1),(x+6,y+wing)],0)
    im.paste(back,(far,0),mask)
    d = ImageDraw.Draw(im)
    if key in _HORIZON:
        if key=='shasta':
            _reflection(im,t,wind)
        from ocean_swell import coast_view
        if key=='shasta' or not coast_view(im,key,t,night,kind,_HORIZON[key],options):
            _waves(d,t,night,wind,_HORIZON[key],clear)
        if key=='halfmoon':
            _breaker(im,t,night,wind,near)
        elif key=='mendocino':
            _swell(d,t,night,wind,near)
    elif key=='deathvalley':
        _dust(d,t,night,wind,far)
    im.paste(front,(near,0),foreground)
    if key=='joshua':
        _sand(d,t,night,wind,near)
    elif key=='sequoia':
        _motes(d,t,night,wind)

