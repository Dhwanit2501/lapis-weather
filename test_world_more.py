"""Offline checks on both native ink and the physical panel's one-bit screen."""
import unittest
from types import SimpleNamespace

from PIL import Image, ImageChops

import world_more
from weather_effects import monochrome


KEYS = ('centralpark', 'bigben', 'kyoto', 'santorini', 'singapore',
        'fjords', 'hongkong', 'rockies', 'amsterdam', 'maldives')


def render(key, t=1.25, night=False, kind=None, tilt=0, sky=186,
           motion=True, wildlife=False, traffic=True):
    im = Image.new('L', (400, 240), sky)
    options = SimpleNamespace(motion=motion, wildlife=wildlife, traffic=traffic)
    world_more.draw(im, key, t, night, kind or ('moon' if night else 'sun'), options, tilt)
    return im


def changed(a, b):
    diff = ImageChops.logical_xor(monochrome(a), monochrome(b))
    return diff.crop((0, 0, 400, 215)).histogram()[255]


class WorldMoreTests(unittest.TestCase):
    def test_order_names_and_distinct_panels(self):
        names = ('New York Central Park', 'London Big Ben', 'Kyoto', 'Santorini',
                 'Marina Bay', 'Norwegian Fjords', 'Hong Kong Harbour',
                 'Canadian Rockies', 'Amsterdam Canals', 'Maldives')
        self.assertEqual(world_more.SCENES, tuple(zip(KEYS, names)))
        images = [monochrome(render(key, traffic=False)).crop((0, 40, 400, 175))
                  for key in KEYS]
        for i, frame in enumerate(images):
            for other in images[:i]:
                diff = ImageChops.logical_xor(frame, other)
                self.assertGreater(diff.histogram()[255], 4500)

    def test_sky_and_toolbar_overscan_at_full_tilt(self):
        for key in KEYS:
            flat = render(key, kind='storm')
            for tilt in (-28, 0, 28):
                with self.subTest(key=key, tilt=tilt):
                    a = render(key, tilt=tilt, kind='storm')
                    b = render(key, tilt=tilt, kind='storm', sky=23)
                    diff = ImageChops.difference(a, b)
                    self.assertEqual(diff.crop((0, 0, 400, 7)).getextrema(), (163, 163))
                    self.assertGreater(diff.histogram()[163], 400*30)
                    self.assertIsNone(diff.crop((0, 180, 400, 240)).getbbox())
                    if tilt:
                        self.assertGreater(changed(a, flat), 1000)
                        clamped = render(key, tilt=tilt*3, kind='storm')
                        self.assertEqual(a.tobytes(), clamped.tobytes())

    def test_environment_moves_without_traffic_day_and_night(self):
        for key in KEYS:
            with self.subTest(key=key):
                self.assertGreater(changed(render(key), render(key, night=True)), 1000)
                for night in (False, True):
                    a = render(key, night=night, traffic=False)
                    b = render(key, night=night, traffic=False, t=3.5)
                    self.assertGreater(changed(a, b), 30)
                    still = render(key, night=night, motion=False, wildlife=True)
                    later = render(key, t=51, night=night, motion=False, wildlife=True)
                    self.assertEqual(still.tobytes(), later.tobytes())

    def test_weather_and_independent_opt_outs(self):
        for key in KEYS:
            with self.subTest(key=key):
                plain = render(key, traffic=False)
                self.assertGreater(changed(plain, render(key)), 50)
                self.assertGreater(changed(plain, render(key, traffic=False, wildlife=True)), 0)
                for kind in ('rain', 'storm', 'fog', 'snow'):
                    wet = render(key, kind=kind, traffic=False)
                    self.assertGreater(changed(plain, wet), 25)
                    self.assertEqual(wet.tobytes(), render(key, kind=kind, traffic=False,
                                                           wildlife=True).tobytes())

    def test_cache_only_depends_on_normalized_key_and_light(self):
        world_more._plates.cache_clear()
        for key in KEYS:
            a = render(key)
            expected = a.tobytes()
            a.paste(0, (0, 0, 400, 240))
            render(key, t=5, tilt=-23, sky=0, kind='rain', traffic=False)
            self.assertEqual(expected, render(' '+key.upper()+' ').tobytes())
            render(key, night=True)
        cache = world_more._plates.cache_info()
        self.assertEqual(cache.misses, 2*len(KEYS))
        self.assertEqual(cache.hits, 2*len(KEYS))
        self.assertLessEqual(cache.maxsize, len(KEYS))
        self.assertEqual(cache.currsize, cache.maxsize)


if __name__ == '__main__':
    unittest.main()
