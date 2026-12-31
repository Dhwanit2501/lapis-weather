"""Offline checks for the second set of California plates, including panel ink."""
import unittest
from types import SimpleNamespace

from PIL import Image, ImageChops

import west_more
from weather_effects import monochrome


SCENES = (('lakeshasta', 'Lake Shasta'), ('sandiego', 'San Diego'),
          ('griffith', 'Griffith Observatory'), ('malibu', 'Malibu'),
          ('redwoods', 'Redwood National Park'), ('carmel', 'Carmel-by-the-Sea'),
          ('sanjose', 'San Jose'), ('oakland', 'Oakland Skyline'),
          ('berkeley', 'Berkeley Hills'), ('mammoth', 'Mammoth Lakes'))


def render(key, t=1.25, night=False, kind=None, tilt=0, sky=183,
           wildlife=False, traffic=False, motion=True):
    image = Image.new('L', (400, 240), sky)
    options = SimpleNamespace(wildlife=wildlife, traffic=traffic, motion=motion)
    west_more.draw(image, key, t, night, kind or ('moon' if night else 'sun'), options, tilt)
    return image


def changed(a, b):
    diff = ImageChops.logical_xor(monochrome(a), monochrome(b))
    return diff.crop((0, 0, 400, 215)).histogram()[255]


class WestMoreTests(unittest.TestCase):
    def test_gallery(self):
        self.assertEqual(west_more.SCENES, SCENES)
        thumbnails = set()
        for key, _ in SCENES:
            with self.subTest(key=key):
                day = render(key)
                self.assertGreater(len(day.getcolors()), 16)
                thumb = monochrome(day.crop((0, 0, 400, 215)).resize((220, 118), Image.Resampling.LANCZOS))
                self.assertGreater(min(thumb.histogram()[::255]), 2500)
                thumbnails.add(thumb.tobytes())
        self.assertEqual(len(thumbnails), len(SCENES))

    def test_sky_and_toolbar_bleed(self):
        for key, _ in SCENES:
            for night in (False, True):
                for tilt in (-28, 0, 28):
                    with self.subTest(key=key, night=night, tilt=tilt):
                        a = render(key, night=night, tilt=tilt, sky=217)
                        b = render(key, night=night, tilt=tilt, sky=12)
                        diff = ImageChops.difference(a, b)
                        self.assertEqual(diff.getpixel((200, 4)), 205)
                        self.assertGreater(diff.histogram()[205], 10000)
                        self.assertIsNone(diff.crop((0, 160, 400, 240)).getbbox())
                        self.assertGreater(len(a.crop((0, 215, 400, 240)).getcolors()), 3)
                        if tilt:
                            self.assertGreater(changed(a, render(key, night=night, sky=217)), 500)
                            self.assertEqual(a.tobytes(), render(key, night=night, tilt=2*tilt, sky=217).tobytes())

    def test_motion_light_and_weather_in_visible_rows(self):
        for key, _ in SCENES:
            self.assertGreater(changed(render(key), render(key, night=True)), 900)
            for night in (True, False):
                with self.subTest(key=key, night=night):
                    frame = render(key, night=night)
                    self.assertGreater(changed(frame, render(key, t=2.75, night=night)), 20)
                    for kind in ('cloud', 'rain', 'storm', 'fog', 'snow'):
                        self.assertGreater(changed(frame, render(key, night=night, kind=kind)), 30)

    def test_independent_switches(self):
        for key, _ in SCENES:
            with self.subTest(key=key):
                base = render(key)
                self.assertGreater(changed(base, render(key, traffic=True)), 80)
                self.assertGreater(changed(base, render(key, wildlife=True)), 0)
                self.assertEqual(render(key, kind='storm', wildlife=True).tobytes(),
                                 render(key, kind='storm').tobytes())
                frozen = render(key, t=17, motion=False, wildlife=True, traffic=True)
                self.assertEqual(frozen.tobytes(), render(key, t=0, wildlife=True, traffic=True).tobytes())

    def test_cache_is_bounded_and_frame_independent(self):
        west_more._plates.cache_clear()
        first = render('lakeshasta')
        original = first.tobytes()
        first.paste(0, (0, 0, 400, 240))
        render('lakeshasta', t=122, tilt=-17, traffic=True, kind='fog')
        self.assertEqual(render(' LAKESHASTA ').tobytes(), original)
        info = west_more._plates.cache_info()
        self.assertEqual(info.misses, 1)
        self.assertLessEqual(info.maxsize, 10)
        west_more._plates.cache_clear()
        self.assertEqual(render('lakeshasta').tobytes(), original)


if __name__ == '__main__':
    unittest.main()
