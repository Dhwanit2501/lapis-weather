"""Exercise real report boundaries, not a clock-driven demo loop."""
from dataclasses import replace
from datetime import datetime
from unittest import TestCase
from PIL import Image, ImageChops

import bay_area_weather as app
from california import SF, Weather
from outlook import Outlook
from rainfall import RainTrack, field
from weather_story import Front, Passage, clouds
from weather_effects import STRIKES, strike_at
from storm_depth import depth, pulse, reflect, sky
from bridge_art import strike

NOW=datetime(2026,3,11,8,30,tzinfo=SF)
CLEAR=Weather(52,0,True,NOW,{},sun={NOW.date():(NOW.replace(hour=7),NOW.replace(hour=19))},wind=2.)
WET=replace(CLEAR,code=63,rain=4.,wind=-14.)


class PassageTests(TestCase):
    def test_approaching_but_not_raining(self):
        front=Front()
        for offset,amount,snow in ((1801,1,False),(1100,1,True),(5,0,False),(-1,1,False)):
            data=Outlook(periods=((NOW.timestamp()+offset,amount,snow),))
            self.assertIsNone(front.update(CLEAR,1,NOW,data))
        story=front.update(CLEAR,2,NOW,Outlook(periods=((NOW.timestamp()+670,.9,False),)))
        self.assertGreater(story.cloud,.4)
        self.assertGreater(story.breeze,1)
        self.assertIsNone(story.rain(None))
        self.assertEqual(CLEAR.code,0)

    def test_visible_report_change_and_continuity(self):
        front=Front(); rain=RainTrack()
        front.update(CLEAR,100000,NOW)
        rain.update(CLEAR,100000)
        levels=[]
        for t in (100001,100004,100007,100013):
            story=front.update(WET,t,NOW)
            profile=story.rain(rain.update(WET,t))
            levels.append(profile.rate)
            self.assertTrue(profile.varied)
            if t==100001:
                self.assertAlmostEqual((t*WET.wind/12+story.wind_offset)%800,(t*CLEAR.wind/12)%800)
        self.assertTrue(all(b>a for a,b in zip(levels,levels[1:])))
        last=field(t,profile,rain.wet,rain.arrivals)
        story=front.update(CLEAR,t+.03,NOW)
        tail=story.rain(rain.update(CLEAR,t+.03,trailing=True))
        nxt=field(t+.03,tail,rain.wet,rain.arrivals)
        for d in last.drops:
            if d.age<0:
                self.assertTrue(any(d.x==n.x and d.size==n.size and abs(n.age-d.age-.03)<1e-6 for n in nxt.drops))
        self.assertTrue(story.clearing)
        late=front.update(CLEAR,t+10.1,NOW)
        self.assertGreater(late.rainbow,.95)
        self.assertLess(late.rain(None).rate,.02)
        self.assertIsNone(front.update(CLEAR,t+12,NOW).rain(None))
        self.assertEqual(front.update(CLEAR,t+31,NOW).cloud if front.offset else 0,0)
        self.assertIsNone(front.update(None,t+32,NOW))
        self.assertIsNone(front.update(WET,t+33,NOW))
        self.assertIsNone(front.update(replace(CLEAR,station=11),t+34,NOW))
        self.assertIsNone(front.update(replace(WET,station=11),t+95,NOW))

    def test_no_arc_at_noon_or_night(self):
        for hour in (13,23):
            f=Front();time=NOW.replace(hour=hour)
            f.update(WET,1,time); f.update(CLEAR,2,time)
            self.assertEqual(f.update(CLEAR,13,time).rainbow,0.)
        plate=Image.new('L',(400,240),178)
        bank=Image.new('L',(400,150),64)
        clouds(plate,Passage(cloud=.78,rainbow=.86),bank,True,False)
        self.assertLess(plate.getpixel((30,5)),178)
        self.assertEqual(plate.getpixel((30,180)),178)

    def test_storm_layers_use_existing_cues(self):
        levels={}
        for t,x in STRIKES:
            flash=strike_at(t+.07)
            self.assertIsNotNone(flash)
            self.assertIsNone(strike_at(t+.6))
            skyplate=Image.new('L',(400,240),52)
            sky(skyplate,flash,*strike(round(400*x)))
            levels[depth(x)]=pulse(*flash)
            self.assertLess(pulse(.47,x),pulse(.07,x))
            self.assertEqual(skyplate.getpixel((395,205)),52)
            self.assertEqual(skyplate.getextrema()[1]==255,depth(x)=='near')
        self.assertTrue(levels['far']<levels['middle']<levels['near'])
        from microclimate import _asphalt
        a=Image.new('L',(400,240),10); b=a.copy()
        reflect(b,15,1.65,(.05,.417))
        diff=ImageChops.difference(a,b)
        self.assertIsNotNone(diff.getbbox())
        self.assertIsNone(ImageChops.multiply(diff,ImageChops.invert(_asphalt(15))).getbbox())
        self.assertEqual(app.led_pixels('sun',1.)[4],[173,93,0])
