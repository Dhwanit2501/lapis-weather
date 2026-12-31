"""Offline checks against California plates, prior to camera and HUD."""
from dataclasses import replace
from datetime import datetime
import unittest

from PIL import Image, ImageChops, ImageStat

from california import Options, SF, Weather
import living_bay
import seasonal_landscape as seasons
from terrain import Reading, Terrain


NOW = datetime(2026, 7, 15, 13, tzinfo=SF)


def render(index, month=7, *, source=None, terrain=None, weather=None, t=1.25,
           night=False, kind='sun', tilt=0, **options):
    im = source.copy() if source is not None else Image.new('L',(400,240),106)
    seasons.draw(im, index, NOW.replace(month=month), t, night, kind, weather,
                 Options(**options), tilt, terrain)
    return im


def mean(im, box):
    return ImageStat.Stat(im.crop(box)).mean[0]


class SeasonalLandscapeTests(unittest.TestCase):
    def test_plates_change_locally_and_reproducibly(self):
        for index in range(20):
            with self.subTest(index=index):
                base = living_bay.landscape(Image.new('L',(400,240),185), index,
                                            1.25,False,'sun',0,None,NOW,Options())
                prints = []
                for month in (1,4,7,10):
                    im = render(index,month,source=base)
                    self.assertEqual(im,render(index,month,source=base,tilt=5))
                    self.assertEqual((im.mode,im.size),('L',(400,240)))
                    diff = ImageChops.difference(im,base)
                    self.assertIsNotNone(diff.getbbox())
                    self.assertGreater(diff.getbbox()[1],40)
                    # Napa's winter trellises replace the full lower vineyard.
                    untouched = .5 if index==18 and month==1 else .75
                    self.assertGreater(diff.histogram()[0],400*240*untouched)
                    prints.append(im.tobytes())
                self.assertEqual(len(set(prints)),4)

    def test_off_and_unknown_scene_are_no_ops(self):
        clean = Image.new('L',(400,240),106)
        for index in (0,11,18):
            self.assertEqual(render(index,4,seasons=False),clean)
        for index in (-1,20,42):
            self.assertEqual(render(index,10),clean)

    def test_rain_memory_and_home_station(self):
        hill = (250,113,400,156)
        dry = render(9)
        wet = Terrain(9,NOW,soil=.9,wet=0)
        self.assertGreater(mean(dry,hill),mean(render(9,terrain=wet),hill)+10)
        self.assertGreater(mean(dry,hill),mean(render(9,4),hill)+10)
        self.assertEqual(render(9,terrain=replace(wet,index=11)),dry)
        home = Weather(55,61,True,NOW,{},wet=1.)
        self.assertEqual(render(9,weather=home),dry)
        local = replace(home,station=9)
        self.assertLess(mean(render(9,weather=local),hill),mean(dry,hill))
        self.assertEqual(render(9,weather=local,terrain=wet,memory=False),dry)
        self.assertLess(mean(render(9,night=True),hill),mean(dry,hill))

    def test_spring_flow_does_not_repaint_the_merced(self):
        base,_ = living_bay.plate(11,1.25,False,'sun')
        small = Terrain(11,NOW,gauge=Reading(0,20))
        large = replace(small,gauge=Reading(0,2800))
        low = render(11,4,source=base,terrain=small)
        high = render(11,4,source=base,terrain=large)
        falls = (281,93,325,148)
        self.assertGreater(mean(low,falls),mean(base,falls))
        self.assertGreater(mean(high,falls),mean(low,falls))
        self.assertNotEqual(high.crop(falls),render(11,4,source=base,t=2,terrain=large).crop(falls))
        river = (166,150,258,180)
        self.assertEqual(high.crop(river),base.crop(river))
        self.assertEqual(render(11,7,source=base).crop(falls),base.crop(falls))

    def test_flowers_yield_to_snow_and_respect_the_lagoon(self):
        bank = (70,124,140,140)
        clean = Image.new('L',(400,240),106)
        spring = render(13,4)
        self.assertNotEqual(spring.crop(bank),render(13,1).crop(bank))
        self.assertEqual(render(13,4,terrain=Terrain(13,NOW,depth=15)).crop(bank),clean.crop(bank))
        self.assertEqual(render(13,4,kind='snow').crop(bank),clean.crop(bank))
        water = (0,145,400,240)
        self.assertEqual(spring.crop(water),clean.crop(water))

    def test_vines_turn_then_open_in_winter(self):
        base,_ = living_bay.plate(18,1.25,False,'sun')
        rows = (0,143,400,210)
        summer,fall,winter = [render(18,m,source=base) for m in (7,10,1)]
        self.assertGreater(mean(fall,rows),mean(summer,rows))
        self.assertGreater(mean(winter,rows),mean(summer,rows))
        for im in (summer,fall,winter):
            tower = (80,0,170,132)
            self.assertEqual(im.crop(tower),base.crop(tower))

    def test_bare_branches_and_local_autumn_motion(self):
        sky = Image.new('L',(400,240),106)
        winter = render(15,1)
        summer = render(15,7)
        def unchanged(im):
            return ImageChops.difference(im,sky).histogram()[0]
        self.assertGreater(unchanged(winter),unchanged(summer))
        self.assertNotEqual(winter,sky)
        self.assertEqual(winter,render(15,1,t=3))
        a,b = render(15,10),render(15,10,t=3)
        self.assertNotEqual(a,b)
        gate = (90,20,330,175)
        self.assertEqual(a.crop(gate),sky.crop(gate))
        self.assertEqual(b.crop(gate),sky.crop(gate))
