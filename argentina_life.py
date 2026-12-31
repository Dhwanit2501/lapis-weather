"""Wind, water, animals and transport for the Argentine postcards.

Everything here is a function of elapsed seconds in the plates' own world
coordinates. The same call therefore continues through the tilt overscan.
"""
from math import cos, exp, pi, sin

from global_art import _yacht


# (left, right, lip, foot): curtains shared by the ink and by falling water.
FALLS = ((-144, -103, 80, 132), (-84, -51, 86, 139), (-29, 12, 82, 134), (33, 58, 88, 140), (76, 107, 78, 133),
         (126, 152, 73, 145), (160, 235, 69, 151), (244, 266, 74, 144), (288, 311, 84, 135), (327, 349, 88, 142),
         (365, 397, 83, 137), (421, 450, 87, 142), (474, 519, 82, 136))
LOWER = ((-129, -88, 148, 182), (-44, -12, 151, 185), (30, 65, 150, 187), (99, 121, 153, 186),
         (282, 311, 151, 187), (338, 367, 153, 185), (405, 449, 151, 186), (492, 531, 153, 183))
# Vehicles that cross in front of the near plate and travel out of frame.
CROSSING = ('obelisco', 'colon', 'laslenas', 'cardones', 'purmamarca')
# Raptors soar in front of the ridges instead of behind them.
CONDORS = ('aconcagua', 'lanin', 'laslenas', 'cardones', 'purmamarca')
_WET = ('rain', 'storm')
_MIST = {'obelisco': 141, 'colon': 150, 'puertomadero': 139, 'iguazu': 125, 'mendoza': 120, 'lanin': 126,
         'aconcagua': 141, 'laslenas': 132, 'cardones': 118, 'peritomoreno': 141, 'ushuaia': 124, 'valdes': 101,
         'purmamarca': 134, 'bariloche': 134, 'ibera': 113}

SITES = frozenset(_MIST)


def haul(x):
    """Haul rope of the Las Leñas lift, rising to the east."""
    return round(134-.285*x+.00012*(x-200)**2)


def penguin(d, x, y, h, lean, night, left=False):
    s = -1 if left else 1
    w = h*.24
    d.polygon([(x-w, y-h*.12), (x-w*.9+lean, y-h*.62), (x-w*.45+lean, y-h*.94), (x+w*.5+lean, y-h*.94),
               (x+w*.9+lean, y-h*.6), (x+w, y-h*.12), (x+w*.5, y), (x-w*.6, y)], 0)
    d.polygon([(x-w*.4+s, y-h*.1), (x-w*.4+lean+s, y-h*.55), (x+w*.4+lean+s, y-h*.55), (x+w*.5+s, y-h*.1)],
              205 if night else 255)
    d.line((x-w*.5+lean, y-h*.60, x+w*.6+lean, y-h*.60), 0, 2)
    d.line((x+lean+s*w*.5, y-h*.84, x+lean+s*w*1.5, y-h*.80), 0, 2)
    d.line((x+lean-s*w*.3, y-h*.86, x+lean+s*w*.2, y-h*.88), 255)


def birds(d, key, t):
    """Condors tilt on broad fingered wings; other skies carry small flocks."""
    if key in CONDORS:
        for i in range(2):
            x = 188+i*51+round((62-i*22)*cos(t*.17+i*2.4))
            y = 57+i*11+round(8*sin(t*.23+i))-(12 if key == 'cardones' else 0)
            w, bank = 13-i*3, 3*sin(t*.41+i)
            d.line([(x-w, y+bank), (x-w*.45, y-2), (x, y), (x+w*.45, y-2), (x+w, y-bank)], 0, 3)
            for s in (-1, 1):
                for j in range(3):
                    d.line((x+s*(w-2), y-s*bank, x+s*(w+2), y-s*bank-3+j*2), 0)
            # White ruff and the pale panel along the upper wing.
            d.line((x-w*.45, y-3, x+w*.45, y-3), 255)
            d.line((x-1, y+2, x+1, y+3), 0, 2)
        return
    height = {'peritomoreno': 61, 'ushuaia': 58, 'valdes': 73, 'ibera': 64, 'iguazu': 50}.get(key, 53)
    for i in range(6 if key in ('ibera', 'colon', 'iguazu') else 4):
        x = round((t*8+155+13*i) % 520)-60
        y = round(height-abs(i-2)*4+4*sin(t*.56+i))
        wing = round(4*sin(t*3.8+i))
        d.line([(x-6, y+wing), (x-3, y-1), (x, y+1), (x+3, y-1), (x+6, y+wing)], 0)


def _falling(d, t, night, heavy):
    for n, (left, right, top, foot) in enumerate(FALLS+LOWER):
        speed = 34 if n < len(FALLS) else 41
        span = foot-top
        for i in range((right-left)//4+4*heavy):
            x = left+2+(i*17+n*5) % max(1, right-left-3)
            p = (i*.382+t*speed/span+n*.17) % 1
            y = top+span*p*p
            d.line((x, y, x+round(sin(i+n)), min(foot, y+3+8*p)), (0, 255, 120, 255)[i % 4], 1+(i % 5 == 0))
        for i in range(5):
            x = left+(right-left)*(i+.5)/5+2*sin(t*2+i)
            r = 4+2*sin(t*2.6+i*2+n)
            d.ellipse((x-r, foot-r*.7, x+r, foot+r*.6), 224 if night else 255)
    # The Devil's Throat breathes a tall, drifting column of spray.
    for i in range(54):
        p = (i*.618+t*.16) % 1
        x = 198+round((i % 13-6)*(4+7*p)+9*sin(t*.5+i))
        y = 150-round(74*p)
        d.line((x, y, x+3+i % 7, y-1), (255 if i % 3 else 214) if not night else 168, 1+(p < .45))


def _rainbow(d, t):
    for j, tone in enumerate((255, 82, 235, 130, 255)):
        r = 82-j*3
        for i in range(29):
            u = pi*(1.10+i*.0225)
            if sin(i*2.1+t*.7) > -.72:
                d.line((246+r*cos(u), 176+r*sin(u), 246+r*cos(u+.045), 176+r*sin(u+.045)), tone, 2)


def _plume(d, t, x, y, strength):
    for i in range(38):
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
    for i, (x, y, w) in enumerate(((-104, 169, 17), (-49, 187, 26), (12, 167, 13), (61, 176, 22), (118, 163, 11),
                                  (156, 185, 18), (244, 171, 14), (287, 181, 24), (339, 166, 12), (446, 163, 15), (508, 165, 12))):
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
    x, y = 178+round(26*sin(t*.11)), 184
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
        if not night and kind in ('sun', 'partly'):
            _rainbow(d, t)
    elif key == 'lanin':
        _plume(d, t, 219, 23, 1+gust)
    elif key == 'aconcagua':
        _plume(d, t, 229, 21, 2+gust)
    elif key == 'laslenas':
        _plume(d, t, 212, 25, 1+gust)
        for i in range(46):
            x = (i*131+t*(25+i % 5*6)*(1+gust)) % 710-160
            y = 121+i*37 % 58-max(0, x-150)*.13
            d.line((x, y, x+5+i % 9, y-1), 0 if i % 5 == 0 and not night else 255)
    elif key == 'peritomoreno':
        _calving(d, t, night)
    elif key == 'ushuaia':
        if night:
            # Two pale fans rotate through the haze behind the lantern.
            for s in (0, pi):
                u = t*.64+s
                reach = 205*cos(u)
                width = 6+10*abs(sin(u))
                for j in range(9):
                    v = (j-4)*width/4
                    d.line((211+(j % 3)*cos(u), 60, 211+reach, 60+v+reach*.02), 164 if j % 2 else 104)
        for i in range(26):
            x = 82+i*10
            p = (t*.43+i*.31) % 1
            h = (9+8*gust)*sin(pi*p)**2
            d.line([(x-7, 187), (x, 187-h), (x+4, 182-h*.6), (x+11, 187)], 255, 2)
    elif key == 'valdes':
        _whale(d, t, night)
    elif key == 'puertomadero':
        for i, x in enumerate((-119, -69, -21, 33, 81, 129, 311, 337, 360, 387, 414, 442, 473, 501, 531)):
            for j in range(9):
                a = x+round((2+j*.5)*sin(t*2.3+j*.8+i))
                d.line((a-2-j//3, 156+j*5, a+3+j//2, 156+j*5), (255 if j % 3 else 118) if night else (255 if j % 2 else 0))
    elif key == 'ibera':
        if getattr(options, 'wildlife', True) and kind not in _WET:
            _yacare(d, t, night)
        for i, (x, y) in enumerate(((136, 151), (214, 143), (67, 166), (276, 157))):
            p = (t*.31+i*.27) % 1
            w = 3+p*20
            d.arc((x-w, y-w*.18, x+w, y+w*.22), 0, 360, 255 if p < .6 else 0)
    elif key == 'bariloche':
        for i in range(12):
            p = (i/12+t*.13) % 1
            for x in (196, 231):
                a = x+round(p*20+3*sin(p*7+t))
                d.line((a, 61-round(20*p), a+2+round(p*4), 60-round(20*p)), 255 if not night else 150, 1+(p > .3))
    elif key == 'mendoza':
        for i in range(34):
            x = (i*149+t*(6+i % 4)*(1+2*gust)) % 700-150
            y = 135+i*29 % 75
            d.line((x, y, x+3+i % 6, y-1), 255 if i % 3 else 0)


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
    d.line([(x, y-10*s), (x+lean, y-5*s), (x-lean*.5, y)], 0, 3)
    d.ellipse((x-2, y-14*s, x+2, y-10*s), 0)
    d.line((x-6*s, y+1, x+6*s, y-lean*.3), 0, 2)
    d.line((x+lean*.4, y-7*s, x+lean*2, y-2*s), 0)


def _mule(d, x, y, step, pack):
    d.polygon([(x-10, y-6), (x-9, y-12), (x+6, y-12), (x+11, y-19), (x+16, y-17), (x+15, y-13), (x+10, y-6)], 0)
    d.line((x+11, y-19, x+11, y-22), 0, 2)
    for i, a in enumerate((-8, -5, 5, 8)):
        d.line((x+a, y-7, x+a+round(2*sin(step+i*1.7)), y), 0, 2)
    if pack:
        d.rounded_rectangle((x-7, y-17, x+4, y-10), 2, 255, 0)
        d.line((x-2, y-17, x-2, y-10), 0)
    else:
        d.polygon([(x-4, y-12), (x-3, y-22), (x+3, y-22), (x+4, y-12)], 255, 0)
        d.ellipse((x-2, y-27, x+3, y-22), 0)
        d.line((x-5, y-26, x+6, y-26), 0, 2)
    d.line((x-6, y-11, x+5, y-11), 220)


def _llama(d, x, y, t, i, light):
    d.polygon([(x-13, y-9), (x-14, y-18), (x-9, y-21), (x+6, y-21), (x+9, y-34), (x+12, y-38), (x+18, y-34),
               (x+14, y-31), (x+14, y-17), (x+9, y-9)], light, 0)
    d.line((x+11, y-37, x+11, y-42), 0, 2)
    for j, a in enumerate((-10, -6, 5, 9)):
        d.line((x+a, y-10, x+a+round(3*sin(t*3+j*1.6+i)), y), 0, 3)
    for a, b in ((-8, -17), (-2, -14), (4, -18)):
        d.arc((x+a-3, y+b-2, x+a+3, y+b+3), 180, 350, 0)
    d.line((x+7, y-26, x+14, y-26), 0, 2)
    d.point((x+14, y-35), 0)


def traffic(d, key, t, night):
    if key == 'obelisco':
        for i, off in enumerate((160, 430, 705)):
            _bus(d, round((off+t*17) % 820)-210, 200, 1, i, night)
        for i, off in enumerate((95, 520)):
            _taxi(d, 610-round((off+t*23) % 820), 189, -1, night)
    elif key == 'colon':
        for i, off in enumerate((215, 505, 760)):
            _taxi(d, round((off+t*19) % 860)-230, 190, 1, night)
        _bus(d, 620-round((t*14+330) % 850), 184, -1, 1, night)
    elif key == 'puertomadero':
        x, y = 146+round(33*sin(t*.14)), 194+round(sin(t*1.5))
        # Rowing eight along the dock, blades entering together.
        d.polygon([(x-42, y-3), (x-29, y-5), (x+29, y-5), (x+43, y-3), (x+27, y), (x-28, y)], 0, 255)
        for a in range(-23, 27, 12):
            u = x+a+round(3*sin(t*2.2))
            d.line((x+a, y-5, u, y-11), 0, 4)
            d.ellipse((u-2, y-16, u+2, y-12), 0)
            d.line((u, y-9, x+a-10*cos(t*2.2), y+5), 0, 2)
            d.line((x+a-10*cos(t*2.2)-3, y+5, x+a-10*cos(t*2.2)+3, y+5), 255)
    elif key == 'iguazu':
        # Inflatable boat holding station below the lower cataracts.
        x, y = 204+round(19*sin(t*.23)), 207+round(2*sin(t*2))
        d.rounded_rectangle((x-25, y-7, x+24, y), 3, 0, 255)
        for a in range(-18, 17, 7):
            d.ellipse((x+a-2, y-14, x+a+2, y-9), 0, 255)
            d.line((x+a, y-9, x+a, y-5), 255, 3)
        for j in range(3):
            d.line((x-29-j*8, y+1+j*2, x+18, y+1+j*2), 255 if j % 2 == 0 else 0, 2)
    elif key == 'mendoza':
        x, y = 154+round(58*sin(t*.07+.8)), 138
        d.rectangle((x-11, y-10, x+4, y-3), 0, 255)
        d.rectangle((x-9, y-18, x-1, y-9), 0, 255)
        d.rectangle((x-7, y-16, x-3, y-12), 255 if night else 188)
        d.ellipse((x-13, y-9, x-3, y+1), 0, 255)
        d.ellipse((x+1, y-5, x+7, y+1), 0, 255)
        p = (t*1.4) % 1
        d.line((x+3, y-11-p*6, x+5+p*4, y-11-p*6), 150, 2)
    elif key == 'lanin':
        x, y = 189+round(45*sin(t*.12)), 171+round(sin(t*1.5))
        d.polygon([(x-23, y-6), (x+24, y-7), (x+16, y), (x-17, y)], 0, 255)
        d.line((x-3, y-6, x-1, y-16), 0, 5)
        d.ellipse((x-4, y-21, x+1, y-16), 0, 255)
        tip = x+31, y-28+round(5*sin(t*1.7))
        d.line((x, y-14, *tip), 0)
        d.line([tip, (x+42+round(6*sin(t*.8)), y+1)], 230)
    elif key == 'aconcagua':
        lead = 219+round(74*sin(t*.055))
        for i in range(4):
            _mule(d, lead-i*27, 158+i % 2, t*3+i, i > 0)
    elif key == 'laslenas':
        for i in range(10):
            x = (i*77+t*9) % 760-180
            y = haul(x)+(4 if i % 2 else -3)
            d.line((x, y, x, y+11), 0, 2)
            d.line([(x-6, y+10), (x-6, y+17), (x+6, y+17)], 0, 2)
            for a in (x-3, x+3):
                d.line((a, y+9, a, y+15), 0, 4)
                d.ellipse((a-2, y+5, a+2, y+9), 0, 220)
            d.line((x-7, y+21, x+8, y+20), 0)
        for i in range(5):
            p = (t*.055+i*.21) % 1
            y = 118+p*84
            x = 262-p*92+(10+17*p)*sin(p*25+i)+i*9
            lean = 4*cos(p*25+i)
            _skier(d, x, y, .6+.55*p, lean)
            for j in range(4):
                d.line((x-lean*(1+j), y+2-j, x-lean*(3+j), y-1-j*2), 170 if not night else 90)
    elif key == 'cardones':
        # Pick-up approaches on the straight, dragging a widening dust tail.
        p = ((t*.045+.42) % 1)
        z = p*p
        y = 132+z*92
        x = 203.5-(y-128)*.24+4*z
        s = .16+1.12*z
        for i in range(27):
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
        x, y = 139+round(37*sin(t*.09)), 177+round(sin(t*1.6))
        d.polygon([(x-31, y-8), (x+35, y-8), (x+27, y), (x-27, y)], 0, 255)
        d.rounded_rectangle((x-23, y-17, x+20, y-8), 3, 255, 0)
        d.rounded_rectangle((x-14, y-23, x+9, y-17), 2, 255, 0)
        for a in range(x-20, x+18, 6):
            d.rectangle((a, y-14, a+3, y-10), 0)
        d.line((x-7, y-31, x-7, y-23), 0, 2)
        d.line((x-28, y-4, x+28, y-4), 255)
    elif key == 'ushuaia':
        x, y = 62+round(25*sin(t*.12)), 167+round(2*sin(t*1.4))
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
    elif key == 'purmamarca':
        for i in range(3):
            _llama(d, round((t*6+246+i*41) % 760)-180, 205-i % 2*3, t, i, (226, 255, 170)[i] if not night else 170)
        x = round((t*6+356) % 760)-180
        step = round(3*sin(t*3))
        for s in (-1, 1):
            d.line((x, 194, x+s*step, 206), 0, 3)
        d.polygon([(x-5, 178), (x+5, 178), (x+11, 195), (x-11, 195)], 0, 255)
        for y in (184, 189):
            d.line((x-8, y, x+8, y), 255)
        d.ellipse((x-3, 170, x+3, 178), 0)
        d.line((x-8, 172, x+8, 172), 0, 2)
        d.polygon([(x-4, 171), (x, 166), (x+4, 171)], 0)
    elif key == 'bariloche':
        _yacht(d, 129+round(36*sin(t*.14)), 173, 41, t, night)
        _yacht(d, 281+round(23*sin(t*.11+1)), 160, 24, t, night)
    elif key == 'ibera':
        x, y = 158+round(23*sin(t*.1)), 148+round(sin(t*1.3))
        d.polygon([(x-31, y-6), (x-21, y-3), (x+23, y-3), (x+33, y-7), (x+22, y+1), (x-22, y+1)], 0, 255)
        d.line((x-17, y-3, x-16, y-19), 0, 5)
        d.ellipse((x-19, y-25, x-13, y-19), 0)
        d.line((x-23, y-22, x-9, y-22), 0, 2)
        a = round(5*sin(t*1.1))
        d.line((x-9+a, y-34, x-18-a, y+6), 0, 2)
        for u in (3, 14):
            d.line((x+u, y-3, x+u, y-10), 0, 5)
            d.ellipse((x+u-2, y-15, x+u+2, y-11), 0)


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
        d.line((301, 129, 301, 181), 0, 3)
        d.line((300, 130, 300, 180), 220)
        _flag(d, 302, 131, 27, t, gust)
        _petals(d, t, gust, 40, (0, 210, 255) if not night else (150, 220), 112, 96)
    elif key == 'colon':
        for x in (181, 214, 247):
            d.line((x, 18 if x == 214 else 24, x, 40), 0 if not night else 230, 2)
            _flag(d, x+1, 19 if x == 214 else 25, 18, t+x, gust)
        _petals(d, t, gust, 36, (0, 220, 255) if not night else (140, 220), 121, 93)
        if wildlife:
            for i in range(9):
                x = 185+i*17 % 97
                y = 208+i % 3*5
                bob = round(2*sin(t*4+i*2))
                d.ellipse((x-4, y-4, x+4, y), 0, 230)
                d.ellipse((x+2+bob, y-7, x+5+bob, y-3), 0)
    elif key == 'puertomadero':
        d.line((-112, 157, -112, 208), 0, 3)
        _flag(d, -110, 159, 24, t, gust)
        d.line((388, 157, 388, 214), 0, 3)
        _flag(d, 389, 159, 24, t, gust)
    elif key == 'mendoza':
        for i in range(9):
            # Loose tendrils on the close trellis sway in the valley breeze.
            x = 337+i*24
            a = x-7+round((2+4*gust)*sin(t*1.7+i))
            d.line([(x, 171), (a, 179), (a+3, 186)], 0, 2)
        _petals(d, t, gust, 22, (0, 120, 235), 128, 82)
    elif key in ('cardones', 'purmamarca'):
        for i in range(42):
            x = (i*127+t*(13+i % 6*4)*(1+gust)) % 700-150
            y = (178 if key == 'cardones' else 177)+i*23 % 40+2*sin(t+i)
            d.line((x, y, x+5+i % 10, y-1), 255 if i % 3 else 110)
        if key == 'purmamarca':
            # Carnival bunting tied from the bell tower to both old trees.
            for a, b, c, e in ((-51, 121, 171, 108), (196, 108, 351, 119)):
                last = None
                for i in range((c-a)//11+1):
                    p = i*11/(c-a)
                    x, y = a+i*11, b+(e-b)*p+19*4*p*(1-p)*.8
                    if last:
                        d.line((*last, x, y), 0)
                    last = x, y
                    flap = round((2+2*gust)*sin(t*3+i))
                    d.polygon([(x-3, y), (x+4, y), (x+flap, y+9)], (0, 255, 128)[i % 3], 0)
        elif wildlife:
            for i, x in enumerate((280, 318, 432)):
                # Guanacos lift their heads between mouthfuls of scrub.
                y = 164+i*4
                up = sin(t*.4+i*2) > -.1
                d.polygon([(x-10, y-6), (x-9, y-12), (x+7, y-12), (x+8, y-6)], 0)
                for a in (-8, -5, 5, 7):
                    d.line((x+a, y-7, x+a, y), 0)
                d.line([(x+6, y-11), (x+10, y-22 if up else y-5), (x+14, y-21 if up else y-3)], 0, 3)
                d.line((x-8, y-7, x+5, y-7), 235)
    elif key == 'ushuaia':
        lamp = .5+.5*cos(t*1.28)
        r = 2+round(5*lamp**3)
        d.ellipse((211-3, 57, 211+3, 64), 255, 0)
        if night:
            for u in (0, pi/2, pi/4, 3*pi/4):
                d.line((211-r*2*cos(u), 60-r*2*sin(u), 211+r*2*cos(u), 60+r*2*sin(u)), 255)
        for i in range(31):
            x = 90+i*8+round(3*sin(t+i))
            d.line((x, 190+i % 3*2+round(sin(t*2+i)), x+7, 190+i % 3*2), 255, 2)
    elif key == 'valdes':
        for i in range(74):
            x = -146+i*9.5+3*sin(t*.8+i)
            shore = 207+4*sin(x*.02) if x < 240 else 207-(x-240)*.128
            y = shore-7+4*sin(t*.72+x*.018)
            d.line((x, y, x+9, y+sin(i)), 255, 2)
        for i, x in enumerate((325, 352, 421)):
            a = x+round(9*sin(t*.31+i)) if wildlife else x
            penguin(d, a, 213-(x-325)*.13, 23, round(2*sin(t*3+i)) if wildlife else 0, night, cos(t*.31+i) < 0)
    elif key == 'ibera':
        for i in range(15):
            x = (-132+i*17) if i < 13 else 350+(i-13)*31
            a = x+round((3+5*gust)*sin(t*1.2+x*.05))
            d.line([(x, 240), (x, 211), (a, 190-i % 4*5)], 0, 2)
            d.line((a, 183-i % 4*5, a, 191-i % 4*5), 0, 4)
        if wildlife:
            for i in range(3):
                x = 118+i*61+19*sin(t*.7+i*3)
                y = 165+i*11+9*sin(t*1.1+i)
                w = 3+2*sin(t*17+i)
                d.line((x-5, y, x+5, y+1), 0, 2)
                d.line((x+1, y, x-w, y-5), 0)
                d.line((x+1, y, x+3+w, y-5), 0)
        elif night and kind in ('moon', 'partly', 'unknown'):
            for i in range(25):
                if sin(t*1.9+i*2.7) > .15:
                    x = (i*97) % 670-135+round(9*sin(t*.31+i))
                    y = 138+i*17 % 70
                    d.line((x, y, x+1, y), 255, 2)
    elif key in ('lanin', 'bariloche', 'peritomoreno'):
        _petals(d, t, gust, 20, (0, 110, 230), 105, 110)
    elif key == 'aconcagua':
        for i in range(32):
            x = (i*139+t*(15+i % 5*4)*(1+gust)) % 700-150
            y = 196+i*17 % 31
            d.line((x, y, x+4+i % 7, y-1), 255 if i % 3 else 90)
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
    if key in ('mendoza', 'cardones', 'purmamarca', 'aconcagua') and not wet and kind != 'snow':
        if speed >= 22:
            dust(im, t, {'mendoza': 137, 'cardones': 141, 'purmamarca': 171, 'aconcagua': 176}[key], night, speed, wind)
    elif key in ('obelisco', 'colon') and seasons and when.month in (10, 11) and not wet:
        # Buenos Aires turns violet: blossom gathers on crowns and pavement.
        crowns = ((18, 128), (66, 134), (105, 142), (326, 141), (365, 131)) if key == 'obelisco' else ((13, 129), (418, 124))
        for n, (x, y) in enumerate(crowns):
            for i in range(17):
                a = x+near+round((i*7 % 37-18)+1.5*sin(t+i+n))
                b = y+i*5 % 23-8
                d.ellipse((a-2, b-2, a+2, b+1), 176 if night else 220, 0)
    elif key in ('ibera', 'puertomadero', 'lanin', 'bariloche') and getattr(options, 'deep_fog', True):
        if kind == 'fog' or dawn(when, weather) and not wet and speed < 18:
            bank(im, t, {'ibera': 128, 'puertomadero': 153}.get(key, 141), 24, 132 if night else 230,
                 184 if kind == 'fog' else 132, wind or 5)
    elif key in ('ushuaia', 'valdes') and getattr(options, 'water_motion', True) and (speed >= 22 or kind == 'storm'):
        for x, y in (((112, 187), (146, 188), (289, 188), (325, 188)) if key == 'ushuaia' else ((285, 198), (339, 190), (378, 185))):
            spray(d, t, x+near, y, 13+speed*.32, wind*.5)
