"""A local, device-only departure plan. No calendar, account or geolocation."""
from dataclasses import dataclass, asdict, replace
from datetime import date, datetime, time, timedelta
from functools import lru_cache
import json
from math import ceil

from PIL import Image, ImageDraw
from california import SF, LOCATIONS, PREFS, BASE_STATIONS
from wallpaper import SIZE, font, label
import units

FILE = PREFS.with_name('departure.json')
RULES = ('Off', 'Once', 'Weekdays', 'Every day')
STATIONS = BASE_STATIONS


@dataclass(frozen=True)
class Trip:
    arrive: datetime
    leave: datetime

    def minutes(self, now):
        return ceil((self.leave.timestamp()-now.timestamp())/60)

    def cue(self, now, lead=30):
        return -300 < self.leave.timestamp()-now.timestamp() <= lead*60


@dataclass(frozen=True)
class Plan:
    hour: int = 9
    minute: int = 0
    travel: int = 30
    buffer: int = 10
    rule: int = 0
    station: int = 0
    once: str = ''

    def edit(self, row, direction):
        key=('hour','minute','travel','buffer','rule','station')[row]
        choices=(range(24),range(0,60,5),range(5,245,5),range(0,95,5),range(len(RULES)),STATIONS)[row]
        value=choices[(choices.index(getattr(self,key))+direction)%len(choices)]
        return replace(self,**{key:value},once='')

    def _trip(self, day):
        # On the spring DST gap, use the first valid local minute. On the
        # repeated hour use the first occurrence. Travel is elapsed time.
        target=datetime.combine(day,time(self.hour,self.minute),SF)
        for _ in range(61):
            arrive=datetime.fromtimestamp(target.timestamp(),SF)
            if arrive == target:
                break
            target+=timedelta(minutes=1)
        leave=datetime.fromtimestamp(arrive.timestamp()-60*(self.travel+self.buffer),SF)
        return Trip(arrive,leave)

    def next_trip(self, now, *, planning=False):
        if not self.rule:
            return None
        today=now.astimezone(SF).date()
        fixed=self.rule==1 and self.once
        for offset in range(8):
            day=date.fromisoformat(self.once) if fixed else today+timedelta(days=offset)
            if self.rule==2 and day.weekday()>=5:
                continue
            trip=self._trip(day)
            # A saved trip stays visible briefly after departure. A new trip
            # is always the next achievable one, with its date shown explicitly.
            grace=0 if planning else 300
            if trip.leave.timestamp()+grace>now.timestamp():
                return trip
            if fixed:
                break
        return None

    def committed(self, now):
        plan=replace(self,once='')
        if self.rule==1:
            target=plan.next_trip(now,planning=True)
            return replace(plan,once=target.arrive.date().isoformat())
        return plan

    def save(self, path=FILE):
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(asdict(self),indent=2)+'\n')
        tmp.replace(path)

    @classmethod
    def load(cls, path=FILE):
        try:
            obj=json.loads(path.read_text())
            p=cls(**obj)
            for row,v in enumerate((p.hour,p.minute,p.travel,p.buffer,p.rule,p.station)):
                if type(v) is not int:
                    return cls()
                p.edit(row,0)  # Validate against the same choices as the UI.
            if not isinstance(p.once,str):
                return cls()
            if p.rule==1:
                date.fromisoformat(p.once)
            return p
        except (OSError,TypeError,ValueError,OverflowError):
            return cls()


def clock(dt):
    return units.clock(dt)


def day_name(dt, now):
    days=(dt.date()-now.astimezone(SF).date()).days
    return ('Today','Tomorrow')[days] if days in (0,1) else dt.strftime('%a %b %-d')


def countdown(trip,now):
    m=trip.minutes(now)
    if m<=0:
        return 'Leave now'
    if m<=60:
        return f'In {m} min'
    return day_name(trip.leave,now)


def led_cue(pixels,trip,now,lead=30):
    if not trip or not trip.cue(now,lead):
        return pixels
    # Two outer lights ease from green to amber. Leave the rest to weather.
    p=max(0.,min(1.,1-(trip.leave.timestamp()-now.timestamp())/(lead*60)))
    color=[round(20+215*p),round(154-67*p),4]
    return [color,*pixels[1:-1],color]


def _header(d,title,right):
    d.ellipse((14,10,36,32),outline=255,width=2)
    d.line([(25,14),(25,21),(30,24)],255,2)
    label(d,(45,21),title,22,660,'lm')
    label(d,(386,21),right,15,610,'rm')
    for y in (40,181):
        d.line((14,y,386,y),255)


def _footer(d,left,center,right):
    for x,s,a in ((14,left,'lm'),(200,center,'mm'),(386,right,'rm')):
        label(d,(x,198),s,14,610,a)


def _finish(im):
    return im.point([0]*110+[255]*146,'1')


def editor(plan, now, row, error=False):
    im=Image.new('L',SIZE)
    d=ImageDraw.Draw(im)
    trip=plan.next_trip(now,planning=True)
    hint=f'{day_name(trip.leave,now)} {clock(trip.leave)}' if trip else 'Reminders off'
    _header(d,'Leave by' if now.tzinfo==SF else 'Leave by · PT', 'Save failed' if error else hint)
    fields=(('Arrive at',None),('Travel time',f'{plan.travel} min'),('Extra time',f'{plan.buffer} min'),
            ('Repeat',RULES[plan.rule]),('Arrival weather',LOCATIONS[plan.station][0]))
    for i,(name,value) in enumerate(fields):
        y=56+i*27
        label(d,(16,y),name,17,590,'lm')
        if i==0:
            # Hour and minute are independently selectable, including AM/PM.
            chunks=[(282,str(plan.hour%12 or 12),0),(301,':',-1),(322,f'{plan.minute:02}',1),
                    (363,'AM' if plan.hour<12 else 'PM',0)]
            if units.clock24():
                chunks=[(320,f'{plan.hour:02}',0),(339,':',-1),(360,f'{plan.minute:02}',1)]
            for x,s,j in chunks:
                if row==j:
                    d.rounded_rectangle((x-16,y-11,x+16,y+11),5,fill=255)
                d.text((x,y),s,0 if row==j else 255,font(16,660),anchor='mm')
        else:
            active=row==i+1
            if active:
                d.rounded_rectangle((211,y-11,386,y+11),6,fill=255)
            d.text((376,y),value,0 if active else 255,font(16,650),anchor='rm')
    _footer(d,'A Save','↑ ↓ Select    ↔ Edit','Tap Cancel')
    return _finish(im)


def status(plan,now,forecast):
    im=Image.new('L',SIZE)
    d=ImageDraw.Draw(im)
    trip=plan.next_trip(now)
    _header(d,'Leave by' if now.tzinfo==SF else 'Leave by · PT',RULES[plan.rule] if trip else 'Not set')
    if trip:
        label(d,(14,72),clock(trip.leave),39,650,'lm')
        label(d,(385,72),countdown(trip,now),20,630,'rm')
        day=day_name(trip.arrive,now)
        if day in ('Today','Tomorrow'):
            day=day.lower()
        label(d,(16,107),f'Arrive {day} at {clock(trip.arrive)}',18,620,'lm')
        label(d,(16,132),f'{plan.travel} min travel  +  {plan.buffer} min extra',16,540,'lm')
        info=LOCATIONS[plan.station][1]+'  ·  '+(forecast or 'Arrival forecast unavailable')
        size=16 if font(16,620).getlength(info)<369 else 14
        if font(size,620).getlength(info)>369:
            while font(size,620).getlength(info+'…')>369:
                info=info[:-1]
            info+='…'
        label(d,(16,161),info,size,620,'lm')
    else:
        label(d,(200,78),'When do you need to arrive?',23,650,'mm')
        label(d,(200,114),'Set your travel time and a buffer.',17,550,'mm')
        label(d,(200,141),'No calendar or location access needed.',16,540,'mm')
    _footer(d,'A Edit trip' if trip else 'A Set trip','↑ Golden Window','Tap Close')
    return _finish(im)


@lru_cache(maxsize=12)
def _strip(title,hint):
    im=Image.new('L',(400,37))
    d=ImageDraw.Draw(im)
    d.ellipse((14,10,30,26),outline=255,width=2)
    d.line([(22,13),(22,18),(26,20)],255,2)
    label(d,(38,18),title,17,660,'lm')
    size=14
    if font(size,600).getlength(hint)>167:
        size=12
    label(d,(385,18),hint,size,600,'rm')
    return _finish(im)


def reminder(frame,trip,now,forecast):
    title='Leave by '+clock(trip.leave.astimezone(now.tzinfo))
    hint=countdown(trip,now)
    if trip.minutes(now)>5 and forecast:
        # Keep the weather station and risk if the whole description won't fit.
        parts=forecast.split(' · ')
        if len(parts)>=4 and font(12,600).getlength(forecast)>167:
            forecast=' · '.join([parts[0],parts[1],parts[-1]])
        if font(12,600).getlength(forecast)<=167:
            hint=forecast
    frame.paste(_strip(title,hint),(0,177))
