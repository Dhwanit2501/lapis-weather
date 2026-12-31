"""Offline tests for the six California ink plates."""
import unittest
from types import SimpleNamespace

from PIL import Image, ImageChops

import west_art
from weather_effects import monochrome


KEYS = ('joshua', 'deathvalley', 'shasta', 'halfmoon', 'mendocino', 'sequoia')


def render(key, t=1.25, night=False, kind=None, tilt=0, wildlife=False, sky=183):
    im = Image.new('L', (400, 240), sky)
    options = SimpleNamespace(wildlife=wildlife, traffic=False)
    west_art.draw(im, key, t, night, kind or ('moon' if night else 'sun'), options, tilt)
    return im


class WestArtTests(unittest.TestCase):
    def test_collection_and_native_ink(self):
        self.assertEqual(tuple(key for key, _ in west_art.SCENES), KEYS)
        scenes = set()
        for key in KEYS:
            with self.subTest(key=key):
                im = render(key)
                self.assertEqual(im.mode, 'L')
                self.assertGreater(len(im.getcolors()), 16)
                scenes.add(monochrome(im).tobytes())
        self.assertEqual(len(scenes), len(KEYS))

    def test_clear_sky_and_full_bleed_under_tilt(self):
        for key in KEYS:
            for night in (False, True):
                for tilt in (-28, 0, 28):
                    with self.subTest(key=key, tilt=tilt, night=night):
                        im = render(key, tilt=tilt, night=night)
                        other = render(key, tilt=tilt, night=night, sky=13)
                        diff = ImageChops.difference(im, other)
                        self.assertEqual(diff.getpixel((200, 4)), 170)
                        self.assertIsNone(diff.crop((0, 170, 400, 240)).getbbox())
                        if tilt:
                            self.assertNotEqual(im.tobytes(), render(key, night=night).tobytes())

    def test_visible_motion_light_and_weather_without_wildlife(self):
        for key in KEYS:
            for night in (False, True):
                with self.subTest(key=key, night=night):
                    frame = monochrome(render(key, night=night))
                    for params in ({'t': 2.75, 'night': night}, {'night': not night},
                                   {'night': night, 'kind': 'storm'}):
                        other = monochrome(render(key, **params))
                        diff = ImageChops.logical_xor(frame, other)
                        self.assertGreater(diff.histogram()[255], 20)

    def test_wildlife_and_repeatable_cache(self):
        for key in KEYS:
            with self.subTest(key=key):
                im = render(key)
                expected = im.tobytes()
                im.paste(0, (0, 0, 400, 240))
                self.assertEqual(render(key).tobytes(), expected)
                self.assertNotEqual(render(key, wildlife=True).tobytes(), expected)
                self.assertEqual(render(key, kind='storm', wildlife=True).tobytes(),
                                 render(key, kind='storm').tobytes())
                west_art._plates.cache_clear()
                self.assertEqual(render(key).tobytes(), expected)


if __name__ == '__main__':
    unittest.main()
