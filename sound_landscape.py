"""Recorded nature alongside quiet procedural city and harbour sounds."""
from math import exp, sin, tau
from random import Random

from field_audio import RATE, Loop, Clip, LOOPS, family

_RAD = tau / RATE

# Pole coefficients (air, body, DC rejection) and body/air balance. The body
# and air bands overlap: a single noise source drives both sides of a wash.
_WASH = {
    'city':     (.17, .081, .035, 1.14, .16),
    'traffic':  (.29, .112, .035, .73, .14),
    'car':      (.43, .165, .032, .54, .14),
    'train':    (.32, .093, .026, .89, .15),
}


class _Wash:
    def __init__(self, name, rng):
        self.name = name
        self.rng = rng
        self.air = self.body = self.dc = 0.
        self.gains = None
        self.t = rng.uniform(0, 120)
        self.flutter = 0.

    def balance(self, t):
        # A fast irregular rustle rides a slower, wandering swell.
        self.flutter = .76*self.flutter + .24*self.rng.uniform(-1, 1)
        rustle = self.flutter
        gust = sin(1.17*t + .82*sin(.73*t)) + .55*sin(2.71*t)
        if self.name == 'traffic':
            passing = (.5 + .5*sin(1.43*t + sin(.51*t)))**4
            return .81 + .61*passing + .09*gust, .62 + 1.1*passing + .21*rustle
        if self.name == 'city':
            return 1 + .11*gust, .94 + .2*gust + .17*rustle
        return 1 + .065*gust, 1 + .13*gust + .23*rustle

    def mix(self, out, level, envelope=None):
        n = len(out)
        self.t += n/RATE
        a, b, c, bass, hiss = _WASH[self.name]
        swell, spray = envelope if envelope is not None else self.balance(self.t)
        target = bass*swell, hiss*spray
        # Interpolate internal modulation; scene fades belong to the caller.
        lo, hi = self.gains or target
        self.gains = target
        dlo, dhi = (target[0]-lo)*level/n, (target[1]-hi)*level/n
        lo *= level
        hi *= level
        rand = self.rng.random
        air, body, dc = self.air, self.body, self.dc
        for i in range(n):
            air += a*(rand() - .5 - air)
            body += b*(air - body)
            dc += c*(body - dc)
            out[i] += lo*(body - dc) + hi*(air - body)
            lo += dlo
            hi += dhi
        self.air, self.body, self.dc = air, body, dc


_DURATION = {'sea_lion': .46, 'bell': 2.1,
             'train': 3.8, 'foghorn': 2.7, 'car': 2.35}


class _Event:
    def __init__(self, name, rng):
        self.name = name
        self.rng = rng
        self.length = round(RATE*_DURATION[name]*rng.uniform(.85, 1.15))
        self.scale = rng.uniform(.92, 1.08)
        self.trim = {'bell':.65,'sea_lion':.72,'foghorn':.78}.get(name,1.)
        self.age = 0
        self.phase = self.amp = 0.
        self.wash = _Wash(name, rng) if name in ('train', 'car') else None

    def mix(self, out):
        n = min(len(out), self.length - self.age)
        x = (self.age + n)/self.length
        if self.wash:
            # Approach and recede. Wheel joints briefly excite brighter noise.
            near = sin(.5*tau*x)**2
            if self.name == 'car':
                body = .85*near**2
                spray = .98*near**5
            else:
                axle = (.5 + .5*sin(88*x + 2*sin(9*x)))**5
                body = near*(.82 + .14*axle)
                spray = near*(.56 + .98*axle)
            self.wash.mix(out, 1., (body, spray))
            # Subdued engine behind the tyres, dropping as it passes; on
            # the railway a faint, uneven metallic wheel flange instead.
            if self.name == 'car':
                freq = 219 + 24*sin(tau*(.5-x))
                target = .034*near
            else:
                freq = 1272 + 49*sin(x*7) + 8*sin(x*56)
                target = .026*near*axle
            phase, gain = self.phase, self.amp
            step = _RAD*freq*self.scale
            delta = (target-gain)/n
            for i in range(n):
                out[i] += gain*sin(phase)
                gain += delta
                phase += step
            self.phase, self.amp = phase % tau, target
        elif self.name == 'bell':
            # A single struck shell, with differently damped inharmonic modes.
            for freq, amp, decay in ((791,.112,5), (810,.042,7), (1327,.075,9),
                                     (2136,.048,16), (3294,.028,29)):
                w = _RAD*freq*self.scale
                gain = self.trim*amp*exp(-decay*self.age/self.length)
                damping = exp(-decay/self.length)
                for i in range(n):
                    out[i] += gain*sin(w*(self.age+i))
                    gain *= damping
        else:
            self.call(out, n, x)
        self.age += n
        return self.age < self.length

    def contour(self, x):
        if self.name == 'sea_lion':
            return 228 + 88*sin(4.8*x) + 17*sin(38*x), .128*sin(.5*tau*x)**.55
        return 179 + 1.2*sin(13*x) - 5*x, .116*min(1., x*9, (1-x)*4)

    def call(self, out, n, x):
        freq, _ = self.contour(self.age/self.length)
        end, target = self.contour(x)
        target *= self.trim
        phase, gain = self.phase, self.amp
        step = freq*_RAD*self.scale
        sweep = (end-freq)*_RAD*self.scale/n
        delta = (target-gain)/n
        if self.name == 'sea_lion':
            second, third, jitter = .72, .57, .049
        else:
            second, third, jitter = .59, .23, .002
        rand = self.rng.random
        for i in range(n):
            out[i] += gain*(sin(phase) + second*sin(2*phase) + third*sin(3*phase))
            phase += step + jitter*(rand()-.5)
            step += sweep
            gain += delta
        self.phase, self.amp = phase % tau, target


class LandscapeFX:
    """Mix active layers and isolated event triggers at 22050 Hz, mono."""

    def __init__(self, seed=None):
        self._rng = Random(seed)
        self._layers = {name: _Wash(name, Random(self._rng.getrandbits(64)))
                        for name in ('city','traffic')}
        for name in LOOPS:
            self._layers[name]=Loop(f'nature_{name}.wav',Random(self._rng.getrandbits(64)))
        self._events = []
        self._last={}
        self._rest=0.
        self._chirr=0.
        self._phrase=0.

    @property
    def busy(self):
        return bool(self._events)

    def stop_events(self):
        self._events.clear()

    def render(self, n, levels, events):
        out = [0.]*n
        if not n:
            return out
        for name, level in levels.items():
            if level and name in self._layers:
                trim={'leaves':.43,'crickets':.62,'surf':.82,'creek':.73}.get(name,1.)
                if name=='crickets':
                    # Preserve quiet stretches between naturally timed calls.
                    if self._rest<=0:
                        self._phrase=self._chirr=self._rng.uniform(4,10)
                        self._rest=self._chirr+self._rng.uniform(2,7)
                    trim*=max(0.,min(1.,self._chirr/.8,(self._phrase-self._chirr+.02)/.55))
                    self._chirr-=n/RATE
                    self._rest-=n/RATE
                self._layers[name].mix(out, level*trim)
        for name in events:
            if name in ('bird','gull'):
                files=family(name)
                choices=[f for f in files if f!=self._last.get(name)] or files
                self._last[name]=file=self._rng.choice(choices)
                self._events.append(Clip(file,self._rng.uniform(.56,.76)))
            elif name in _DURATION:
                self._events.append(_Event(name, Random(self._rng.getrandbits(64))))
        self._events = [event for event in self._events if event.mix(out)]
        return out
