"""Translate presented weather frames into small, anonymous sound cues.

No I/O, random scheduling, or sample generation on the display path. Only
confirmed frames can trigger an impact or flash. No station/name goes to audio.
"""
from dataclasses import dataclass
from typing import NamedTuple
from rainfall import RAIN_SAMPLES, rate_for
from storm_depth import depth
from weather_effects import strike_at


class Demo(NamedTuple):
    label: str
    scene: int
    step: int
    sample: object = None


TOUR = (Demo('Drizzle',1,5,RAIN_SAMPLES[0]),Demo('Heavy rain',8,5,RAIN_SAMPLES[2]),
        Demo('Thunderstorm',0,6),Demo('Ocean waves',3,0),Demo('Redwood forest',5,0),
        Demo('Summer night',18,1))

# Profiles are keyed by art, not by a forecast station. Local sketches only
# pass the scene family (not their city seed) to the planner.
_SURFACES = ('metal','roof','roof','water','stone','leaves','metal','road','metal',
             'road','water','stone','stone','water','water','roof','water','stone','leaves','water')
_DEST = {'nyc':6,'london':6,'mumbai':19,'ahmedabad':13,'fuji':10,'tokyo':15,
         'city':9,'river':13,'hills':18,
         'alps':10,'paris':7,'venice':13,'sydney':16,'iceland':4,'dubai':9,
         'gateway':16,'unity':13,'oldcity':15,'taj':13,'udaipur':13,'kutch':9,
         'joshua':9,'deathvalley':9,'shasta':11,'halfmoon':3,'mendocino':4,'sequoia':5,
         'amritsar':13,'varanasi':13,'jaipur':15,'kerala':10,'goa':19,
         'kashmir':10,'sealink':6,'bengaluru':1,'somnath':4,'gir':18,
         'centralpark':1,'bigben':7,'kyoto':13,'santorini':17,'singapore':6,
         'fjords':12,'hongkong':6,'rockies':10,'amsterdam':13,'maldives':3,
         'lakeshasta':10,'sandiego':16,'griffith':9,'malibu':3,'redwoods':5,
         'carmel':17,'sanjose':7,'oakland':6,'berkeley':9,'mammoth':10,
         'obelisco':7,'colon':1,'puertomadero':13,'iguazu':11,'mendoza':18,
         'lanin':10,'aconcagua':10,'laslenas':10,'cardones':9,'peritomoreno':10,
         'ushuaia':4,'valdes':3,'ischigualasto':18,'bariloche':10,'ibera':13}
_COAST = (0,3,4,6,12,14,16,17,19)
_TOWN = (0,1,2,6,7,8,9,13,15,16,19)
# Bridge decks and city streets keep the approved urban rain bed. Coasts,
# exposed mountain slopes and enclosed woodland have distinct reflections.
_PROFILES=('urban','urban','open','water','water','forest','urban','urban','urban',
           'open','water','open','water','water','water','urban','water','water','open','water')


def blocked(o, hour, low_power):
    if not o.sound:
        return 'Sound off'
    if low_power:
        return 'Battery saver'
    if o.quiet_at(hour):
        return 'Quiet hours'
    if not (o.wallpaper_volume or o.weather_volume):
        return 'Both volumes at 0%'
    if not ((o.weather_volume and (o.rain_audio or o.thunder)) or
            (o.wallpaper_volume and (o.nature_audio or o.city_audio))):
        return 'All layers off'
    return ''


@dataclass(frozen=True)
class Cue:
    scene: int
    kind: str
    period: str
    hour: int
    speed: float
    rate: float
    wet: float
    phase: float
    exposure: object = None
    demo: bool = False
    tour: bool = False
    destination: str = ''
    fog: float = 0.
    severe: bool = False
    source: object = None  # only compared locally; never serialized


def frame(index,view,kind,period,wall,weather,phase,exposure,story=None,demo=False,tour=False):
    dest = view.key.partition(':')[0] if view else ''
    scene = _DEST.get(dest,index)
    rate = exposure.rate if exposure else (rate_for(weather) if weather and kind in ('rain','storm') else 0.)
    wet = exposure.wet if exposure else getattr(weather,'wet',0.)
    speed = max(abs(getattr(weather,'wind',None) or 0),getattr(weather,'speed',None) or 0)
    if demo:
        speed = {'storm':39,'rain':min(25,3+rate*2.2),'snow':12,'fog':6,'sun':7,'moon':4}.get(kind,12)
    elif story:
        speed *= story.breeze
    fog=getattr(weather,'fog',0.) or 0.
    # Don't let a brief lull in the animated drops unmute a severe report.
    severe=(getattr(weather,'code',None) in (65,67,75,82,86,95,96,99) or
            (demo and kind=='rain' and exposure is not None and exposure.gain>=.99))
    return Cue(scene,kind,period,wall.hour,speed,rate,wet,phase,exposure,demo,tour,dest,fog,severe,
               getattr(weather,'station',None))


def landscape_gain(c):
    """Physical masking follows the visible weather, not the speaker setting."""
    if c.severe or c.kind=='storm' or c.speed>=45 or c.rate>=7.5:
        return 0.
    wind=min(1.,(45-c.speed)/25)
    fog=max(c.fog,.75 if c.kind=='fog' else 0.)
    gain=min(wind,1-.68*min(1.,fog))
    if c.kind=='snow':
        gain=min(gain,.24)
    if c.kind=='rain' or c.rate>0:
        # Keep a trace of coastline in drizzle, not a competing surf track.
        gain=min(gain,.41*(1-c.rate/7.5)/(1+.65*c.rate))
    return gain


def calm_weather(c):
    return (not c.severe and not c.rate and c.kind not in ('rain','storm','snow','fog')
            and c.fog<.45 and c.speed<25)


def mix(c,o,recovery=None,stable=None):
    i=c.scene
    wet=c.rate>0 or c.kind in ('rain','storm')
    dark=c.period in ('night','twilight')
    late=dark and (c.hour>=23 or c.hour<5) and not c.tour
    light={'dawn':.65,'morning':1.,'afternoon':.9,'sunset':.72,'twilight':.55,'night':.38}[c.period]
    light=.12 if late else light
    activity={'dawn':.24,'morning':1.,'afternoon':.83,'sunset':.59,'twilight':.32,'night':.16}[c.period]
    if late:activity=.045
    wind=min(1.,c.speed/47)
    wind=max(wind,{'cloud':.14,'partly':.10,'fog':.045,'storm':.45,'sun':.055}.get(c.kind,0.))
    if not wet:
        wind*=.43+.57*light
        # A still afternoon needs no continuous wind generator.
        if c.kind not in ('fog','snow') and c.speed<10:
            wind*=max(0.,(c.speed-5)/5)
    if c.kind=='snow':
        wind*=.44
    if not wet and c.kind not in ('snow','fog') and c.speed<15:
        # Suppress low-level simulated air underneath clearer recorded beds.
        wind*=.55
    rain_only=o.sound_mode=='Rain only'
    weather=o.rain_audio and o.weather_volume>0
    storm=c.kind=='storm' and o.thunder and o.weather_volume>0
    foggy=c.kind=='fog' or c.fog>=.45
    calm=calm_weather(c)
    presence=landscape_gain(c) if o.wallpaper_volume else 0.
    if late:presence*=.38
    surface=_SURFACES[i]
    profile={'river':'water','fuji':'open','city':'urban','hills':'open',
             'alps':'open','dubai':'urban','unity':'open','taj':'urban'}.get(c.destination,_PROFILES[i])
    # Recovery is measured from the final displayed rain, including the
    # taper, never from a demo, a forecast or accumulated ground wetness.
    elapsed=60. if recovery is None else recovery
    if elapsed<30:
        t=max(0.,(elapsed-3)/27)
        presence*=.08+.92*t*t*(3-2*t)
    stable=elapsed if stable is None else stable
    wildlife=calm and stable>=36
    residual=weather and not rain_only and not wet and elapsed<24
    runoff=.47*min(1.,c.wet) if weather and wet else 0.
    if residual:
        runoff=.15*(1-elapsed/24)
    levels={}
    calls={}
    if presence and o.nature_audio:
        if i in _COAST:
            levels['surf']=(.88 if i in (3,4,12,17,19) else .38)*(.66+.34*light)
        if i in (5,10,13) or c.destination=='river':
            levels['creek']=.69 if i==5 else .26
        if i==11:
            levels['falls']=.72
        if i in (1,2,5,7,10,11,12,13,17,18):
            rustle=(.24+.54*wind)*(.51 if dark else 1.)
            if c.speed>=6 or c.tour:
                levels['leaves']=rustle
        if wildlife and dark and i in (1,2,5,7,9,10,11,13,18):
            levels['crickets']=(.25 if late else .42 if c.period=='twilight' else .64)*min(1.,(stable-36)/10)
        if wildlife and c.kind!='unknown' and not dark:
            calls['gull' if i in _COAST else 'bird']={'dawn':10,'morning':21,'afternoon':68,'sunset':43}[c.period]
            if i==16:
                calls['sea_lion']=97
    # Fog is quiet by itself; the occasional coastal signal belongs to
    # weather, never to nature or traffic, even in Weather only mode.
    if weather and not rain_only and foggy and not wet and i in _COAST:
        calls['foghorn']=110
    if presence and o.city_audio and c.destination not in ('joshua','deathvalley','kutch','cardones'):
        if i in _TOWN:
            levels['city']=.36*activity
            levels['traffic']=(.52 if i in (0,6,7,8,9,15,19) else .22)*activity
            if calm and not late:
                calls['car']=36/activity
        if calm and not late and i==8:
            calls['bell']=68
        if calm and not late and c.destination in ('tokyo','city','hills'):
            calls['train']=80
    return dict(scene=[i,c.destination,c.demo,c.tour],surface=surface,profile=profile,
                period=c.period,returning=36<=stable<60,
                wallpaper_volume=o.wallpaper_volume,weather_volume=o.weather_volume,
                calm=calm,storm=storm,rain=c.rate if weather else 0.,
                wind=wind if weather and not rain_only else 0.,
                snow=.65 if weather and not rain_only and c.kind=='snow' else 0.,
                runoff=runoff,levels={k:v*presence for k,v in levels.items()},calls=calls,
                demo=c.demo,tour=c.tour,dripping=residual,
                categories=[weather,o.thunder,o.nature_audio,o.city_audio])


class Conductor:
    """Consume at most eight outstanding presentation receipts, never a lookahead."""
    def __init__(self):
        self.pending={}
        self.previous=None
        self.last_seq=-1
        self.strike=None
        self.last_drop=-100.
        self.last_send=-100.
        self.last_mode=None
        self.last_rain=self.unsettled=None

    def submit(self,seq,cue):
        if len(self.pending)>=8:
            self.pending.pop(next(iter(self.pending)))
        self.pending[seq]=cue

    def dropped(self,seq):
        self.pending.pop(seq,None)

    def presented(self,seq,now,o,low=False):
        c=self.pending.pop(seq,None)
        if not c or seq<=self.last_seq:
            return None
        self.last_seq=seq
        if blocked(o,c.hour,low):
            return None
        p=self.previous
        self.previous=c
        # Track shower and calm times separately. A gust or fog bank delays
        # wildlife without replaying the drips or restarting the landscape fade.
        if c.demo or c.kind=='unknown' or (p and p.source!=c.source):
            self.last_rain=self.unsettled=None
        if not c.demo and (c.rate>0 or c.kind in ('rain','storm')):
            self.last_rain=self.unsettled=now
        if self.unsettled is not None:
            if not calm_weather(c):
                self.unsettled=now
            elif now-self.unsettled>=60:
                self.last_rain=self.unsettled=None
        recovery=now-self.last_rain if self.last_rain is not None else None
        stable=now-self.unsettled if self.unsettled is not None else None
        if c.rate>0 or c.kind in ('snow','rain','storm'):
            recovery=None
        continuity=p and p.demo==c.demo and 0<=c.phase-p.phase<.30
        if not continuity:
            self.strike=None
            self.last_drop=-100.
        events=[]
        if c.kind=='storm' and o.thunder and o.weather_volume:
            flash=strike_at(c.phase)
            if flash:
                age,x=flash
                key=round(c.phase-age,3)
                if key!=self.strike and age<.22:
                    self.strike=key
                    events.append(['flash',depth(x)])
        if c.exposure and o.weather_volume and o.rain_audio and c.exposure.gain>.11:
            for drop in c.exposure.drops:
                if not 0<=drop.age<.155:
                    continue
                at=c.phase-drop.age
                if at-self.last_drop<.29 or (continuity and at<=p.phase):
                    continue
                if drop.size==0 and (c.rate>1 or drop.x%3):
                    continue
                if drop.size==1 and c.rate>2 and drop.x%3:
                    continue
                self.last_drop=at
                events.append(['drop',drop.size])
        mode=(c.scene,c.destination,c.kind,c.period,c.demo,c.tour,o.wallpaper_volume,o.weather_volume,o.sound_mode,
              o.rain_audio,o.thunder,o.nature_audio,o.city_audio)
        if not events and now-self.last_send<.16 and mode==self.last_mode:
            return None
        self.last_send,self.last_mode=now,mode
        return dict(mix(c,o,recovery,stable),events=events,stamp=now)
