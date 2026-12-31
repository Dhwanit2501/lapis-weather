"""Wind, water, animals and transport for the Argentine postcards.

Everything here is a function of elapsed seconds in the plates' own world
coordinates. The same call therefore continues through the tilt overscan.
"""
from math import cos, pi, sin

from global_art import _yacht


# (left, right, lip, foot): curtains shared by the ink and by falling water.
FALLS = ((-144, -112, 84, 158), (-84, -40, 98, 164), (-12, 20, 86, 160), (44, 58, 104, 165), (80, 118, 92, 161),
         (142, 274, 76, 170), (298, 332, 94, 162), (352, 364, 106, 165), (388, 436, 88, 160), (466, 486, 101, 164),
         (514, 544, 87, 160))
# Vehicles that cross in front of the near plate and travel out of frame.
CROSSING = ('obelisco', 'colon', 'laslenas', 'cardones', 'ischigualasto')
# Raptors soar in front of the ridges instead of behind them.
CONDORS = ('aconcagua', 'lanin', 'laslenas', 'cardones', 'ischigualasto')
_WET = ('rain', 'storm')
_MIST = {'obelisco': 141, 'colon': 150, 'puertomadero': 139, 'iguazu': 125, 'mendoza': 120, 'lanin': 126,
         'aconcagua': 141, 'laslenas': 132, 'cardones': 118, 'peritomoreno': 141, 'ushuaia': 124, 'valdes': 101,
         'ischigualasto': 134, 'bariloche': 134, 'ibera': 113}

SITES = frozenset(_MIST)


def shoreline(x):
    """Waterline of the Valdés beach, shared by its sand and its foam."""
    p = max(0., ((19600+856*(x-190))**.5-140)/428)
    return 243-156*p+63*p*p


def haul(x):
    """Haul rope of the Las Leñas lift, rising to the east."""
    return round(134-.285*x+.00012*(x-200)**2)


def penguin(d, x, y, h, lean, night, left=False):
    """Magellanic: black back, white belly, chest band, beak and flippers."""
    s = -1 if left else 1
    w, a = h*.23, x+lean
    white = 235 if night else 255
    if night:
        # A thin moonlit rim separates the black coat from the dark bay.
        d.ellipse((x-w*1.15-2, y-h*.72-2, x+w*1.15+2, y+1), 225)
        d.ellipse((a-w*.75-2, y-h-2, a+w*.75+2, y-h*.62), 225)
    for k in (-1, 1):
        d.polygon([(a+k*w*.8, y-h*.66), (a+k*w*1.75, y-h*.3), (a+k*w*.8, y-h*.38)], 0)
        d.ellipse((x+k*w*.55-w*.5, y-2, x+k*w*.55+w*.5, y+2), 0)
    d.ellipse((x-w*1.15, y-h*.72, x+w*1.15, y), 0)
    d.ellipse((a-w*.75, y-h, a+w*.75, y-h*.62), 0)
    d.polygon([(a+s*w*.5, y-h*.89), (a+s*w*1.7, y-h*.80), (a+s*w*.5, y-h*.76)], 0)
    d.ellipse((x-w*.72, y-h*.60, x+w*.72, y-h*.06), white)
    d.line((x-w*.7, y-h*.47, x+w*.7, y-h*.47), 0, 2)
    d.arc((a-w*.45, y-h*.95, a+w*.55, y-h*.68), 60, 300, white)


def birds(d, key, t):
    """One broad-winged condor in the Andes; three clear gulls elsewhere."""
    if key in CONDORS:
        x, y = 260+round(20*cos(t*.17)), 45+round(6*sin(t*.23))
        bank = 4*sin(t*.41)
        d.polygon([(x-20, y-3+bank), (x-9, y-5), (x, y-3), (x+9, y-5), (x+20, y-3-bank), (x+9, y+2), (x, y+3), (x-9, y+2)], 0)
        for s in (-1, 1):
            for j in (-3, 0, 3):
                d.line((x+s*17, y-1-s*bank, x+s*24, y-3-s*bank+j), 0)
        d.line((x-8, y-3, x+8, y-3), 255)
        return
    height = {'peritomoreno': 56, 'ushuaia': 40, 'valdes': 70, 'ibera': 62, 'iguazu': 48, 'colon': 30, 'mendoza': 30, 'bariloche': 30}.get(key, 50)
    for i in range(3):
        x = round((t*8+236+24*i) % 520)-60
        y = round(height-abs(i-1)*9+4*sin(t*.56+i))
        wing = round(3*sin(t*3.8+i))
        d.line([(x-9, y-2+wing), (x-4, y-4), (x, y), (x+4, y-4), (x+9, y-2+wing)], 0, 2)


def _falling(d, t, night, heavy):
    for n, (left, right, top, foot) in enumerate(FALLS):
        span = foot-top
        for i in range((right-left)//(5 if heavy else 7)):
            x = left+4+(i*17+n*5) % max(1, right-left-7)
            p = (i*.382+t*34/span+n*.17) % 1
            y = top+span*p*p
            d.line((x, y, x, min(foot, y+6+9*p)), 90 if i % 2 else 160, 1)
        # One soft bank of mist hides where every curtain lands.
        for i in range(left-4, right+8, 10):
            r = 8+2*sin(t*2+i)
            d.ellipse((i-r, foot-r*.8, i+r, foot+r*.6), 224 if night else 255)


def _plume(d, t, x, y, strength):
    for i in range(24):
        p = (.19*t+i*.173) % 1
        a = x+round(p*(27+17*strength))
        b = y+round(p*9-5*sin(p*pi)+3*sin(i+p*5))
        d.line((a, b, a+3+i % 4, b+1), 255, 1+(p < .25))


def _calving(d, t, night):
    white = 206 if night else 255
    # Every 19 seconds a tower leans, drops and sends out a widening swell.
    age = (t+7) % 19
    if age < 3.2:
        q = age/3.2
        x, y = 224+round(9*q*q), 105+round(55*q*q)
        d.polygon([(x-7, y), (x-3, y-6), (x+4, y-3), (x+9, y+4), (x+7, min(152, y+42)), (x-6, min(152, y+42))], white, 0)
        d.line((x+2, y, x+1, min(151, y+34)), 88)
    if 2.1 < age < 7:
        q = (age-2.1)/4.9
        h = 29*sin(min(1, q*2.4)*pi)
        for i in range(29):
            u = (i-14)*(1+q)
            v = max(0, h*(1-abs(i-14)/17)*(.7+.3*sin(i*7)))
            d.line((229+u, 153, 229+u*1.2, 153-v), white if i % 4 else 0)
        for j in range(3):
            r = 17+q*105-j*13
            if r > 3:
                d.arc((229-r, 154-r*.13, 229+r, 157+r*.20), 0, 180, white if j % 2 == 0 else 0, 2)
    for i, (x, y, w) in enumerate(((-90, 184, 30), (20, 178, 24), (228, 194, 27), (300, 172, 20), (430, 176, 24))):
        x += round(4*sin(t*.23+i))
        y += round(1.3*sin(t*1.3+i*2))
        d.polygon([(x-w, y), (x-w*.7, y-w*.34), (x-w*.2, y-w*.46), (x+w*.08, y-w*.8), (x+w*.5, y-w*.5), (x+w, y)], white, 0)
        d.polygon([(x+w*.08, y-w*.8), (x+w*.5, y-w*.5), (x+w, y), (x+w*.2, y)], 78 if night else 150)
        d.line((x-w-3, y+2, x+w+3, y+2), 0)
        d.line((x-w, y+4, x+w-3, y+4), white)


def _whale(d, t, night):
    # Southern right whale: slow fluke-up dive, dripping edges, then a blow.
    phase = (t+4) % 17
    rim = 245 if night else 236
    x, base = 215, 176
    if phase < 11:
        rise = min(1, phase/1.8)*min(1, (11-phase)/2.2)
        y = base-round(78*rise)
        sway = round(4*sin(t*.7))
        if rise > .06:
            d.polygon([(x-15, base), (x-6+sway, y+17), (x+6+sway, y+17), (x+17, base)], 0)
            d.line([(x-11, base-1), (x-4+sway, y+18)], rim, 2)
            for s in (-1, 1):
                lobe = [(x+sway, y+18), (x+sway+s*16, y+10), (x+sway+s*35, y+1), (x+sway+s*51, y-6),
                        (x+sway+s*45, y-12), (x+sway+s*27, y-13), (x+sway+s*10, y-7), (x+sway, y-1)]
                d.polygon([(a, min(base, b)) for a, b in lobe], 0)
                d.line([(a, min(base, b)) for a, b in lobe[3:]], rim, 2)
                for j in range(5):
                    p = (t*.9+j*.21) % 1
                    a = x+sway+s*(12+j*8)
                    b = y+8-j*2+p*42
                    if b < base:
                        d.line((a, b, a, b+3), 255)
    else:
        q = (phase-11)/6
        d.polygon([(x-49, base), (x-32, base-9), (x-4, base-13), (x+27, base-10), (x+48, base)], 0)
        d.line([(x-32, base-9), (x-4, base-13), (x+27, base-10)], rim, 2)
        for a, b in ((31, 7), (37, 5), (26, 9)):
            d.ellipse((x+a-2, base-b-2, x+a+3, base-b+1), 255, 0)
        for s in (-1, 1):
            for i in range(23):
                p = i/22
                h = 39*sin(pi*min(1, q*1.5))
                a = x+19+s*(2+p*15)+2*sin(t*3+i)
                b = base-12-h*p*(1.45-.55*p)
                d.line((a, b, a+s*2, b+2), 255 if i % 3 else 0, 1+i % 2)
    for j in range(4):
        w = 29+j*10+3*sin(t*2+j)
        d.arc((x-w, base-4-j, x+w, base+5+j*2), 5, 175, 255 if j % 2 == 0 else 0, 2)


def _yacare(d, t, night):
    # Only the armoured back and eyes break the surface.
    x, y = 176+round(12*sin(t*.11)), 177
    d.line([(x-44, y+1), (x-31, y-2), (x-3, y-3), (x+5, y-5), (x+27, y-1)], 0, 4)
    for a in range(x-35, x+2, 5):
        d.polygon([(a-2, y-2), (a, y-6), (a+3, y-2)], 0)
    d.ellipse((x+3, y-9, x+8, y-4), 0)
    d.point((x+6, y-7), 255)
    d.line((x-32, y-1, x+20, y-1), 160 if night else 220)
    for j in range(3):
        d.line((x-46-j*8, y+3+j*2, x-14+j*11, y+3+j*2), 255 if j % 2 == 0 else 0)


def behind(d, key, t, night, kind, options):
    gust = kind in _WET
    if key == 'iguazu':
        _falling(d, t, night, kind == 'storm')
    elif key == 'lanin':
        _plume(d, t, 219, 23, 1+gust)
    elif key == 'aconcagua':
        _plume(d, t, 229, 21, 2+gust)
    elif key == 'laslenas':
        _plume(d, t, 220, 24, 1+gust)
    elif key == 'peritomoreno':
        _calving(d, t, night)
    elif key == 'ushuaia':
        if night:
            # Two pale fans rotate through the haze behind the lantern.
            for s in (0, pi):
                u = t*.64+s
                reach, width = 205*cos(u), 6+10*abs(sin(u))
                d.polygon([(211, 56), (211+reach, 56-width), (211+reach, 56+width)], 132)
        for i, x in enumerate((92, 122, 300, 330)):
            p = (t*.35+i*.31) % 1
            h = (7+9*gust)*sin(pi*p)**2
            d.line([(x-9, 187), (x, 187-h), (x+11, 187)], 255, 2)
    elif key == 'valdes':
        _whale(d, t, night)
    elif key == 'puertomadero':
        # Tower lights and piers break into a few long, slow reflections.
        for i, x in enumerate((-100, -30, 40, 330, 368, 409, 454, 505)):
            for j in range(4):
                a = x+round(3*sin(t*1.8+j*1.1+i))
                d.line((a-5, 159+j*9, a+6, 159+j*9), 255, 1+night)
    elif key == 'ibera':
        if getattr(options, 'wildlife', True) and kind not in _WET:
            _yacare(d, t, night)


def _bus(d, x, y, s, number, night):
    # Rounded porteño colectivo with filete stripes and a lit route plate.
    d.rounded_rectangle((x-31, y-23, x+31, y-3), 4, 0, 255)
    d.rectangle((x-29, y-19, x+28, y-11), 255 if night else 214)
    for a in range(x-20, x+28, 10):
        d.line((a, y-19, a, y-11), 0, 2)
    d.line((x-29, y-8, x+29, y-8), 255, 2)
    d.line((x-29, y-5, x+29, y-5), 128)
    front = x+s*28
    d.rectangle((min(front, front-s*10), y-23, max(front, front-s*10), y-20), 255, 0)
    d.line((front, y-19, front, y-11), 0, 2)
    if number:
        d.line((x-7, y-5, x+7, y-5), 255, 3)
    for a in (x-19, x+19):
        d.ellipse((a-5, y-7, a+5, y+3), 0, 255)
        d.point((a, y-2), 255)
    if night:
        for j in range(5):
            d.line((front+s*(4+j*5), y-5+j//2, front+s*(8+j*6), y-5+j//2), 210)


def _taxi(d, x, y, s, night):
    # Black body, pale (yellow) roof, illuminated free sign.
    d.polygon([(x-23, y-3), (x-22, y-10), (x-13, y-11), (x-7, y-19), (x+8, y-19), (x+15, y-11), (x+23, y-9), (x+24, y-3)], 0, 255)
    d.line((x-7, y-19, x+8, y-19), 255, 3)
    d.polygon([(x-10, y-12), (x-5, y-17), (x+1, y-17), (x+1, y-12)], 255 if night else 190)
    d.polygon([(x+4, y-12), (x+4, y-17), (x+8, y-17), (x+12, y-12)], 255 if night else 190)
    d.rectangle((x-3, y-23, x+4, y-21), 255, 0)
    for a in (x-13, x+14):
        d.ellipse((a-4, y-7, a+4, y+2), 0, 255)
    if night:
        d.line((x+s*25, y-7, x+s*47, y-5), 220, 2)


def _skier(d, x, y, s, lean):
    """Knees bent, two poles and one pair of long skis."""
    way = 1 if lean > 0 else -1
    d.line((x-13*s, y+3*s, x+14*s, y-1*s), 0, 2)
    d.line([(x+way*s, y), (x+4*way*s, y-6*s), (x-2*way*s, y-11*s)], 0, 4)
    d.line((x-2*way*s, y-10*s, x+3*way*s, y-18*s), 0, 6)
    d.ellipse((x+3*way*s-3*s, y-25*s, x+3*way*s+3*s, y-19*s), 0)
    d.line([(x+2*way*s, y-16*s), (x+9*way*s, y-11*s), (x+6*way*s, y+1)], 0, 2)
    d.line([(x+way*s, y-15*s), (x-8*way*s, y-9*s), (x-12*way*s, y-1)], 0, 2)


def _mule(d, x, y, s, step, pack):
    def at(*points):
        return [(x+a*s, y+b*s) for a, b in points]
    for i, a in enumerate((-9, -6, 6, 9)):
        d.line(at((a, -9), (a+2*sin(step+i*1.7), 0)), 0, 3)
    d.rounded_rectangle((x-12*s, y-18*s, x+11*s, y-8*s), 4*s, 0)
    d.polygon(at((5, -16), (12, -27), (17, -25), (12, -10)), 0)
    d.polygon(at((11, -28), (15, -28), (23, -22), (21, -18), (13, -21)), 0)
    for a in (11, 14):
        d.line(at((a, -26), (a-1, -33)), 0, 2)
    d.line(at((-11, -16), (-15, -7)), 0, 2)
    if pack:
        d.rounded_rectangle((x-9*s, y-25*s, x+4*s, y-13*s), 3, 255, 0, 2)
        d.line(at((-2.5, -24), (-2.5, -14)), 0, 2)
    else:
        d.polygon(at((-5, -16), (-4, -29), (3, -29), (4, -16)), 255, 0)
        d.line(at((0, -16), (3, -8)), 255, 2)
        d.ellipse((x-3*s, y-36*s, x+3*s, y-29*s), 0)
        d.line(at((-7, -34), (7, -34)), 0, 2)


def traffic(d, key, t, night):
    if key == 'obelisco':
        _bus(d, round((330+t*17) % 760)-180, 205, 1, 0, night)
        _taxi(d, 560-round((230+t*23) % 760), 201, -1, night)
    elif key == 'colon':
        _taxi(d, round((275+t*19) % 760)-180, 198, 1, night)
    elif key == 'puertomadero':
        _yacht(d, 176+round(24*sin(t*.12)), 180, 38, t, night)
    elif key == 'iguazu':
        # One inflatable, with its passengers, gives the falls their size.
        x, y = 232+round(16*sin(t*.23)), 203+round(2*sin(t*2))
        for a in range(-18, 17, 11):
            d.rounded_rectangle((x+a-4, y-15, x+a+4, y-4), 2, 0)
            d.ellipse((x+a-3, y-22, x+a+3, y-15), 0)
        d.polygon([(x-30, y-9), (x+26, y-9), (x+38, y-14), (x+31, y), (x-26, y)], 0, 255)
        for j in range(3):
            d.line((x-29-j*8, y+1+j*2, x+18, y+1+j*2), 255 if j % 2 == 0 else 0, 2)
    elif key == 'mendoza':
        # The harvest tractor keeps to the clear lane beside the winery.
        x, y = 122+round(26*sin(t*.09+.8)), 138
        d.rectangle((x-4, y-15, x+16, y-6), 0)
        d.rectangle((x-13, y-28, x+1, y-9), 0)
        d.rectangle((x-10, y-25, x-2, y-17), 255 if night else 230)
        d.line((x+11, y-15, x+11, y-23), 0, 2)
        for a, q in ((-9, 8), (13, 5)):
            d.ellipse((x+a-q, y-2*q, x+a+q, y), 0, 255)
            d.ellipse((x+a-2, y-q-2, x+a+2, y-q+2), 255)
    elif key == 'lanin':
        x, y = 189+round(45*sin(t*.12)), 171+round(sin(t*1.5))
        d.polygon([(x-23, y-6), (x+24, y-7), (x+16, y), (x-17, y)], 0, 255)
        d.line((x-3, y-6, x-1, y-16), 0, 5)
        d.ellipse((x-4, y-21, x+1, y-16), 0, 255)
        tip = x+31, y-28+round(5*sin(t*1.7))
        d.line((x, y-14, *tip), 0)
        d.line([tip, (x+42+round(6*sin(t*.8)), y+1)], 230)
    elif key == 'aconcagua':
        # An arriero leads one loaded mule across the valley floor.
        lead = 226+round(48*sin(t*.055))
        _mule(d, lead, 168, 1.2, t*3, False)
        _mule(d, lead-46, 168, 1.2, t*3+1, True)
    elif key == 'laslenas':
        for i in range(6):
            x = (i*127+t*9) % 762-180
            y = haul(x)
            d.line((x, y, x, y+15), 0, 2)
            d.line([(x-9, y+13), (x-9, y+24), (x+9, y+24)], 0, 3)
            for a in (x-4, x+4):
                d.line((a, y+14, a, y+22), 0, 5)
                d.ellipse((a-3, y+7, a+3, y+13), 0)
        for i in range(2):
            p = (t*.05+.45+i*.5) % 1
            y = 134+p*66
            u = p*13+i*2
            x, lean = 262-26*p+24*sin(u), cos(u)
            # The track behind each skier is the only line on the piste.
            path = []
            for j in range(9):
                q = max(0, p-j*.022)
                path.append((262-26*q+24*sin(q*13+i*2), 134+q*66+2))
            d.line(path, 110 if night else 130, 2)
            _skier(d, x, y, .8+.55*p, lean)
    elif key == 'cardones':
        # Pick-up approaches on the straight, dragging a widening dust tail.
        p = ((t*.045+.42) % 1)
        z = p*p
        y = 132+z*92
        x = 203.5-(y-128)*.24+4*z
        s = .16+1.12*z
        for i in range(6):
            q = (i*.37+t*.6) % 1
            a = x+(7+28*q)*s*sin(i*4)
            b = y-(4+31*q)*s
            r = (2+7*q)*s
            d.ellipse((a-r, b-r*.5, a+r, b+r*.5), 168 if night else (255 if i % 3 else 186))
        d.rectangle((x-17*s, y-17*s, x+17*s, y-3*s), 0, 255 if s > .4 else None)
        d.polygon([(x-13*s, y-16*s), (x-10*s, y-27*s), (x+10*s, y-27*s), (x+13*s, y-16*s)], 0, 255 if s > .4 else None)
        if s > .3:
            d.polygon([(x-10*s, y-17*s), (x-8*s, y-25*s), (x+8*s, y-25*s), (x+10*s, y-17*s)], 190 if not night else 60)
            d.line((x-8*s, y-9*s, x+8*s, y-9*s), 180, 2)
        for a in (-13, 13):
            d.rectangle((x+a*s-3*s, y-4*s, x+a*s+3*s, y), 0)
            d.ellipse((x+a*s-2*s, y-12*s, x+a*s+2*s, y-8*s), 255)
    elif key == 'peritomoreno':
        x, y = 142+round(30*sin(t*.09)), 176+round(sin(t*1.6))
        d.polygon([(x-31, y-8), (x+35, y-8), (x+27, y), (x-27, y)], 0, 255)
        d.rounded_rectangle((x-23, y-17, x+20, y-8), 3, 255, 0)
        d.rounded_rectangle((x-14, y-23, x+9, y-17), 2, 255, 0)
        for a in range(x-20, x+18, 6):
            d.rectangle((a, y-14, a+3, y-10), 0)
        d.line((x-7, y-31, x-7, y-23), 0, 2)
        d.line((x-28, y-4, x+28, y-4), 255)
    elif key == 'ushuaia':
        x, y = 48+round(18*sin(t*.12)), 164+round(2*sin(t*1.4))
        d.polygon([(x-28, y-9), (x+32, y-11), (x+23, y), (x-24, y)], 0, 255)
        d.rounded_rectangle((x-20, y-19, x+14, y-9), 3, 255, 0)
        d.rectangle((x-1, y-27, x+10, y-19), 255, 0)
        for a in range(x-17, x+11, 7):
            d.rectangle((a, y-16, a+4, y-12), 0)
        d.line((x-7, y-35, x-7, y-19), 0, 2)
        d.line((x-29, y+2, x+18, y+2), 255, 2)
    elif key == 'valdes':
        x, y = 99+round(17*sin(t*.13)), 143+round(sin(t*1.7))
        d.polygon([(x-22, y-6), (x+24, y-8), (x+17, y), (x-18, y)], 0, 255)
        for a in (-13, -5, 3, 11):
            d.line((x+a, y-7, x+a, y-12), 0, 4)
            d.ellipse((x+a-2, y-17, x+a+2, y-13), 0, 255)
        d.line((x-25, y+2, x+12, y+2), 255, 2)
    elif key == 'ischigualasto':
        # Two walkers in brimmed hats give the stone its scale.
        for i, a in enumerate((0, 22)):
            x, y = 116+a+round(16*sin(t*.07)), 180-i*2
            step = 2+round(3*sin(t*2.4+i*1.4))
            d.line((x, y-12, x-step, y), 0, 3)
            d.line((x, y-12, x+step, y), 0, 3)
            d.rounded_rectangle((x-4, y-25, x+4, y-10), 2, 0)
            d.rounded_rectangle((x-8, y-24, x-3, y-14), 2, 0)
            d.ellipse((x-3, y-32, x+3, y-25), 0)
            d.line((x-6, y-30, x+6, y-30), 0, 2)
    elif key == 'bariloche':
        _yacht(d, 214+round(46*sin(t*.12)), 184, 40, t, night)
    elif key == 'ibera':
        x, y = 126+round(14*sin(t*.1)), 163+round(sin(t*1.3))
        d.polygon([(x-34, y-8), (x-22, y-4), (x+23, y-4), (x+35, y-9), (x+23, y+2), (x-22, y+2)], 0, 255)
        d.line((x-12, y-4, x-11, y-21), 0, 7)
        d.ellipse((x-15, y-29, x-7, y-21), 0)
        d.line((x-19, y-26, x-3, y-26), 0, 2)
        a = round(5*sin(t*1.1))
        d.line((x-2+a, y-36, x-14-a, y+6), 0, 2)


def _flag(d, x, y, w, t, gust):
    # Celeste y blanca, with the Sun of May reduced to one ink dot.
    wave = [(x+i, y+round((1.4+.05*i)*sin(i*.33-t*(6 if gust else 3)))) for i in range(w)]
    h = max(2, w//5)
    for j, tone in ((0, 142), (h, 255), (2*h, 142)):
        d.polygon([(a, b+j) for a, b in wave]+[(a, b+j+h) for a, b in wave[::-1]], tone)
    d.line(wave, 0)
    d.line([(a, b+3*h) for a, b in wave], 0)
    a, b = wave[w//2]
    d.line((a, b+h+h//2, a+1, b+h+h//2), 0, max(1, h//2))


def _petals(d, t, gust, count, inks, top=88, depth=121):
    for i in range(count):
        p = (i*.31+t*(.22 if gust else .09)) % 1
        x = (i*157) % 690-145+round(38*p+8*sin(t+i+p*5))
        y = top+round(p*depth)
        d.line((x, y, x+2, y+round(2*sin(t*3+i))), inks[i % len(inks)], 2)


def _puddles(d, t, night, top, count=34):
    for i in range(count):
        x = (i*131) % 690-146
        y = top+i*19 % max(1, 236-top)
        p = (i*.17+t*1.7) % 1
        w = 2+7*p
        d.arc((x-w, y-1, x+w, y+2), 0, 300, 255 if p < .65 else 0)
        if p < .18:
            d.line((x, y, x+1, y-4), 255)


def _atmosphere(d, key, t, kind, night):
    if kind == 'fog':
        for i in range(44):
            x = (i*87+round(t*(2+i % 4))) % 760-200
            y = _MIST[key]+i % 15+round(2*sin(i+.3*t))
            d.line((x, y, x+36+i % 5*18, y), 112 if night else 200, 1+i % 2)
    elif kind == 'snow':
        for i in range(120):
            x = i*223 % 700-150+round(5*sin(2*t+i))
            y = 98+round((i*51+t*(7+i % 4*3)) % 104)
            d.line((x, y, x+1, y+1), 255, 1+i % 2)
    elif kind in _WET:
        _puddles(d, t, night, {'cardones': 181, 'mendoza': 151}.get(key, 191), 52 if kind == 'storm' else 34)


def front(d, key, t, night, kind, options):
    """Accents in front of the near plate, plus weather near the ground."""
    gust = kind in _WET
    wildlife = getattr(options, 'wildlife', True) and not night and not gust and kind not in ('fog', 'snow')
    if key == 'obelisco':
        d.line((285, 124, 285, 178), 0, 3)
        _flag(d, 287, 126, 32, t, gust)
    elif key == 'colon':
        d.line((214, 15, 214, 38), 0 if not night else 230, 2)
        _flag(d, 216, 16, 26, t, gust)
    elif key == 'mendoza':
        # A few leaves let go of the nearest trellis.
        _petals(d, t, gust, 18, (0, 120), 128, 82)
    elif key in ('cardones', 'ischigualasto', 'aconcagua'):
        for i in range(14):
            x = (i*127+t*(13+i % 6*4)*(1+gust)) % 700-150
            y = 188+i*23 % 34+2*sin(t+i)
            d.line((x, y, x+9+i % 10, y-1), 150 if i % 3 else 255, 2)
    elif key == 'ushuaia':
        r = 1+round(5*(.5+.5*cos(t*1.28))**3)
        d.ellipse((211-r, 56-r, 211+r, 56+r), 0 if not night else 255)
        if night:
            for u in (0, pi/2, pi/4, 3*pi/4):
                d.line((211-r*2*cos(u), 56-r*2*sin(u), 211+r*2*cos(u), 56+r*2*sin(u)), 255)
        for i in range(12):
            x = 84+i*22+round(4*sin(t+i))
            d.line((x, 191+i % 2*3, x+15, 191+i % 2*3), 255, 2)
    elif key == 'valdes':
        # One wash of foam follows the beach; two residents face the bay.
        wash = [(x, shoreline(x)-4+3*sin(t*.72+x*.02)) for x in range(194, 545, 10)]
        d.line(wash, 255, 3)
        d.line([(x-7, y-6) for x, y in wash], 0 if not night else 150)
        for i, (x, y, h) in enumerate(((322, 184, 37), (356, 179, 34))):
            a = x+round(4*sin(t*.31+i)) if wildlife else x
            penguin(d, a, y, h, round(2*sin(t*2+i)) if wildlife else 0, night, i == 0)
    elif key == 'ibera':
        for i, x in enumerate((-118, -56, 2, 38, 376, 500)):
            a = x+round((3+5*gust)*sin(t*1.2+x*.05))
            d.line([(x, 240), (x, 211), (a, 184-i % 3*6)], 0, 3)
            d.line((a, 172-i % 3*6, a, 186-i % 3*6), 0, 6)
        if night and kind in ('moon', 'partly', 'unknown'):
            for i in range(12):
                if sin(t*1.9+i*2.7) > .15:
                    x = (i*97) % 670-135+round(9*sin(t*.31+i))
                    y = 138+i*17 % 70
                    d.line((x, y, x+1, y), 255, 2)
    _atmosphere(d, key, t, kind, night)


# Seasonal accents belong with place_weather. Months are the *southern* ones.
def season(im, key, when, t, night, kind, weather, options, tilt, bank, dust, spray, dawn):
    """Zonda dust, spring jacaranda, valley mist and shore spray, from its cues."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    near = round(.39*tilt)
    wind = max(-50, min(50, getattr(weather, 'wind', None) or 0))
    speed = min(80, max(abs(wind), getattr(weather, 'speed', None) or 0))
    wet = kind in _WET
    seasons = getattr(options, 'seasons', True)
    if key in ('mendoza', 'cardones', 'ischigualasto', 'aconcagua') and not wet and kind != 'snow':
        if speed >= 22:
            dust(im, t, {'mendoza': 137, 'cardones': 141, 'ischigualasto': 171, 'aconcagua': 176}[key], night, speed, wind)
    elif key in ('obelisco', 'colon') and seasons and when.month in (10, 11) and not wet:
        # Buenos Aires turns violet: blossom gathers on crowns and pavement.
        crowns = ((36, 133), (112, 146), (318, 146), (378, 135)) if key == 'obelisco' else ((20, 124), (412, 123))
        for n, (x, y) in enumerate(crowns):
            for i in range(14):
                a = x+near+round((i*7 % 37-18)+1.5*sin(t+i+n))
                b = y+i*5 % 23-8
                d.ellipse((a-2, b-2, a+2, b+1), 176 if night else 220, 0)
    elif key in ('ibera', 'puertomadero', 'lanin', 'bariloche') and getattr(options, 'deep_fog', True):
        if kind == 'fog' or dawn(when, weather) and not wet and speed < 18:
            bank(im, t, {'ibera': 128, 'puertomadero': 153}.get(key, 141), 24, 132 if night else 230,
                 184 if kind == 'fog' else 132, wind or 5)
    elif key in ('ushuaia', 'valdes') and getattr(options, 'water_motion', True) and (speed >= 22 or kind == 'storm'):
        for x, y in (((112, 187), (146, 188), (289, 188), (325, 188)) if key == 'ushuaia' else ((255, 204), (296, 187), (400, 166))):
            spray(d, t, x+near, y, 13+speed*.32, wind*.5)
