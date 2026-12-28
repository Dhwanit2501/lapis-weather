"""Daylight geometry and native one-bit visibility, without device dependencies."""
from dataclasses import replace
from datetime import datetime, timedelta
import unittest

from PIL import Image, ImageChops, ImageStat

from california import SF, Weather
import living_bay
import sun_shadows


RISE = datetime(2026, 7, 8, 7, tzinfo=SF)
SET = RISE + timedelta(hours=13)
SUN = Weather(65, 0, True, RISE, {}, wind=12)


def frame(index, fraction=.25, kind='sun', t=0, weather=SUN, base=None):
    im = Image.new('L', (400,240), 145) if base is None else base.copy()
    when = RISE + fraction*(SET-RISE)
    sun_shadows.draw(im,index,t,weather,when,RISE,SET,kind)
    return im


def mean(im, box):
    return ImageStat.Stat(im.crop(box)).mean[0]


class DaylightTests(unittest.TestCase):
    def test_no_night_or_storm_cast(self):
        for f in (-.01, 0, 1, 1.2):
            self.assertEqual(frame(5,f,'partly').getextrema(), (145,145))
        for kind in ('rain','snow','fog','moon','storm'):
            self.assertEqual(frame(5,kind=kind).getextrema(), (145,145))
        self.assertEqual(frame(5,weather=replace(SUN, fog=1)).getextrema(), (145,145))
        im = frame(21)
        for start,end in ((None,SET),(RISE,None),(SET,SET),(SET,RISE)):
            sun_shadows.draw(im,0,0,None,RISE,start,end,'sun')
        self.assertEqual(im.getextrema(), (145,145))

    def test_fraction_not_clock_hour_or_uptime(self):
        im = Image.new('L', (400,240), 145)
        start = RISE + timedelta(hours=2)
        sun_shadows.draw(im,0,987654,None,start+timedelta(hours=2),start,
                         start+timedelta(hours=8),'sun')
        self.assertEqual(im, frame(0))
        self.assertNotEqual(im, frame(0,.35))
        self.assertGreater(frame(0,.001).getextrema()[0], im.getextrema()[0])

    def test_all_native_scenes_survive_panel_screen_and_spare_hud(self):
        def panel(im):
            return living_bay.monochrome(im.point(living_bay.TONES))
        for index in range(20):
            with self.subTest(index=index):
                layer,mask = living_bay.plate(index,0,False,'sun')
                base = Image.new('L',(400,240),193)
                base.paste(layer,mask=mask)
                a = frame(index,base=base)
                b = frame(index,.75,base=base)
                delta = ImageChops.difference(panel(a),panel(b))
                self.assertGreater(delta.histogram()[255], 100)
                for im in (a,b,frame(index,kind='partly',base=base)):
                    _,top,_,end = ImageChops.difference(im,base).getbbox()
                    self.assertGreaterEqual(top, 83)
                    self.assertLessEqual(end, 177)

    def test_bridge_deck_and_projected_cables_both_move(self):
        for index,sea in ((0,154),(6,158)):
            delta = ImageChops.difference(frame(index),frame(index,.75))
            for box in ((0,112,400,148),(0,sea,400,177)):
                self.assertGreater(ImageStat.Stat(delta.crop(box)).sum[0], 10000)
            self.assertEqual(delta.crop((176,87,207,105)).getbbox(), None)

    def test_reversing_window_bays_and_forest_beams(self):
        for index,left,right in ((1,(47,130,56,154),(70,130,78,154)),
                                 (5,(135,113,172,137),(228,113,260,137))):
            am,pm = frame(index),frame(index,.75)
            if index==5:  # shafts travel away from the sun
                left,right = right,left
            self.assertGreater(mean(am,left),mean(pm,left)+10)
            self.assertLess(mean(am,right),mean(pm,right)-10)

    def test_noon_shortens_road_shadows(self):
        for index,road in ((7,(146,90,250,169)),(8,(0,143,400,175))):
            def covered(f):
                return sum(frame(index,f).crop(road).histogram()[:130])
            self.assertGreater(min(covered(.18),covered(.82)), 2*covered(.5))

    def test_clouds_follow_wind_without_painting_the_sky(self):
        for kind in ('partly','cloud'):
            a = frame(10,.5,kind,5)
            self.assertNotEqual(a,frame(10,.5,kind,10))
            self.assertEqual(a,frame(10,.5,kind,-5,replace(SUN,wind=-12)))
            self.assertEqual(frame(10,.5,kind,20,replace(SUN,wind=0)),frame(10,.5,kind,0))
            self.assertEqual(a.crop((210,135,240,150)).getextrema(), (145,145))
        sky = frame(3,kind='partly')
        self.assertEqual(sky.crop((0,85,100,124)).getextrema(), (145,145))

    def test_reuse_solar_masks_while_clouds_pass(self):
        frame(11,kind='partly')
        old = sun_shadows._sun.cache_info()
        for t in range(5):
            frame(11,kind='partly',t=t)
        new = sun_shadows._sun.cache_info()
        self.assertEqual(new.hits-old.hits,5)
        self.assertLessEqual(new.maxsize, 12)


if __name__ == '__main__':
    unittest.main()
