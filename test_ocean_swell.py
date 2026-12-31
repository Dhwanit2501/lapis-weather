"""Check temporal continuity in the actual 1-bit space, not just gray previews."""
from statistics import median
from unittest import TestCase
from PIL import Image, ImageChops

import living_bay
import ocean_swell as ocean
from california import Options
from weather_effects import monochrome


STATE = (.35,.31,.52,8.,.72)


def sea(t,night=False):
    return ocean.surface('pacifica',t,night,98,STATE)


def screen(im):
    return monochrome(im.point(living_bay.TONES))


class SwellTests(TestCase):
    def test_panoramic_water_is_one_field_even_across_texture_wraps(self):
        for key in ocean.EXPOSED:
            with self.subTest(key=key):
                def part(origin,width):
                    return ocean.surface(key,314159.27,True,82,STATE,origin=origin,width=width)
                center=part(0,400)
                self.assertEqual(part(-144,166).crop((144,0,166,82)),center.crop((0,0,22,82)))
                self.assertEqual(part(378,166).crop((0,0,22,82)),center.crop((378,0,400,82)))

    def test_no_step_at_wave_cycle_or_integer_phase_on_panel(self):
        for night in (False,True):
            frames=[screen(sea(16+i/40,night)) for i in range(-32,33)]
            counts=[ImageChops.logical_xor(a,b).histogram()[255] for a,b in zip(frames,frames[1:])]
            self.assertGreater(min(counts),30)
            self.assertLess(max(counts),1.8*median(counts))
            self.assertNotEqual(sea(0,night),sea(16,night))
            self.assertEqual(frames[32],screen(sea(16,night)))

    def test_train_advances_shoreward_and_groups_have_distinct_spacing(self):
        # Compare wave profiles half a second apart in the near water.
        first=sea(3).crop((0,44,400,77))
        after=sea(3.5)
        def error(dy):
            delta=ImageChops.difference(first,after.crop((0,44+dy,400,77+dy)))
            return sum(i*n for i,n in enumerate(delta.histogram()))
        self.assertLess(error(2),error(0))
        self.assertLess(error(2),error(-2))
        self.assertGreater(len({ocean.contact('pacifica',x,30,5,8,.72)
                                for x in range(20,380,50)}),4)

    def test_cinematic_rounding_boundary_does_not_shift_whole_shore(self):
        from math import asin
        t=asin(.5/6)/.083
        im=sea(3)
        a,b=(living_bay._coast_camera(im,t+dt,-6,0,True) for dt in (-.01,.01))
        self.assertLessEqual(ImageChops.difference(a,b).getextrema()[1],3)

    def test_travel_limits_and_horizon(self):
        im=Image.new('L',(400,240),127)
        for opts in (Options(effects=False),Options(water_motion=False)):
            self.assertFalse(ocean.coast_view(im,'malibu',1,False,'rain',118,opts))
            self.assertEqual(im.getextrema(),(127,127))
        self.assertTrue(ocean.coast_view(im,'malibu',7,False,'storm',118,Options()))
        self.assertEqual(im.crop((0,0,400,118)).getextrema(),(127,127))
        self.assertNotEqual(im.crop((0,130,400,215)).getextrema(),(127,127))
