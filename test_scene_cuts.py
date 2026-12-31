"""Regression checks for the native and pre-HUD scene compositors."""
from unittest import TestCase

from PIL import Image, ImageStat

from scene_cuts import render
from wallpaper import SIZE

STYLES=('clouds','fog','flock','rain','train','ocean')


def coverage(frame):
    return ImageStat.Stat(frame.convert('L')).mean[0]/255


class SceneCuts(TestCase):
    def test_immediate_and_gentle_first_and_last_frames(self):
        for mode in ('1','L'):
            a,b=Image.new(mode,SIZE),Image.new(mode,SIZE,255)
            for style in STYLES:
                for sign in (-1,1):
                    with self.subTest(style=style,sign=sign,mode=mode):
                        first=render(a,b,style,.012,sign,False,'photo')
                        last=render(a,b,style,.988,sign,False,'photo')
                        self.assertEqual((first.mode,last.mode),(mode,mode))
                        self.assertTrue(0<coverage(first)<.03)
                        self.assertTrue(.97<coverage(last)<1)
                        self.assertIs(render(a,b,style,0,sign,False,'photo'),a)
                        self.assertIs(render(a,b,style,1,sign,False,'photo'),b)
            self.assertEqual((a.getextrema(),b.getextrema()),((0,0),(255,255)))

    def test_no_stalls_or_bursts_throughout_wipe(self):
        a,b=Image.new('L',SIZE),Image.new('L',SIZE,255)
        for style in STYLES:
            with self.subTest(style=style):
                # Exclude moving carriages and birds when tracking the edge.
                def level(i):
                    frame=render(a,b,style,i/32,1,True,'photo')
                    return coverage(frame if style=='clouds' else frame.crop((0,0,400,30)))
                values=[level(i) for i in range(33)]
                for x,y in zip(values,values[1:]):
                    self.assertTrue(.006<y-x<.065,(x,y))

    def test_precomposited_hud_does_not_pop_in(self):
        a,b=Image.new('1',SIZE),Image.new('1',SIZE,255)
        for hud in ('full','idle','minimal'):
            for style in STYLES:
                with self.subTest(style=style,hud=hud):
                    self.assertLess(coverage(render(a,b,style,.012,-1,False,hud)),.03)
                    mid=render(a,b,style,.48,1,False,hud)
                    self.assertEqual(mid.getpixel((350,35)),255)

    def test_photo_preserves_art_and_carriage_ink(self):
        a,b=Image.new('L',SIZE,51),Image.new('L',SIZE,193)
        for style in STYLES:
            with self.subTest(style=style):
                frame=render(a,b,style,.5,1,False,'photo')
                self.assertEqual(frame.mode,'L')
                # The two clock/weather areas must follow the cut, not the text.
                end=(360,195) if style=='clouds' else (360,25)
                expected=(51,193) if style=='ocean' else (193,51)
                self.assertEqual((frame.getpixel((40,25)),frame.getpixel(end)),expected)
                if style=='train':
                    self.assertEqual(frame.crop((80,122,320,170)).getextrema(),(0,255))
        self.assertEqual((a.getextrema(),b.getextrema()),((51,51),(193,193)))
