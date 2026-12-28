"""Panel-level tests for the sky-independent travel drawings."""
import unittest
from types import SimpleNamespace

from PIL import Image, ImageChops

import travel_art
from weather_effects import monochrome


LANDMARKS = ('nyc', 'london', 'mumbai', 'ahmedabad', 'fuji', 'tokyo')
LOCAL = ('city:CH:Zürich', 'river:CH:Zürich', 'hills:CH:Zürich')


def render(key, t=1.25, night=False, kind=None, traffic=True, wildlife=False, sky=176):
    im = Image.new('L', (400, 240), sky)
    options = SimpleNamespace(traffic=traffic, wildlife=wildlife)
    travel_art.draw(im, key, t, night, kind or ('moon' if night else 'sun'), options)
    return im


class TravelArtTests(unittest.TestCase):
    def test_in_place_artwork_leaves_the_callers_sky_visible(self):
        images = set()
        for key in LANDMARKS + LOCAL:
            with self.subTest(key=key):
                day = render(key)
                dark_sky = render(key, sky=11)
                difference = ImageChops.difference(day, dark_sky)
                self.assertEqual(difference.getpixel((200, 4)), 165)
                self.assertLess(difference.histogram()[165], 400*155)
                self.assertGreater(difference.histogram()[165], 400*30)
                images.add(monochrome(day).tobytes())
        self.assertEqual(len(images), len(LANDMARKS + LOCAL))

    def test_visible_motion_and_night_lighting_survive_the_screen(self):
        for key in LANDMARKS + LOCAL:
            with self.subTest(key=key):
                day = monochrome(render(key))
                night = monochrome(render(key, night=True))
                self.assertNotEqual(day.tobytes(), night.tobytes())
                for dark, frame in ((False, day), (True, night)):
                    later = monochrome(render(key, t=2.75, night=dark))
                    self.assertGreater(ImageChops.logical_xor(frame, later).histogram()[255], 15)

    def test_cached_art_is_not_a_frame_or_a_reference_to_output_pixels(self):
        travel_art._plates.cache_clear()
        first = render('mumbai', kind='rain')
        expected = first.tobytes()
        first.paste(0, (0, 0, 400, 240))
        render('mumbai', t=198.75, traffic=False)
        self.assertEqual(render('mumbai', kind='rain').tobytes(), expected)
        self.assertEqual(travel_art._plates.cache_info().misses, 1)

    def test_city_seed_is_repeatable_and_changes_all_three_local_views(self):
        for key in LOCAL:
            with self.subTest(key=key):
                scene = render(key).tobytes()
                other = render(key.replace('Zürich', 'Bern')).tobytes()
                self.assertNotEqual(scene, other)
                travel_art._plates.cache_clear()
                self.assertEqual(scene, render(key.upper()).tobytes())
        self.assertIsNotNone(travel_art._plates.cache_info().maxsize)

    def test_traffic_and_wildlife_preferences_are_independent(self):
        for key in LANDMARKS + LOCAL:
            with self.subTest(key=key):
                quiet = render(key, traffic=False)
                if key != 'fuji':
                    self.assertNotEqual(quiet.tobytes(), render(key).tobytes())
                # At 9s the flock clears the foreground buildings.
                self.assertIsNotNone(ImageChops.difference(render(key, t=9),
                    render(key, t=9, wildlife=True)).getbbox())
                self.assertEqual(render(key, kind='storm', wildlife=True).tobytes(),
                                 render(key, kind='storm', wildlife=False).tobytes())


if __name__ == '__main__':
    unittest.main()
