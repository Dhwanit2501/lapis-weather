"""Land extensions in wing coordinates: x=144 is the existing print's edge.

Each pair of profiles is (west, east), both listed outside-in. Only the
compositor reflects the east plate. Heights include the actual join and a
short run into the old print so that a feather never reveals a vertical cut.
"""
from math import cos, sin

from travel_art import _buildings, _grove, _truss
from west_art import _fir, _giant, _granite, _rough, _tuft, _yucca


def _slope(d, points, ink, floor=240):
    d.polygon(points + [(points[-1][0],floor),(points[0][0],floor)], ink)


def _speckle(d, r, top, bottom, count, colors, length=8):
    for _ in range(count):
        x,y = r.randrange(166),r.randrange(top,bottom)
        d.line((x,y,x+r.randrange(1,length),y-1),r.choice(colors))


def _napa(d, f, r, right, night):
    from getaway_art import _grove as oak
    from panorama import _chalet
    sun = 193 if night else 255
    ridge = ([(0,75),(38,60),(70,73),(97,70),(144,89),(165,81)],
             [(0,96),(39,84),(64,88),(119,68),(144,74),(165,78)])[right]
    _slope(d,ridge,102 if night else 183)
    for x,y in ridge[1:-1]:
        d.polygon([(x,y),(x-20,y+16),(x-10,y+11),(x-8,y+11)],sun)
    folds = ([(0,87),(46,96),(100,79),(144,87),(165,91)],
             [(0,113),(48,91),(89,96),(144,88),(165,92)])[right]
    _slope(d,folds,65 if night else 118)
    if right:
        # Rows curling over the shoulder beyond the estate.
        _slope(d,[(0,125),(61,102),(95,98),(144,110),(165,107)],sun)
        for x in range(6,142,6):
            y = 99+round(abs(95-x)*(.3 if x<95 else .24))
            d.line([(x,y),(x-8,y+6),(x-13,129)],0)
        for x in (14,25,38,64):
            h = r.randint(26,52)
            oak(d,r,x,128-h//2,4,h//2,138)
    else:
        _slope(d,[(0,110),(87,118),(144,104),(165,101)],183 if not night else 98)
        for x,y,w in ((17,126,16),(49,124,24),(81,121,12)):
            _chalet(d,x,y,w,night)
        d.rectangle((59,96,72,121),166 if not night else 60,0)
        d.polygon([(56,96),(65,89),(75,96)],0)
        d.line((61,97,61,118),sun,2)
    for x in range(0,166,6):
        oak(d,r,x,126+r.randrange(-4,4),8,r.randint(4,9),168)
    for x,y,w,h in ([(106,118,25,12),(142,119,13,12)] if not right else [(91,116,11,8)]):
        oak(d,r,x,y,w,h,sun)
    d.rectangle((0,131,165,239),141 if night else 220)
    _speckle(d,r,138,240,160,(0,0,sun),5)
    # Project the *same* trellises as getaway_art._vines. A row entering
    # the join at y=180 must emerge from the same vanishing point, not a
    # second vineyard centred on the wing. Add rows only beyond the field.
    def vine(i,y):
        world = round(162+(i*17+(-2 if i<0 else 2))*(1+(y-133)*.038)+.43*(y-133))
        return 543-world if right else 144+world
    rows = range(23,1,-1) if right else range(-19,-1)
    for i in rows:
        y = round(133+3*cos(i*.22))
        x,b = vine(i,y),vine(i,252)
        sign = -1 if right else 1
        f.polygon([(x-sign*3,y),(x+sign*4,y),(b+sign*27,252),(b-sign*17,252)],0)
        f.line((x-sign*4,y,b-sign*23,252),sun)
        while y<255:
            w = 2+(y-132)//8
            a = vine(i,y)
            if -25<a<190:
                oak(f,r,a,y,w,max(1,w-2),sun)
            y += max(1,round(w/(1+abs(i)*.16)))
        for y in (140,155,181,224):
            x,h = vine(i,y),5+(y-134)//4
            w = 1+h//8
            f.rectangle((x-w,y-h,x+w,y+3),0)
            f.line([(x-sign*w,y+2),(x-sign*w,y-h),(x+sign*w,y-h)],sun)


# Backbones, not randomized peaks. The last two vertices in each trace
# meet the silhouette behind the native trees, rather than their crowns.
_RANGES = {
    'tahoe': ([(0,78),(29,43),(42,52),(56,31),(81,54),(92,47),(144,61),(165,54)],
              [(0,41),(15,54),(43,45),(70,74),(112,57),(144,64),(165,68)]),
    'yosemite': ([(0,113),(23,102),(33,66),(49,52),(71,51),(94,80),(144,73),(165,67)],
                 [(0,80),(31,59),(47,64),(91,34),(123,39),(144,48),(165,54)]),
    'mammoth': ([(0,40),(22,68),(35,59),(74,81),(88,77),(144,92),(165,88)],
                [(0,88),(32,75),(45,49),(51,66),(60,56),(78,89),(144,86),(165,79)]),
    'rockies': ([(0,59),(39,18),(54,26),(73,67),(89,49),(112,77),(144,76),(165,63)],
                [(0,81),(35,65),(58,78),(92,32),(101,45),(122,28),(144,41),(165,42)]),
    'shasta': ([(0,92),(29,91),(74,68),(99,82),(144,102),(165,97)],
               [(0,112),(56,90),(76,103),(114,91),(144,99),(165,95)]),
    'lakeshasta': ([(0,93),(16,87),(37,95),(94,55),(144,68),(165,74)],
                   [(0,58),(38,43),(66,47),(92,77),(144,61),(165,72)]),
    'alps': ([(0,91),(32,68),(47,72),(93,35),(119,44),(144,71),(165,93)],
             [(0,34),(13,47),(38,37),(87,96),(125,73),(144,85),(165,79)]),
    'kashmir': ([(0,77),(22,90),(67,45),(81,42),(108,74),(144,82),(165,76)],
                [(0,87),(34,71),(52,78),(86,49),(97,59),(118,52),(144,77),(165,85)]),
    'fuji': ([(0,85),(34,83),(69,102),(115,109),(144,117),(165,120)],
             [(0,107),(39,95),(83,119),(102,111),(144,123),(165,119)]),
    'fjords': ([(0,64),(25,49),(44,24),(70,15),(144,26),(165,30)],
               [(0,91),(51,65),(76,21),(108,8),(144,18),(165,20)]),
    'iceland': ([(0,96),(32,73),(70,93),(97,91),(144,120),(165,121)],
                [(0,120),(23,107),(49,112),(90,79),(144,93),(165,98)]),
}

# Shoreline of the near bank (not the far waterline), and individual pines.
_BANKS = {
    'tahoe': (([(0,219),(31,197),(75,183),(99,149),(144,139),(165,145)],
               [(79,179,47),(98,168,88),(127,153,61)]),
              ([(0,113),(47,129),(83,118),(144,143),(165,149)],
               [(20,145,104),(45,149,68),(84,142,126),(105,144,75),(149,175,179)])),
    'lakeshasta': (([(0,109),(52,113),(144,153),(165,163)],
                    [(6,132,55),(45,133,101),(89,156,72),(137,165,111)]),
                   ([(0,215),(36,196),(84,187),(144,162),(165,165)],
                    [(13,224,67),(110,182,62),(134,183,91)])),
    'mammoth': (([(0,131),(35,146),(93,142),(144,172),(165,182)],
                 [(7,171,72),(26,162,125),(79,167,81),(120,182,62)]),
                ([(0,232),(46,203),(95,201),(144,180),(165,188)],
                 [(36,218,73),(127,198,81)])),
    'rockies': (([(0,151),(39,162),(90,201),(144,193),(165,200)],
                 [(20,169,74),(37,172,88),(73,205,60),(136,207,111)]),
                ([(0,225),(61,213),(116,214),(144,199),(165,199)],
                 [(97,233,62),(139,218,98)])),
    'shasta': (([(0,150),(40,172),(94,203),(144,175),(165,176)],
                [(17,167,65),(51,192,85),(107,202,50)]),
               ([(0,224),(55,208),(110,202),(144,185),(165,190)],
                [(12,234,56),(111,221,50),(137,198,77)])),
    'yosemite': (([(0,159),(53,175),(96,151),(144,115),(165,125)],
                  [(28,185,69),(80,185,112),(107,160,75),(139,133,61)]),
                 ([(0,106),(35,93),(86,128),(144,121),(165,130)],
                  [(6,141,124),(24,144,71),(79,135,88),(120,148,77)])),
}


def _mountains(d, f, r, key, right, night, sea):
    from panorama import _chalet
    h = sea or 160
    ridge = _rough(r,_RANGES[key][right],3,1.6)
    _slope(d,ridge,74 if night else 152,sea or 240)
    cliff = key in ('fjords','yosemite')
    snowy = key not in ('lakeshasta','fuji','fjords','yosemite')
    for x,y in ridge:
        length = r.randint(5,max(5,h-y))
        if cliff:
            drift = round(length*.13*sin(x*.06))
        else:
            drift = round(length*(.52*sin(x*.085)+r.uniform(-.25,.25)))
            if not snowy:
                length //= 2
                drift //= 2
        ink = r.choice((0,26,79,103) if night else (6,61,109,183))
        d.polygon([(x,y),(x+drift,y+length),(x+drift//2+6,y+length//2)],ink)
        if snowy and r.random()<.72:
            d.polygon([(x,y),(x+drift*.75,y+length*.75),(x+6,y+6)],201 if night else 255)
        if cliff:
            d.line((x,y+1,x+drift,y+length),r.choice((0,32,116,212)),2)
    d.line(ridge,168 if night else 0)
    if key=='iceland':
        # Left: open sound below a snow cornice. Right: churchyard fence.
        if right:
            _slope(f,[(0,126),(40,136),(90,133),(144,153),(165,159)],161 if night else 255)
            for x in range(4,166,16):
                y = 159-(144-x)//5
                f.line((x,y-15,x,y+2),0,3)
                f.line((x,y-11,x+16,y-8),0,2)
            _chalet(f,45,135,23,night)
            _speckle(f,r,166,237,78,(65,138),24)
        edge = ([(0,232),(71,216),(111,210),(144,188),(165,197)],
                [(0,182),(93,211),(144,182),(165,194)])[right]
        _slope(f,_rough(r,edge),0)
        _speckle(f,r,218,240,56,(92,159),20)
        return
    if key=='fjords':
        if right:
            for x in range(75,166,10):
                _fir(f,r,x,246,34+(x-75)+r.randrange(20),0,142)
        else:
            _slope(f,[(0,92),(48,115),(105,109),(144,134),(165,142)],0)
            for x in range(0,166,6):
                _fir(f,r,x,122+x//6,r.randrange(17,65),0,159)
            f.polygon([(0,174),(76,166),(116,180),(57,187),(0,207)],190 if night else 242)
            _chalet(f,60,168,21,night)
        return
    if key=='alps':
        snow = 154 if night else 250
        edge = ([(0,195),(55,175),(144,150),(165,153)],
                [(0,110),(75,140),(144,138),(165,136)])[right]
        for x,y in _rough(r,edge,5):
            _fir(d,r,x,y+3,r.randrange(15,39),0,snow)
        _slope(d,edge,snow)
        _speckle(d,r,195,240,63,(70,115,151),28)
        if right:
            for x in range(0,166,24):
                y = 176-(144-x)//5
                f.line((x,y-16,x,y),0,4)
                f.line((x,y-13,x+24,y-8),0,3)
            _chalet(d,45,139,21,night)
            trees = [(98,186,73),(136,213,102)]
        else:
            f.line((44,22,44,183),0,6)
            f.line((30,26,57,26),0,4)
            for j in (0,4):
                f.line([(0,13+j),(44,26+j),(144,62+j),(165,69+j)],0,2)
            trees = [(22,221,72),(99,192,116),(142,200,90)]
        for x,y,height in trees:
            _fir(f,r,x,y,height,0,snow)
        return
    if key=='kashmir':
        from india_more import _teak
        for x in range(0,166,6):
            _fir(d,r,x,h,r.randint(13,42),0,120)
        if not right:
            for x in (18,52,81):
                _chalet(d,x,h,17,night)
            f.polygon([(0,189),(69,211),(0,240)],0)
        # Ground the chinar at the existing fork, not a twin in the lake.
        if right:
            _teak(f,r,113,177,115,night)
            f.polygon([(77,182),(105,172),(144,169),(165,180),(112,186)],0)
        else:
            f.line([(145,175),(112,134),(95,93)],0,7)
            for x in (65,93,116,132):
                _grove(f,r,x,79+x//7,23,night)
            f.polygon([(99,181),(141,168),(165,174),(156,182)],0)
        for _ in range(43 if right else 14):
            x,y = r.randrange(166),r.randrange(194,240)
            f.ellipse((x-6,y-2,x+6,y+2),0,201)
        return
    if key=='fuji':
        for x in range(0,166,5):
            _fir(d,r,x,h,r.randrange(8,24),0,144)
        if not right:
            for x in (20,48,81):
                _chalet(d,x,h,13,night)
        # Blossom sprays climbing the right-hand side of the pagoda.
        for x in range(0,172,8):
            y = (78+x//3 if right else 221-x//2)+r.randrange(14)
            f.rectangle((x,y,x+9,240),0)
            for _ in range(32):
                a,b = x+r.randrange(-9,10),y+r.randrange(-10,41)
                f.ellipse((a-3,b-3,a+3,b+3),r.choice((102,180,255)),0)
                f.point((a,b),0)
        return
    if not cliff:
        far = ([(0,h-5),(51,h-13),(144,h-51),(165,h-44)],
               [(0,h-23),(37,h-31),(99,h-10),(144,h-38),(165,h-35)])[right]
        _slope(d,_rough(r,far),39 if night else 89,h)
        for x,y in _rough(r,far):
            _fir(d,r,x,y+6,r.randint(7,17),27 if night else 62,119)
        d.line((0,h,165,h),190)
    bank,trees = _BANKS[key][right]
    _slope(f,_rough(r,bank),0)
    for x,y in _rough(r,bank,6):
        if key in ('rockies','mammoth'):
            _granite(f,r,x,y+13,r.randint(19,44),r.randint(14,31),night)
        else:
            _fir(f,r,x,y+5,r.randint(8,23),0,161)
    for x,y,height in trees:
        _fir(f,r,x,y,height,0,154 if night else 221)
    if key=='tahoe' and not right:
        # Timber landing on the sheltered side of Emerald Bay.
        f.polygon([(18,171),(92,165),(92,171),(18,179)],0)
        for x in range(20,91,13):
            y = 171-x//13
            f.line((x,y-3,x,y+11),0,3)
            f.line((x,y,x+9,y),236)
    if key=='yosemite' or (key=='tahoe' and right):
        _speckle(f,r,187,232,86,(0,70,159))


def _forest(d, f, r, key, right, night):
    from west_more import _trunk, _fern
    # The edge of each print is partway through a massive trunk. Finish
    # that tree on the plate; open a clearing *behind* it, at another depth.
    muir = key=='muir'
    d.rectangle((0,0,165,239),92 if night else 207)
    for x in range(0,166,8):
        b = r.randrange(120,158)
        d.line((x,0,x+r.randrange(-17,18),b),r.choice((45,67,125,164)),r.randrange(3,10))
        _fir(d,r,x,b,r.randrange(55,124),38 if night else 98,146)
    if muir and not right:
        for x in (54,66,77):
            d.polygon([(x,0),(x+3,0),(x-47,128),(x-57,131)],134 if night else 242)
    edge = ([(0,139),(64,154),(144,120),(165,126)],
            [(0,103),(61,129),(90,124),(144,154),(165,149)])[right]
    _slope(d,_rough(r,edge),0 if muir else 30)
    if not right:
        # A side path emerges from between trunks then curves away out of
        # frame. On the Muir boardwalk, the planks widen toward the viewer.
        walk = [(31,133),(67,153),(76,169),(0,232),(0,183),(54,164),(54,155)]
        d.polygon(walk,155 if night else 227)
        if muir:
            for i in range(8):
                x = 67-i*i*1.6
                d.line((x-18,163+i*i*.6,x+9,166+i*i*1.09),0,2)
            for x in (10,38,60,76):
                y = 232-x*.82
                d.line((x,y,x,y-24+x*.13),0,4)
                d.line((x,y-23+x*.13,x+1,y-23+x*.13),255)
            d.line((0,211,76,159),0,3)
            d.line((0,209,76,157),255)
        else:
            _speckle(d,r,160,224,120,(0,125))
    else:
        for x in range(0,121,11):
            _grove(d,r,x,137+x//5,13,night)
    trunks = {
        'muir': (((7,153,12),(102,173,14),(162,178,28)),
                 ((39,156,22),(86,146,11),(153,181,21))),
        'redwoods': (((8,144,14),(94,165,15),(159,179,31)),
                     ((48,176,32),(105,150,8),(158,186,28))),
        'sequoia': (((0,149,18),(89,167,9),(148,203,35)),
                    ((46,174,39),(110,164,10),(140,209,34))),
    }
    for x,y,w in trunks[key][right]:
        if key=='sequoia':
            _giant(f,r,x,y,w,night)
        else:
            _trunk(f,r,x,y,w,night or muir)
    if right:
        # A fallen nurse log supports a sapling, ferns and shelf fungi.
        f.polygon([(0,158),(77,189),(77,216),(0,188)],0)
        for i in range(7):
            f.line(_rough(r,[(0,159+i*4),(77,190+i*4)]),r.choice((42,93,169)))
        for i in range(14,0,-3):
            f.ellipse((77-i,202-i,77+i,202+i),86 if night else 185,0)
        _fir(f,r,36,173,46,0,213)
        for x,y in ((17,172),(26,181),(46,190)):
            f.pieslice((x-8,y-5,x+7,y+4),175,360,236,0)
    for x in range(0 if right else 62,166,7):
        h = r.randint(11,38)
        if key=='sequoia':
            _tuft(f,x,r.randint(215,250),h,7,163)
        elif not muir or x<128:
            _fern(f,x,r.randint(207,252),h//2 if muir else h,night)


def _desert(d, f, r, key, right, night):
    from west_art import _range
    if key=='joshua':
        crest = ([(0,81),(42,98),(77,89),(144,119),(165,115)],
                 [(0,117),(67,90),(84,99),(117,86),(144,115),(165,110)])[right]
        _range(d,r,crest,144,night)
        d.rectangle((0,139,165,240),92 if night else 210)
        _speckle(d,r,142,198,160,(50,113,217))
        rocks = ([(127,146,68,47),(98,148,39,22)],
                 [(20,135,55,46),(61,102,61,55),(53,141,88,57),
                  (107,137,52,32),(149,142,84,51)])[right]
        for args in rocks:
            _granite(d,r,*args,night)
        edge = ([(0,191),(94,169),(144,175),(165,182)],
                [(0,161),(83,187),(144,179),(165,184)])[right]
        _slope(f,_rough(r,edge),41 if night else 113)
        if not right:
            _yucca(f,r,45,190,.84,night)
        else:
            _yucca(f,r,105,168,.26,night)
            _granite(f,r,35,211,94,32,night)
        for x in (28,77,112,151):
            _tuft(f,x,r.randrange(194,220),r.randrange(14,34),0,174)
        _granite(f,r,143,212,61 if right else 72,25 if right else 35,night)
        _speckle(f,r,215,240,90,(0,93,156))
        return
    death = key=='deathvalley'
    if death:
        trace = ([(0,87),(23,70),(32,75),(86,46),(144,75),(165,82)],
                 [(0,43),(23,39),(52,70),(73,74),(112,46),(144,62),(165,68)])[right]
        _range(d,r,trace,126,night)
        fan = ([(0,117),(42,96),(83,111),(144,85),(165,93)],
               [(0,86),(52,111),(77,100),(109,103),(144,83),(165,89)])[right]
        fan = _rough(r,fan,5)
        _slope(d,fan,27 if night else 85)
        for x,y in fan:
            a = x+r.randrange(13,36)
            d.polygon([(x,y),(a,125),(a+13,125)],r.choice((12,58,90) if night else (41,112,156)))
        for y in range(125,240):
            d.line((0,y,165,y),(185 if night else 255)-min(74,y-125))
        rows = ([(139,11),(146,18),(154,24),(164,33),(172,39),(190,49),(230,61)],
                [(140,10),(147,14),(156,24),(162,30),(174,38),(190,52),(225,64)])[right]
    else:
        ridge = ([(0,95),(56,85),(94,91),(144,103),(165,107)],
                 [(0,114),(78,109),(116,98),(144,104),(165,106)])[right]
        _slope(d,ridge,61 if night else 167)
        d.rectangle((0,119,165,240),159 if night else 245)
        if right:
            # Tent camp rather than a duplicate line of bhunga huts.
            for x,y,w in ((84,124,10),(56,132,19),(113,129,14)):
                d.polygon([(x-w,y),(x,y-w-7),(x+w,y)],236,0)
                d.polygon([(x-4,y),(x,y-w),(x+6,y)],0)
                d.line((x,y-w-14,x,y-w),0)
        else:
            for x in range(22,130,19):
                d.line((x,122,x,115-x//6),0,2)
                d.line((x,115-x//6,x+19,112-x//6),0)
        rows = [(149,19),(155,29),(161,40),(175,50),(188,58),
                (205 if right else 214,69),(228 if right else 237,85)]
    _speckle(d,r,126,138 if death else 149,85,(104,157,215),19)
    # Join crystals at the heights of the salt seams at world x=0/399.
    previous = []
    for j,(y,w) in enumerate(rows):
        line = [(144,y)]
        while line[-1][0]>-w:
            x = line[-1][0]-w+r.randrange(-w//5,w//5)
            b = y+r.randint(-j,j)
            if death and len(line)%2:
                b -= 2+j*2
            line.append((x,b))
        for i,a in enumerate(line[:-1]):
            ends = [line[i+1]]
            if previous and i and (not death or i%2):
                ends.append(min(previous,key=lambda p:abs(p[0]-a[0])))
            if not i:
                ends.append((165,y+round((y-line[1][1])*21/w)))
            for b in ends:
                path = _rough(r,[a,b],3 if death else 14,1+j*.16)
                f.line(path,62 if death else 48 if j>3 else 135,1+j//2 if death else 1)
                f.line([(x,v-1-j//4) for x,v in path],211 if night else 255,1+j//3 if death else 1)
        previous = line


def _garden(d, f, r, key, right, night):
    from panorama import _cypress, _chalet
    from india_more import _teak
    if key=='gir':
        crest = ([(0,63),(76,99),(144,96),(165,98)],
                 [(0,117),(61,83),(144,101),(165,104)])[right]
        _slope(d,_rough(r,crest),82 if night else 182)
        for x in range(0,165,8):
            _grove(d,r,x,134,11,night)
        d.rectangle((0,138,165,240),77 if night else 191)
        _speckle(d,r,141,227,205,(0,97,255))
        if right:
            _teak(d,r,32,167,119,night)
            _teak(d,r,107,149,76,night)
        else:
            _teak(d,r,23,148,52,night)
            d.polygon([(0,186),(57,205),(83,234),(165,207),(165,240),(63,240)],233 if not night else 126)
        for x in range(0,166,4):
            _tuft(f,x,242,r.randint(21,81),6,171)
        return
    if key=='lombard':
        from lombard_art import _facade, _hydrangea
        d.rectangle((0,81,165,240),0)
        buildings = ([(1,75,60,128,0),(76,99,63,108,1)],
                     [(28,64,66,142,2),(105,93,51,106,0)])[right]
        for x,y,w,h,s in buildings:
            _facade(d,x,y,w,h,1,s,night,0)
        if right:
            _cypress(f,r,77,207,118,night)
        else:
            for j in range(12):
                f.line((39-j*4,180+j*6,68+j*5,180+j*6),217,2)
        for x in range(0,166,8):
            if right or not 17<x<89:
                _hydrangea(f,r,x,r.randrange(198,230),16,167)
        return
    if key=='hills':
        for j,tone in enumerate((177,133,65,16)):
            y = (117 if right else 87)+j*19
            edge = [(x,round(y+(19 if right else -14)*sin((x-144)*(.039+j*.006)))) for x in range(0,166,3)]
            _slope(d,_rough(r,edge),tone//2 if night else tone)
        d.rectangle((0,191,165,240),33 if night else 151)
        _speckle(d,r,192,240,62,(79,108,185),23)
        _truss(d,0,165,lambda x:184,7,13,night)
        for x in (31,83,135):
            d.line((x,189,x,240),0,7)
        if right:
            for x in range(0,123,9):
                _fir(f,r,x,220-x//3,r.randint(34,93),0,145)
        else:
            for x in range(4,106,20):
                _chalet(d,x,134+x//3,12,night)
        for x in range(116,166,9):
            _grove(f,r,x,165,19,night)
        return
    if key=='centralpark':
        from world_more import _lantern
        if right:
            _buildings(d,r,night,129,38,75,68,0,108,True)
        bank = ([(0,220),(52,229),(144,215),(165,217)],
                [(0,150),(46,153),(98,201),(144,217),(165,212)])[right]
        f.polygon([(0,123),(165,123)]+bank[::-1],0)
        for x in range(0,166,9):
            _grove(f,r,x,104 if right else 82+x//4,29,night)
        if right:
            _lantern(f,102,182,night)
        else:
            f.polygon([(0,157),(114,175),(0,181)],91 if night else 187)
            _cypress(f,r,58,192,142,night)
        for x,y in _rough(r,bank):
            f.line((x,y-6,x-4,y-r.randint(8,27)),164)
        return
    if key=='alamo':
        from urban_art import _victorian
        _buildings(d,r,night,126,64 if right else 14,56,76,0,165,True)
        d.rectangle((0,120,165,240),0)
        if right:
            for x,y,w,s in ((2,154,49,5),(54,156,45,3),(103,157,43,2)):
                _victorian(d,x,y,w,s,night)
        else:
            _cypress(d,r,40,181,130,night)
            _cypress(d,r,118,179,91,night)
            for x in range(0,166,9):
                _grove(d,r,x,142,17,night)
        y = 159 if right else 177
        b = y-6 if right else y+7
        height = 8 if right else 13
        d.polygon([(0,b),(144,y),(165,y),(165,y+height),(144,y+height),(0,b+height)],64 if night else 176)
        for k in (1,4,height):
            d.line([(0,b+k),(144,y+k),(165,y+k)],0 if k==4 else 255)
        return
    if key=='berkeley':
        edge = ([(0,107),(61,96),(95,103),(144,88),(165,94)],
                [(0,76),(51,41),(144,64),(165,70)])[right]
        _slope(d,edge,65 if night else 147,110)
        if right:
            _slope(d,[(0,102),(44,80),(165,105)],39 if night else 87)
            for x in (15,45,83,116):
                _chalet(d,x,109+x//7,18,night)
            _cypress(f,r,98,129,126,night)
        else:
            _cypress(f,r,130,146,111,night)
    elif key=='peaks':
        # Continue the East Bay ridge and the miniature span behind the hills.
        ridge=([(0,69),(21,78),(64,82),(96,77),(119,84),(144,91),(165,86)],
               [(0,82),(46,73),(77,79),(98,75),(120,82),(144,86),(165,82)])[right]
        _slope(d,ridge,75 if night else 163)
        d.line(ridge,184 if night else 0)
        d.rectangle((0,94,165,111),105 if night else 255)
        for _ in range(27):
            a,b=r.randrange(166),r.randrange(96,107)
            d.line((a,b,a+r.randrange(2,10),b),238 if night else 93)
        if right:
            for a in (74,107,140):
                d.line((a,85,a,103),0,2)
                d.line((a,85,a,92),237)
                d.line([(a+i,86+round(8*sin(i*3.14159/33))) for i in range(34)],0)
            d.line((72,96,165,96),0,2)
            d.line((72,95,165,95),255)
        _buildings(d,r,night,121,63 if right else 15,15,52,0,165)
    elif key=='griffith' and right:
        _slope(d,[(0,87),(63,50),(144,73),(165,79)],64 if night else 155)
    else:
        d.rectangle((0,125,165,240),0)
        _buildings(d,r,night,126,89 if right else 32,62,75,0,165,True)
        _buildings(d,r,night,144,34 if right else 100,57,59,0,165)
    # Distinct west and east shoulders for the city overlooks.
    edge = {
        'peaks': ([(0,151),(71,107),(144,111),(165,116)],[(0,80),(83,112),(144,117),(165,114)]),
        'berkeley': ([(0,168),(55,157),(144,137),(165,140)],[(0,115),(61,133),(144,112),(165,110)]),
        'griffith': ([(0,208),(64,194),(144,151),(165,148)],[(0,95),(55,109),(144,131),(165,137)]),
        'sutro': ([(0,152),(73,136),(144,116),(165,113)],[(0,92),(67,113),(144,123),(165,119)]),
    }[key][right]
    _slope(f,_rough(r,edge),0)
    for x,y in _rough(r,edge,6):
        if key!='peaks':
            _grove(f,r,x,y,11,night)
        for _ in range(8):
            b = r.randint(y+3,240)
            f.line((x,b,x+5,b-3),r.choice((54,105,168)))
    if key=='peaks':
        # Handrail returns at the west corner; the east end runs uphill.
        path = ([(0,156),(52,121),(144,136),(165,139)],
                [(0,124),(144,147),(165,150)])[right]
        for x,y in _rough(r,path,39,0):
            f.line((x,y,x,y+32),0,4)
            f.line((x,y,x,y+31),255)
        for j in (0,11):
            rail = [(x,y+j) for x,y in path]
            f.line(rail,0,5)
            f.line(rail,255)
    elif key=='sutro':
        _cypress(f,r,138,148,64,night)
        if right:
            _cypress(f,r,29,147,120,night)
        else:
            f.polygon([(0,196),(73,152),(91,155),(0,215)],211)
    elif key=='griffith' and right:
        f.polygon([(0,169),(87,149),(38,126),(75,128),(99,126),(48,129),(114,151),(0,181)],187)


def paint(d, f, r, key, right, night, sea):
    if key=='napa':
        _napa(d,f,r,right,night)
    elif key in _RANGES:
        _mountains(d,f,r,key,right,night,sea)
    elif key in ('muir','redwoods','sequoia'):
        _forest(d,f,r,key,right,night)
    elif key in ('joshua','deathvalley','kutch'):
        _desert(d,f,r,key,right,night)
    else:
        _garden(d,f,r,key,right,night)


def life(d, key, right, t, night, kind, options):
    # Local x reverses on the east plate: wind must keep moving in the
    # same world direction. Stagger gusts across the full 688-pixel span.
    sign = -1 if right else 1
    t *= 1.7 if kind in ('rain','storm') else 1
    if key in ('joshua','deathvalley','kutch'):
        for i in range(7 if right else 16):
            x = round((sign*t*(14+i%7)+37*i+right*81)%167)-17
            y = (151 if key=='joshua' else 130)+(i*29+right*13)%28
            d.line((x,y,x+6+i%11,y-1),217 if night or i%2 else 107)
    elif key in ('muir','redwoods','sequoia'):
        for i in range(16 if right else 23):
            x = (76 if right else 35)+i*37%55+round(6*sin(i+t*.54))
            y = 7+round((31*i+right*81+t*(3+i%4))%158)
            d.line((x,y,x+2,y-1),round(159+96*sin(t+i+right*4)))
    else:
        # Wind catches foliage on land; stray petals, snow or needles
        # drift across open space on the opposite side. Never root grass
        # in the lake, across the lift cable, or in the middle of a road.
        if key in ('napa','gir','griffith','sutro','alamo','berkeley','peaks') and not right:
            x0,y = (86,128) if key=='napa' else (12,227)
            for i in range(31):
                x = x0+(i*37)%52
                b = y+round(4*cos(i*13))
                a = x+round(4*sin(t*1.6-x*.07)+2*sin(i*12))
                h = (4 if key=='napa' else 10)+i%6
                d.line((x,b,a,b-h),0,2)
                d.line((a,b-h,a+1,b-h+3),145 if night else 227)
        else:
            for i in range(8 if right else 13):
                x = round((sign*t*(4+i%3)+i*53+right*38)%138)
                y = 89+round((23*i+t*(4+i%5)+right*19)%94)
                d.line((x,y,x+2,y+round(sin(t*2+i))),224 if night or i%3 else 0)
