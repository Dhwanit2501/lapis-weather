"""Secondary rain, in the native coordinates of the California engravings.

These are local contacts, not extra arrivals on the shared LED strip. The
foreground pass owns the bottom of the screen (large drops land at y=206).
All motion is a function of scene time, including on skipped/replayed frames.
"""
from functools import lru_cache
from math import sqrt

from PIL import Image, ImageDraw

from bridge_art import quad
from rainfall import rate_for


# Upward-facing edges (x0, y0, x1, y1). Keep off signs, faces and windows.
# The deck lines are the top rails, not the bottoms of the trusses.
_EDGES = {
    0: ((89,134,231,125), (267,123,388,115)),
    2: ((177,48,227,48), (188,63,216,63), (189,100,215,100), (186,120,218,120)),
    3: ((202,49,221,42), (221,42,251,50), (249,63,267,60)),
    4: ((191,97,228,75), (251,74,278,88), (123,110,159,110), (160,76,171,76)),
    5: ((127,175,185,147), (185,147,203,139)),  # split rail above Redwood Creek
    6: ((67,137,134,129), (153,128,214,121), (250,117,396,101)),
    7: ((3,99,27,73), (27,73,52,99), (56,81,96,81), (100,82,119,61),
        (311,98,333,74), (333,74,356,98), (361,77,398,77)),
    # Fixed cornices and telephone crossarms; the coach can be parked or moving.
    8: ((1,85,28,85), (29,96,49,96), (56,91,72,91), (365,80,398,80)),
    9: ((1,135,56,144), (65,94,76,88), (85,90,95,97), (313,160,398,146)),
    10: ((152,130,159,128), (159,128,166,129)),  # Fannette Island tea house
    11: ((59,58,83,53), (91,55,119,60), (262,77,268,68), (281,62,291,68)),
    12: ((86,82,112,82), (125,82,274,82), (288,82,319,82)),
    13: ((169,66,259,66), (164,76,264,76), (202,38,226,38)),
    14: ((107,80,205,72), (205,72,240,77), (47,119,95,119), (244,123,291,123)),
    15: ((174,51,252,51), (122,85,162,85), (264,85,304,85)),
    16: ((273,113,289,97), (299,107,318,91), (322,96,349,80), (349,80,377,96)),
    17: ((138,72,185,55), (185,55,221,47), (224,47,267,58)),
    18: ((85,101,103,101), (102,89,117,77), (117,77,135,89), (134,101,168,101)),
    19: ((7,133,176,133), (276,133,398,133), (310,102,342,102)),
}

# Fixed release points on the *underside*, with the next surface below each.
# These supplement, rather than repeat, terrain's lingering post-rain drips.
_DRAINS = {
    0: ((113,143,164), (163,141,172), (207,139,168), (278,137,174), (306,136,163)),
    2: ((180,51,84), (225,51,91), (189,103,121), (215,103,121)),
    3: ((211,55,76), (245,57,75), (259,70,79)),
    4: ((160,78,98), (205,78,89), (191,99,127), (283,102,111), (118,120,143)),
    5: ((133,68,100), (143,96,127), (173,58,115), (187,55,123), (195,31,112),
        (255,62,121), (261,49,120), (268,62,103), (290,80,124), (181,152,165)),
    6: ((103,142,168), (179,136,173), (203,134,165), (264,130,175), (321,125,168)),
    7: ((52,99,133), (95,93,119), (311,98,130), (356,98,141), (361,89,119)),
    8: ((28,88,128), (51,99,127), (57,96,130), (71,96,132)),
    9: ((33,141,152), (87,124,151), (109,157,168), (326,162,173), (361,156,167)),
    10: ((68,108,127), (90,117,137), (300,113,124), (319,130,163), (350,104,139)),
    11: ((23,125,145), (57,138,159), (330,134,156), (365,128,150)),
    12: ((137,93,109), (161,93,101), (194,101,151), (223,104,150), (262,119,159)),
    13: ((163,78,98), (265,78,98), (184,92,135), (243,92,135)),
    14: ((105,83,113), (239,80,99), (261,56,99), (294,127,146)),
    15: ((150,69,86), (276,69,86), (109,101,143), (316,101,143)),
    16: ((272,116,131), (302,116,130), (322,116,130), (379,116,130)),
    17: ((161,76,128), (177,88,119), (241,88,118), (278,90,130)),
    18: ((76,113,133), (102,91,101), (135,91,101), (177,113,135)),
    19: ((51,156,173), (123,156,181), (192,156,170), (285,156,181), (351,156,174)),
}

# Trace chipped faces (and the seams of the rotunda) rather than drawing
# vertical streaks through the relief. Each path descends from lip to foot.
_RUNS = {
    3: (((150,116),(142,124),(136,129),(133,137),(122,145)),
        ((194,111),(192,120),(187,130),(184,149)),
        ((246,99),(238,104),(237,112),(226,127),(220,134),(205,145)),
        ((288,124),(282,135),(271,143),(266,159),(258,167))),
    4: (((132,159),(128,167),(121,174),(120,179)),
        ((171,149),(160,154),(149,163),(145,178)),
        ((259,148),(249,153),(239,166),(236,184))),
    11: (((81,61),(73,69),(71,86),(65,94),(59,114)),
         ((99,69),(109,80),(110,90),(105,117),(99,126)),
         ((117,68),(119,95),(116,103),(116,111),(111,131)),
         ((134,73),(136,94),(138,106),(144,118)),
         ((284,64),(281,85),(275,102),(272,112),(264,122)),
         ((297,103),(291,122),(286,126),(284,133))),
    12: (((310,105),(305,106),(304,117),(296,126),(290,142),(282,147)),
         ((343,111),(334,117),(324,139),(315,159),(305,171))),
    13: (((205,41),(192,48),(186,55),(183,66)), ((220,40),(227,48),(229,66)),
         ((229,41),(244,51),(252,66))),
    14: (((151,116),(146,127),(136,133),(127,147)), ((206,124),(198,130),(194,147))),
    17: (((175,133),(158,138),(157,148),(145,168)),
         ((201,135),(184,141),(182,156),(174,168)),
         ((240,128),(231,136),(219,139),(213,149),(202,152),(195,175)),
         ((263,127),(256,135),(249,154),(238,162))),
}

# Open-water *centres*, inset by a wave radius from the headlands, island,
# piers, docks and the swans' path. Shallower, broken arcs in exposed water.
_WATER = {
    0: ((98,164,218,180), (139,181,245,189)),
    3: ((12,166,127,183), (137,181,204,188), (226,185,310,189)),
    4: ((11,171,53,185),),
    5: ((242,167,246,174),),
    6: ((23,170,199,188), (263,166,292,185)),
    10: ((230,145,272,166), (135,170,273,176), (176,177,236,185)),
    12: ((180,147,209,169), (101,182,243,188)),
    13: ((15,181,383,189),),
    14: ((10,164,388,189),),
    16: ((10,180,385,189),),
    17: ((334,170,387,179), (239,183,386,189)),
    19: ((12,166,387,189),),
}


@lru_cache(maxsize=1)
def _victorians():
    # Steiner St. runs uphill; match urban_art._alamo's individual gables.
    edges, drains = [], []
    x = 45
    for i, width in enumerate(range(36, 49, 2)):
        y = 124 - 4*i
        mid = x + width//2
        peak = y - width//2 + 1
        edges.extend(((x,y,mid,peak), (mid,peak,x+width-1,y)))
        drains.append((x,y+1,y+31))
        x += width
    return edges, drains


@lru_cache(maxsize=1)
def _canopy():
    # Large masses only: the nearest staves in redwood_art._giants and
    # their fans of pendant needles. Leave the distant grove, sky window,
    # path and lower 80 px open. No second art render on a night transition.
    mask = Image.new('1', (400,240))
    d = ImageDraw.Draw(mask)
    for shape in (
        ((0,0),(41,0),(36,78),(43,141),(52,156),(0,159)),
        ((94,0),(126,0),(118,79),(120,132),(134,145),(66,150),(77,100)),
        ((295,0),(334,0),(349,108),(355,146),(292,153),(296,118)),
        ((371,0),(399,0),(399,159),(360,159),(366,98)),
        ((99,23),(124,14),(149,16),(172,11),(206,20),(192,32),(162,29),
         (143,44),(103,51)),
        ((104,89),(129,81),(164,89),(148,97),(120,102)),
        ((252,16),(277,11),(317,23),(322,53),(295,46),(279,29),(250,26)),
        ((251,61),(284,54),(310,61),(321,78),(289,72),(269,66)),
        ((30,13),(65,13),(107,30),(98,38),(60,27)),
    ):
        d.polygon(shape, 255)
    return mask


@lru_cache(maxsize=6)
def _shifted_canopy(dx, dy):
    # The rain is in screen space but the shelter moves with the forest.
    from ambient import camera, pitch_camera
    if not dx and not dy:
        return _canopy()
    shifted = camera(_canopy().convert('L'), 0, 0, dx)
    return pitch_camera(shifted, dy).convert('1', dither=Image.Dither.NONE)


def intercept(frame, index, base, dx=0, dy=0):
    """Restore occluded parts of a '1' frame from its pre-rain copy, in place."""
    if index == 5:
        frame.paste(base, mask=_shifted_canopy(dx,dy))


def _splash(d, x, y, phase, tilt, bright):
    # A low crown spreads and collapses, carrying just a little crosswind.
    r = 1 + round(3*phase)
    h = round(12*phase*(1-phase))
    dx = round(tilt*r)
    d.line((x-r,y,x+r,y), 15)
    d.line((x-1,y,x+1,y), bright)
    for side in (-1, 1):
        u = x + side*r + dx
        d.point((u,y-h+1), 6)
        d.point((u,y-h), bright)


def _ring(d, x, y, phase, calm, night, bright):
    r = 1 + round((8 if calm else 6)*phase)
    h = 1 + int(calm and r >= 5)
    dark, light = (bright, 10) if night else (10, bright)
    # Start with a pinprick, then a glancing reflection on the near lip.
    if phase < .18:
        d.line((x,y-2,x,y), light)
    cut = round(phase**3*59)
    d.arc((x-r,y-h,x+r,y+h), 5+cut, 175-cut, dark)
    d.arc((x-r,y-h-1,x+r,y+h-1), 20+cut, 145-cut, light)
    if calm and phase < .76:
        d.arc((x-r,y-h,x+r,y+h), 198, 335, dark)


def _drip(d, x, y, foot, age, tilt, bright, water_night=None):
    # Pool on an edge before detaching. Flight time follows drop height.
    fall = sqrt((foot-y)/300)
    if age < .29:
        d.line((x-1,y,x+1,y), 6)
        d.line((x,y,x,y+round(age*6)), bright)
    elif age < .29 + fall:
        p = (age-.29)/fall
        dy = round((foot-y)*p*p)
        x += round(.22*tilt*dy)
        y += dy
        tail = round(5*p)
        d.line((x+1,y-tail,x+1,y+1), 6)
        d.line((x,y-tail,x,y+1), bright)
    else:
        since = age - .29 - fall
        x += round(.22*tilt*(foot-y))
        if since < .22:
            _splash(d,x,foot,since/.22,tilt,bright)
        elif water_night is not None and since < .77:
            _ring(d,x,foot,(since-.22)/.55,False,water_night,bright)


@lru_cache(maxsize=48)
def _course(path):
    # One x per scanline for gravity-driven flow over a sloping rock.
    points = []
    for (x,y),(u,v) in zip(path,path[1:]):
        for row in range(y,v):
            points.append((x+round((u-x)*(row-y)/(v-y)),row))
    return tuple(points) + path[-1:]


def _cables(d, index, t, amount, bright):
    # Front cables only. Reuse the quadratic controls from bridge_art.
    # Beads run *toward* the valley, meet a hanger, then follow it down.
    if index == 0:
        spans = ((77,89,148,239,23,130), (239,23,102,413,113,360))
        height, grade = 143, .061
    else:
        spans = ((138,83,142,221,26,161), (221,26,127,436,79,357))
        height, grade = 146, .105
    for j,(left,a,b,right,c,hanger) in enumerate(spans):
        deck = round(height-grade*hanger)
        y0 = quad(a,b,c,(hanger-left)/(right-left))
        for k in range(2):
            cycle, age = divmod(t+j*.67+k*1.26,2.52)
            if (cycle*.618+j*.29+k*.46)%1 > amount:
                continue
            if age < 1.12:
                p = age/1.12
                # Approach from the steeper side, slowing on the flatter run.
                span = min(65,right-hanger-6) if not j else -76
                x = hanger + round(span*(1-p)**1.35)
                y = quad(a,b,c,(x-left)/(right-left))
                d.line((x-1,y+1,x+1,y+1), 10)
                d.line((x-1,y,x+1,y), bright)
            else:
                _drip(d,hanger,y0,deck,age-1.12,0,bright)


def draw(im, index, t, weather, exposure, night):
    """Add native L contacts after foreground, before camera and lettering.

    exposure is a rainfall.RainFrame or None. The caller selects rain/storm;
    direct previews without a live weather object use ordinary rain.
    """
    if not 0 <= index < 20:
        return
    if exposure is None:
        rate = rate_for(weather) if weather is not None else 1.
        wet = getattr(weather, 'wet', 0.) or 0.
        tilt = max(-.46,min(.46,(getattr(weather,'wind',0) or 0)/65))
    else:
        rate, wet, tilt = exposure.rate, exposure.wet, exposure.tilt
    if rate <= 0:
        return
    strength = min(1.,sqrt(rate/9))
    hits = (.14 + .86*strength)*min(1.,sqrt(rate/.12))
    runoff = hits*(.34 + .66*wet)
    bright = 225 if night else 255
    d = ImageDraw.Draw(im)
    edges, drains = (_victorians() if index == 1 else
                     (_EDGES.get(index,()), _DRAINS.get(index,())))

    # Fixed clocks: changes to rainfall fill more slots without speeding up
    # the flow or moving existing contacts along a roof.
    for i,(x,y,u,v) in enumerate(edges):
        slots = 1+(u-x)//24
        for j in range(slots):
            cycle, age = divmod(t+i*.317+j*.489, .83)
            if age >= .38 or (cycle*.618+i*.29+j*.43)%1 > hits:
                continue
            p = (j + (cycle*.382+i*.23+j*.631+.17)%1)/slots
            a, b = x+round(p*(u-x)), y+round(p*(v-y))
            if age < .12:
                h = round((.12-age)*95)
                dx = round(tilt*h)
                tail = a-dx-round(3*tilt)
                d.line((tail+1,b-h-3,a-dx+1,b-h), 12)
                d.line((tail,b-h-3,a-dx,b-h), bright)
            else:
                _splash(d,a,b,(age-.12)/.26,tilt,bright)
    for i,(x,y,foot) in enumerate(drains):
        cycle, age = divmod(t+i*.653,1.57+.19*(i%4))
        if (cycle*.618+i*.371)%1 <= runoff:
            _drip(d,x,y,foot,age,tilt,bright,night if index in (0,6,19) else None)
    if index in (0,6):
        _cables(d,index,t,runoff,bright)
    for i,path in enumerate(_RUNS.get(index,())):
        cycle, age = divmod(t+i*.721,1.84+.16*(i%3))
        if age >= 1.63 or (cycle*.618+i*.391)%1 > runoff:
            continue
        course = _course(path)
        length = round(5 + 10*runoff)
        stop = 1 + round((len(course)+length-1)*(age/1.63)**1.32)
        trail = course[max(0,stop-length):stop]
        if trail:
            d.line(trail, 12, 2)
            d.line(trail[-6:], bright)
            d.point(trail[-1], bright)
    for i,(x,y,u,v) in enumerate(_WATER.get(index,())):
        calm = index in (5,10,13,16)
        slots = 1+(u-x)//53
        for j in range(slots):
            cycle, age = divmod(t+i*.357+j*.527,1.07)
            life = .94 if calm else .65
            if age >= life or (cycle*.618+j*.33+i*.421)%1 > hits:
                continue
            a = x + round((u-x)*(j+(cycle*.379+j*.618+i*.17+.43)%1)/slots)
            b = y + round((v-y)*((cycle*.723+j*.417+i*.11+.19)%1))
            _ring(d,a,b,age/life,calm,night,bright)
