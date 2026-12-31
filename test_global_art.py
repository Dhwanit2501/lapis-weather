"""Offline regression checks for the six World plates, after panel stippling."""
import unittest
from types import SimpleNamespace

from PIL import Image, ImageChops

import global_art
from weather_effects import monochrome


KEYS = ('alps', 'paris', 'venice', 'sydney', 'iceland', 'dubai')


def render(key, t=1.25, night=False, kind=None, sky=177, tilt=0, traffic=True, wildlife=False):
    im = Image.new('L', (400, 240), sky)
    options = SimpleNamespace(traffic=traffic, wildlife=wildlife)
    global_art.draw(im, key, t, night, kind or ('moon' if night else 'sun'), options, tilt)
    return im


def visible_changes(a, b):
    diff = ImageChops.logical_xor(monochrome(a), monochrome(b))
    return diff.crop((0, 0, 400, 211)).histogram()[255]


class GlobalArtTests(unittest.TestCase):
    def test_rotation_and_six_distinct_panels(self):
        self.assertIsInstance(global_art.SCENES, tuple)
        self.assertEqual(tuple(k for k, _ in global_art.SCENES), KEYS)
        self.assertTrue(all(name for _, name in global_art.SCENES))
        images = {monochrome(render(k)).tobytes() for k in KEYS}
        self.assertEqual(len(images), len(KEYS))

    def test_sky_preserved_and_landscape_fills_edges_with_tilt(self):
        for key in KEYS:
            for tilt in (-18, 0, 18):
                with self.subTest(key=key, tilt=tilt):
                    a = render(key, tilt=tilt, kind='storm')
                    b = render(key, tilt=tilt, kind='storm', sky=33)
                    diff = ImageChops.difference(a, b)
                    self.assertEqual(diff.getpixel((200, 4)), 144)
                    self.assertGreater(diff.histogram()[144], 400*30)
                    self.assertIsNone(diff.crop((0, 180, 400, 240)).getbbox())
                    if tilt:
                        flat = render(key, kind='storm')
                        self.assertGreater(visible_changes(a, flat), 500)

    def test_animated_by_day_and_night_above_the_toolbar(self):
        for key in KEYS:
            with self.subTest(key=key):
                day = render(key)
                night = render(key, night=True)
                self.assertGreater(visible_changes(day, night), 1000)
                for frame, dark in ((day, False), (night, True)):
                    self.assertGreater(visible_changes(frame, render(key, t=3.5, night=dark)), 30)

    def test_aurora_adds_light_only_through_open_night_sky(self):
        def sky(night, kind, t=2):
            return render('iceland', night=night, kind=kind, t=t, sky=20).crop((0, 0, 400, 102))

        for night in (False, True):
            overcast = sky(night, 'cloud')
            for kind in ('rain', 'fog', 'snow', 'storm'):
                self.assertEqual(sky(night, kind).tobytes(), overcast.tobytes())
        self.assertEqual(sky(False, 'sun').tobytes(), sky(False, 'cloud').tobytes())
        clear = sky(True, 'moon')
        self.assertNotEqual(clear.tobytes(), sky(True, 'moon', t=7).tobytes())
        self.assertIsNone(ImageChops.subtract(overcast, clear).getbbox())
        self.assertIsNotNone(ImageChops.subtract(clear, overcast).getbbox())

    def test_options_and_cached_layers_do_not_capture_a_frame(self):
        global_art._plates.cache_clear()
        for key in KEYS:
            with self.subTest(key=key):
                still = render(key, traffic=False)
                if key in ('alps', 'paris', 'venice', 'sydney'):
                    self.assertGreater(visible_changes(still, render(key)), 30)
                self.assertGreater(visible_changes(still, render(key, wildlife=True, traffic=False)), 0)
                self.assertEqual(render(key, kind='storm', wildlife=True).tobytes(),
                                 render(key, kind='storm').tobytes())
                expected = still.tobytes()
                still.paste(0, (0, 0, 400, 240))
                render(key, t=120.5, tilt=16, sky=231)
                self.assertEqual(expected, render(key.upper(), traffic=False).tobytes())
        self.assertEqual(global_art._plates.cache_info().misses, 6)
        self.assertIsNotNone(global_art._plates.cache_info().maxsize)


if __name__ == '__main__':
    unittest.main()
