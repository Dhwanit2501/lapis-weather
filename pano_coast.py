"""Outside-in plates for the strait and the nine coastal woodcuts.

The last control points are in the old picture: 144 is column 0 (399
on the right), 165 is column 21 (378). The two sides of a view share
neither silhouettes nor animation tracks. Leave the negative space clear.
"""
from math import sin

from global_art import _yacht
from india_art import _coping
from india_more import _coconut, _wall
from travel_art import _grove
from west_art import _granite, _rough, _tuft
from west_more import _palm, _scrub


def _ledge(d, ridge, bottom, tone):
    d.polygon(ridge + [(ridge[-1][0],bottom),(ridge[0][0],bottom)], tone)


def _shale(d, r, rim, foot, night):
    # Broken slabs with a long lit edge and a second, shorter fracture.
    # The rim follows the upper ledge, not the horizon.
    d.polygon(rim + foot, 0)
    for (x,y),(u,v) in zip(rim, rim[1:]):
        for a in range(x,u,10):
            b = round(y+(v-y)*(a-x)/(u-x))
            h = r.randint(23,56)
            offset = r.randint(6,24)
            slab = [(a,b+3),(a+8,b+4),(a+offset+8,b+h//2),
                    (a+offset+5,b+h//2-3),(a+offset+6,b+h),
                    (a+offset-3,b+h*2//3),(a+3,b+15)]
            d.polygon(slab,r.choice((48,78,139) if night else (48,139,185)))
            d.line(slab[1:4],208 if night else 255)
            d.line((a+3,b+8,a+offset,b+h//2),0)


def _gate(d, f, r, right, night):
    from panorama import _bay_city, _marin, CLEAR
    # Keep the tunnel and the cellhouse, re-cut the approaches. The main
    # cable is not parallel to the roadway. On the south side the two
    # strands cross the edge at 105 and 111, ABOVE the rail at 114.
    if right:
        _bay_city(d,f,r,night)
        f.rectangle((96,0,165,239),CLEAR)
        d.rectangle((113,0,165,155),CLEAR)
        _ledge(d,[(92,115),(114,106),(144,115),(165,123)],154,111 if night else 179)
        _ledge(d,[(97,128),(144,124),(165,132)],154,94)
        f.polygon([(81,192),(96,151),(109,130),(131,127),(144,134),
                   (165,139),(165,240),(82,240)],0)
        for x,y in [(95,156),(108,141),(121,136),(132,138)]:
            _grove(f,r,x,y,9,night)
        f.polygon([(93,112),(165,117),(165,133),(92,130)],0)
        f.line((93,110,165,115),0)
        for x in range(95,165,7):
            y = 119+round(.061*(x-144))
            f.line([(x,y+2),(x+3,y+5),(x+6,y+2)],255)
            f.line((x,y-5,x,y-2),0)
        for x in (96,106):
            f.rectangle((x-4,115,x+4,153),0)
            f.line((x-2,125,x-2,150),255)
        f.rectangle((91,102,101,157),0)
        f.line((94,105,94,136),255,2)
        f.line([(102,113),(126,110),(144,105),(165,99)],0)
        f.line([(117,115),(144,111),(165,107)],0,2)
        for x in range(117,166,9):
            f.line((x,112-round((x-117)*.24),x,118),0)
        f.line((93,113,165,118),255)
    else:
        _marin(d,f,r,night)
        d.rectangle((100,0,165,155),CLEAR)
        _ledge(d,[(100,98),(121,102),(144,114),(165,123)],154,111 if night else 179)
        d.polygon([(72,90),(100,98),(116,104),(100,122),(81,108)],111 if night else 179)
        _ledge(d,[(100,117),(119,123),(144,134),(165,138)],154,94)
        _ledge(d,[(100,133),(144,137),(165,139)],154,38)
        d.polygon([(96,139),(165,141),(165,146),(96,149)],0)
        d.line((105,142,165,139),0)
        for x in range(102,166,7):
            y = 143-round(.061*(x-144))
            d.line([(x,y+2),(x+3,y+5),(x+6,y+2)],255)
        d.polygon([(109,143),(115,135),(121,135),(125,143)],0)
        for y in (132,135):
            d.line([(117,136),(144,y),(165,y-5)],0)
        for x in range(124,166,5):
            d.line((x,136-round(.18*(x-124)),x,144),0)
        d.line([(96,139),(118,143),(144,142),(165,141)],255)
        f.polygon([(91,161),(113,147),(144,150),(165,157),(165,240),(91,240)],0)
        for x in range(110,164,5):
            y = 153+round(.23*(x-144))
            f.ellipse((x-4,y-3,x+4,y+4),0)


def _pacifica(d, f, r, right, night):
    from panorama import _stone, _cypress
    if not right:
        # The skerries peter out offshore. A navigation buoy marks the gap.
        for rock in ((12,163,52,27),(45,163,22,14),(66,162,14,6),(125,152,14,5)):
            _stone(f,*rock,night)
        return
    rim = [(0,85),(29,63),(52,61),(88,43),(115,55),(144,69),(165,79)]
    _shale(f,r,rim,[(165,181),(144,184),(100,193),(47,200),(0,214)],night)
    f.polygon([(94,82),(144,72),(165,80),(165,118),(144,142),(119,136),
               (114,147),(102,127),(91,131),(101,105)],128)
    f.line([(106,76),(130,86),(144,99),(165,119)],255,4)
    f.polygon([(119,98),(144,121),(154,140),(144,129),(125,121)],0)
    f.line([(0,212),(50,198),(99,191),(126,185),(144,183),(165,180)],255,4)
    _cypress(f,r,84,49,31,night)
    _cypress(f,r,52,65,23,night)


def _reyes(d, f, r, right, night):
    from panorama import _stone
    if not right:
        # Separate the distant Drakes Bay cape from the foreground reef.
        _ledge(d,[(0,119),(37,124),(63,134),(97,142)],142,83 if night else 174)
        for rock in ((40,191,57,48),(75,193,39,24),(99,195,17,9)):
            _stone(f,*rock,night)
        return
    # The stairway climbs to an observation platform. Match both rails,
    # the little flat landings and every fourth-pixel tread of _walk.
    rim = [(0,48),(41,54),(72,73),(98,77),(121,88),(144,102),(165,115)]
    _shale(f,r,rim,[(165,216),(144,216),(76,225),(0,230)],night)
    f.polygon([(88,95),(165,124),(165,148),(134,141),(90,133)],48)
    f.line([(101,101),(144,117),(165,125)],208,3)
    f.line([(103,138),(128,149),(165,152)],255)
    path = [(0,50),(44,50),(72,70),(94,70),(112,84),(122,84),(144,104),(161,114),(165,114)]
    for (x,y),(u,v) in zip(path,path[1:]):
        for off,ink,w in ((0,0,7),(0,255,4),(-11,0,3),(-11,255,1),(-6,255,1)):
            f.line((x,y+off,u,v+off),ink,w)
        for a in range(x,u,4):
            b = y+round((a-x)*(v-y)/(u-x))
            if (a-x)%8==0:
                f.line((a,b-11,a,b-1),0,2)
                f.line((a,b-11,a,b-1),255)
            if y!=v:
                f.line((a,b+1,a+2,b+1),0)
    f.line((24,35,24,49),0,3)
    f.rounded_rectangle((17,30,30,37),3,0)
    f.line((19,32,26,32),255)


def _bixby(d, f, r, right, night):
    from panorama import _cypress
    pale, mid = (115,86) if night else (185,139)
    if right:
        rim = [(0,90),(31,82),(55,67),(80,59),(96,40),(120,47),(144,63),(165,70)]
        road = [(0,106),(44,91),(80,76),(108,62),(123,66),(144,73),(165,81)]
        foot = [(165,240),(0,240)]
        _cypress(d,r,61,69,48,night)
        _cypress(d,r,28,86,35,night)
    else:
        rim = [(0,42),(32,33),(54,39),(84,26),(116,36),(144,50),(165,59)]
        road = [(0,80),(34,72),(53,68),(84,66),(119,69),(144,75),(165,80)]
        foot = [(165,189),(144,197),(97,218),(61,225),(0,240)]
    _shale(f,r,[(x,y+29 if right else y+51) for x,y in rim],foot,night)
    f.polygon(rim+[(x,y+(31 if right else 56)) for x,y in reversed(rim)],pale)
    f.line(rim,0,2)
    for off in (-11,10):
        f.line([(x,y+off) for x,y in road],0)
    f.line(road,255,6 if right else 10)
    if right:
        f.polygon([(98,182),(128,147),(137,121),(165,103),(165,130),(146,144)],0)
        for x in range(8,158,22):
            f.line((x,209-x//5,x+23,176-x//5),139)
        for x in range(0,86,6):
            _tuft(f,x,221,r.randint(24,59),-17,139)
    else:
        f.line(foot[:-1],pale,2)
        f.polygon([(96,88),(114,65),(144,90),(165,92),(165,99),(144,106),(112,112)],pale)
        f.polygon([(106,130),(144,113),(165,103),(165,128),(144,145),(119,149)],mid)
        f.polygon([(110,175),(144,158),(165,138),(165,153),(144,168)],pale)
        f.line(road,255,10)
        for x in range(0,97,8):
            _grove(f,r,x,99-x//8,7,night)


def _monterey(d, f, r, right, night):
    from panorama import _stone, _cypress
    if right:
        _ledge(d,[(0,95),(40,87),(88,99),(144,111),(165,115)],135,48 if night else 185)
        _ledge(d,[(0,111),(57,106),(93,117),(144,126),(165,132)],137,86 if night else 139)
        d.line((0,137,165,137),255)
        for x in range(0,62,6):
            _grove(d,r,x,113-x//9,6,night)
        for rock in ((10,161,48,29),(37,163,27,16),(89,155,15,8)):
            _stone(f,*rock,night)
    else:
        _ledge(f,[(0,86),(37,91),(50,102),(85,109),(97,117),(144,132),(165,142)],240,0)
        _cypress(f,r,39,99,68,night)
        for x in range(75,165,7):
            _tuft(f,x,92+round(.31*x),r.randint(7,17),7,139)
        f.line([(0,129),(46,125),(85,140),(144,146),(165,151)],255)
        for y in (158,184,211):
            f.line([(0,y),(31,y+7),(63,y-3),(115,y+13),(165,y+9)],139)
        # Cable railing along the Pebble Beach walk.
        for x in range(5,130,38):
            y = 126+x//4
            f.rectangle((x-3,y-36,x+3,y),0)
            f.line((x-2,y-34,x-2,y-3),255)
            if x<115:
                for h in (31,18):
                    f.line([(x,y-h),(x+16,y-h+11),(x+38,y-h+10)],255)


def _halfmoon(d, f, r, right, night):
    foam = 210 if night else 255
    if right:
        # Pitching lip has broken here. Taper the spent whitewater seaward.
        edge = [(0,178),(38,168),(61,151),(99,141),(144,141),(165,138)]
        d.polygon(edge+[(165,180),(94,186),(0,193)],foam)
        d.polygon([(0,185),(36,181),(73,184),(144,178),(165,178),
                   (165,196),(54,197),(0,201)],19 if night else 69)
        for x,y in _rough(r,edge,3,4):
            a = r.randint(4,10)
            d.ellipse((x-a,y-a,x+a,y+a),foam if r.randrange(5) else 136)
            d.arc((x-a,y-a,x+a,y+a),27,149,71)
    else:
        _ledge(d,[(0,99),(39,73),(76,61),(88,63),(144,79),(165,84)],114,22 if night else 90)
        for x in range(0,149,4):
            y = 62+round(abs(74-x)*.45)
            d.line((x,y+2,x-10,y+13),63 if night else 147)
        d.line((57,70,57,26),0,2)
        for y in (34,42,49):
            d.line((49,y,65,y),0,2)
        d.line([(34,79),(57,27),(81,67)],0)
        lip = [(0,159),(41,149),(86,148),(144,145),(165,144)]
        d.polygon(lip+[(165,182),(144,183),(0,194)],19 if night else 69)
        d.line(lip,foam,5)
        for x in range(12,155,6):
            d.line((x,169-x//12,x-9,179-x//12),147 if night else 181)
        for x in range(0,161,21):
            _granite(f,r,x,226-x//9,r.randint(33,62),r.randint(18,44),night)


def _mendocino(d, f, r, right, night):
    from panorama import _chalet, _cypress
    if not right:
        for rock in ((9,177,55,21),(41,181,47,60),(75,184,36,39),(130,193,28,13)):
            _granite(f,r,*rock,night)
        return
    ridge = [(0,118),(22,101),(58,98),(83,83),(108,85),(144,91),(165,93)]
    _cypress(d,r,123,95,43,night)
    _chalet(f,97,91,21,night)
    _chalet(f,44,104,16,night)
    # White steeple and open bell chamber.
    f.rectangle((51,60,70,99),121 if night else 242,0)
    f.rectangle((54,65,67,78),0)
    f.line((60,69,60,74),255,3)
    f.polygon([(47,60),(60,20),(74,60)],0)
    f.line((60,24,54,57),255)
    _ledge(f,ridge,240,9 if night else 55)
    f.line(ridge,111 if night else 191,5)
    for x,y in _rough(r,ridge,3,3):
        b = y+r.randrange(3,20)
        f.polygon([(x,b),(x-8,b+5),(x+13,b+r.randint(14,59))],r.choice((0,56,106) if night else (0,118,194)))
    _ledge(f,[(0,157),(36,169),(76,187),(144,197),(165,200)],240,0)
    for x in range(0,164,9):
        for y in (209,237):
            _tuft(f,x,y,r.randint(25,49),12,148 if night else 237)


def _malibu(d, f, r, right, night):
    if right:
        _ledge(d,[(45,118),(144,117),(165,117)],118,109 if night else 187)
        edge = [(0,238),(52,234),(144,217),(165,214)]
    else:
        ridge = [(0,77),(52,47),(86,31),(144,58),(165,64)]
        _ledge(d,ridge,118,109 if night else 187)
        for x,y in _rough(r,ridge,4):
            d.polygon([(x,y+3),(x+29,115),(x+42,117)],61 if night else 143)
        _ledge(d,[(0,96),(51,85),(74,69),(144,82),(165,86)],118,34 if night else 104)
        # Pier middle plate is cropped by twelve pixels regardless of tilt.
        for x in range(21,166,17):
            d.line((x,124,x-3,158),0,5)
            for a in (-14,14):
                d.line((x,124,x+a,146),0,2)
            d.line((x-2,125,x-5,156),178)
        d.rectangle((0,119,165,127),0)
        for x in range(6,166,7):
            d.line((x,111,x,120),0,2)
        for y in (111,114,120,124):
            d.line((0,y,165,y),229 if y>=120 else 0)
        edge = [(0,141),(61,160),(144,169),(165,171)]
    f.polygon(edge+[(165,240),(0,240)],97 if night else 220)
    f.line(edge,235 if night else 255,3)
    for x,y in _rough(r,edge,3):
        b = y+r.randint(6,56)
        f.line((x,b,x+r.randint(3,13),b+1),r.choice((39,149,230)))
    if not right:
        _palm(f,37,173,120,16)
        _palm(f,75,183,91,-5)
        for x in range(0,97,10):
            _tuft(f,x,183,31,-12,198)


def _carmel(d, f, r, right, night):
    from panorama import _cypress
    if right:
        edge = [(0,214),(29,210),(63,182),(97,195),(144,170),(165,178)]
        for rock in ((16,180,43,24),(36,175,33,38),(57,179,29,15)):
            _granite(d,r,*rock,night)
    else:
        _ledge(d,[(0,74),(33,65),(69,72),(111,96),(144,94),(165,88)],126,94 if night else 176)
        _ledge(d,[(0,85),(71,83),(105,94),(144,98),(165,99)],126,18 if night else 72)
        _cypress(d,r,40,89,47,night)
        _granite(d,r,132,143,57,21,night)
        edge = [(0,123),(40,128),(90,132),(144,155),(165,163)]
    _scrub(f,r,edge,night)
    for x,y in _rough(r,edge,12):
        _tuft(f,x,y+25,r.randint(17,42),-11 if right else 11,162 if night else 242)


def _somnath(d, f, r, right, night):
    if right:
        return  # The Arabian Sea and the fishing fleet, painted in life().
    _ledge(d,[(0,132),(65,119),(144,122),(165,122)],139,0)
    for x,h,a in ((12,56,12),(55,86,-19),(90,70,18),(129,45,9)):
        _coconut(d,x,136,h,a,night)
    _wall(d,48,97,111,138,187 if night else 238,11,night)
    for y in (137,141,145):
        _coping(d,0,165,y)
    f.polygon([(0,149),(165,149),(165,225),(144,232),(111,240),(0,240)],0)
    for _ in range(54):
        x,y = r.randrange(155),r.randint(150,204)
        w = r.randint(4,14)
        f.polygon([(x-w,y+2),(x-3,y-w//2),(x+w,y-1),(x+5,y+6)],r.choice((0,0,48)),113 if night else 164)
        f.line((x-w,y+2,x-3,y-w//2),255)


_PAINTERS = dict(gate=_gate, pacifica=_pacifica, reyes=_reyes, bixby=_bixby,
                 monterey=_monterey, halfmoon=_halfmoon, mendocino=_mendocino,
                 malibu=_malibu, carmel=_carmel, somnath=_somnath)


def paint(d, f, r, key, right, night, sea):
    _PAINTERS[key](d,f,r,right,night)


def _waves(d, key, t, night, kind):
    # Continue _foam and _water in screen space, including their phase.
    rough = kind in ('rain','storm')
    if key=='malibu':
        wind = {'storm':1.87,'rain':1.44,'snow':.83,'fog':.58}.get(kind,1.)
        for i in range(3):
            a = (i/3+t*.13*wind)%1
            for x in range(381,551,5):
                y = round(141+36*a+.057*x+2*sin(x*.047+a*4))
                b = y+round(2*sin(4*t*wind+(x+14)//5))
                u = 543-x
                d.line((u,b+2,u-7,y+4),22,2)
                d.line((u,b,u-9,y),203 if night else 255,1+int(4*a))
                d.line((u-1,b-3,u-4,y-4),233)
    else:
        for j in range(4):
            u = (t*(.16 if rough else .093)+j/4)%1
            pts = [(543-x,148+round(4+102*u*u+u*(6*sin(.064*x+j)+3*sin(.153*x-t))))
                   for x in range(380,551,5)]
            d.line(pts,0,3 if rough else 2)
            d.line([(x,b+2) for x,b in pts],255,1+round(3*u))


_BREAKS = {('gate',True):(49,228,29), ('pacifica',False):(26,164,21),
           ('pacifica',True):(87,195,37), ('reyes',False):(62,193,38),
           ('bixby',False):(112,213,22), ('monterey',True):(31,164,26),
           ('mendocino',False):(57,184,40), ('carmel',True):(42,176,28),
           ('reyes',True):(97,222,24), ('halfmoon',True):(78,149,43),
           ('halfmoon',False):(49,149,28), ('somnath',False):(123,236,19)}
_GRASS = {('gate',False):(13,107,186), ('bixby',True):(4,83,218),
          ('monterey',False):(78,132,146), ('mendocino',True):(20,131,212),
          ('malibu',False):(3,90,181), ('carmel',False):(5,74,148)}


def life(d, key, right, t, night, kind, options):
    from panorama import _breeze, _surf
    traffic = getattr(options,'traffic',True)
    if not getattr(options,'motion',True):
        t = 0
    rough = kind in ('rain','storm')
    track = key,right
    if track in _BREAKS:
        _surf(d,*_BREAKS[track],t*(2.3 if right else 1.7)+.6,night,rough)
    if track in _GRASS:
        _breeze(d,*_GRASS[track],t,night)
    if key=='gate':
        if right:
            if night or kind=='fog':
                d.line((72,136,80,136),round(180+75*sin(t*3)))
            if traffic:
                _yacht(d,35+round(17*sin(t*.18)),201,25,t,night)
        elif traffic:
            for j in range(3):
                x = 53+round((t*13+31*j)%94)
                y = 143-round(13*max(0,(102-x)/49)**1.4)
                d.rectangle((x-3,y-3,x+3,y),0)
                d.line((x-1,y-3,x+1,y-3),255)
                d.point((x+3,y-1),255)
    elif key=='pacifica' and not right:
        x = 96+round(3*sin(t))
        y = 173+round(2*sin(t*1.7))
        d.polygon([(x-6,y),(x,y-15),(x+6,y)],0)
        d.line((x-6,y-4,x+6,y-4),255,2)
        d.line((x-8,y,x+8,y),0,3)
        d.point((x,y-13),255)
    elif key in ('malibu','somnath') and right:
        if not (getattr(options,'water_motion',True) and getattr(options,'effects',True)):
            _waves(d,key,t,night,kind)
        if traffic:
            _yacht(d,68+round(26*sin(t*.12)),146 if key=='malibu' else 179,
                   31 if key=='malibu' else 47,t,night)


