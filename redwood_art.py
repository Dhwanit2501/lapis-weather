"""Muir Woods • Redwood Creek. A 400 × 240 two-plate relief print."""
from functools import lru_cache
from math import sin, pi, exp
from random import Random

from PIL import Image, ImageDraw, ImageChops


class _Cut:
    def __init__(self, seed):
        self.image = Image.new('LA', (400, 240))
        self.draw = ImageDraw.Draw(self.image)
        self.r = Random(seed)

    def fill(self, pts, v=0):
        self.draw.polygon(pts, (v, 255))

    def line(self, pts, v=0, w=1):
        self.draw.line(pts, (v, 255), w)

    def dash(self, x, y, dx, v=255):
        self.line([(x,y), (x+dx,y)], v)

    def bough(self, x, y, span, rise, weight=1, v=0):
        """Upturned limb, supporting overlapping fans of pendulous needles."""
        r = self.r
        s = 1 if span > 0 else -1
        a = abs(span)
        dip = r.uniform(-.04, .14)*a
        def arc(t):
            return (x+t*span, y-rise*t+4*t*(1-t)*dip)
        pts = [arc(i/10) for i in range(11)]
        self.fill(pts+[(x+span*.36,arc(.36)[1]+weight*.43), (x,y+weight)],v)
        self.line(pts, v)
        # Open forks at the wood end; denser, finer sprays at the tip.
        for i in range(max(3, int(a/4))):
            t = r.uniform(.21,.98)
            u, h = arc(t)
            length = (1.34-t)*r.uniform(.19,.46)*min(a,49) + 2
            slope = r.uniform(-.75,.63)
            end = u+s*length, h+length*slope
            bend = u+s*length*.43, h+length*slope*.64-1
            self.line([(u,h),bend,end], v)
            depth = r.uniform(.18,.41)*length
            for j in range(1, int(length)+1):
                f=j/length
                px = u+s*j
                py = h+j*slope-1
                size = r.uniform(.42,1.25)*depth*(1.2-f*.7)
                self.line([(px,py-r.random()*size*.42),
                           (px+s*(size*.55+.7),py+size)],v)

    def tree(self, x, foot, width, lean, v=0, cut=255, knot=None):
        """Tapered staves: each incision follows the same swelling roots and burls."""
        r = self.r
        side = 1 if x < 210 else -1
        phase = r.random()*pi*2
        root = min(width*1.25, foot*.39)
        def stave(y,f):
            t = y/foot
            flare = max(0,1-(foot-y)/root)
            center = x+lean*(1-t) + width*(.035*sin(t*6+phase)+.015*sin(t*14))
            u = f*width*(.37+.13*t+.10*flare+.42*flare**6)
            if knot:
                b = min(6, width*.15)
                u += (1 if f > .45 else -1)*b*exp(-((y-knot)/(2*b))**2-((f-.45)/.39)**2)
            return round(center+side*u), y
        ys = list(range(-2, foot, 3))+[foot]
        self.fill([stave(y,-1) for y in ys]+[stave(y,1) for y in reversed(ys)],v)
        if width < 7:
            return
        # Scalloped light at the edge, only rarely cutting into deep shade.
        for k in range(round(width*.42)):
            f = 1-2*((k+.5)/(width*.42))**1.45
            y = r.randint(-44, 10)
            while y < foot-4:
                length = r.randint(11,55)
                if r.random() < (.25+.55*f if f>0 else .14):
                    pts = []
                    for h in range(y,min(y+length,foot-r.randrange(5)),3):
                        px,py = stave(h,f)
                        pts.append((px+round(.64*sin(h*.18+phase+k)),py))
                    if len(pts)>1:
                        self.line(pts,cut)
                        if f>.54 and length>19:
                            self.fill(pts+[ (px-side,py) for px,py in pts[-3:1:-1] ],cut)
                y += length+r.randint(2,13)
        if knot:
            u,h = stave(knot,.45)
            b = round(min(6,width*.15))
            self.fill([(u,h-2*b),(u+b,h-2),(u+b,h+b),(u,h+2*b),(u-b,h+2),(u-b,h-3)],v)
            self.line([(u-side*(b//2),h-3*b),(u-side*b,h-3),(u-side*b,h+b//2),
                       (u-2*side,h+b),(u,h+2*b)],cut)
            self.line([(u-2*side,h+3),(u-2*side,h-2),(u,h-5),
                       (u+2*side,h-2),(u+side,h+1)],cut)

    def fern(self, x, y, scale, v=0):
        r = self.r
        for dx,dy in [(-32,-10),(-25,-22),(-11,-27),(4,-33),(19,-24),(31,-14),(27,-4)]:
            a = scale*r.uniform(.77,1.12)
            bow = abs(dx)*.39+2
            def p(t):
                return x+a*dx*t, y+a*(dy*t-bow*4*t*(1-t))
            self.line([p(i/10) for i in range(11)],v)
            n = max(3, int(a*13))
            for i in range(2,n):
                t = i/n
                u,h = p(t)
                du,dh = dx,dy-bow*4*(1-2*t)
                q = a*(1-t)**.6*6.8/(du*du+dh*dh)**.5
                for side in [-1,1]:
                    self.line([(u,h),(u+q*(du*.6+side*dh),h+q*(dh*.6-side*du))],v)

    def thicket(self, pts, size, v):
        r = self.r
        self.fill(pts+[(pts[-1][0],239),(pts[0][0],239)],v)
        for (ax,ay),(bx,by) in zip(pts,pts[1:]):
            for x in range(ax,bx,2):
                y = ay+(x-ax)*(by-ay)/(bx-ax)
                h = size*r.uniform(.16,1)
                for _ in range(4):
                    u = x+r.uniform(-h,h)
                    self.line([(x,y),(u,y-r.random()*h)],v,2)


def _grove(c):
    # A ravine disappearing into mist. Leave the high central window unprinted.
    for x,y,w,d in [(139,108,4,8),(161,108,6,-4),(179,111,5,-5),(233,111,3,-4),
                    (209,111,4,-7),(222,111,2,1),(240,112,3,0),(253,112,5,-2),
                    (267,114,4,-5),(291,104,6,7)]:
        if x in (209,222,240):
            # Tops of distant saplings, not more full-height columns.
            h = {209:55,222:79,240:63}[x]
            c.fill([(x,h),(x-w*.5,y),(x+w*.5,y)],197)
            for i in range(3,47,3):
                c.bough(x,h+i,c.r.choice((-1,1))*(2+i*.23),c.r.randint(-3,1),1,197)
        else:
            c.tree(x,y,w,d,185)
            for i in range(7):
                h = c.r.randrange(15,92)
                c.bough(x+d*(1-h/y),h,c.r.choice((-1,1))*c.r.randrange(8,19),3,1,185)
    c.thicket([(0,94),(140,96),(182,105),(209,106),(222,109),(242,106),
               (271,99),(310,96),(400,99)],6,169)
    for x,y,w,d in [(89,118,10,3),(124,115,12,-4),(145,117,6,1),(172,115,8,4),
                    (224,117,12,-1),(250,116,8,5),(264,113,5,-2),(294,122,11,-8),
                    (326,123,15,1),(368,123,12,4)]:
        c.tree(x,y,w,d,71,156)
    for x,y,l,h in [(224,49,21,8),(224,28,-30,10),(224,88,-20,1),(252,61,27,11),
                     (251,75,-16,3),(178,64,-31,9),(125,56,30,1),(298,94,-26,0)]:
        c.bough(x,y,l,h,2,71)
    c.thicket([(0,100),(110,96),(130,110),(165,108),(180,114),(202,112),(212,117),
               (226,114),(251,115),(269,107),(285,110),(319,99),(400,101)],8,67)
    c.tree(157,128,18,5,12,218,81)
    c.fill([(239,-1),(249,-1),(248,35),(249,63),(247,90),(250,108),
            (257,117),(233,117),(239,111),(240,81),(241,48)],19)
    c.line([(241,6),(242,26),(242,54),(241,72)],214)
    c.line([(243,94),(243,105),(240,113)],214)
    c.line([(245,68),(248,64),(254,62),(259,57)],19,2)
    c.tree(280,129,21,-6,12,218)
    c.tree(60,136,24,-4,8,174)
    c.tree(356,135,18,7,8,174)
    for x,y,l,h in [(155,64,-38,8),(162,57,32,6),(156,30,48,7),
                     (272,35,-24,7),(279,83,31,11),(275,50,-14,4)]:
        c.bough(x,y,l,h,3,12)


def _rays(c, night, storm):
    # Sloping cuts through fog fall behind the nearest trunks.
    im = Image.new('L', c.image.size)
    d = ImageDraw.Draw(im)
    for u,w,k in [(218,2,155),(228,14,219),(245,2,163),(263,6,194),(284,2,124)]:
        d.polygon([(u,-1),(u+w,-1),(u+w-87,127),(u-89,127)],k)
    fade = Image.new('L',(1,240))
    fade.putdata([int(255*max(0,1-((y-71)/80)**2)) for y in range(240)])
    im = ImageChops.multiply(im,fade.resize(im.size))
    if night or storm:
        im = im.point(lambda i: i*(.37 if storm else .86))
    layer, alpha = c.image.split()
    # Distant haze gathers low in the ravine. Leave a clear disc for sun/moon.
    haze = Image.new('L', im.size)
    d = ImageDraw.Draw(haze)
    d.polygon([(0,67),(140,54),(179,78),(194,87),(224,69),(282,56),
               (400,64),(400,125),(0,125)],255)
    sky = Image.new('L',im.size,69 if night or storm else 180)
    haze = ImageChops.lighter(alpha,haze)
    hazed = Image.composite(layer,sky,alpha)
    c.image.paste(Image.merge('LA',(ImageChops.screen(hazed,im),haze)))


def _banks(c):
    c.thicket([(0,111),(73,116),(120,119),(153,124),(172,120),(187,122),(207,118),
               (218,120),(236,117),(247,120),(288,115),(307,121),(343,106),(400,112)],8,0)
    for x,y,a in [(132,122,.56),(165,129,.44),(182,124,.51),(255,123,.42),
                  (269,126,.43),(299,127,.67),(345,123,.6)]:
        c.fern(x,y,a)
    for pts in [[(0,130),(51,125),(95,129),(127,130),(161,127),(173,129)],
                [(252,126),(277,124),(291,124),(335,116)],
                [(240,134),(264,132),(286,128),(301,130),(345,124)],
                [(304,151),(332,140),(369,139),(401,132)],
                [(14,153),(64,142),(106,141),(126,145),(153,141)],
                [(273,138),(303,135),(336,128)]]:
        c.line(pts,217)


def _rock(c, x, y, w, h):
    c.fill([(x-w,y),(x-w*.48,y-h*.9),(x+w*.32,y-h),(x+w*.82,y-h*.5),
            (x+w,y),(x+w*.42,y+2),(x-w*.58,y+2)])
    c.line([(x-w*.72,y-1),(x-w*.43,y-h*.84),(x+w*.26,y-h+1)],255)
    c.dash(x-w*.66,y+3,w*1.5,226)


def _creek(c, night, storm):
    # Sky silver in the middle of the channel, dark reflected banks either side.
    light = 194 if night or storm else 255
    c.fill([(217,117),(224,117),(242,121),(244,125),(234,129),(246,133),
            (280,139),(298,147),(300,154),(280,163),(278,168),(313,179),
            (326,188),(174,188),(187,175),(212,167),(236,158),(246,151),
            (229,144),(211,138),(210,132),(230,124)],light)
    for pts in [[(241,122),(222,128),(234,128),(243,125)],
                [(208,131),(224,130),(215,133),(231,137),(215,136)],
                [(252,135),(252,138),(239,139),(275,142),(265,143),(276,148),
                 (263,151),(291,151),(264,154),(270,156),(257,161),(291,161),(308,146)],
                [(211,138),(239,144),(233,145),(254,149),(246,150),(258,152),
                 (246,154),(251,155),(209,164)],
                [(170,180),(227,167),(214,172),(233,173),(206,178),(202,184)],
                [(289,159),(260,163),(271,165),(253,168),(272,169),(281,174),
                 (254,175),(288,181),(309,181)]]:
        c.fill(pts,32)
    for x,y,l in [(231,126,12),(218,133,8),(237,141,15),(253,143,15),(271,146,15),
                  (221,147,17),(242,151,7),(264,153,27),(248,157,7),(233,161,20),
                  (256,159,22),(249,170,23),(192,172,25),(274,176,26),(205,179,19)]:
        c.dash(x,y,l)
    for x,y,l in [(218,119,7),(230,124,6),(218,127,7),(227,134,5),(245,140,10),
                  (257,145,6),(255,151,9),(252,156,6),(241,158,3),(236,163,10),
                  (218,166,7),(245,168,3),(223,170,5),(216,173,12),(238,177,6)]:
        c.dash(x,y,l,0)
    for spec in [(241,128,6,3),(229,144,10,5),(276,147,10,6),(294,151,13,8),
                 (278,160,9,5),(232,162,9,6),(214,164,14,8),(206,171,9,4),
                 (255,171,8,5),(283,175,18,10),(311,181,22,13),(185,181,19,7)]:
        _rock(c,*spec)


def _walk(c):
    # Wooden trail, receding around the bend. Cross-planks and raking shadows.
    c.fill([(52,186),(74,174),(107,165),(140,158),(167,149),(178,143),(180,137),
            (176,133),(177,129),(185,124),(206,119),(209,116),(203,115),(214,115),
            (213,119),(195,125),(192,129),(198,134),(206,140),(207,145),
            (201,153),(189,160),(166,170),(151,180),(147,186)],235)
    for x,y,l in [(184,125,7),(178,130,8),(177,132,13),(179,136,12),(177,141,22),
                  (174,145,14),(169,148,27),(163,151,35),(153,154,32),(135,160,48),
                  (120,164,43),(103,167,72),(88,171,69),(67,177,76)]:
        c.line([(x,y),(x+l,y+int(l*.045))],0)
    for pts in [[(168,150),(193,146),(174,151)],[(136,160),(173,156),(146,164),(101,168)],
                [(73,175),(143,170),(91,181),(131,181),(55,187)]]:
        c.fill(pts)
    # Single split rail on the creek side. Leave glimpses of the water between posts.
    for x,y,h,w in [(195,129,6,1),(199,135,8,1),(207,143,10,2),(202,153,14,2),
                    (184,164,17,3),(155,182,24,5)]:
        c.draw.rectangle((x,y-h,x+w-1,y+1),(0,255))
        c.dash(x,y-h,w-1)
        c.line([(x+w,y-h+1),(x+w,y)],255)
    for pts,w in [([(195,124),(200,128),(208,135),(203,141),(185,149)],1),
                  ([(203,141),(185,149),(157,161),(126,177)],3)]:
        c.line(pts,0,w)
        c.line([(x,y-w//2-1) for x,y in pts],255)


def _giants(c):
    for p in [(106,42,83,30,7),(110,19,42,4,6),(103,94,45,2,4),
              (307,44,-46,26,6),(324,29,-49,23,8),(320,62,-52,4,4),
              (87,29,-54,18,5),(353,59,-40,11,5)]:
        c.bough(*p)
    c.tree(97,148,45,13,knot=101)
    c.tree(326,155,57,-12,knot=113)
    c.tree(16,175,61,4)
    c.tree(391,183,55,-1)
    for pts in [[(109,123),(113,136),(125,142),(150,144),(120,148)],
                [(94,133),(86,144),(63,154),(85,149),(99,146)],
                [(305,127),(299,141),(285,145),(267,145),(286,149),(305,148)],
                [(321,133),(313,150),(303,158),(327,151)],
                [(364,141),(367,154),(348,163),(309,170),(345,168),(374,163)],
                [(49,135),(57,152),(67,159),(109,161),(55,168)]]:
        c.fill(pts)
        c.line(pts[:4],255)
    # Long cuts on the buttresses and scattered shafts on the forest floor.
    for path in [[(91,25),(86,66),(87,84),(82,125),(74,140),(61,147)],
                 [(85,101),(80,127),(72,136)],[(104,111),(106,133),(109,141),(116,144)],
                 [(327,70),(329,98),(331,127),(339,143),(361,152)],
                 [(341,79),(340,103),(346,130),(351,139)],
                 [(16,67),(17,105),(12,144),(-1,161)],
                 [(382,84),(384,122),(380,143),(367,161)],
                 [(116,150),(139,147),(158,141),(165,141)],
                 [(235,122),(267,120),(278,121)],
                 [(241,131),(268,128),(276,128)]]:
        c.line(path,245)
    for x,y,s in [(124,156,.62),(143,155,.34),(65,150,.52),(301,162,.66),
                  (317,161,.49),(345,149,.63),(282,135,.37),(51,174,.9),(152,139,.38),(265,134,.35)]:
        c.fern(x,y,s,238)
    for x,y,s in [(64,177,1.22),(83,181,.77),(115,162,.57),(307,179,1.1),
                  (327,174,.95),(371,178,1.35),(22,180,1.29)]:
        c.fern(x,y,s)
    c.thicket([(0,171),(56,174),(92,183),(176,185),(233,188),(283,180),
               (327,172),(371,166),(400,157)],6,0)


@lru_cache(maxsize=4)
def _print(night, storm):
    c = _Cut(113)
    _grove(c)
    _rays(c, night, storm)
    _banks(c)
    _creek(c, night, storm)
    _walk(c)
    _giants(c)
    layer, mask = c.image.split()
    if night or storm:
        # Keep carved whites on the posts and bark rather than screening them.
        layer = layer.point(lambda i: i if i>=194 else int(i*(.78 if night else .88)))
    return layer, mask


def redwoods(t, night, storm):
    """Return a luminance and opaque-ink mask, with glints on Redwood Creek."""
    base, mask = _print(night, storm)
    layer = base.copy()
    d = ImageDraw.Draw(layer)
    for i,(x,y,w) in enumerate([(222,128,3),(266,143,4),(236,148,4),(273,156,7),
                                (254,161,6),(212,167,5),(261,174,9),(236,179,8)]):
        age = (t*(1.26 if storm else .63)+i*.37)%1
        dx = round(w*sin(age*pi))
        if dx:
            x -= int(age*w)
            d.line((x,y,x+dx,y),255)
    return layer, mask
