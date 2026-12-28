"""A shared, deterministic rain field for the one-bit display and eight LEDs.

Rates and crosswind come from weather. Gusts, arrival times, drop sizes and
surface response are illustrative, not measurements of individual drops.
"""
from dataclasses import dataclass, field as member
from functools import lru_cache
from math import exp, floor, sin, sqrt
from random import Random
from typing import NamedTuple


class RainSample(NamedTuple):
    label: str
    code: int
    rate: float
    wind: float  # eastward km/h; negative travels toward screen left
    gain: float
    varied: bool = True


RAIN_SAMPLES = (RainSample('Drizzle', 51, .15, -3., .42),
                RainSample('Light rain', 61, 1.2, -8., .72),
                RainSample('Heavy rain', 65, 10., -17., 1.))
SIZE_TEST = (RainSample('A · Uniform', 63, 4., -16., .84, False),
             RainSample('B · Varied', 63, 4., -16., .84, True))


class Drop(NamedTuple):
    age: float       # negative while in flight
    x: int           # landing coordinate, NOT the top of the streak
    size: int        # 0 fine, 1 normal, 2 large
    splash: bool


class RainFrame(NamedTuple):
    rate: float
    tilt: float
    gain: float
    drops: tuple
    wet: float


def _clamp(v):
    return min(1., max(0., v))


def rate_for(weather):
    # A trace can round to zero even with a precipitation code. Use the
    # code only when a positive modeled rate isn't available.
    if weather.rain and weather.rain > 0:
        return min(40., weather.rain)
    return {51:.12, 53:.25, 55:.45, 56:.15, 57:.35, 61:1., 63:4., 65:10.,
            66:1., 67:5., 80:1.5, 81:5., 82:12., 95:6., 96:7., 99:12.}.get(weather.code, 0.)


def intensity(rate):
    # Continuous interpolation between the four visual reference levels.
    for low, high, a, b in ((0.,.15,.35,.42),(.15,1.2,.42,.72),
                            (1.2,4.,.72,.84),(4.,10.,.84,1.)):
        if rate <= high:
            return a + (b-a)*_clamp((rate-low)/(high-low))
    return 1.


def _wave(t):
    return .17*sin(.87*t+.2) + .12*sin(1.59*t+2.7) + .08*sin(.39*t-1.4)


@lru_cache(maxsize=64)
def _candidate(slot):
    # Fixed slots avoid randomizing a drop on each frame, including across
    # a block boundary. The rank sequence spaces out light drizzle.
    rng = Random(91373 + slot)
    at = (slot + rng.uniform(.12,.88)) / 6
    rank = ((slot*.61803398875 + .3) % 1)*.94 + rng.random()*.06
    return at, rank, rng.randrange(8), rng.randint(9,40), rng.random()


def field(t, sample, wet=None, arrivals=None):
    """Compute one immutable exposure, shared by the panel and LED receipt."""
    wind = max(-35., min(35., sample.wind))
    power = _clamp(abs(wind)/22)
    gust = .5 + .5*sin(1.12*t + .8*sin(.41*t))
    slope = max(-.46, min(.46, wind*(.82 + .48*gust)/65))
    rate = sample.rate
    density = min(5.15, .41 + 1.37*sqrt(rate))
    if sample.gain<.35:
        density *= sample.gain/.35  # the tail of a clearing shower
    drops = []
    first = floor((t-.85)*6)
    if arrivals is not None:
        # Keep in-flight decisions across forecast changes. This small cache
        # is local to the window, never global across stations or demos.
        while arrivals and next(iter(arrivals)) < first:
            arrivals.pop(next(iter(arrivals)))
    for slot in range(first, floor((t+1.67)*6)+1):
        at, rank, column, offset, mark = _candidate(slot)
        if arrivals is not None and slot in arrivals:
            bead = arrivals[slot]
            if bead is not None:
                drops.append(bead._replace(age=t-at))
            continue
        # Assess the burst and gust at landing time, not on each redraw.
        if rank*6 > density*(1+_wave(at)):
            if arrivals is not None:
                arrivals[slot] = None
            continue
        band = floor(at/1.72)
        if power > .12 and _candidate(band)[4] < power and sin(band*2.1) > -.4:
            # A run of drops crosses the strip downwind, without wrapping
            # the outgoing crest around to the opposite edge.
            lane = min(7, int((at/1.72-band)*8))
            column = lane if wind > 0 else 7-lane
        size = (0 if mark < .40 else 2 if mark > .76 else 1) if sample.varied else 1
        # An exposed impact can kick up spray even in uniform mode.
        splash = size == 2 if sample.varied else mark > .76
        bead = Drop(t-at, column*50+offset, size, splash)
        drops.append(bead)
        if arrivals is not None:
            arrivals[slot] = bead
    if wet is None:
        wet = .22 + .76*(1-exp(-max(0,t)*(.07+.04*sqrt(rate))))
    return RainFrame(rate*(1+_wave(t)), slope, sample.gain, tuple(drops), wet)


@dataclass
class RainTrack:
    """Smooth updates without mutating the observed forecast or recording travel."""
    station: object = None
    last: float | None = None
    rate: float = 0.
    wind: float = 0.
    wet: float = 0.
    arrivals: dict = member(default_factory=dict)

    def update(self, weather, now, *, trailing=False):
        if not weather:
            self.last = None
            return None
        rainy = weather.code in (51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99)
        rate = rate_for(weather) if rainy else 0.
        wind = weather.wind or 0.
        if self.station != weather.station or self.last is None or now-self.last > 5400:
            self.station = weather.station
            self.arrivals.clear()
            self.last = now
            self.rate, self.wind, self.wet = rate, wind, weather.wet
        dt = max(0., now-self.last)
        self.last = now
        blend = 1-exp(-dt/4.)
        self.rate += (rate-self.rate)*blend
        self.wind += (wind-self.wind)*blend
        if rainy:
            # A water film builds up gradually, not all at once on a refresh.
            target = max(weather.wet, .42+.58*_clamp(sqrt(rate/5)))
            self.wet += (target-self.wet)*(1-exp(-dt*(.006+.009*sqrt(rate))))
        else:
            self.wet = max(weather.wet, self.wet*exp(-dt/1200))
        if not rainy:
            if not trailing:
                self.arrivals.clear()
            return None
        return RainSample('', weather.code, self.rate, self.wind, intensity(self.rate))
