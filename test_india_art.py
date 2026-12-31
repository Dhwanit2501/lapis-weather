"""Offline checks for the India plates, including what survives the 1-bit panel."""
import unittest
from types import SimpleNamespace

from PIL import Image, ImageChops

import india_art
from weather_effects import monochrome


KEYS = ('gateway', 'unity', 'oldcity', 'taj', 'udaipur', 'kutch')


def render(key, t=1.25, night=False, kind=None, sky=176, tilt=0, traffic=True, wildlife=False):
    im = Image.new('L', (400, 240), sky)
    options = SimpleNamespace(traffic=traffic, wildlife=wildlife)
    india_art.draw(im, key, t, night, kind or ('moon' if night else 'sun'), options, tilt)
    return im


def changed(a, b):
    # Only count pixels on the visible portion of the display.
    bits = ImageChops.logical_xor(monochrome(a), monochrome(b))
    return bits.crop((0, 0, 400, 211)).histogram()[255]


class IndiaArtTests(unittest.TestCase):
    def test_rotation_and_gallery_silhouettes(self):
        self.assertEqual(tuple(key for key, _ in india_art.SCENES), KEYS)
        thumbnails = set()
        for key in KEYS:
            with self.subTest(key=key):
                day = render(key)
                thumb = monochrome(day.crop((0, 0, 400, 215)).resize((220, 118), Image.Resampling.LANCZOS))
                self.assertGreater(thumb.histogram()[0], 2500)
                self.assertGreater(thumb.histogram()[255], 2500)
                thumbnails.add(thumb.tobytes())
        self.assertEqual(len(thumbnails), len(KEYS))

    def test_existing_sky_and_no_tilt_seams_below_the_horizon(self):
        for key in KEYS:
            for tilt in (-28, 0, 28):
                with self.subTest(key=key, tilt=tilt):
                    a = render(key, tilt=tilt, sky=213)
                    b = render(key, tilt=tilt, sky=7)
                    mask = ImageChops.difference(a, b)
                    self.assertGreater(mask.histogram()[206], 400*27)
                    self.assertLess(mask.histogram()[206], 400*150)
                    self.assertIsNone(mask.crop((0, 160, 400, 240)).getbbox())
            self.assertGreater(changed(render(key), render(key, tilt=12)), 500)

    def test_motion_lighting_and_wet_weather_on_the_panel(self):
        for key in KEYS:
            with self.subTest(key=key):
                self.assertGreater(changed(render(key), render(key, night=True)), 900)
                for night in (False, True):
                    still = render(key, night=night, traffic=False)
                    later = render(key, night=night, t=2.75, traffic=False)
                    rain = render(key, night=night, kind='rain', traffic=False)
                    self.assertGreater(changed(still, later), 15)
                    self.assertGreater(changed(still, rain), 15)

    def test_traffic_and_wildlife_are_independent(self):
        for key in KEYS:
            with self.subTest(key=key):
                if key != 'taj':
                    self.assertGreater(changed(render(key), render(key, traffic=False)), 100)
                self.assertGreater(changed(render(key, t=9), render(key, t=9, wildlife=True)), 0)
                self.assertEqual(render(key, kind='storm', wildlife=True).tobytes(),
                                 render(key, kind='storm').tobytes())

    def test_plates_are_not_camera_or_frame_dependent(self):
        india_art._plates.cache_clear()
        first = render('udaipur')
        original = first.tobytes()
        first.paste(0, (0, 0, 400, 240))
        render('udaipur', t=216.25, tilt=-20, kind='fog', traffic=False)
        self.assertEqual(render(' UDAIPUR ').tobytes(), original)
        self.assertEqual(india_art._plates.cache_info().misses, 1)
        india_art._plates.cache_clear()
        self.assertEqual(render('udaipur').tobytes(), original)


if __name__ == '__main__':
    unittest.main()
