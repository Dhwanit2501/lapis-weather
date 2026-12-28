"""Short, visual-only passages between real reports. No simulated readings."""
from dataclasses import dataclass
from functools import lru_cache
from math import sin, pi
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from california import conditions
from rainfall import RainSample, intensity, rate_for

WET = ('rain','storm')
FAIR = ('sun','partly','moon','cloud')


def ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)


@dataclass(frozen=True)
class Passage:
    cloud: float = 0.   # remaining cloud cover over a fair sky
    shower: float = 1.  # fraction of the target rainfall
    breeze: float = 1.
    rainbow: float = 0.
    clearing: bool = False
    prior_wind: float = 0.
    prior_rate: float = 0.
    arriving: float = 1.  # opacity of an incoming rain bank
    wind_offset: float = 0.

    def drift(self, t):
        # A bounded gust avoids accelerating a many-day monotonic clock.
        return self.wind_offset + (self.breeze-1)*sin(.64*t)*2

    def rain(self, profile):
        if self.clearing:
            if self.shower <= 0:
                return None
            profile=RainSample('',61,self.prior_rate,self.prior_wind,intensity(self.prior_rate))
        if profile is None or self.shower >= 1:
            return profile
        return profile._replace(rate=profile.rate*self.shower**2,
                                wind=profile.wind*self.breeze,
                                gain=profile.gain*(self.shower**.62 if self.clearing else .32+.68*self.shower))


class Front:
    """Track a single visible station, never bridge two locations or offline gaps."""
    def __init__(self):
        self.previous = self.started = self.direction = self.rain = None
        self.last = None
        self.offset = 0.

    def update(self, weather, now, wall, outlook=None):
        if not weather:
            self.__init__()
            return None
        kind=conditions(weather.code,weather.is_day)[1]
        if (not self.previous or weather.station != self.previous.station or
                now-self.last > 60 or now < self.last):
            self.direction=self.rain=None
            self.offset=0.
        else:
            # Move layers continuously even if a new report reverses the wind.
            def drift(w):
                return 1 if w.wind is None else max(-2.6,min(2.6,w.wind/12))
            self.offset=(self.offset+now*(drift(self.previous)-drift(weather)))%800
            prior=conditions(self.previous.code,self.previous.is_day)[1]
            if kind in WET and prior in FAIR:
                self.direction='arriving'
                self.started=now
            elif prior in WET and kind in FAIR:
                self.direction='clearing'
                self.rain=self.previous
                self.started=now
            elif kind not in FAIR+WET:
                self.direction=None
        self.previous,self.last=weather,now
        if self.direction=='arriving':
            age=now-self.started
            if age < 12:
                return Passage(shower=.09+.91*ease(age/12),breeze=1+.24*sin(pi*age/12),
                               arriving=.38+.62*ease(age/7),wind_offset=self.offset)
            self.direction=None
        if self.direction=='clearing':
            age=now-self.started
            if age < 29:
                low=False
                sun=weather.sun.get(wall.date())
                if sun and sun[0] < wall < sun[1]:
                    fraction=(wall-sun[0])/(sun[1]-sun[0])
                    low=.03 < fraction < .235 or .765 < fraction < .97
                # A broken arc only in low daylight through lingering spray.
                arc=(ease((age-6)/4)*ease((21-age)/7)
                     if low and weather.is_day and kind in ('sun','partly') else 0.)
                return Passage(cloud=1-ease((age-1)/28),shower=1-ease(age/11),
                               breeze=.82+.18*ease(age/20),rainbow=arc,clearing=True,
                               prior_wind=self.rain.wind or 0.,
                               prior_rate=rate_for(self.rain),wind_offset=self.offset)
            self.direction=None
            self.rain=None
        if kind in FAIR and outlook:
            # A positive 15-minute forecast can suggest an approaching bank,
            # but does not start precipitation before the current feed does.
            stamp=wall.timestamp()
            for end,amount,snow in outlook.periods:
                if not snow and amount>0 and stamp < end < stamp+1800:
                    p=ease((stamp+1800-end)/1200)
                    return Passage(cloud=.56*p,breeze=1+.32*p,wind_offset=self.offset)
        return Passage(wind_offset=self.offset) if self.offset else None


@lru_cache(maxsize=2)
def _bow(right):
    layer=Image.new('L',(400,145))
    d=ImageDraw.Draw(layer)
    x=253 if right else 147
    for r,value in ((111,78),(108,153),(105,54),(102,107)):
        d.arc((x-r,153-r,x+r,153+r),198,342,fill=value,width=2)
    return layer.filter(ImageFilter.GaussianBlur(.7))


def clouds(im, story, bank, afternoon, night):
    if not story or story.cloud<=0 and not story.rainbow:
        return
    top=im.crop((0,0,400,145))
    if story.cloud>0:
        # A broken moving boundary, not a hard horizontal wipe. The cloud
        # plate and sun are composited before landmarks and foreground detail.
        cover=bank.crop((0,0,400,145))
        amount=round(story.cloud*255)
        mask=cover.point(lambda v:max(0,min(255,amount*2-v*1.65)))
        if night:
            cover=cover.point(lambda v:max(0,v-19))
        top=Image.composite(cover,top,mask)
    if story.rainbow:
        top=ImageChops.add(top,_bow(afternoon).point(lambda v:round(v*story.rainbow*.78)))
    im.paste(top,(0,0))
