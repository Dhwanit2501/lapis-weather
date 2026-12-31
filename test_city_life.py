"""Native-scale street and coastal life. No hardware, network or wall clock."""
from datetime import datetime
from types import SimpleNamespace
from unittest import TestCase

from PIL import Image, ImageChops

import city_life
from california import Options, SF
from living_bay import TONES, monochrome, plate


RUSH = datetime(2026,7,6,8,tzinfo=SF)  # Monday
SATURDAY = RUSH.replace(day=4,hour=13)
BASE = Image.new('L',(400,240),127)


def frame(index, t=0., when=RUSH, kind='sun', night=False, base=BASE, weather=None, **kw):
    im = base.copy()
    city_life.draw(im,index,when,t,night,kind,weather,Options(**kw),(0,0))
    return im


def screen(im):
    return monochrome(im.point(TONES))


class CityLifeTests(TestCase):
    def test_rhythm(self):
        def level(h, weekend=False, kind='sun'):
            return city_life.activity((SATURDAY if weekend else RUSH).replace(hour=h),kind)
        for day in (RUSH,SATURDAY):
            for m in range(0,1440,15):
                for kind in ('sun','storm','rain','fog','snow','unknown'):
                    value = city_life.activity(day.replace(hour=m//60,minute=m%60),kind)
                    self.assertTrue(0. <= value <= 1.)
        self.assertLess(level(3),.1)
        self.assertGreater(level(8),level(8,True))
        self.assertGreater(level(17),level(13))
        self.assertGreater(level(13,True),level(13))
        self.assertGreater(level(21,True),level(21))
        self.assertLess(level(8,kind='storm'),level(8))
        self.assertGreater(city_life.activity(None,'unknown'),0.)

    def test_quiet_hours_switches_and_unrelated_scenes(self):
        for index in range(20):
            self.assertEqual(frame(index,kind='rain',traffic=False),BASE)
            self.assertEqual(frame(index,kind='rain',effects=False),frame(index))
            def asleep(t):
                return frame(index,t,RUSH.replace(hour=3),'moon',True)
            self.assertEqual(asleep(0),asleep(30))
        for index in (-1,4,5,10,11,14,18,20):
            self.assertEqual(frame(index,kind='fog'),BASE)
        self.assertEqual(frame(1,wildlife=False),frame(1))

    def test_bus_moves_with_steiner_car_and_cabin_lights(self):
        # The 08:00 coach uses the first visible native car's 30 px/s slot.
        for t in (0.,1.,3.5):
            x = round(30*(t+6))-24
            y = 187-round(.053*x)
            a = frame(1,t)
            b = frame(1,t,RUSH.replace(hour=18),'moon',True)
            self.assertEqual(a.getpixel((x-12,y-22)),0)
            self.assertEqual(a.getpixel((x-19,y-12)),0)
            self.assertEqual(b.getpixel((x-19,y-12)),255)
            self.assertEqual(frame(1,t),a)
        # No buses in the bakery delivery slot before eight.
        self.assertEqual(frame(1,when=RUSH.replace(hour=7)).getpixel((144,157)),127)

    def test_fog_lights_move_without_touching_landmarks(self):
        for i in (0,2,6,9,12):
            with self.subTest(index=i):
                a = frame(i,kind='fog')
                b = frame(i,1,kind='fog')
                self.assertNotEqual(screen(a),screen(b))
                self.assertEqual(a,frame(i,weather=SimpleNamespace(fog=.8)))
                self.assertEqual(frame(i,kind='fog',effects=False),BASE)
        # At native scale, only the circular headlamp of coach 26 changes.
        changed = ImageChops.difference(frame(8,kind='fog'),frame(8))
        self.assertEqual(changed.crop((100,40,270,169)).getbbox(),(107,92,122,107))

    def test_walkers_and_umbrellas_survive_the_display_screen(self):
        for i in (1,3,7,8,13,15,16,17,19):
            with self.subTest(index=i):
                a = frame(i,0,SATURDAY,'rain')
                b = frame(i,1.8,SATURDAY,'rain')
                self.assertNotEqual(screen(a),screen(b))
                self.assertEqual(a,frame(i,0,SATURDAY,'rain'))
        # Grant Avenue: an umbrella extends above the head in dry weather.
        hood = (187,155,200,158)
        self.assertEqual(frame(15).crop(hood),BASE.crop(hood))
        self.assertNotEqual(frame(15,kind='rain').crop(hood),BASE.crop(hood))
        self.assertNotEqual(frame(15,kind='rain',weather=SimpleNamespace(wind=25)),
                            frame(15,kind='rain',weather=SimpleNamespace(wind=-25)))

    def test_shop_closing_and_summer_waterfront(self):
        for i in (15,16,19):
            lit = frame(i,0,SATURDAY.replace(hour=19),'moon',True)
            closed = frame(i,0,SATURDAY.replace(hour=3),'moon',True)
            self.assertGreater(lit.histogram()[255],closed.histogram()[255])
        for i in (3,17,16,19):
            winter = SATURDAY.replace(month=4)  # also a Saturday
            summer = frame(i,when=SATURDAY)
            quiet = frame(i,when=winter)
            self.assertEqual(quiet,frame(i,when=SATURDAY,seasons=False))
            self.assertGreater(sum(ImageChops.difference(summer,BASE).tobytes()),
                               sum(ImageChops.difference(quiet,BASE).tobytes()))
        for i in (3,19):
            water = (0,182,400,215)
            self.assertNotEqual(frame(i,when=SATURDAY).crop(water),BASE.crop(water))
            self.assertEqual(frame(i,when=SATURDAY,kind='storm').crop(water),BASE.crop(water))

    def test_engraved_landmarks_stay_clear(self):
        boxes = {8:(95,54,248,120),13:(165,33,266,118),15:(100,25,320,135),
                 16:(327,96,373,110),19:(173,30,280,154)}
        for index, box in boxes.items():
            for t in (0.,7.,19.,32.):
                base = plate(index,t,False,'rain',SATURDAY)[0]
                enriched = frame(index,t,SATURDAY,'rain',base=base)
                self.assertEqual(enriched.crop(box),base.crop(box))
                self.assertEqual(enriched.crop((0,215,400,240)),base.crop((0,215,400,240)))
