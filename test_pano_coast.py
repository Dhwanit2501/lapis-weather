"""Pin the approach geometry separately from sky, water and camera motion."""
from random import Random
from unittest import TestCase
from PIL import Image, ImageDraw, ImageChops

import panorama as p
import pano_coast as coast


def plate(key, right, night=False):
    im = Image.new('L',(p.WING+p.JOIN,240),p.CLEAR)
    front = im.copy()
    coast.paint(ImageDraw.Draw(im),ImageDraw.Draw(front),Random(key+str(right)),
                key,right,night,p._HORIZON[key])
    im.paste(front,mask=front.point([255,0]+[255]*254,'1'))
    return im


class CoastTests(TestCase):
    def test_contact_points(self):
        # Heights and tones at the outside edge of the native woodcuts.
        for key,right,points in [
            ('gate',False,{114:179,132:0,142:255}),
            ('gate',True,{105:0,111:0,117:255,155:0}),
            ('pacifica',True,{68:1,87:128,183:255}),
            ('reyes',True,{93:255,104:255,170:0,217:1}),
            ('bixby',False,{75:255,125:139,160:185}),
            ('bixby',True,{73:255,230:0}),
            ('monterey',True,{110:1,112:185,128:139}),
            ('halfmoon',False,{145:255,155:69}),
            ('malibu',False,{120:229,124:229,169:255}),
            ('somnath',False,{138:255,142:255,146:255})]:
            im = plate(key,right)
            for y,tone in points.items():
                with self.subTest(key=key,right=right,y=y):
                    self.assertEqual(im.getpixel((144,y)),tone)

    def test_distinct_silhouettes_and_moving_ink(self):
        for key in p._COAST | {'gate'}:
            for night in (True,False):
                left,right = [plate(key,s,night) for s in (False,True)]
                delta = ImageChops.difference(left,right).crop((10,0,135,240))
                self.assertGreater(125*240-delta.histogram()[0],1200,key)
                for side,im in enumerate((left,right)):
                    def frame(t):
                        out = im.copy()
                        coast.life(ImageDraw.Draw(out),key,bool(side),t,night,'storm',None)
                        return out
                    self.assertNotEqual(frame(1),frame(3),key)
                    self.assertEqual(frame(1),frame(1))
