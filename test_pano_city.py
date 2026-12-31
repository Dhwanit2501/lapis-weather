"""Offline tests of the two plates before the sky and shore pass."""
from random import Random
from unittest import TestCase
from PIL import Image, ImageDraw
import panorama as p
from california import Options
import pano_city


def plate(key, right, night=False):
    back = Image.new('L',(p.WING+p.JOIN,240),p.CLEAR)
    front = back.copy()
    pano_city.paint(ImageDraw.Draw(back),ImageDraw.Draw(front),Random(key),
                    key,right,night,p._HORIZON.get(key))
    back.paste(front,mask=front.point(lambda v: 255 if v!=p.CLEAR else 0))
    return back


class CityWings(TestCase):
    def test_distinct_designs_even_with_identical_seed(self):
        keys = p._STREET | p._BRIDGES | p._PALACES | set('''amsterdam boardwalk city
            dubai goa hongkong kerala maldives mumbai oakland palace rock sandiego
            sanjose santorini singapore sydney unity venice wharf'''.split())
        for key in sorted(keys):
            for night in (False,True):
                with self.subTest(key=key,night=night):
                    sides = [plate(key,right,night).crop((10,0,138,240)) for right in (False,True)]
                    self.assertNotEqual(sides[0].convert('1'),sides[1].convert('1'))

    def test_continuous_deck_at_join(self):
        for key,left,right in [('bay',146,104),('nyc',142,103),('sealink',131,131),
                               ('london',134,134),('river',127,127),('ahmedabad',133,133),
                               ('bigben',140,140),('paris',130,130)]:
            for side,y in enumerate((left,right)):
                im = plate(key,bool(side))
                self.assertNotIn(p.CLEAR,im.crop((139,y+1,150,y+4)).tobytes(),key)

    def test_traffic_and_open_water(self):
        for side in (False,True):
            im = plate('rock',side)
            self.assertEqual(im.crop((0,140,145,240)).getextrema(),(p.CLEAR,p.CLEAR))
            still = im.copy()
            for traffic in (False,True):
                pano_city.life(ImageDraw.Draw(im),'rock',side,4.,False,'sun',Options(traffic=traffic))
                self.assertEqual(im!=still,traffic)
