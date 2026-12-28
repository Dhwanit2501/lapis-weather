"""Offline checks of the fog pass in native landscape coordinates."""
from dataclasses import replace
from datetime import datetime
import unittest

from PIL import Image, ImageChops, ImageStat

from california import SF, Weather
import daily_motion
import depth_fog


NOW = datetime(2026, 12, 22, 8, 15, tzinfo=SF)
FOG = Weather(50, 3, True, NOW, {}, wind=12, fog=1., visibility=500)


def frame(index, t=0., weather=FOG, night=False):
    im = Image.new('L', (400,240))
    depth_fog.draw(im, index, t, weather, night)
    return im


def mean(im, box=None):
    return ImageStat.Stat(im.crop(box) if box else im).mean[0]


class DepthFog(unittest.TestCase):
    def test_no_weather_and_wmo_fallback(self):
        clear = replace(FOG, fog=0, visibility=None, wind=None)
        self.assertFalse(frame(0, weather=None).getbbox())
        self.assertFalse(frame(0, weather=clear).getbbox())
        self.assertFalse(frame(20).getbbox())
        for code in (45,48):
            self.assertTrue(frame(0, weather=replace(clear, code=code)).getbbox())

    def test_all_scenes_move_and_keep_the_foreground(self):
        scenes = set()
        for i in range(20):
            with self.subTest(index=i):
                im = frame(i)
                scenes.add(im.tobytes())
                self.assertTrue(im.getbbox())
                self.assertFalse(im.crop((0,190,400,240)).getbbox())
                self.assertNotEqual(im, frame(i, 4))
                self.assertGreater(mean(im), mean(frame(i, night=True)))
        self.assertEqual(len(scenes), 20)
        # Revisit after evicting the initial masks.
        self.assertIn(frame(0).tobytes(), scenes)

    def test_transport_and_opacity(self):
        east = frame(0, 2.)
        west = frame(0, 2., replace(FOG, wind=-12))
        self.assertNotEqual(east, west)
        self.assertEqual(east, frame(0, -2., replace(FOG, wind=-12)))
        self.assertGreater(mean(east), mean(frame(0, 2., replace(FOG, fog=.45))))
        self.assertGreater(mean(east), mean(frame(0, 2., replace(FOG, visibility=12000))))
        # The far slice wraps at t=0. Motion across the seam is subpixel.
        self.assertLess(mean(ImageChops.difference(frame(0, -.01), frame(0, .01))), 1.)

    def test_golden_gate_through_the_truss(self):
        im = frame(0, 6.)
        leg = mean(im, (236,95,243,122))
        self.assertGreater(mean(im, (245,97,254,116)), leg+20)
        self.assertGreater(mean(im, (72,97,92,123)), leg+30)
        self.assertGreater(mean(im, (238,128,242,163)), leg)
        self.assertFalse(im.crop((233,15,265,59)).getbbox())

    def test_traffic_loses_contrast_with_distance(self):
        for index in (0,6):
            empty = Image.new('L', (400,240))
            cars = empty.copy()
            daily_motion.city(cars, index, 0., NOW, True)
            before = ImageChops.difference(cars, empty)
            for im in (empty,cars):
                depth_fog.draw(im, index, 0., FOG, True)
            after = ImageChops.difference(cars, empty)
            far, near = (0,106,140,152), (260,90,400,139)
            far_ratio = mean(after, far)/mean(before, far)
            near_ratio = mean(after, near)/mean(before, near)
            self.assertLess(far_ratio, near_ratio-.1)
            self.assertGreater(near_ratio, .65)

    def test_sutro_sink_and_reveal(self):
        crest, low = frame(2, 10), frame(2, 29)
        antennas = (180,21,224,50)
        decks = (194,78,210,96)
        self.assertGreater(mean(crest, antennas), mean(low, antennas)+40)
        self.assertGreater(mean(low, decks), mean(crest, decks)+40)
        self.assertLess(mean(crest, (181,134,222,165)), 15)

    def test_tunnel_view(self):
        im = frame(11, 9)
        merced = mean(im, (172,139,238,157))
        self.assertGreater(merced, mean(im, (60,80,78,122))+30)  # El Cap
        self.assertGreater(merced, mean(im, (330,118,380,172))+30)  # near firs
        self.assertFalse(im.crop((202,74,230,83)).getbbox())  # Half Dome

    def test_lighthouse_follows_fresnel_sweep(self):
        right, left = frame(4, 1.25, night=True), frame(4, 3.75, night=True)
        west, east = (30,57,139,66), (220,57,354,66)
        self.assertGreater(mean(right, east), mean(left, east)+50)
        self.assertGreater(mean(left, west), mean(right, west)+50)
        self.assertFalse(right.crop((165,50,198,64)).getbbox())
