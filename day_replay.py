"""Today's current-condition reports, not a forecast, screenshot or travel log.

One memory-only timeline for the clock station. Purge on disable, day change,
station change or restart. Never infer observations for a gap in coverage.
"""
from bisect import bisect_right
from dataclasses import dataclass, replace
from datetime import datetime
from functools import lru_cache

from PIL import Image, ImageDraw
from california import conditions, station_zone
from wallpaper import font, label
import units

SECONDS = 36
GAP = 1800


class Journal:
    def __init__(self):
        self.key = None
        self.reports = []

    def clear(self):
        self.key = None
        self.reports.clear()

    def update(self, enabled, station, now, weather):
        if not enabled:
            if self.key:
                self.clear()
            return
        zone = station_zone(station)
        day = now.astimezone(zone).date()
        if self.key != (station, day):
            self.clear()
            self.key = (station, day)
        if not weather or weather.station != station:
            return
        at = weather.fetched.astimezone(zone)
        if at.date() != day or not 0 <= now.timestamp()-at.timestamp() < 900:
            return
        if self.reports and at.timestamp()-self.reports[-1].fetched.timestamp() < 300:
            return
        # Only one day's own solar interval, never the forecast or other sites.
        solar = {day:weather.sun[day]} if day in weather.sun else {}
        self.reports.append(replace(weather, fetched=at, sun=solar, hourly=(), extremes={}))
        del self.reports[:-300]

    def start(self, now, scene, view):
        if len(self.reports) < 2:
            return None
        # Compress long outages to a straight cut, not a fictional storm.
        steps = [0.]
        for a,b in zip(self.reports,self.reports[1:]):
            gap = b.fetched.timestamp()-a.fetched.timestamp()
            steps.append(steps[-1]+(gap if gap <= GAP else 90.))
        return Reel(now, scene, view, tuple(self.reports), tuple(steps))


@dataclass(frozen=True)
class Reel:
    start: float
    scene: int
    view: object
    reports: tuple
    steps: tuple

    def sample(self, elapsed):
        x = self.steps[-1] * max(0.,min(1.,elapsed/(SECONDS-1.2)))
        i = min(len(self.steps)-2, bisect_right(self.steps,x)-1)
        a,b = self.reports[i:i+2]
        u = (x-self.steps[i])/(self.steps[i+1]-self.steps[i])
        first,last = a.fetched.timestamp(),b.fetched.timestamp()
        w = a if u < .5 else b
        if last-first > GAP:
            return w.fetched,w
        stamp = datetime.fromtimestamp(first+(last-first)*u, a.fetched.tzinfo)
        # Solar position follows the clock. Weather codes and temperature
        # stay with their nearest actual reading. Blend only animation inputs.
        def blend(key):
            left,right = getattr(a,key),getattr(b,key)
            if left is None or right is None:
                return getattr(w,key)
            return left+(right-left)*u
        daylight = w.is_day
        interval = w.sun.get(stamp.date())
        if interval and interval[1]>interval[0]:
            daylight = interval[0] <= stamp < interval[1]
        return stamp,replace(w,is_day=daylight,wind=blend('wind'),speed=blend('speed'),wet=blend('wet'))

    def frame(self, now, options, render):
        from weather_atlas import Layers
        elapsed = now-self.start
        at,w = self.sample(elapsed)
        # Only the slow celestial plate uses a five-minute lattice. Animate
        # water, clouds, vehicles and the playback clock on every request.
        minute=at.timetz().replace(minute=at.minute//5*5,second=0,microsecond=0)
        # Use real-time animation for passing cars and ripples. Never feed
        # playback into the LED, weather worker, preview or audio state.
        im=render(at.date(),self.scene,w,minute=minute,mode='photo',phase=elapsed,
                  options=replace(options,rare_moments=False,sky_events=False),
                  layers=Layers(w,travel=self.view,wall=at),seasonal=options.seasonal)
        units.use(options)
        tag = _caption(units.clock(at), units.degrees(w.temperature),
                       conditions(w.code,w.is_day)[0], at.tzname() or '')
        im.paste(tag,(0,0))
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((10,185,389,209),8,fill=0)
        label(d,(20,197),'Tap to exit',13,610,'lm')
        start,end=self.reports[0].fetched,self.reports[-1].fetched
        label(d,(100,197),start.strftime('%H:%M'),13,620,'lm')
        label(d,(378,197),end.strftime('%H:%M'),13,620,'rm')
        d.line((147,197,330,197),255)
        x=147+round(183*min(1,max(0,elapsed/(SECONDS-1.2))))
        d.line((147,197,x,197),255,3)
        d.ellipse((x-3,194,x+3,200),255)
        return im


@lru_cache(maxsize=8)
def _caption(time, temperature, conditions, zone):
    im=Image.new('L',(400,36))
    d=ImageDraw.Draw(im)
    label(d,(13,18),'REPLAY',13,710,'lm')
    label(d,(85,18),time,19,640,'lm')
    if font(12,560).getlength(zone)<44:
        label(d,(179,19),zone,12,560,'lm')
    label(d,(386,18),f'{temperature}  {conditions}',14,620,'rm')
    return im.point([0]*110+[255]*146,'1')
