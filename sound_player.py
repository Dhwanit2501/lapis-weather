"""Low-latency mono SFX worker. Only this child opens a PipeWire stream.

The app sends bounded, nonblocking datagrams over a private socket. There is
no shared player, microphone, system volume change or output-device override.
"""
from array import array
from ctypes import (CDLL, Structure, byref, c_char_p, c_int, c_size_t,
                    c_uint8, c_uint32, c_void_p, POINTER)
import json
import math
import random
import select
import socket
import sys
import time

from sound_weather import WeatherFX, RATE
from sound_landscape import LandscapeFX

BLOCK=RATE//50
DELAY={'near':(.5,1.5),'middle':(2.,4.),'far':(5.,9.)}


def smooth(current, target, factor):
    for key in current.keys() | target.keys():
        prev=current.get(key,0.)
        value=prev+(target.get(key,0.)-prev)*factor
        if value<.001 and not target.get(key):
            current.pop(key,None)
        else:
            current[key]=value


class Mixer:
    def __init__(self,seed=None):
        self.rng=random.Random(seed)
        self.weather=WeatherFX(self.rng.getrandbits(64))
        self.land=LandscapeFX(self.rng.getrandbits(64))
        # Keep fog signals separate from all landscape calls, including tails.
        self.fog=LandscapeFX(self.rng.getrandbits(64))
        self.profile=None
        self.levels={}
        self.bed={}
        self.events=[]
        self.thunder=[]
        self.next_call={}
        self.rest_until=0.
        self.weather_gain=self.wallpaper_gain=0.
        self.surface_filter=0.
        self.sub=self.top=0.
        self.land_sub=self.land_top=0.
        self.warmth=0.
        self.last_sample=0
        self.declick=False

    def update(self,p,now):
        old=self.profile
        reset=old and (old['scene']!=p['scene'] or old['categories']!=p['categories'] or
                       old['storm']!=p['storm'])
        if old and old['period']!=p['period']:
            self.next_call.clear()
        if old and (old['rain']>0)!=(p['rain']>0):
            self.events.clear()
        if reset or (old and old['calm'] and not p['calm']):
            self.declick=True
            self.land.stop_events()
            self.levels.pop('crickets',None)
            self.next_call.clear()
            self.rest_until=0.
        if reset or (old and 'foghorn' in old['calls'] and 'foghorn' not in p['calls']):
            self.declick=True
            self.fog.stop_events()
        if (old and old['storm'] and not p['storm']) or (old and old['scene']!=p['scene']):
            self.thunder.clear()
            self.weather.cancel_thunder()
        if not p['categories'][0] or (old and old['scene']!=p['scene']):
            self.events.clear()
        self.profile=p
        self.weather.rain.profile=p['profile']
        for event,value in p['events']:
            if event=='flash' and p['storm']:
                when=p['stamp']+self.rng.uniform(*DELAY[value])
                self.thunder=(self.thunder+[(when,value)])[-3:]
            elif event=='drop' and now-p['stamp']<.16:
                self.events.append(('drop',value))
        self.events=self.events[-3:]

    def render(self,now,release=False):
        p=self.profile
        if not p:
            return bytes(BLOCK*2)
        # Fast fade under an arriving storm, slow return once skies clear.
        factor=.14 if not p['calm'] else .036 if p['tour'] else .017
        smooth(self.levels,p['levels'],factor)
        smooth(self.bed,{k:p[k] for k in ('rain','wind','snow','runoff')},.07 if p['tour'] else .036)
        events,self.events=self.events,[]
        for when,distance in self.thunder:
            if when<=now<when+.22:
                events.append(('thunder',distance))
        self.thunder=[e for e in self.thunder if e[0]>now]
        self.weather.approaching=any(0<due-now<.32 for due,_ in self.thunder)
        calls=p['calls'].copy()
        if p['dripping']:
            calls['drip']=6.-22*p['runoff']
        sounds=[]
        horns=[]
        for name in self.next_call.keys()-calls.keys():
            del self.next_call[name]
        for name,interval in calls.items():
            if name not in self.next_call:
                if p['tour']:
                    wait=1.7
                elif p['returning'] and name in ('bird','gull'):
                    wait=self.rng.uniform(2.,12.)
                elif p['demo']:
                    wait=self.rng.uniform(3.,9.)
                else:
                    wait=self.rng.uniform(.23,.95)*interval
                self.next_call[name]=now+wait
            elif now>=self.next_call[name]:
                # Let a foreground call finish, then leave a real pause before
                # a bell, bird, car or horn. Do not queue up missed events.
                if (self.land.busy or self.fog.busy or now<self.rest_until or
                        self.weather.thunder or self.weather.approaching or events):
                    self.next_call[name]=now+self.rng.uniform(2.,6.)
                    continue
                self.rest_until=now+(1.1 if name=='drip' else self.rng.uniform(4.5,7.5))
                if name=='drip':
                    events.append(('drop',self.rng.choice((0,1))))
                elif name=='foghorn':
                    horns.append(name)
                else:
                    sounds.append(name)
                self.next_call[name]=now+self.rng.uniform(.62,1.68)*interval
        w=self.weather.render(BLOCK,*(self.bed.get(k,0.) for k in ('wind','rain','snow','runoff')),
                              p['surface'],events)
        if 'foghorn' in calls:
            horn=self.fog.render(BLOCK,{},horns)
            w=[x+y for x,y in zip(w,horn)]
        a=self.land.render(BLOCK,self.levels,sounds)
        # Separate, sample-interpolated faders. Neither is a master for the
        # other. Zero mutes its bus by the end of this block.
        def ramp(gain,volume):
            target=volume*.01
            if release or not volume:
                return 0.
            return gain+(target-gain)*(.115 if p['tour'] or gain>target else .044)
        wg,lg=self.weather_gain,self.wallpaper_gain
        self.weather_gain=ramp(wg,p['weather_volume'])
        self.wallpaper_gain=ramp(lg,p['wallpaper_volume'])
        dw=(self.weather_gain-wg)/BLOCK
        dl=(self.wallpaper_gain-lg)/BLOCK
        pcm=array('h')
        # Environment-specific colour below the sharper, synced impacts.
        # Vary the balance between filtered body and bright surface spray.
        tone={'metal':.06,'leaves':.46,'roof':.24,'water':.14,'stone':.09,'road':.35}[p['surface']]
        self.warmth+=(tone*(.84 if p['rain'] else 0.)-self.warmth)*.038
        warmth,body=self.warmth,self.surface_filter
        # Keep sub-bass out of the small speaker and round off the very
        # top of the spray without muffling bird calls or the attack of rain.
        sub,top=self.sub,self.top
        land_sub,land_top=self.land_sub,self.land_top
        for x,y in zip(w,a):
            wg+=dw
            lg+=dl
            body+=.29*(x-body)
            x+=warmth*(body-x)
            sub+=.027*(x-sub)
            top+=.76*(x-sub-top)
            land_sub+=.027*(y-land_sub)
            land_top+=.76*(y-land_sub-land_top)
            # Limit each bus before its fader: a silent channel's slider
            # cannot change compression, volume or tone on the audible one.
            z=wg*top/math.sqrt(1+top*top)+lg*land_top/math.sqrt(1+land_top*land_top)
            if abs(z)>.85:
                z=math.copysign(.85+.15*math.tanh((abs(z)-.85)/.15),z)
            pcm.append(round(29600*z))
        self.sub,self.top=sub,top
        self.land_sub,self.land_top=land_sub,land_top
        self.surface_filter=body
        if self.declick:
            # Smooth the boundary if a scene switch canceled a ringing bell
            # or thunder mid-wave. Sustained layers crossfade independently.
            for i in range(88):
                pcm[i]=round(self.last_sample+(pcm[i]-self.last_sample)*i/88)
            self.declick=False
        self.last_sample=pcm[-1]
        if sys.byteorder!='little':
            pcm.byteswap()
        return pcm.tobytes()


class Spec(Structure):
    _fields_=[('format',c_int),('rate',c_uint32),('channels',c_uint8)]


class Buffer(Structure):
    _fields_=[(key,c_uint32) for key in ('maxlength','tlength','prebuf','minreq','fragsize')]


class Speaker:
    """Pulse simple API over the documented Lapis PipeWire socket only."""
    def __init__(self):
        lib=self.lib=CDLL('libpulse-simple.so.0')
        lib.pa_simple_new.argtypes=[c_char_p,c_char_p,c_int,c_char_p,c_char_p,POINTER(Spec),
                                     c_void_p,POINTER(Buffer),POINTER(c_int)]
        lib.pa_simple_new.restype=c_void_p
        lib.pa_simple_write.argtypes=[c_void_p,c_char_p,c_size_t,POINTER(c_int)]
        lib.pa_simple_write.restype=c_int
        lib.pa_simple_free.argtypes=[c_void_p]
        lib.pa_simple_free.restype=None
        lib.pa_simple_drain.argtypes=[c_void_p,POINTER(c_int)]
        lib.pa_simple_drain.restype=c_int
        err=c_int()
        spec=Spec(3,RATE,1)  # PA_SAMPLE_S16LE
        buf=Buffer(0xffffffff,6*BLOCK,0xffffffff,BLOCK,0xffffffff)
        self.stream=lib.pa_simple_new(b'unix:/run/lapis-audio/pulse',b'Bay Area Weather',1,
                                      None,b'Wallpaper sounds',byref(spec),None,byref(buf),byref(err))
        if not self.stream:
            raise OSError('Wallpaper audio unavailable: Pulse error %d'%err.value)

    def write(self,pcm):
        err=c_int()
        if self.lib.pa_simple_write(self.stream,pcm,len(pcm),byref(err))<0:
            raise OSError('Wallpaper audio interrupted: Pulse error %d'%err.value)

    def close(self):
        self.lib.pa_simple_drain(self.stream,None)
        self.lib.pa_simple_free(self.stream)


def run(sock,output=Speaker):
    # A lost presentation heartbeat or parent EOF can never leave an ambient
    # stream behind. The parent also reaps this worker on visibility changes.
    m=Mixer()
    sink=None
    last=time.monotonic()
    try:
        while True:
            now=time.monotonic()
            if now-last>1.0:
                break
            if select.select([sock],[],[],0 if sink else .25)[0]:
                data=sock.recv(4096)
                if not data:
                    break
                p=json.loads(data)
                now=time.monotonic()
                if now-p['stamp']<.45:
                    last=now
                    m.update(p,now)
                if select.select([sock],[],[],0)[0]:
                    continue
            if m.profile:
                if not sink:
                    sink=output()
                    # Opening an output can take a while after a route change.
                    # Check for a pending close or newer frame before playing.
                    continue
                sink.write(m.render(time.monotonic()))
    finally:
        if sink:
            try:
                sink.write(m.render(time.monotonic(),release=True))
            finally:
                sink.close()


if __name__=='__main__':
    try:
        with socket.socket(fileno=0) as channel:
            run(channel)
    except OSError as exc:
        print(exc,file=sys.stderr)
        sys.exit(1)
