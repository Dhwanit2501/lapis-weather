"""Offline native-scale regression tests for the glass and HUD passes."""
from dataclasses import replace
from datetime import datetime
from math import dist
from unittest import TestCase

from PIL import Image, ImageChops, ImageFilter

from california import Options, SF, Weather
from living_bay import TONES
from rainfall import RAIN_SAMPLES, field
from wallpaper import text_layers
from weather_effects import monochrome
import window_glass as glass


NOW = datetime(2026,1,6,8,58,tzinfo=SF)
FAIR = Weather(66,0,True,NOW,{})
RAIN = replace(FAIR,code=63,rain=4.)
BASE = Image.new('L',(400,240),118)
READING = (58,'Rain','rain',(64,49),'SF','Rain in ~30 min')
HUD = text_layers(NOW,READING,'Golden Gate Bridge',0,20,'full',None)[0]


def pane(kind='rain', weather=RAIN, *, t=1.2, tilt=(0,0), wipe=None, sample=None, base=BASE):
    im = base.copy()
    glass.draw(im,t,NOW,kind,weather,sample,tilt,wipe)
    return im


def type_frame(kind, t=3., *, mask=HUD, when=NOW, weather=FAIR, night=False, **opts):
    im = mask.copy()
    glass.lettering(im,mask,t,when,kind,weather,night,Options(**opts))
    return im


def changed(im):
    return im.width*im.height-im.histogram()[0]


class WindowTests(TestCase):
    def test_no_input_and_warm_clear_bypass(self):
        for kind in ('unknown','sun','cloud','partly','moon'):
            for weather in (None,FAIR):
                self.assertEqual(pane(kind,weather),BASE)
        self.assertNotEqual(pane('rain',None),BASE)
        self.assertNotEqual(pane('snow',None),BASE)
        self.assertEqual(pane('rain',RAIN,sample=field(1.,RAIN_SAMPLES[0])._replace(gain=0)),BASE)

    def test_beads_are_sparse_screened_and_repeatable(self):
        t = 343216.25
        im = pane(t=t)
        self.assertNotEqual(im,pane(t=t+.5))
        self.assertEqual(im,pane(t=t))
        self.assertEqual(im.crop((0,215,400,240)).getextrema(),(118,118))
        changes = []
        for profile in RAIN_SAMPLES:
            sample = field(1.2,profile)
            scene = pane('cloud',None,sample=sample)
            changes.append(changed(ImageChops.difference(scene,BASE)))
            self.assertNotEqual(monochrome(scene.point(TONES)),monochrome(BASE.point(TONES)))
        self.assertLess(0,changes[0])
        self.assertLess(changes[0],changes[-1])
        self.assertLess(changes[-1],500)

    def test_coalescence_and_tilt(self):
        def drops(phase, tilt=(0,0)):
            return list(glass._pair(180,80,phase,1,*tilt))
        a,b = drops(.25)
        c,d = drops(.54)
        self.assertGreater(dist(a[:2],b[:2]),dist(c[:2],d[:2]))
        self.assertLessEqual(dist(c[:2],d[:2]),c[2]+d[2])
        joined, = drops(.57)
        self.assertGreater(joined[2],max(c[2],d[2]))
        self.assertGreater(drops(.73)[0][1],joined[1])
        for axis in (0,1):
            lo = drops(.76,(-28,-19))[0][axis]
            hi = drops(.76,(28,19))[0][axis]
            self.assertLess(lo,drops(.76)[0][axis])
            self.assertGreater(hi,drops(.76)[0][axis])
        self.assertNotEqual(pane(tilt=(28,0)),pane(tilt=(-28,0)))
        self.assertNotEqual(pane(tilt=(0,19)),pane(tilt=(0,-19)))

    def test_drop_refracts_underlying_landscape(self):
        scene = BASE.copy()
        scene.paste(231,(70,45,91,48))
        scene.paste(12,(70,61,91,64))
        glass._lens(scene.load(),80,54,4)
        self.assertGreater(scene.getpixel((80,55)),scene.getpixel((80,53)))
        self.assertEqual(scene.crop((70,45,91,48)).getextrema(),(231,231))

    def test_frost_and_condensation_stay_at_the_edges(self):
        cold = replace(FAIR,temperature=37,humidity=85)
        dew = pane('sun',cold)
        frost = pane('sun',replace(cold,temperature=29))
        self.assertNotEqual(dew,pane('sun',replace(cold,humidity=35)))
        self.assertNotEqual(dew,frost)
        for im in (dew,frost,pane('fog',FAIR)):
            delta = ImageChops.difference(im,BASE)
            self.assertIsNone(delta.crop((26,26,374,189)).getbbox())
            self.assertIsNone(delta.crop((0,215,400,240)).getbbox())
            self.assertTrue(delta.crop((0,60,23,158)).getbbox())
            self.assertTrue(delta.crop((378,60,400,158)).getbbox())

    def test_sweep_includes_heavy_streams(self):
        downpour=replace(RAIN,code=65,rain=12.)
        self.assertEqual(pane(weather=downpour,wipe=(1.,1)).crop((0,0,400,215)),BASE.crop((0,0,400,215)))
        self.assertEqual(pane(weather=downpour,wipe=(21.,1)),pane(weather=downpour))

    def test_sweep_clears_only_the_pane_then_weather_returns(self):
        for kind in ('storm','snow','fog'):
            with self.subTest(kind=kind):
                original = pane(kind)
                for sign in (-1,1):
                    self.assertEqual(pane(kind,wipe=(0.,sign)),original)
                    im = pane(kind,wipe=(.39,sign))
                    left,right = (0,0,150,215),(250,0,400,215)
                    dry,wet = (left,right) if sign>0 else (right,left)
                    self.assertEqual(im.crop(dry),BASE.crop(dry))
                    self.assertEqual(im.crop(wet),original.crop(wet))
                    self.assertEqual(pane(kind,wipe=(1.,sign)),BASE)
                    self.assertNotEqual(pane(kind,wipe=(10.,sign)),BASE)
                    self.assertEqual(pane(kind,wipe=(58.,sign)),original)


class LetteringTests(TestCase):
    def test_never_erodes_ink_or_touches_small_print(self):
        saved = HUD.copy()
        for kind in ('sun','partly','moon','cloud','snow','fog','rain','storm'):
            with self.subTest(kind=kind):
                frame = type_frame(kind,night=kind=='moon')
                self.assertEqual(HUD,saved)
                self.assertEqual(ImageChops.multiply(frame,HUD),HUD)
                delta = ImageChops.difference(monochrome(frame).convert('L'),HUD)
                self.assertTrue(delta.crop((0,6,180,66)).getbbox())
                self.assertTrue(delta.crop((267,6,400,52)).getbbox())
                self.assertIsNone(delta.crop((0,66,400,240)).getbbox())
                self.assertIsNone(delta.crop((267,52,400,240)).getbbox())
                self.assertLess(changed(delta),480)

    def test_respects_settings_and_absent_clock(self):
        self.assertEqual(type_frame('snow',lettering=False),HUD)
        self.assertEqual(type_frame('fog',effects=False),HUD)
        self.assertEqual(type_frame('sun',wildlife=False,shadows=False),HUD)
        self.assertEqual(type_frame('unknown',weather=None),HUD)
        minimal = text_layers(NOW,READING,'SF',0,20,'minimal',None)[0]
        blank = Image.new('L',HUD.size)
        for kind in ('sun','rain','snow','fog'):
            self.assertEqual(type_frame(kind,mask=blank),blank)
            im = type_frame(kind,mask=minimal)
            self.assertIsNone(im.crop((0,0,180,66)).getbbox())
            self.assertNotEqual(im,minimal)

    def test_precipitation_mist_and_birds_move_behind_digits(self):
        for kind in ('rain','storm','snow','fog','sun'):
            a = type_frame(kind,1.,shadows=False)
            b = type_frame(kind,3.,shadows=False)
            self.assertNotEqual(monochrome(a),monochrome(b),kind)
            self.assertEqual(a,type_frame(kind,1.,shadows=False))
        birds = ImageChops.difference(type_frame('sun',shadows=False),HUD)
        self.assertIsNone(ImageChops.multiply(birds,HUD.filter(ImageFilter.MaxFilter(3))).getbbox())
        self.assertIsNone(birds.crop((180,0,400,240)).getbbox())
        self.assertEqual(type_frame('moon',night=True),type_frame('moon',night=True,wildlife=False))

    def test_sun_tracks_local_time_and_night_has_a_fine_rim(self):
        morning = type_frame('sun',wildlife=False)
        evening = type_frame('sun',when=NOW.replace(hour=16),wildlife=False)
        self.assertNotEqual(monochrome(morning),monochrome(evening))
        moon = type_frame('moon',night=True)
        self.assertNotEqual(monochrome(moon),monochrome(morning))
        self.assertIsNone(ImageChops.subtract(moon,HUD.filter(ImageFilter.MaxFilter(7))).getbbox())
