"""Offline checks in both luminance and final one-bit screen space."""
from dataclasses import replace
from datetime import datetime
from math import sin
from unittest import TestCase
from unittest.mock import patch

from PIL import Image, ImageChops

import celestial
import living_bay
import marine
import travel
import travel_art
import water_motion as water
from california import Options, SF, Weather
from rainfall import Drop, RainFrame
from scene_moments import behind
from weather_effects import monochrome


DAY = datetime(2026,12,23,12,tzinfo=SF)
FULL = DAY.replace(hour=23,minute=40)
BASE = Image.new('L',(400,240),129)
FAIR = Weather(61,0,True,DAY,{},wind=0,speed=0)
BUOY = marine.Marine(3,DAY,9414290,46026,{},(),(),
                     marine.Wind(DAY.timestamp(),18,270),
                     marine.Wave(DAY.timestamp(),12,13,285),None)


def frame(index, t=2., *, when=DAY, kind='sun', night=False, weather=None,
          tilt=0, tide=0., ferry=None, data=None, sample=None, view=None,
          base=BASE, pan=(0,0), **options):
    im = base.copy()
    water.draw(im,index,when,t,night,kind,weather,Options(**options),tilt,
               tide,ferry,data,sample,view,pan=pan)
    return im


def screen(im):
    return monochrome(im.point(living_bay.TONES))


class WaterTests(TestCase):
    def test_switches_land_bounds_and_replay(self):
        for index in range(20):
            with self.subTest(index=index):
                self.assertEqual(frame(index,kind='storm',effects=False),BASE)
                self.assertEqual(frame(index,kind='storm',water_motion=False),BASE)
                a = frame(index,kind='storm',ferry=.55)
                b = frame(index,3.25,kind='storm',ferry=.55)
                self.assertEqual(frame(index,kind='storm',ferry=.55),a)
                if index not in living_bay.SEA and index not in (5,11):
                    self.assertEqual(a,BASE)
                    continue
                self.assertNotEqual(screen(a),screen(b))
                self.assertEqual(a.crop((0,0,400,105)),BASE.crop((0,0,400,105)))
                self.assertEqual(a.crop((0,215,400,240)),BASE.crop((0,215,400,240)))

    def test_sets_follow_buoy_bearing_height_period_and_expiry(self):
        a = frame(3,4,data=BUOY)
        for change in (dict(period=7),dict(direction=90),dict(feet=2)):
            other = replace(BUOY,wave=replace(BUOY.wave,**change))
            self.assertNotEqual(screen(a),screen(frame(3,4,data=other)))
        for delta in (-5400,60):
            stamp = DAY.timestamp()+delta
            stale = replace(BUOY,wave=replace(BUOY.wave,stamp=stamp),
                            wind=replace(BUOY.wind,stamp=stamp))
            self.assertEqual(frame(3,data=stale),frame(3))
        self.assertEqual(frame(4,data=BUOY),frame(4))
        self.assertNotEqual(frame(3,data=BUOY),frame(3,data=replace(BUOY,wind=None)))
        self.assertEqual(frame(3,data=BUOY,weather=replace(FAIR,wind=-24)),
                         frame(3,data=BUOY,weather=FAIR))

    def test_separate_reef_runup_and_breaking_front(self):
        low = frame(3,tide=-1,data=BUOY)
        high = frame(3,tide=1,data=BUOY)
        for box in ((35,138,60,165),(13,165,137,191),(200,184,399,211)):
            self.assertNotEqual(screen(low).crop(box),screen(high).crop(box))
        # The crash projects above the waterline; the trail on the ridge
        # and the roof of the lighthouse never get whitecaps.
        wet = frame(3,0,data=BUOY)
        self.assertNotEqual(wet.crop((25,127,70,150)),BASE.crop((25,127,70,150)))
        self.assertEqual(wet.crop((120,35,380,120)),BASE.crop((120,35,380,120)))
        self.assertEqual(frame(4).crop((117,0,390,164)),BASE.crop((117,0,390,164)))

    def test_ferry_stern_and_bow_track_actual_hull_not_the_tide(self):
        for i in (6,14):
            for value in (None,-.5,True,1.1,'late'):
                self.assertEqual(frame(i,ferry=value),frame(i))
            self.assertEqual(frame(i,ferry=.53,traffic=False),frame(i,traffic=False))
            for tilt in (-22,0,22):
                t = 1.25
                boat = BASE.copy()
                behind(boat,i,t,False,'sun',when=DAY,ferry=.48)
                pan = round(3*sin(t*.083)-.8*tilt)
                x,y = round(17+366*.48)+pan,172+round(.7*sin(t*2))
                boat = ImageChops.offset(boat,pan,0)
                wake = frame(i,t,ferry=.48,tilt=tilt,cinematic=True,base=boat)
                silent = frame(i,t,tilt=tilt,cinematic=True,base=boat)
                changed = ImageChops.difference(wake,silent)
                self.assertIsNotNone(changed.crop((x-81,y-12,x-36,y+13)).getbbox())
                bow = changed.crop((x+4,y+1,x+18,y+4)).getbbox()
                if i==6 and tilt==-22:  # bow behind the nearest pier
                    self.assertIsNone(bow)
                else:
                    self.assertIsNotNone(bow)
                hull = (x-14,y-12,x+13,y+1)
                self.assertEqual(wake.crop(hull),boat.crop(hull))
                self.assertIsNone(changed.crop((x+19,0,400,240)).getbbox())
        # The nearby western span stands in front of the moving boat.
        pier = (221,152,226,178)
        self.assertEqual(frame(6,ferry=.64).crop(pier),BASE.crop(pier))

    def test_moon_tracks_ephemeris_and_visibility(self):
        def path(**kw):
            return frame(14,when=FULL,night=True,kind='moon',traffic=False,**kw)
        dark = frame(14,when=FULL,night=True,kind='cloud',traffic=False)
        self.assertNotEqual(screen(path()),screen(dark))
        self.assertEqual(path(weather=replace(FAIR,fog=.91)),dark)
        self.assertEqual(path(weather=replace(FAIR,visibility=400)),dark)
        state = celestial.ephemeris(int(FULL.timestamp()//60))
        with patch.object(celestial,'ephemeris',return_value=state._replace(lit=.01)):
            self.assertEqual(path(),dark)
        for angle in (-20,20):
            delta = ImageChops.difference(path(tilt=angle),dark)
            self.assertGreater(delta.getbbox()[1],150)
            self.assertLess(delta.getbbox()[3],215)

    def test_rain_hits_share_camera_compensated_contact(self):
        rain = RainFrame(4.,.17,.8,(),.7)
        def impact(age,tilt=0):
            sample = rain._replace(drops=(Drop(age,216,2,True),))
            return ImageChops.difference(frame(14,sample=sample,tilt=tilt),
                                         frame(14,sample=rain,tilt=tilt))
        self.assertIsNone(impact(-.03).getbbox())
        self.assertIsNone(impact(.90).getbbox())
        near = impact(.07).getbbox()
        late = impact(.65).getbbox()
        self.assertLess(near[2]-near[0],late[2]-late[0])
        self.assertEqual(late[0]-18,impact(.65,18).getbbox()[0])
        sample=rain._replace(drops=(Drop(.65,216,2,True),))
        def moved(pan):
            return ImageChops.difference(frame(14,sample=sample,pan=pan),frame(14,sample=rain,pan=pan)).getbbox()
        self.assertEqual(moved((40,12))[:2],(late[0]-40,late[1]-12))
        self.assertIsNone(moved((40,-20)))
        self.assertEqual(frame(14,sample=rain._replace(rate=0)),frame(14))

    def test_lake_mirrors_the_actual_ridge_and_excludes_fannette(self):
        scene = BASE.copy()
        scene.paste(0,(227,71,251,81))
        def reflected(speed):
            kw = dict(weather=replace(FAIR,speed=speed),traffic=False)
            delta = ImageChops.difference(frame(10,base=scene,**kw),frame(10,**kw))
            delta.paste(0,(0,0,400,127))
            return delta
        calm = reflected(0)
        self.assertIsNotNone(calm.crop((219,153,261,179)).getbbox())
        self.assertGreater(sum(calm.tobytes()),sum(reflected(36).tobytes()))
        self.assertIsNone(ImageChops.multiply(calm,living_bay.plate(10,0,False,'sun')[1]).getbbox())
        self.assertEqual(frame(10,night=True,traffic=True),frame(10,night=True,traffic=False))
        self.assertNotEqual(frame(10),frame(10,traffic=False))

    def test_bridalveil_drift_stays_in_the_amphitheatre(self):
        def mist(east):
            return ImageChops.difference(frame(11,weather=replace(FAIR,wind=east)),BASE)
        left,right = mist(-30).getbbox(),mist(30).getbbox()
        self.assertLess(left[0],right[0])
        self.assertGreater(left[1],90)
        self.assertLess(right[3],156)

    def test_travel_never_uses_california_slot_or_marine_state(self):
        for key in ('nyc','london','ahmedabad','fuji','tokyo'):
            view = travel.View(key,key,3,12)
            a = frame(3,view=view,ferry=.5,tide=.86,data=BUOY)
            self.assertEqual(a,frame(11,view=view))
            if key=='tokyo':
                self.assertEqual(a,BASE)
                continue
            top = travel_art._WATER[key]
            self.assertEqual(a.crop((0,0,400,top)),BASE.crop((0,0,400,top)))
            self.assertNotEqual(screen(a),screen(frame(3,view=view,kind='rain')))
            cover = travel_art._plates(key,key,False)[1][1]
            self.assertIsNone(ImageChops.multiply(cover,ImageChops.difference(a,BASE)).getbbox())
