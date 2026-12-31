"""Native-pixel side streets, approaches and waterfronts for panorama.

Coordinates count inwards, with the old picture edge at 144. Keep the
vanishing lines in the coordinates of the original painters until the last
step. In particular a rising span keeps rising on the *other* shore.
"""
from math import sin, cos, pi

from global_art import _yacht
from india_art import _arch, _chhatri, _coping, _dome, _palm, _tree
from india_more import _coconut, _spire, _teak, _wall
from travel_art import _buildings, _grove, _span, _truss
from world_more import _lantern


END = 165


def _bank(d, r, night, path, size=14):
    d.polygon(path+[(path[-1][0],240),(path[0][0],240)],0)
    for (x,y),(a,b) in zip(path,path[1:]):
        for u in range(x,a,size):
            _grove(d,r,u,y+(b-y)*(u-x)//(a-x),size,night)


def _steps(d, y, slope, pitch, night):
    for i in range(0,240-y+abs(slope)+1,pitch):
        a = y+i
        d.polygon([(0,a+slope),(END,a-slope//7),(END,300),(0,300)],0)
        d.line((0,a+slope+1,END,a+1-slope//7),171 if night else 255)


def _chain(d, x, y, spacing, sag, night):
    while x >= -spacing:
        d.rounded_rectangle((x-5,y,x+5,240),4,0,255)
        _coping(d,x-6,x+6,y+6)
        d.line([(x+i,y+10+round(sag*sin(i*pi/spacing))) for i in range(spacing+1)],0,3)
        x -= spacing


def _shops(d, f, r, key, right, night):
    # Match the outer bay and the pavement tangent at each street corner.
    cable = key == 'cable'
    if cable:
        d.rectangle((0,119,END,240),48 if night else 184)
        for _ in range(155):
            x,y = r.randrange(155),r.randrange(145,240)
            d.line((x,y,x+r.randrange(6),y+1),r.choice((0,255)))
        for y in (145,153,163,176,193,217):
            a = y-25 if right else y+11
            b = -13 if right else 13
            d.line((0,a+b,END,a-b//7),0,2)
            d.line((0,a+b+1,END,a+1-b//7),255)
        if right:
            for slope in (49,72,96):
                for dy,ink,w in ((0,0,6),(-1,255,2),(3,255,1)):
                    d.line((0,122+dy+slope*536/392,END,122+dy+slope*371/392),ink,w)
            d.polygon([(0,133),(END,133),(END,154),(0,170)],0)
            d.line((0,165,END,150),255,3)
            lots = [(132,166,80,149),(83,132,70,154),(28,83,44,159),(-4,28,62,164)]
        else:
            lots = [(109,166,85,131),(62,109,68,135),(-4,62,49,140)]
    else:
        d.rectangle((0,142,END,240),62 if night else 162)
        d.polygon([(0,142),(END,142),(END,209),(0,269)],0)
        for y in (209,217):
            d.line((0,y+51,END,y-7),255,2 if y==217 else 1)
        lots = ([(124,165,48,174),(97,124,27,183),(32,97,39,194),(-5,32,9,201)] if right
                else [(125,165,27,183),(69,125,59,193),(-4,69,18,206)])
    for x,z,y,b in lots:
        d.rectangle((x,y,z,b),0)
        d.rectangle((x+2,y+4,z-4,b-14),r.choice((56,89) if night else (181,224,255)))
        d.line((x-2,y+1,z+2,y+1),255)
        step = 8 if cable else 12
        for v in range(b-17,y+step+5,-step*2):
            for u in range(x+4,z-step,step):
                d.rectangle((u,v-step-3,u+step-3,v-1),0)
                if night and r.randrange(3):
                    d.rectangle((u+1,v-step-2,u+step-4,v-2),255)
                d.line((u,v-step,u+step-3,v-step),255)
            d.line((x,v,z,v),255)
            d.line((x,v+2,z,v+2),0,2)
        for u in range(x+3,z-3,7):
            d.rectangle((u,b-11,u+4,b-2),r.choice((113,236)))
            d.polygon([(u,b-16),(u+3,b-16),(u+1,b-11),(u-2,b-11)],255)
    if cable:
        a,b = (89,160) if right else (33,143)
        for v in (0,5):
            f.line([(0,63+v),(a,54+v),(117,71+v),(144,80+v),(165,83+v)],0)
            f.line((a-11,54+v,a+11,54+v),0,3)
        f.line((a,50,a,b),0,5)
        f.line((a-1,50,a-1,b),255)
        _lantern(f,39 if right else 104,b-2,night)
        if not right:
            _teak(f,r,58,154,59,night)
    else:
        x = 55 if right else 101
        for y in (70,108):
            f.polygon([(x-40,y-6),(x-25,y),(x,y-10),(x+25,y),(x+40,y-6),
                       (x+31,y+9),(x-31,y+9)],0)
            f.line([(x-37,y),(x-23,y+4),(x,y-5),(x+23,y+4),(x+37,y)],255)
            f.line((x-30,y+8,x+30,y+8),255)


def _alley(d, f, r, key, right, night):
    if key in ('cable','chinatown'):
        return _shops(d,f,r,key,right,night)
    # Project the eaves, screens and column plinths to the same eye point.
    old = key == 'oldcity'
    kyoto = key == 'kyoto'
    base = (214 if right else 225) if kyoto else 223 if old else 221
    d.rectangle((0,155,END,240),66 if night else 192)
    def foot(x):
        return base+round((144-x)*(.39 if old else .32))
    def top(x):
        return (68 if right else 61)-round((144-x)*.17) if kyoto else (92 if old else 105)-round((144-x)*.3)
    if not kyoto:
        d.rectangle((0,0,END,145),94 if night else 179)
        for x in range(-4 if right else 7,END,17 if old else 14):
            for y in range(-6,top(x)-15,28):
                d.rectangle((x,y,x+10,y+21),0)
                if old or (night and r.randrange(3)):
                    for i in (2,5,8):
                        d.line((x+i,y+2,x+i,y+18),246 if night else 161)
                d.line((x-2,y+23,x+13,y+23),255)
    d.polygon([(0,top(0)),(END,top(END)),(END,foot(END)),(0,foot(0))],0)
    for x in range(0,END,10 if kyoto else 8):
        d.line((x,top(x)+22,x,foot(x)-7),r.choice((255,189,125)),4)
    for dy in (0,20):
        d.line((0,top(0)+dy,END,top(END)+dy),0,11)
        d.line((0,top(0)+dy+4,END,top(END)+dy+4),255,2)
        for x in range(0,END,8):
            d.line((x,top(x)+dy-3,x+5,top(x)+dy+2),156)
    for x in range(13 if right else 37,END,65 if right else 58):
        y,b = top(x)+26,foot(x)-3
        d.line((x,y,x,b),0,13)
        d.line((x-3,y,x-3,b),255,2)
        if old:
            for v in (y,y+9,b-16,b-8):
                _coping(d,x-10,x+10,v,5)
            d.polygon([(x-25,y),(x+25,y),(x,y+21)],196,0)
    d.line((0,foot(0),END,foot(END)),255,2)
    if kyoto:
        for x in range(0,148 if right else 88,10):
            _grove(f,r,x,top(x)+r.randint(-5,17),19,night)
    elif old:
        x = 36 if right else 94
        _wall(f,x-26,x+26,top(x)+17,228,204,52,night)
        for i in range(-18,20,6):
            f.line((x+i,top(x)+51,x+i,226),132,2)
    elif right:
        for dy in (0,6,11):
            f.line([(0,12+dy),(55,37+dy),(97,64+dy),(144,62+dy),(165,54+dy)],0)
        f.line((54,18,54,240),0,8)
        f.line((52,21,52,240),255)


def _spans(d, f, r, key, right, night, sea):
    height = {'bay':28,'nyc':61,'river':84,'london':51,'sealink':52,'bigben':35}.get(key,44)
    _buildings(d,r,night,sea-1,91 if right else 31,height,83,0,END,True)
    if key not in ('sealink','ahmedabad'):
        _buildings(d,r,night,sea-1,22 if right else 112,height//2,68,0,END)
    d.rectangle((0,sea-3,END,sea),0)
    d.line((0,sea-2,END,sea-2),255)
    if key in ('nyc','bay'):
        bay = key == 'bay'
        def deck(x):
            u = 544-x if right else x-144
            return round(146-.105*u) if bay else round(142-.097*u)
        if bay:
            # The far tower at -21 and near steel tower at 436 are in the
            # original cable equation but outside its 400px framing.
            x,y,w,base = (80,77,28,188) if right else (123,118,5,154)
            for a in (x,x+w):
                _span(d,(-18,55 if right else 143),(a,y+2),10 if right else 7,deck,8,night)
                _span(d,(a,y+2),(172,95 if right else 134),5,deck,7,night)
            _truss(d,0,END,deck,15 if right else 5,9,night)
            for a in (x,x+w):
                d.line((a,y-3,a,base),0,9 if right else 3)
                d.line((a-3 if right else a-1,y,a-3 if right else a-1,base),255)
            for b in range(y+2,base-w,w+3):
                for p,q in ((b,b),(b,b+w),(b+w,b)):
                    d.line((x,p,x+w,q),0,3 if right else 1)
                d.line((x,b,x+w,b),255)
            _coping(d,x-7,x+w+7,base-6,8)
            if right:
                for x in range(18,146,23):
                    y = 157-round((144-x)*.29)
                    f.rectangle((x,y,x+8,y+22),0)
                    f.line((x+1,y+1,x+1,y+17),255)
                _steps(f,174,-42,24,night)
        else:
            if right:
                for dx in (0,32):
                    _span(d,(98-dx,67),(314-dx,51),35,deck,9,night)
                    d.rectangle((91-dx,64,105-dx,166),0)
                    for v in range(69,161,6):
                        d.line((93-dx,v,103-dx,v),194,3)
                d.polygon([(0,63),(83,63),(115,104),(115,157),(0,157)],0)
                _wall(d,0,99,104,155,174,31,night)
            else:
                for x in (14,76,119):
                    d.rectangle((x,149,x+8,159),0)
                    d.line((x+1,150,x+1,158),255)
            _truss(d,0,END,deck,9,11,night)
    elif key == 'london':
        for dy in (0,6):
            if right:
                _span(d,(91,134+dy),(280,57+dy),17,lambda x:134,9,night)
            else:
                _span(d,(96,132+dy),(255,69+dy),17,lambda x:134,9,night)
        _truss(d,0,END,lambda x:134,8,12,night)
        if right:
            _wall(d,0,68,116,159,123,23,night)
            _lantern(d,37,115,night)
        else:
            _truss(d,0,95,lambda x:134,8,12,night)
            for x in (17,61,86):
                d.rectangle((x,140,x+6,158),0)
                d.line((x+1,142,x+1,157),217)
            _spire(d,38,118,9,55,night)
        for x,y in ([(9,211),(82,193),(112,181),(135,187)] if right else [(36,180),(95,168),(144,173)]):
            f.rectangle((x-9,y,x+9,240),0)
            f.ellipse((x-9,y-3,x+9,y+2),189,0)
            f.line((x-9,y+6,x+9,y+7),255,2)
            for j in range(4):
                a = x+r.randint(-8,8)
                f.line((a,y+11,a,y+r.randrange(21,58)),112)
    elif key in ('paris','bigben'):
        paris = key == 'paris'
        if paris:
            pitch, pier, y, base, scale = 156,32,130,178,.0049
        else:
            pitch, pier, y, base, scale = 123,114 if right else 78,140,173,.006
        for x in (pier-pitch,pier):
            arc = [(x+i,base-round(scale*i*(pitch-i))) for i in range(pitch+1)]
            d.polygon(arc+[(x+pitch,y),(x,y)],0)
            d.line(arc,0,6)
            d.line(arc,255)
            for a,b in arc[::6]:
                d.line((a,b-3,a,y+7),147)
        d.rectangle((pier-7,y,pier+7,base+4),0)
        d.line((pier-5,y,pier-5,base),156,3)
        _lantern(d,pier,y,night)
        for b in (y,y+5):
            _coping(d,0,END,b,4)
        if paris:
            if right:
                _bank(f,r,night,[(0,211),(72,179),(165,188)],20)
                _teak(f,r,52,209,111,night)
            else:
                _steps(f,185,23,9,night)
                _lantern(f,57,187,night)
                for x in (10,64,114):
                    _wall(d,x-18,x+26,88+x//9,129,151,9,night)
                    d.polygon([(x-24,88+x//9),(x-16,74+x//9),(x+21,74+x//9),(x+31,88+x//9)],0)
        elif not right:
            _wall(d,0,121,100,138,231,11,night)
            for a in range(0,121,22):
                d.polygon([(a-4,101),(a,84),(a+4,101)],0)
    elif key == 'river':
        for x in range(-40 if right else -48,170,48):
            d.arc((x,131,x+48,193),180,360,0,6)
            d.arc((x,131,x+48,193),180,360,238,2)
            d.rectangle((x-3,139,x+3,154),0)
        _truss(d,0,END,lambda x:127,6,8,night)
    elif key == 'ahmedabad':
        for b in range(144,160,3):
            _coping(d,0,END,b)
        bays = [(9,98),(56,81),(111,73),(180,81)] if right else [(0,113),(36,92),(106,101),(175,83)]
        for (x,y),(a,b) in zip(bays,bays[1:]):
            mid = (a+x)//2
            d.polygon([(x,y),(a,b),(mid,128)],r.choice((180,235,88)),0)
            d.polygon([(x,y),(mid+7,112),(mid-8,93)],0)
            for u,v in ((x,y),(a,b)):
                for z in (mid,x+a-u):
                    d.line((u,v,z,135),0,4)
                    d.line((u,v,z,135),255,2)
        d.line((0,124,END,124),0,2)
        _truss(d,0,END,lambda x:133,7,14,night)
        _steps(f,221 if right else 201,-5 if right else -19,6,night)
        if not right:
            _bank(f,r,night,[(0,203),(91,180),(165,204)],21)
    else:  # Worli approach, beyond the last fan of stays
        _coping(d,0,END,131,7)
        for x in range(4 if right else 6,165,23):
            d.line([(x,131),(x,119),(x+5,119)],0)
        _steps(f,200,24 if right else -12,35,night)
        for x in range(2,170,19):
            y = 194+r.randrange(-16,15)+round((144-x)*(.13 if right else -.08))
            f.ellipse((x-19,y+6,x+19,y+43),0)
            for j in range(3):
                u = x+j*2*pi/3
                a,b = x+round(16*cos(u)),y+round(16*sin(u))
                f.line((x,y,a,b),0,14)
                f.line((x-4,y,a-4,b),196,3)
                f.ellipse((a-6,b-4,a+6,b+4),70,255)
    if key in ('ahmedabad','sealink'):
        for x in range(15 if right else 7,164,53 if right else 69):
            d.polygon([(x-12,137),(x+12,137),(x+4,146),(x+4,sea+3),(x-4,sea+3),(x-4,146)],0)
            d.line((x-2,142,x-2,sea),255,2)
    if key in ('nyc','river'):
        _chain(f,165 if right else 144,205,42,8,night)
        _bank(f,r,night,[(0,172 if right else 235),(57,201 if right else 226),(165,219)],21)


def _ghats(d, f, r, key, right, night, sea):
    stone = 90 if night else 254
    if key == 'taj':
        d.rectangle((0,143,END,240),48 if night else 142)
        _wall(d,0,END,134,155,stone,11,night)
        if not right:
            _wall(d,11,79,79,151,stone,19,night)
            _coping(d,7,83,78,6)
            _arch(d,45,92,19,151,0)
            _arch(d,45,97,14,151,stone)
            _arch(d,45,102,12,151,0)
            for a in (15,73):
                _chhatri(d,a,66,11,night)
        for x in range(0,170,12):
            _tree(d,r,x,r.randint(136,152),16,night)
        if right:
            _chhatri(d,99,115,15,night)
        for x in range(6 if right else 34,137,49 if right else 63):
            f.ellipse((x-15,109+x//3,x+15,214+x//6),0)
            f.line((x-6,152+x//4,x-6,192),122,2)
            _coping(f,x-20,x+20,213+x//6,6)
        return
    road = not sea
    base = {'gateway':153,'amritsar':137,'varanasi':139 if not right else 141,
            'bengaluru':154,'jaipur':172}.get(key,146)
    if road:
        jaipur = key == 'jaipur'
        d.rectangle((0,base,END,240),76 if night else 205 if jaipur else 118)
        for b in ((181,200,219) if jaipur else (181,207)):
            d.line((0,b,END,b),0,2)
            d.line((0,b+1,END,b+1),255)
    if key in ('udaipur','varanasi'):
        d.polygon([(0,94 if right else 114),(47,86),(114,96),(165,112),(165,base),(0,base)],60 if night else 169)
    open_side = (right and key in ('varanasi','gateway')) or (not right and key=='udaipur')
    end = 96 if open_side else END
    step = 32 if right else 41
    for x in range(-3,end,step):
        a = min(x+step,end)
        top = r.randint(100,119) if open_side or key=='amritsar' else r.randint(74,114)
        if key == 'jaipur':
            top = r.randint(89,116)
        if r.randrange(3) and a-x>22:
            if key=='varanasi':
                _spire(d,x+14,top,11,r.randrange(24,51),night)
            else:
                _chhatri(d,x+14,top-10,10,night)
        while top<base-23:
            _wall(d,x,a,top,top+19,stone,11,night)
            top+=19
        _wall(d,x,a,min(top,base-13),base,stone,11,night)
    _coping(d,0,END,base-2,5)
    if key == 'amritsar':
        if right:
            _wall(d,24,64,65,125,stone,10,night)
            _dome(d,44,66,20,night)
            _arch(d,44,84,10,123,0)
        else:
            _tree(d,r,53,126,34,night)
            _tree(d,r,86,126,20,night)
        _wall(d,0,END,120,136,stone,10,night)
        d.rectangle((0,137,END,147),36 if night else 181)
        if not right:
            d.rectangle((0,137,END,144),0)
            for a in range(0,END,7):
                d.line((a,138,a-1,143),255,2)
        _chain(f,149 if right else 136,177,59,16,night)
        f.polygon([(0,161 if right else 179),(94,183),(144,189),(165,200),(165,240),(0,240)],stone,0)
        for y in (200,222):
            f.line((0,y,134,y+8),0,2)
    elif road:
        x = 43 if right else 108
        _teak(f,r,x,base+5,72 if right else 58,night)
        if jaipur:
            _coping(f,x-22,x+22,178,8)
        else:
            _bank(f,r,night,[(0,217),(87,226),(165,221)],13)
            for a in range(0,166,12):
                _grove(d,r,a,158,9,night)
            _coping(d,0,END,176)
    elif key == 'udaipur':
        _palm(d,60 if right else 93,143,73,night)
        for x in range(0,164,29):
            y = 187+round((x-144)*(.13 if right else -.16))
            d.rectangle((x,y,x+7,240),0)
            d.arc((x,y-14,x+36,y+24),180,360,0,7)
        for x in range(0,176,13):
            _grove(f,r,x,172+round((x-144)*(.13 if right else -.16)),15,night)
    elif key == 'gateway':
        for y in range(153,168,4):
            _coping(d,0,END,y)
        if right:
            _palm(d,93,151,72,night)
            _palm(d,138,156,54,night)
        else:
            _dome(d,64,87,23,night)
            _wall(d,42,86,87,151,stone,11,night)
        _chain(f,157 if right else 135,210,49,8,night)
        _steps(f,229,-21 if right else 7,9,night)
    elif not right:
        for y in range(138,202,4):
            _coping(d,0,END,y,4)
        for a in (25,99):
            d.line((a,135,a-28,200),0,11)
            d.line((a,135,a-28,200),255)
        f.line((0,201,165,201),0,7)
        for a in (124,159):
            f.line((a,147,a-8,221),0,5)
            f.line((a+1,147,a-7,221),255)
    else:
        _teak(d,r,87,139,47,night)


def _canal(d, f, r, key, right, night):
    if key == 'santorini' and not right:
        d.polygon([(0,71),(34,86),(47,82),(92,121),(165,104),(165,132),(0,132)],54 if night else 162)
        _coping(d,0,END,127,5)
        for x in range(0,56,18):
            _wall(d,x,x+18,52+x,93+x//2,235,8,night)
        return
    end = 150 if key == 'amsterdam' else 196 if key == 'venice' else 240
    step = 44 if right else 34
    for x in range(-4,161,step):
        y = r.randint(29,75) if key != 'santorini' else r.randint(82,144)
        wall = 79 if night else (r.choice((68,194,244)) if key=='amsterdam' else 255)
        d.rectangle((x,y,x+step,end),wall,0)
        if key=='amsterdam':
            for i in range(4):
                d.rectangle((x+4*i,y-5*i,x+step-4*i,y-5*i+5),wall,0)
        else:
            _coping(d,x-1,x+step,y)
        for a in range(x+9,x+step,14):
            for b in range(y+8,end-12,24):
                _arch(d,a,b,4,b+14,0)
                d.line((a,b+4,a,b+12),255 if night else 95,2)
                d.line((a-5,b+16,a+5,b+16),0)
    if key=='amsterdam':
        _teak(d,r,107 if right else 34,151,89,night)
        d.polygon([(0,157),(165,141),(165,230),(72,240),(0,240)],0)
        for i in (0,8,13):
            d.line((0,157+i,165,141+i),255)
        for a in range(0,166,8):
            y = 157-a//10
            d.line((a,y,a,y+8),255)
        _lantern(f,67 if right else 122,151,night)
    elif key=='venice':
        d.polygon([(0,191),(160,173),(160,181),(0,239)],0)
        d.line((0,239,165,176),0,6)
        for x in ((32,63) if right else (76,122)):
            y = 240-x//3
            f.line((x,y-93,x,y),0,16)
            for b in range(y-80,y,16):
                f.line((x-7,b,x+7,b-9),255,6)
            f.ellipse((x-8,y-98,x+8,y-82),0)
    else:
        _bank(f,r,night,[(0,219),(96,197),(165,184)],23)


def _islands(d, f, r, key, right, night, sea):
    if key=='unity':
        d.polygon([(0,54 if right else 114),(58,74),(105,95),(165,112),(165,sea),(0,sea)],54 if night else 157)
        if not right:
            for x in range(0,170,13):
                d.polygon([(x,102+x//13),(x+9,103+x//13),(x+14,155),(x+4,155)],0)
                d.line((x+3,104+x//13,x+7,153),255,3)
        _bank(f,r,night,[(0,120 if right else 190),(74,155),(165,162)],17)
        _teak(f,r,47 if right else 88,176,83,night)
        return
    if key=='goa' and not right:
        _wall(d,0,END,98,134,174,11,night)
    elif key=='maldives' and not right:
        for x in (8,69,128):
            d.polygon([(x-36,76),(x,44),(x+36,76)],0)
            for i in range(-24,25,6):
                d.line((x+i//4,59,x+i,74),152)
            for i in range(-27,30,6):
                d.line((x+i,76,x+i,114),0,5)
            _coping(d,x-31,x+31,114,6)
            for a in (x-21,x+19):
                d.line((a,119,a,131),0,4)
    else:
        end = END if key=='kerala' else 84 if key=='maldives' else 46
        for x in range(0,end,14):
            _tree(d,r,x,sea-4,16,night)
        d.rectangle((0,sea-6,end,sea),0)
        for x in range(9,end,43 if right else 54):
            _coconut(d,x,sea,r.randint(38,69),r.randint(-19,21),night)
    if key=='kerala':
        path = [(0,155 if right else 184),(92,159 if right else 176),(165,178)]
        d.polygon(path+[(165,184),(94,193),(0,201)],0)
        for a,b in path:
            _grove(d,r,a,b,21,night)
        _grove(f,r,40 if right else 39,181,17,night)
        _coconut(f,88 if right else 39,184,124,15 if right else -21,night)
        return
    beach = 137 if key=='goa' and not right else 212 if key=='goa' else 182
    path = [(0,beach-27),(77,beach-13),(165,beach+4)]
    f.polygon(path+[(165,240),(0,240)],91 if night else 243)
    f.line(path,0)
    f.line([(a,b+3) for a,b in path],255,2)
    for _ in range(89):
        x,y = r.randrange(149),r.randrange(beach+6,239)
        f.line((x,y,x+3,y),92)
    _coconut(f,86 if right else 29,beach+24,123 if right else 91,-35 if right else 50,night)
    for x in range(10 if right else 54,166,17):
        _grove(f,r,x,beach+14+x//9,15,night)


def _pier(d, f, r, key, right, night, sea):
    if key=='palace':
        _buildings(d,r,night,139,81 if right else 19,45,82,0,END,True)
        for x in range(12 if right else 53,166,28):
            d.rectangle((x,91,x+11,139),224,0)
            d.line((x+8,95,x+8,137),0,4)
            _coping(d,x-4,x+15,91)
        _coping(d,12 if right else 53,END,83,9)
        for x in range(0,170,13):
            _grove(d,r,x,132,16,night)
        _teak(f,r,120 if right else 16,142,75 if right else 101,night)
        _coping(d,0,END,141)
        return
    if key=='rock' or (key=='wharf' and not right):
        if key=='rock':
            end = 107 if right else 78
            d.polygon([(0,83 if right else 110),(41,102),(end,132),(0,132)],59 if night else 183)
            _buildings(d,r,night,132,51,24,46,0,end-17,True)
            if right:
                _coping(d,0,91,126,5)
                _lantern(d,69,126,night)
            return
        for x in (11,44,85,125):
            y = r.randint(64,93)
            d.line((x,y,x,128),0,2)
            d.line([(x-24,126),(x,y),(x+19,126)],0)
            d.polygon([(x-26,125),(x+21,125),(x+15,134),(x-18,134)],255,0)
            d.line((x-12,129,x+10,129),0,2)
        return
    if key=='boardwalk' and not right:
        track = [(0,78),(35,64),(74,85),(109,121),(165,114)]
        for (a,b),(x,y) in zip(track,track[1:]):
            for i in range(a,x,9):
                u = b+(i-a)*(y-b)//(x-a)
                d.line([(i,u),(i,154),(i+10,u+7)],0)
            d.line((a,b,x,y),0,3)
            d.line((a,b,x,y),255)
    else:
        for a in (0,55,110):
            y = sea-r.randint(30,48)
            d.rectangle((a,y,a+55,sea),211,0)
            d.polygon([(a-3,y),(a+27,y-17),(a+58,y)],255,0)
            d.ellipse((a+24,y-11,a+30,y-5),0)
            for x in range(a,a+54,6):
                d.line((x,y+2,x,sea-3),0,4)
                d.line((x,y+3,x-3,y+11),255,3)
    if key=='boardwalk':
        _palm(d,71 if right else 107,155,91 if right else 63,night)
    for x in range(0,166,14):
        d.line((x,sea-3,x,sea+7),0,4)
    _coping(d,0,END,sea-5,6)


def _metro(d, f, r, key, right, night, sea):
    base = sea or (153 if key=='sanjose' else 190)
    high = key in ('city','dubai','hongkong','singapore')
    _buildings(d,r,night,base-4,41 if right else 76,114 if high else 69,80,0,END,True)
    _buildings(d,r,night,base-1,89 if right else 27,89 if high else 51,72,0,END)
    _coping(d,0,END,base-6,6)
    if key=='sanjose':
        d.rectangle((0,153,END,240),78 if night else 142)
        for y in (155,169,185,199):
            _coping(d,0,END,y)
        _bank(f,r,night,[(0,193 if right else 220),(91,204),(165,194)],17)
    elif not sea:
        for x in range(0,165,30):
            d.rectangle((x,190,x+30,240),72 if night else 196,0,2)
            for y in (210,222):
                for a in range(x+4,x+24,7):
                    d.rectangle((a,y,a+4,y+6),255 if night else 0)
        _truss(d,0,END,lambda x:168,11,13,night)
        for x in range(21 if right else 42,166,55):
            d.rectangle((x,177,x+10,207),0)
            d.line((x+2,181,x+2,208),189)
        for x in range(0,170,13):
            _grove(f,r,x,184+r.randrange(12),13,night)
    elif key=='mumbai' and right:
        for factor,tone in ((.79,148),(.73,255),(.69,31 if night else 126),(.4,255),(.38,0),(.34,65 if night else 198)):
            curve = [(x,round(135+factor*(1+.000006*(424-x)**3))) for x in range(166)]
            f.polygon(curve+[(165,134),(0,134)],tone)
        _coconut(f,66,192,126,22,night)
    elif key=='hongkong':
        _chain(f,136 if right else 126,187,69,17,night)
        if right:
            _lantern(f,51,208,night)
    elif key=='sydney':
        if not right:
            _truss(d,0,END,lambda x:117,10,8,night)
            for x in (38,114):
                d.rectangle((x,117,x+11,155),0)
                d.line((x+2,117,x+2,148),255)
        _steps(f,191 if right else 186,-28 if right else -55,15,night)
        if right:
            _lantern(f,75,180,night)
    elif key=='dubai':
        for x in range(0,170,14):
            _grove(f,r,x,189+x//20 if right else 222-x//5,14,night)
    elif key=='singapore' and right:
        _steps(f,173,-16,9,night)
    elif key in ('sandiego','oakland'):
        if key=='sandiego' and right:
            _truss(d,0,END,lambda x:round(93+x*.15),8,11,night)
            for x in range(4,166,28):
                d.line((x,100+x*.15,x,133),0,5)
        _bank(f,r,night,[(0,159 if right else 209),(82,178),(165,191)],18)
    if key in ('dubai','sanjose','sandiego','oakland'):
        for x,h in ([(33,104),(94,139)] if right else [(68,113)]):
            root = 212 if key=='dubai' and not right else 188
            _coconut(f,x,root,h,-16 if right else 29,night)


def paint(d, f, r, key, right, night, sea):
    from panorama import _STREET, _PALACES, _BRIDGES
    if key in _STREET:
        _alley(d,f,r,key,right,night)
    elif key in _BRIDGES:
        _spans(d,f,r,key,right,night,sea)
    elif key in _PALACES:
        _ghats(d,f,r,key,right,night,sea)
    elif key in ('santorini','amsterdam','venice'):
        _canal(d,f,r,key,right,night)
    elif key in ('goa','kerala','maldives','unity'):
        _islands(d,f,r,key,right,night,sea)
    elif key in ('wharf','rock','boardwalk','palace'):
        _pier(d,f,r,key,right,night,sea)
    else:
        _metro(d,f,r,key,right,night,sea)


def life(d, key, right, t, night, kind, options):
    if key in ('tokyo','kyoto','chinatown'):
        wind = 5 if kind in ('rain','storm') else 2
        hooks = [(32,62),(102,73)] if right else [(77,77)]
        for x,y in hooks:
            if key=='tokyo':
                y += 49
            a = x+round(wind*sin(t*1.6+x))
            d.line((x,y,a,y+21),0,2)
            d.ellipse((a-13,y+17,a+13,y+54),255 if night else 211,0,2)
            for b in range(y+25,y+51,5):
                d.line((a-10,b,a+10,b),95)
            _coping(d,a-6,a+6,y+52)
            d.line((a,y+55,2*a-x,y+65),0,2)
    elif key in ('amsterdam','venice') and right:
        d.line([(0,61),(52,79),(98,84),(138,76)],0,2)
        for x in (24,49,81,99):
            y = 61+round(23*sin(x*.019))
            a = x+round(6*sin(t*1.7+x*.02))
            d.polygon([(x,y),(x+13,y+2),(a+13,y+20),(a,y+18)],219,0)
            d.line((a+1,y+15,a+12,y+17),0)
    elif getattr(options,'traffic',True):
        if key in ('rock','boardwalk') or (key in ('wharf','bay','mumbai','singapore','santorini') and not right):
            _yacht(d,(44 if right else 82)+round(23*sin(t*.17)),206 if right else 183,37 if right else 24,t,night)
        elif key in ('cable','sanjose','bengaluru','jaipur') and right:
            x = round((t*12+47)%175)-20
            y = 171-x//10 if key=='cable' else 169 if key=='sanjose' else 198
            d.rounded_rectangle((x-12,y-10,x+12,y),3,0,255)
            d.rectangle((x-8,y-14,x+6,y-7),0,255)
            for a in (x-7,x+7):
                d.ellipse((a-3,y-3,a+3,y+3),0,255)
