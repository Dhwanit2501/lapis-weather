"""Inspect wings outside-in, before the world compositor reflects the east."""
from random import Random
from unittest import TestCase

from PIL import Image, ImageChops, ImageDraw

import panorama as p
import pano_land


KEYS = sorted(p._GARDEN | p._ALPINE | p._FOREST | p._DESERT)


def plate(key, right, night=False):
    back = Image.new('L',(p.WING+p.JOIN,240),p.CLEAR)
    front = back.copy()
    # Same seed on purpose: the shapes themselves must be different.
    pano_land.paint(ImageDraw.Draw(back),ImageDraw.Draw(front),Random(key),
                    key,right,night,p._HORIZON.get(key))
    back.paste(front,mask=front.point([255,0]+[255]*254))
    return back


def motion(key, right, t):
    im = Image.new('L',(166,240),p.CLEAR)
    pano_land.life(ImageDraw.Draw(im),key,right,t,False,'sun',None)
    return im


class LandscapeWings(TestCase):
    def test_all_landscapes_have_distinct_compositions_with_identical_seeds(self):
        for key in KEYS:
            for night in (False,True):
                with self.subTest(key=key,night=night):
                    a,b = (plate(key,right,night) for right in (False,True))
                    delta = ImageChops.difference(a,b).crop((10,0,130,219))
                    self.assertGreater(sum(delta.histogram()[35:]),1000)
                    for im in (a,b):
                        if key not in p._HORIZON:
                            self.assertEqual(im.crop((0,145,166,240)).histogram()[p.CLEAR],0)
                        self.assertGreater(im.crop((10,40,130,215)).getextrema()[1],100)
                        self.assertLess(im.crop((144,0,157,240)).histogram()[p.CLEAR],240*10)

    def test_motion_is_reproducible_and_not_reflected(self):
        for key in KEYS:
            with self.subTest(key=key):
                a,b = (motion(key,right,3.) for right in (False,True))
                self.assertNotEqual(a,b)
                for right,frame in enumerate((a,b)):
                    self.assertEqual(frame,motion(key,right,3.))
                    self.assertNotEqual(frame,motion(key,right,4.))

    def test_native_linear_landmarks_cross_the_join(self):
        for key,west,east in [('alamo',(178,190),(160,167)),
                              ('peaks',(136,147),(147,158))]:
            for right,rows in enumerate((west,east)):
                im = plate(key,right)
                for y in rows:
                    self.assertEqual(im.getpixel((p.WING,y)),255)
        # Napa: native trellis gaps are not centred on the extension.
        for right,soil in enumerate(((186,222),(196,223))):
            im = plate('napa',right)
            for y in soil:
                self.assertEqual(im.getpixel((p.WING,y)),220)

    def test_lake_and_sky_are_not_painted_over(self):
        for key,right,x,y in [('tahoe',False,21,150),('rockies',True,36,169),
                              ('iceland',False,41,162),('shasta',True,69,170),
                              ('fjords',True,27,188),('centralpark',True,28,201)]:
            with self.subTest(key=key):
                im = plate(key,right)
                self.assertEqual(im.getpixel((x,0)),p.CLEAR)
                self.assertEqual(im.getpixel((x,y)),p.CLEAR)
                self.assertNotEqual(im.getpixel((x,p._HORIZON[key]-5)),p.CLEAR)
