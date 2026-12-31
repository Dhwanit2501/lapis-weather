"""Offline tests of the local travel pass on native plates and panel pixels."""
from dataclasses import replace
from datetime import datetime
from unittest import TestCase

from PIL import Image, ImageChops

from california import Options, Weather
from living_bay import TONES, monochrome
import place_weather
import travel


# Kind, month and destination-local hour. Exercise every original plate.
CASES = {
    'nyc': ('rain',10,14), 'london': ('fog',11,9),
    'mumbai': ('storm',7,17), 'ahmedabad': ('sun',1,12),
    'fuji': ('sun',4,14), 'tokyo': ('rain',6,19),
    'alps': ('snow',1,11), 'paris': ('moon',9,22),
    'venice': ('rain',11,14), 'sydney': ('rain',3,12),
    'iceland': ('moon',2,22), 'dubai': ('sun',7,15),
    'gateway': ('storm',7,15), 'unity': ('rain',8,12),
    'oldcity': ('rain',7,16), 'taj': ('sun',10,6),
    'udaipur': ('moon',9,19), 'kutch': ('rain',8,13),
    'joshua': ('sun',3,12), 'deathvalley': ('sun',7,14),
    'shasta': ('partly',12,9), 'halfmoon': ('fog',7,10),
    'mendocino': ('storm',2,16), 'sequoia': ('sun',10,14),
}
WHEN = datetime(2026,1,14,12)
CALM = Weather(70,0,True,WHEN,{})
WIND = replace(CALM,speed=28,wind=-12)
HOT = replace(CALM,temperature=106)
RAIN = replace(WIND,code=63,rain=3.)
BASE = Image.new('L',(400,240),128)


def layer(key, kind='sun', *, when=WHEN, weather=CALM, night=False, t=2.4,
          tilt=0, base=BASE, **settings):
    im = base.copy()
    place_weather.draw(im,key,when,t,night,kind,weather,Options(**settings),tilt)
    return im


def visible(a,b):
    first, second = (monochrome(im.point(TONES)) for im in (a,b))
    return ImageChops.logical_xor(first,second).crop((0,0,400,211)).histogram()[255]


class PlaceWeatherTests(TestCase):
    def test_all_original_destinations_animate_above_toolbar(self):
        # Freeze the original scene so the boat, birds etc. can't pass this test.
        for key,(kind,month,hour) in CASES.items():
            with self.subTest(key=key):
                when = WHEN.replace(month=month,hour=hour)
                night = hour >= 19
                weather = {'rain':RAIN,'storm':replace(RAIN,rain=8.),
                           'snow':replace(WIND,temperature=25)}.get(kind,WIND)
                if key in ('ahmedabad','udaipur','taj'):
                    weather = CALM
                if key == 'deathvalley':
                    weather = HOT
                base = Image.new('L',BASE.size,39 if night else 212)
                travel.draw(base,key,2.4,night,kind,Options())
                args = dict(base=base,when=when,night=night,weather=weather)
                a = layer(key,kind,**args)
                b = layer(key,kind,t=4.4,**args)
                self.assertGreater(visible(base,a),15)
                self.assertGreater(visible(a,b),10)
                self.assertEqual(layer(key,kind,**args),a)
                self.assertEqual(layer(key,kind,effects=False,**args),base)

    def test_no_incidental_changes_or_missing_fields(self):
        for key in ('city:US:Example','other','nyc','london','dubai','mumbai','alps'):
            self.assertEqual(layer(key,'unknown',weather=None,traffic=False),BASE)
        for key in CASES:
            for tilt in (-28,28):
                with self.subTest(key=key,tilt=tilt):
                    frame = layer(key,'storm',night=True,weather=None,tilt=tilt)
                    self.assertEqual((frame.mode,frame.size),('L',BASE.size))

    def test_wind_wetness_and_festival_controls(self):
        kites = layer('ahmedabad')
        self.assertLess(ImageChops.difference(kites,BASE).getbbox()[3],82)
        for settings in ({'seasons':False},{'seasonal':False},{'night':True},
                         {'when':WHEN.replace(day=28)}):
            self.assertEqual(layer('ahmedabad',**settings),BASE)
        for key in ('dubai','ahmedabad','oldcity'):
            when = WHEN.replace(month=5)
            dust = layer(key,weather=WIND,when=when)
            self.assertNotEqual(dust,BASE)
            self.assertNotEqual(dust,layer(key,weather=replace(WIND,wind=12),when=when))
            self.assertEqual(layer(key,weather=replace(WIND,wet=.8),when=when),BASE)
            self.assertEqual(layer(key,weather=replace(WIND,wet=.8),memory=False,when=when),dust)
        july = WHEN.replace(month=7)
        spray = layer('mumbai','rain',weather=RAIN,when=july)
        self.assertEqual(spray.crop((0,0,180,240)),BASE.crop((0,0,180,240)))
        self.assertNotEqual(spray,layer('mumbai','rain',weather=RAIN))
        self.assertNotEqual(spray,layer('mumbai','storm',weather=RAIN,when=july))

    def test_water_sits_in_salt_pan_pool_and_canal(self):
        flooded = layer('kutch',when=WHEN.replace(month=8))
        self.assertGreaterEqual(ImageChops.difference(flooded,BASE).getbbox()[1],170)
        self.assertEqual(layer('kutch',when=WHEN.replace(month=8),seasons=False),BASE)
        hills = Image.new('L',BASE.size,245)
        hills.paste(0,(0,95,400,114))
        haze = layer('kutch',weather=HOT,base=hills)
        self.assertEqual(ImageChops.difference(haze,hills).getbbox()[3],132)
        self.assertEqual(layer('kutch',weather=HOT,base=hills,night=True),hills)
        self.assertEqual(layer('venice','rain',when=WHEN.replace(month=6)),BASE)
        high = layer('venice','rain',when=WHEN.replace(month=11))
        self.assertNotEqual(high,BASE)
        middle = (140,0,250,240)
        self.assertEqual(high.crop(middle),BASE.crop(middle))
        for key in ('venice','kutch','gateway','unity','taj','udaipur','mumbai'):
            self.assertEqual(layer(key,'storm',water_motion=False),BASE)

    def test_udaipur_reflections_preserve_the_existing_boat(self):
        for tilt in (-28,28):
            lake = Image.new('L',BASE.size,37)
            travel.draw(lake,'udaipur',2.4,True,'moon',Options(),tilt)
            reflected = layer('udaipur','moon',base=lake,night=True,tilt=tilt)
            self.assertGreater(visible(lake,reflected),500)
            x = 227+round(tilt*.42)
            boat = (x-30,148,x+33,175)
            self.assertEqual(reflected.crop(boat),lake.crop(boat))
            unmasked = layer('udaipur','moon',base=lake,night=True,tilt=tilt,traffic=False)
            self.assertNotEqual(reflected.crop(boat),unmasked.crop(boat))

    def test_taj_local_dawn_and_pool_registration(self):
        rise = WHEN.replace(hour=8,minute=10)
        sunrise = replace(CALM,sun={WHEN.date():(rise,WHEN.replace(hour=17))})
        self.assertNotEqual(layer('taj',when=rise,weather=sunrise,water_motion=False),BASE)
        self.assertEqual(layer('taj',when=rise,weather=sunrise,deep_fog=False,water_motion=False),BASE)
        self.assertEqual(layer('taj',weather=sunrise,water_motion=False),BASE)
        for tilt in (-28,28):
            pool = layer('taj',tilt=tilt)
            x,y,u,v = ImageChops.difference(pool,BASE).getbbox()
            self.assertEqual((x+u-1)//2,200+round(-.38*tilt))
            self.assertGreater(y,158)

    def test_snow_blossoms_and_forest_light(self):
        april = WHEN.replace(month=4)
        blossoms = layer('fuji',when=april)
        self.assertLess(ImageChops.difference(blossoms,BASE).getbbox()[2],150)
        self.assertEqual(layer('fuji',when=april,seasons=False),BASE)
        snow = layer('fuji','snow',when=april,seasons=False)
        self.assertGreater(ImageChops.difference(snow,BASE).getbbox()[0],230)
        self.assertEqual(layer('sequoia',shadows=False),BASE)
        self.assertNotEqual(layer('sequoia'),BASE)
        self.assertNotEqual(layer('sequoia',when=WHEN.replace(month=10),shadows=False),BASE)
        self.assertEqual(layer('sequoia',night=True,seasons=False),BASE)
        self.assertEqual(layer('shasta','cloud',weather=WIND,cloud_depth=False),BASE)

    def test_existing_train_and_lift_get_accents_not_duplicates(self):
        # First window opening at this time; later the train is off-screen.
        for t,passing in ((2.4,True),(9,False)):
            args = dict(night=True,t=t,weather=RAIN)
            on = layer('tokyo','rain',**args)
            off = layer('tokyo','rain',traffic=False,**args)
            self.assertEqual(on != off,passing)
            if passing:
                self.assertEqual(ImageChops.difference(on,off).getbbox()[1],164)
        self.assertEqual(layer('alps',traffic=False),BASE)
        self.assertNotEqual(layer('alps','snow',traffic=False),BASE)
        self.assertNotEqual(layer('alps','snow'),layer('alps','snow',traffic=False))
        self.assertEqual(layer('paris','moon',night=True,rare_moments=False),BASE)

    def test_aurora_uses_existing_curtain_and_preserves_church(self):
        dark = Image.new('L',BASE.size,26)
        travel.draw(dark,'iceland',2.4,True,'moon',Options())
        glow = layer('iceland','moon',night=True,base=dark)
        x,y,u,v = ImageChops.difference(glow,dark).getbbox()
        self.assertGreater(y,139)
        self.assertLess(u,247)
        self.assertIsNone(ImageChops.subtract(dark,glow).getbbox())
        for settings in ({'sky_events':False},{'when':WHEN.replace(month=6)}):
            self.assertEqual(layer('iceland','moon',night=True,base=dark,**settings),dark)
        self.assertEqual(layer('iceland','cloud',night=True,base=dark),dark)
