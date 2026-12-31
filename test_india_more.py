"""Offline one-bit regressions for the ten additional India landscapes."""
import unittest
from types import SimpleNamespace

from PIL import Image, ImageChops

import india_more
from weather_effects import monochrome


SCENES = (
    ('amritsar', 'Golden Temple'), ('varanasi', 'Varanasi Ghats'),
    ('jaipur', 'Hawa Mahal'), ('kerala', 'Kerala Backwaters'),
    ('goa', 'Goa Beaches'), ('kashmir', 'Dal Lake'),
    ('sealink', 'Mumbai Sea Link'), ('bengaluru', 'Vidhana Soudha'),
    ('somnath', 'Somnath Temple'), ('gir', 'Gir National Park'),
)


def render(key, t=1.25, night=False, kind=None, tilt=0, sky=177,
           motion=True, wildlife=False, traffic=False):
    im = Image.new('L', (400, 240), sky)
    options = SimpleNamespace(motion=motion, wildlife=wildlife, traffic=traffic)
    india_more.draw(im, key, t, night, kind or ('moon' if night else 'sun'), options, tilt)
    return im


def changed(a, b, box=(0, 0, 400, 215)):
    return ImageChops.logical_xor(monochrome(a), monochrome(b)).crop(box).histogram()[255]


class IndiaMoreTests(unittest.TestCase):
    def test_order_and_distinct_thumbnails(self):
        self.assertEqual(india_more.SCENES, SCENES)
        thumbs = []
        for key, _ in SCENES:
            with self.subTest(key=key):
                im = render(key, wildlife=True, traffic=True)
                thumb = monochrome(im.crop((0, 0, 400, 215)).resize((220, 118), Image.Resampling.LANCZOS))
                self.assertGreater(thumb.histogram()[0], 2500)
                self.assertGreater(thumb.histogram()[255], 2500)
                for previous in thumbs:
                    self.assertGreater(ImageChops.logical_xor(previous, thumb).histogram()[255], 1500)
                thumbs.append(thumb)

    def test_preserves_sky_and_covers_ground_including_overscan(self):
        for key, _ in SCENES:
            for tilt in (-28, 0, 28):
                with self.subTest(key=key, tilt=tilt):
                    a = render(key, sky=234, tilt=tilt)
                    b = render(key, sky=8, tilt=tilt)
                    mask = ImageChops.difference(a, b)
                    self.assertGreater(mask.histogram()[226], 400*36)
                    self.assertEqual(a.crop((0, 0, 400, 12)).getextrema(), (234, 234))
                    self.assertIsNone(mask.crop((0, 160, 400, 240)).getbbox())
            self.assertGreater(changed(render(key), render(key, tilt=19)), 1000)
            self.assertEqual(render(key, tilt=28).tobytes(), render(key, tilt=51).tobytes())

    def test_animation_weather_and_lighting_without_traffic_or_animals(self):
        for key, _ in SCENES:
            with self.subTest(key=key):
                self.assertGreater(changed(render(key), render(key, night=True)), 900)
                for night in (False, True):
                    start = render(key, night=night)
                    self.assertGreater(changed(start, render(key, t=2.75, night=night)), 50)
                    for kind in ('rain', 'storm', 'fog', 'snow'):
                        weather = render(key, kind=kind, night=night)
                        self.assertGreater(changed(start, weather), 100)
                        self.assertGreater(changed(weather, render(key, t=4, night=night, kind=kind)), 30)

    def test_independent_options(self):
        for key, _ in SCENES:
            with self.subTest(key=key):
                still = dict(motion=False, traffic=True, wildlife=True)
                self.assertEqual(render(key, **still).tobytes(), render(key, t=17, **still).tobytes())
                self.assertGreater(changed(render(key), render(key, traffic=True)), 100)
                self.assertGreater(changed(render(key, t=9), render(key, t=9, wildlife=True)), 0)
                self.assertEqual(render(key, kind='storm').tobytes(),
                                 render(key, kind='storm', wildlife=True).tobytes())
        # The Gir lion is not baked into either cached plate.
        self.assertGreater(changed(render('gir'), render('gir', wildlife=True), (125, 66, 318, 180)), 2500)

    def test_cache_is_bounded_deterministic_and_frame_independent(self):
        india_more._plates.cache_clear()
        first = render('kerala')
        original = first.tobytes()
        first.paste(0, (0, 0, 400, 240))
        render('kerala', t=23, tilt=-28, kind='rain', traffic=True, wildlife=True)
        self.assertEqual(render(' KERALA ').tobytes(), original)
        self.assertEqual(india_more._plates.cache_info().misses, 1)
        for key, _ in SCENES:
            render(key, night=True)
        self.assertLessEqual(india_more._plates.cache_info().currsize, 10)
        self.assertEqual(render('kerala').tobytes(), original)


if __name__ == '__main__':
    unittest.main()
