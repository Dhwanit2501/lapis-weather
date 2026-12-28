"""Offline 22,050 Hz weather, including recorded rainfall. See sounds/CREDITS.md."""
from math import cos, exp, sqrt, tau
from random import Random
from field_audio import RATE, Loop, Clip, RAIN, TEXTURE, pcm as _pcm


class _Air:
    """Two low pass poles and a DC/bass cut; slow, irregular swells."""

    def __init__(self, rng):
        self.rng = rng
        self.a = self.b = self.low = self.swell = self.target = 0.
        self.remaining = 0

    def mix(self, out, gain, cutoff, bass, speed):
        n = len(out)
        if self.remaining <= 0:
            self.target = self.rng.uniform(-1., 1.)
            self.remaining = RATE * speed * self.rng.uniform(.45, 2.)
        self.remaining -= n
        self.swell += (self.target - self.swell) * min(1., n / (RATE * speed * .6))
        k = 1 - exp(-tau * cutoff * (1 + .37 * self.swell) / RATE)
        hp = 1 - exp(-tau * bass / RATE)
        gain *= 1 + .25 * self.swell
        a, b, low = self.a, self.b, self.low
        rnd = self.rng.random
        for i in range(n):
            a += k * (rnd() - .5 - a)
            b += k * (a - b)
            low += hp * (b - low)
            out[i] += gain * (b - low + .14 * (a - b))
        self.a, self.b, self.low = a, b, low


class _Runoff:
    """Quiet aerated stream: short, irregular gurgles under a fine wash."""

    def __init__(self, rng):
        self.rng = rng
        self.wash = _Air(rng)
        self.x = self.y = self.energy = 0.
        self.pole = 1.92

    def mix(self, out, gain):
        self.wash.mix(out, .39 * gain, 1740, 370, .17)
        x, y, energy, pole = self.x, self.y, self.energy, self.pole
        rnd = self.rng.random
        for i in range(len(out)):
            if rnd() < .003:
                pole = 1.94 * cos(tau * (440 + 1450 * rnd()) / RATE)
                energy = .013 * rnd()
            x, y = pole*x - .9409*y + energy * (rnd() - .5), x
            energy *= .997
            out[i] += gain * x
        self.x, self.y, self.energy, self.pole = x, y, energy, pole


def rain_weights(rate, profile):
    """Equal-power blend between adjacent recordings; pitch never changes."""
    if rate < 2.:
        low,high=RAIN[:2]
        amount=max(0.,(rate-.35)/1.65)
    else:
        low,high=RAIN[1:]
        amount=min(1.,max(0.,(rate-5.)/3.))
    texture=TEXTURE[profile]
    detail=.36 if texture else 0.
    base=sqrt(1-detail*detail)
    weights={low:base*sqrt(1-amount),high:base*sqrt(amount)}
    if texture:
        weights[texture]=detail
    return {name:value for name,value in weights.items() if value>0}


class _Rain:
    """The approved rain is the urban midrange. Four profiles share three beds."""
    def __init__(self,rng):
        self.loops={name:Loop(name,Random(rng.getrandbits(64)))
                    for name in (*RAIN, *filter(None,TEXTURE.values()))}
        self.weights={}
        self.profile='urban'
        self.body=0.

    @property
    def pos(self):
        return self.loops['rain.wav'].pos

    @pos.setter
    def pos(self,value):
        self.loops['rain.wav'].pos=value

    def mix(self,out,rain):
        targets=rain_weights(rain,self.profile)
        if not self.weights:
            self.weights=targets.copy()
        # A scene change or a burst of rain must not cut between recordings.
        blend=1-exp(-len(out)/(.66*RATE))
        for name in tuple(self.weights)+tuple(k for k in targets if k not in self.weights):
            prev=self.weights.get(name,0.)
            value=prev+(targets.get(name,0.)-prev)*blend
            if value<.001 and name not in targets:
                self.weights.pop(name,None)
                self.loops[name].gain=0.
            else:
                if name not in self.weights:
                    self.loops[name].gain=0.
                self.weights[name]=value
        strength=rain/(rain+4.)
        # The close heavy-rain recording has more high spray than the
        # midrange bed. Soften that band and compensate its lost body.
        heavy=self.weights.get('rain_heavy.wav',0.)
        level=strength**.68*(1+.21*heavy)
        bed=[0.]*len(out)
        for name,value in self.weights.items():
            self.loops[name].mix(bed,value*level)
        # Preserve the approved urban rain's gentle high-frequency rolloff.
        warmth=.09+.24*strength+.26*heavy
        body=self.body
        for i,x in enumerate(bed):
            body+=.33*(x-body)
            out[i]+=x+warmth*(body-x)
        self.body=body


# Gentle surface colour on actual short splashes from the recording, not
# synthetic noise or resonant clicks. All nine have tapered starts and tails.
_SURFACES = {'metal': .89, 'leaves': .42, 'roof': .51,
             'stone': .78, 'water': .62, 'road': .37}
_DROP_LEN = 1764


class _Drop:
    def __init__(self, rng, surface, size):
        index = rng.randrange(3) + 3*size
        self.data = _pcm('drops.wav')[index*_DROP_LEN:(index+1)*_DROP_LEN]
        self.left = len(self.data)
        self.k = _SURFACES[surface]
        self.level = rng.uniform(.92, 1.04) * (.025, .049, .085)[size] / 27000
        self.body = 0.

    def mix(self, out):
        start = len(self.data)-self.left
        n = min(len(out), self.left)
        body, k = self.body, self.k
        for i in range(n):
            body += k*(self.data[start+i]-body)
            out[i] += self.level*body
        self.body = body
        self.left -= n


class _Thunder(Clip):
    """A real roll per distance, with restrained peaks and softer far detail."""
    def __init__(self,rng,distance):
        level,cutoff={'near':(.87,.83),'middle':(.64,.54),'far':(.45,.32)}[distance]
        super().__init__(f'thunder_{distance}.wav',level*rng.uniform(.91,1.),cutoff)


class WeatherFX:
    """Render mono float blocks; caller supplies smoothed controls and final limiter."""

    def __init__(self, seed=None):
        rng = Random(seed)
        self.wind = _Air(rng)
        self.snow = _Air(rng)
        self.runoff = _Runoff(rng)
        self.drop_rng = Random(rng.getrandbits(64))
        self.thunder_rng = Random(rng.getrandbits(64))
        self.rain = _Rain(Random(rng.getrandbits(64)))
        self.drops = []
        self.thunder = []
        self.duck = 1.
        self.approaching = False

    def cancel_thunder(self):
        self.thunder.clear()
        self.approaching=False
        self.duck=1.

    def render(self, n, wind, rain, snow, runoff, surface, events):
        """Rain in mm/h, other controls 0..1; events start in this block."""
        out = [0.] * n
        for kind, value in events:
            if kind == 'drop':
                self.drops.append(_Drop(self.drop_rng, surface, value))
            elif kind == 'thunder':
                rng = Random(self.thunder_rng.getrandbits(64))
                self.thunder.append(_Thunder(rng, value))
        # The recording already contains air and water. Pull the other
        # textures back smoothly so they don't turn it into a wall of noise.
        space = 1. / (1. + 12.*rain)
        if wind:
            self.wind.mix(out, .78 * wind * (.10+.90*space), 240 + 300*wind, 126, 1.85)
        if snow:
            self.snow.mix(out, .18 * snow, 850, 246, 2.7)
        if runoff:
            self.runoff.mix(out, .45*runoff*space)
        if rain:
            self.rain.mix(out, rain)
        else:
            self.rain.weights.clear()
            self.rain.body=0.
        if self.drops:
            # Keep CPU bounded even if visual frames arrive in bunches.
            active = self.drops[-4:]
            for voice in active:
                voice.mix(out)
            self.drops = [v for v in active if v.left]
        # Make space for the attack and then restore the bed slowly. Never
        # raise the master level, even when the weather volume is very low.
        goal=.56 if self.approaching else .78 if self.thunder else 1.
        if goal<1 or self.duck<.9999:
            gain=self.duck
            dt=.09 if goal<gain else .80
            self.duck+= (goal-gain)*(1-exp(-n/(RATE*dt)))
            step=(self.duck-gain)/max(1,n)
            for i in range(n):
                gain+=step
                out[i]*=gain
        if self.thunder:
            rolls = [0.] * n
            for voice in self.thunder[-2:]:
                voice.mix(rolls)
            self.thunder = [v for v in self.thunder[-2:] if v.age < v.length]
            for i, x in enumerate(rolls):
                out[i] += x / sqrt(1. + 3.5*x*x)
        return out
