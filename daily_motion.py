"""Street activity on the 400×240 ink plates. Local time sets the timetable;
only elapsed seconds move the vehicles, even when the clock is minute-grained.
"""
from functools import lru_cache
from random import Random

from PIL import Image, ImageChops, ImageDraw


def flow(when):
    """Overnight, shoulder hours, ordinary daytime, weekday commute."""
    if when is None:
        return 2
    # Keep the original four slot tables. Artists, reflections and fog lamps
    # must all select the same slot, including at weekend brunch and dusk.
    from city_life import activity
    level=activity(when,'sun')
    return 0 if level<.12 else 1 if level<.5 else 2 if level<.83 or when.weekday()>=5 else 3


def lights_out(when, night):
    """Stable steps for caching plates; a few rooms stay lit until dawn."""
    if not night or when is None:
        return 0
    hour=when.hour
    # Friday and Saturday nights stay lit an hour later. Saturday and
    # Sunday bedrooms also wake later, without shifting the solar clock.
    if (hour>=21 and when.weekday() in (4,5)) or (hour<=8 and when.weekday()>=5):
        hour=(hour-1)%24
    return (8, 9, 9, 9, 8, 6, 3, 1, 0, 0, 0, 0,
            0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 3, 6)[hour]


def lit(x, y, off):
    # Each room has its own bedtime. Never reseed the procedural architecture.
    return not off or (x*37 + y*13 + x*y*7) % 11 >= off


def lamp(d, x, base, height):
    """Cast-iron standard with a glowing globe and reflected light at its foot."""
    y = base-height
    r = max(2, height//8)
    d.line((x,y,x,base),0,3)
    d.line((x-1,y,x-1,base-1),197)
    d.rectangle((x-2,base-4,x+2,base),0)
    d.line((x-1,base-3,x-1,base),255)
    d.ellipse((x-r-1,y-r-1,x+r+1,y+r+1),255,0)
    d.line((x-r,y-r,x+r,y-r),0)
    d.line((x,y-r-3,x,y-r),0)
    d.line((x-2,y+r+1,x+2,y+r+1),0)
    d.line((x-r*2,base+2,x+r*2,base+2),204)
    d.line((x-r,base+3,x+r,base+3),255)


@lru_cache(maxsize=12)
def _windows(index, off):
    # Isolate the white marks unique to the night engraving. Exclude sky,
    # permanent trim, roadway and bridge lamps; darken groups, not pixels.
    if index in (1, 2):
        from urban_art import urban
        def plate(night):
            return urban(index, 0, night, False, wildlife=False, traffic=False)[0]
        boxes = [(24,48,365,100)] if index == 1 else [(26,99,168,146),(270,125,378,150)]
    elif index == 6:
        from bridge_art import western_span
        def plate(night):
            return western_span(night)[0]
        boxes = [(0,82,400,154)]
    else:
        from city_art import city
        def plate(night):
            return city(15, 0, night, False)[0]
        boxes = [(0,54,45,157),(81,74,114,153),(312,74,345,153),(381,54,400,157)]
    if index == 6:
        # Isolated points on both decks' distant skyline; keep the continuous
        # highlights on the piers and crown of the tower intact.
        mask = plate(True).point(lambda p: 255 if p == 255 else 0)
        dots = mask.copy()
        for dx,dy in ((0,1),(0,-1),(1,0),(-1,0)):
            mask = ImageChops.subtract(mask,ImageChops.offset(dots,dx,dy))
    else:
        mask = ImageChops.subtract(plate(True), plate(False)).point(lambda p: 255 if p >= 220 else 0)
    rng = Random(883+index)
    blocks = Image.new('L',mask.size)
    d = ImageDraw.Draw(blocks)
    for left,top,right,bottom in boxes:
        # Larger, near windows are switched as a whole story.
        if index == 1:
            x = 45
            for i,w in enumerate((36,38,40,42,44,46,48)):
                y = 175-i*2
                eave = y-51-i*2
                for a,b in ((eave-10,eave), (eave+1,(eave+y-12)//2), ((eave+y-12)//2+1,y-10)):
                    if rng.randrange(11)<off:
                        d.rectangle((x,a,x+w-1,b),255)
                x += w
        if index == 15:
            if rng.randrange(11)<off:
                d.rectangle((left,top,right,bottom),255)
        else:
            for y in range(top,bottom,5):
                for x in range(left,right,9):
                    if rng.randrange(11)<off:
                        d.rectangle((x,y,x+8,min(bottom-1,y+4)),255)
    if index == 6:
        for x in range(400):
            y = round(146-.105*x)
            d.line((x,y-6,x,y+9),0)
    return ImageChops.multiply(mask,blocks)


def _span(frame, index, t, when, night):
    # A common speed per lane means faster cars cannot drive through slower
    # ones. Unoccupied slots open gaps in the stream on the counter-commute.
    d = ImageDraw.Draw(frame)
    piers = (((77,3),(87,3),(239,5),(260,5)) if index == 0 else
             ((58,2),(65,2),(138,2),(148,2),(221,4),(243,4)))
    # Keep the near supports in front so vehicles disappear one pixel at a time.
    supports = []
    for x,w in piers:
        y = round(143-.061*x if index == 0 else 146-.105*x)
        box = x-w,y-6,x+w+1,y+5
        supports.append((box,frame.crop(box)))
    busy = flow(when)
    inbound = 1 if index == 0 else -1
    if when is not None and when.hour >= 12:
        inbound = -inbound
    for sign in (-1,1):
        count = (1,3,5,10 if sign == inbound else 6)[busy]
        speed = 13 if sign == 1 else 11
        for j in range(count):
            x = round((sign*t*speed + j*135 + 87*sign + j*j%9) % 440)-20
            if not -9 <= x <= 409:
                continue
            y = round(143-.061*x if index == 0 else 146-.105*x)
            # The Bay Bridge has two decks, the Golden Gate adjacent lanes.
            y += (3 if index == 6 else 0) if sign == 1 else -2
            r = 2 + (x>130) + (x>295)
            d.rectangle((x-r,y-1,x+r,y),0)
            d.line((x-r+1,y-2,x+r-1,y-2),0)
            d.line((x-r+1,y-1,x+r-1,y-1),144 if night else 255)
            if night:
                d.line((x+sign*(r-1),y,x+sign*(r+1),y),255)
                d.point((x-sign*r,y),220)
    for box,post in supports:
        frame.paste(post,box)


def _steiner(d, t, when, night):
    # The bakery's box truck only runs the morning route, every fourth pass.
    gap = (61,23,15,10)[flow(when)]
    trip, age = divmod(t+6,gap)
    morning = when is not None and 5 <= when.hour < 8
    while age < 15:
        _street_car(d,round(30*age)-24,night,morning and trip%4 == 0,trip%3)
        age += gap
        trip -= 1


def _street_car(d, x, night, truck, light):
    y = 187-round(.053*x)
    d.ellipse((x-17,y-3,x+17,y),0)
    if truck:
        d.rectangle((x-18,y-21,x+5,y-3),255,0)
        d.rectangle((x-16,y-17,x+3,y-15),0)
        d.line((x-16,y-6,x+3,y-6),0)
        d.polygon([(x+5,y-14),(x+12,y-14),(x+17,y-8),(x+17,y-3),(x+5,y-3)],255,0)
        d.polygon([(x+7,y-12),(x+11,y-12),(x+14,y-8),(x+7,y-8)],0)
    else:
        paint = 255 if light else 145
        d.polygon([(x-14,y-3),(x-14,y-8),(x-9,y-9),(x-5,y-14),(x+5,y-14),
                   (x+10,y-9),(x+15,y-8),(x+15,y-3)],paint,0)
        d.polygon([(x-7,y-9),(x-4,y-13),(x+4,y-13),(x+8,y-9)],0)
        d.line((x,y-13,x,y-9),paint)
        d.line((x-12,y-5,x+13,y-5),0)
    for a in (x-10,x+10):
        d.ellipse((a-3,y-6,a+3,y),0)
        d.point((a,y-3),255)
    if night:
        d.line((x+14,y-6,x+23,y-4),255,2)
        d.line((x+19,y-2,x+29,y-3),207)


def city(frame, index, t, when, night, traffic=True):
    """Apply street lights and movement to the composited luminance in place."""
    if index not in (0,1,2,6,15):
        return
    off = lights_out(when,night)
    d = ImageDraw.Draw(frame)
    if off and index == 0:
        # The far shoreline lights in living_bay.atmosphere, below the deck.
        for j in range(46):
            x,y = 105+(j*31)%125,142+(j*11)%9
            if not lit(x,y,off):
                d.point((x,y),48)
    elif off:
        frame.paste(24,mask=_windows(index,off))
    if night and index == 1:
        for x in (52,160,289):
            lamp(d,x,176-round(.045*x),24)
    if not traffic:
        return
    if index in (0,6):
        _span(frame,index,t,when,night)
    elif index == 1:
        _steiner(d,t,when,night)
