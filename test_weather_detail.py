"""Native-scale checks; no app, network or device required."""
from dataclasses import replace
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest import TestCase

from PIL import Image, ImageChops

from bridge_art import bridge, western_span
from california import Options, SF, Weather
from living_bay import TONES, monochrome, plate
import weather_detail as detail


MORNING = datetime(2026,1,6,8,10,tzinfo=SF)
NOON = MORNING.replace(hour=12)
CLEAR = Weather(58,0,True,MORNING,{})
WET = replace(CLEAR,wet=1.)
RAIN = replace(WET,code=65,rain=10.)
SNOW = replace(CLEAR,code=73,temperature=28)
BASE = Image.new('L',(400,240),128)


def frame(index, weather=CLEAR, kind='sun', t=0., *, when=MORNING, night=False,
          traffic=True, terrain=None, tilt=(0,0), base=BASE):
    im = base.copy()
    opts = Options(traffic=traffic,cinematic=False)
    detail.draw(im,index,when,t,night,kind,weather,opts,tilt,terrain)
    return im


def delta(im, base=BASE):
    return ImageChops.difference(im,base)


class DetailTests(TestCase):
    def test_bypass_and_repeatability(self):
        for i in range(20):
            with self.subTest(index=i):
                self.assertEqual(frame(i),BASE)
                self.assertEqual(frame(i,None),BASE)
                w = replace(RAIN,wind=-36.)
                a = frame(i,w,'rain',3.25)
                self.assertNotEqual(a,frame(i,w,'rain',3.6))
                self.assertEqual(a,frame(i,w,'rain',3.25))
                self.assertEqual(a.crop((0,216,400,240)).getextrema(),(128,128))
        for i in (-1,20,32):
            self.assertEqual(frame(i,RAIN,'rain'),BASE)

    def test_streams_on_glass_not_drizzle_and_gutters_on_eaves(self):
        self.assertEqual(frame(4,replace(RAIN,rain=.25),'rain'),BASE)
        a = frame(4,RAIN,'rain')
        b = frame(4,RAIN,'rain',tilt=(8,3))
        # Stream is stationary in screen space but keeper's roof moves.
        self.assertNotEqual(delta(a).crop((60,12,80,85)).getbbox(),None)
        self.assertEqual(a.crop((60,12,80,85)),b.crop((52,9,72,82)))
        self.assertNotEqual(delta(a).crop((186,98,197,128)).getbbox(),None)
        self.assertEqual(a.crop((186,98,197,128)),b.crop((186,98,197,128)))
        self.assertEqual(a,frame(4,replace(RAIN,rain=None),'rain'))
        self.assertNotEqual(a,frame(4,RAIN,'rain',night=True))

    def test_pools_mirror_the_actual_frame_and_recede_as_it_dries(self):
        road = BASE.copy()
        road.paste(0,(109,164,140,169))
        a = frame(5,WET,base=road)
        self.assertLess(a.getpixel((124,170)),128)
        self.assertNotEqual(frame(5,WET,t=1,base=road),a)
        b = frame(5,replace(WET,wet=.4),base=road)
        self.assertGreater(sum(delta(a,road).tobytes()),sum(delta(b,road).tobytes()))
        self.assertEqual(frame(5,CLEAR,base=road),road)
        self.assertEqual(frame(5,replace(WET,temperature=32),when=NOON),BASE)

    def test_lamps_follow_real_car_slots_and_traffic_toggle(self):
        def lamps(index,t):
            return delta(frame(index,WET,t=t,night=True),
                         frame(index,WET,t=t,traffic=False,night=True))
        # daily_motion._steiner: front lamp starts 19 px ahead of the car.
        for t in (0.,1.,2.):
            x = round((6+t)*30)-24
            self.assertGreater(lamps(1,t).getpixel((x+19,188-round(.053*x))),100)
        for i in (0,1,2,6,7,8,9,12):
            with self.subTest(index=i):
                self.assertNotEqual(lamps(i,0),lamps(i,1))
        self.assertTrue(lamps(8,0).crop((220,179,270,205)).getbbox())
        self.assertIsNone(lamps(0,0).crop((0,151,400,240)).getbbox())

    def test_wind_moves_foliage_and_carries_leaves_downwind(self):
        east = replace(CLEAR,wind=38.)
        west = replace(east,wind=-38.)
        for i in range(20):
            with self.subTest(index=i):
                self.assertNotEqual(frame(i,east),frame(i,west))
                self.assertNotEqual(frame(i,east),frame(i,east,t=.64))
        # At the pier there are no rooted trees: leaves enter from outside.
        self.assertLess(delta(frame(16,east)).getbbox()[0],60)
        self.assertGreater(delta(frame(16,west)).getbbox()[2],340)
        self.assertEqual(frame(10,replace(CLEAR,speed=38.)),frame(10,east))
        self.assertIsNotNone(delta(frame(17,east)).crop((165,45,272,72)).getbbox())

    def test_cold_morning_caps_and_breath(self):
        cold = replace(CLEAR,temperature=36)
        self.assertEqual(frame(4,cold,when=NOON),BASE)
        self.assertEqual(frame(4,replace(cold,temperature=48)),BASE)
        for i,x,y in ((1,84,100),(4,251,62),(7,43,70),(14,140,68)):
            box = (x-8,y-33,x+8,y)
            self.assertNotEqual(frame(i,cold).crop(box),frame(i,cold,t=.76).crop(box))
        # No disembodied breath on an empty trail; pulses are intermittent.
        self.assertEqual(frame(5,cold,traffic=False),BASE)
        samples = [frame(5,cold,t=t*.25) for t in range(13)]
        self.assertTrue(any(a.crop((147,141,165,155))!=samples[0].crop((147,141,165,155))
                            for a in samples))
        self.assertTrue(any(frame(8,cold,t=t*.25)!=BASE for t in range(13)))

    def test_heat_refracts_detail_above_real_roads_only(self):
        hot = replace(CLEAR,temperature=100)
        for i in (0,1,2,6,7,8,9,12,15,18):
            base = plate(i,0.,False,'sun')[0]
            a = frame(i,hot,base=base)
            b = frame(i,hot,t=.55,base=base)
            self.assertNotEqual(monochrome(a.point(TONES)),monochrome(b.point(TONES)),i)
            self.assertEqual(a.crop((0,0,400,72)),base.crop((0,0,400,72)))
            self.assertEqual(frame(i,hot,base=base,night=True),base)
            self.assertEqual(frame(i,hot,'fog',base=base),base)
        woods = plate(5,0.,False,'sun')[0]
        self.assertEqual(frame(5,hot,base=woods),woods)

    def test_snow_builds_at_fixed_sites_on_all_twenty_plates(self):
        for i in range(20):
            with self.subTest(index=i):
                early = frame(i,SNOW,'snow',0,when=NOON)
                late = frame(i,SNOW,'snow',12,when=NOON)
                self.assertGreater(late.histogram()[255],early.histogram()[255])
                self.assertEqual(late,frame(i,SNOW,'snow',12,when=NOON))
                self.assertEqual(late.crop((0,190,400,240)).getextrema(),(128,128))
        self.assertTrue(delta(frame(10,SNOW,'snow',12)).crop((0,30,55,90)).getbbox())
        self.assertIsNone(delta(frame(16,SNOW,'snow',12)).crop((327,97,373,109)).getbbox())
        self.assertIsNone(delta(frame(15,SNOW,'snow',12)).crop((185,78,242,96)).getbbox())

    def test_snow_on_both_suspension_cables_matches_the_engraving(self):
        for i,mask,x in ((0,bridge()[1],168),(6,western_span(False)[1],186)):
            y = next(y for y in range(15,115) if mask.getpixel((x,y)))
            im = frame(i,SNOW,'snow',12)
            self.assertTrue(delta(im).crop((x-1,y-2,x+2,y+1)).getbbox())
            self.assertEqual(im.crop((130,168,210,192)).getextrema(),(128,128))

    def test_live_snow_uses_consecutive_history_not_device_uptime(self):
        hourly = ((NOON-timedelta(hours=1),29,'sun',0),(NOON,28,'snow',100))
        fresh = replace(SNOW,hourly=hourly)
        a = frame(10,fresh,'snow',1,when=NOON)
        self.assertEqual(a,frame(10,fresh,'snow',987654.,when=NOON))
        b = frame(10,fresh,'snow',1,when=NOON+timedelta(minutes=35))
        self.assertGreater(b.histogram()[255],a.histogram()[255])
        terrain = SimpleNamespace(index=10,depth=15.)
        self.assertNotEqual(frame(10,CLEAR,terrain=terrain),BASE)
        self.assertEqual(frame(11,CLEAR,terrain=terrain),BASE)
        self.assertEqual(frame(11,CLEAR,terrain=SimpleNamespace(index=11,depth=0.,
                         snow=SimpleNamespace(value=85.))),BASE)
