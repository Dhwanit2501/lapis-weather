"""The nocturnal pass runs in luminance, but the details must survive 1-bit ink."""
from dataclasses import replace
from datetime import datetime
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops

import celestial
from california import Options, SF, Weather
from living_bay import TONES
import night_life as nl
from weather_effects import monochrome


EVENING = datetime(2026, 7, 2, 21, 30, tzinfo=SF)
FULL = datetime(2026, 12, 23, 23, 40, tzinfo=SF)
PERSEIDS = datetime(2026, 8, 13, 4, 30, tzinfo=SF)
QUIET = Options(traffic=False, wildlife=False)
WARM = Weather(65, 0, False, EVENING, {}, speed=3)


def frame(index, t, when=EVENING, *, options=QUIET, kind='moon', weather=None,
          station=0, tone=0):
    im = Image.new('L', (400, 240), tone)
    nl.draw(im, index, t, when, weather, kind, options, station)
    return im


def screen(im):
    return monochrome(im.point(TONES))


class NightLifeTests(unittest.TestCase):
    def test_window_occupancy_and_early_kitchens(self):
        for index in (0, 1, 6, 7, 8, 9, 14, 15, 16, 18, 19):
            with self.subTest(index=index):
                lit = [screen(frame(index, 12, FULL.replace(hour=h), kind='cloud')).histogram()[255]
                       for h in (20, 2, 6)]
                self.assertGreater(lit[0], lit[1])
                self.assertGreater(lit[2], lit[1])

    def test_windows_share_sashes_but_do_not_repaint_the_building(self):
        a = frame(1, 0, tone=91)
        b = frame(1, 60, tone=91)
        self.assertNotEqual(screen(a).tobytes(), screen(b).tobytes())
        mask, rooms = nl._rooms(1)
        changed = ImageChops.difference(a, Image.new('L', a.size, 91))
        self.assertIsNone(ImageChops.subtract(changed, mask).getbbox())
        self.assertTrue(any(len(group) > 30 for group, *_ in rooms))
        for group, *_ in rooms:
            self.assertEqual(1, len({a.getpixel(p) for p in group}))
        # A static opening should not leave ghost outlines of moving objects.
        self.assertGreater(nl._rooms(18)[0].getbbox()[1], 85)  # balloon
        self.assertLess(nl._rooms(14)[0].getbbox()[3], 150)    # waves

    def test_air_lights_travel_behind_towers_and_respect_traffic(self):
        flying = replace(QUIET, traffic=True)
        def lights(t, **kwargs):
            return frame(6, t, options=flying, **kwargs).crop((0, 0, 400, 70))
        a, b = lights(18), lights(25)
        self.assertGreater(screen(b).getbbox()[0], screen(a).getbbox()[0])
        self.assertIsNone(frame(6, 18).crop((0, 0, 400, 70)).getbbox())
        self.assertIsNone(lights(18, kind='storm').getbbox())
        self.assertIsNone(lights(18, weather=replace(WARM, visibility=1200)).getbbox())
        self.assertIsNone(lights(18, when=EVENING.replace(hour=2)).getbbox())
        tower = nl._cover(6).crop((0, 0, 400, 70))
        self.assertIsNone(ImageChops.multiply(lights(30), tower).getbbox())

    def test_moon_paths_stay_in_water_and_move_after_screening(self):
        for index, top in nl._WATER.items():
            with self.subTest(index=index):
                a, b = frame(index, 12, FULL), frame(index, 12.5, FULL)
                box = (0, top, 400, 240)
                path = screen(a.crop(box))
                self.assertIsNotNone(path.getbbox())
                self.assertNotEqual(path.tobytes(), screen(b.crop(box)).tobytes())
                self.assertIsNone(ImageChops.multiply(a.crop(box), nl._cover(index).crop(box)).getbbox())

    def test_moon_phase_obstruction_weather_and_switch(self):
        self.assertIsNone(frame(10, 12, EVENING).getbbox())  # moon below horizon
        self.assertIsNone(frame(10, 12, FULL, kind='fog').getbbox())
        self.assertIsNone(frame(10, 12, FULL, weather=replace(WARM, fog=.8)).getbbox())
        self.assertIsNone(frame(10, 12, FULL, options=replace(QUIET, effects=False)).getbbox())
        sky = celestial.ephemeris(int(FULL.timestamp()//60))
        with patch('celestial.ephemeris', return_value=sky._replace(lit=.01)) as ephemeris:
            self.assertIsNone(frame(10, 12, FULL, station=10).getbbox())
            ephemeris.assert_called_once_with(int(FULL.timestamp()//60), 10)

    def test_fireflies_only_in_calm_warm_summer_evenings(self):
        wildlife = replace(QUIET, wildlife=True)
        def fireflies(t=101, when=EVENING, weather=WARM, **options):
            return screen(frame(5, t, when, weather=weather, options=replace(wildlife, **options)))
        lit = fireflies()
        self.assertGreater(lit.getbbox()[1], 110)
        self.assertNotEqual(lit.tobytes(), fireflies(102).tobytes())
        self.assertIsNone(fireflies(0).getbbox())
        self.assertIsNone(fireflies(when=FULL).getbbox())
        self.assertIsNone(fireflies(weather=replace(WARM, temperature=40)).getbbox())
        self.assertIsNone(fireflies(weather=replace(WARM, speed=30)).getbbox())
        self.assertIsNone(fireflies(wildlife=False).getbbox())
        self.assertIsNone(fireflies(seasonal=False).getbbox())

    def test_rare_shower_burst_is_tied_to_the_local_radiant(self):
        a = screen(frame(3, 38, PERSEIDS))
        self.assertGreater(a.histogram()[255], 5)
        self.assertLess(a.getbbox()[3], 82)
        self.assertNotEqual(a.tobytes(), screen(frame(3, 38.2, PERSEIDS)).tobytes())
        self.assertIsNone(frame(3, 42, PERSEIDS).getbbox())
        self.assertIsNone(frame(3, 38, EVENING).getbbox())
        self.assertIsNone(frame(3, 38, PERSEIDS, kind='cloud').getbbox())
        self.assertIsNone(frame(3, 38, PERSEIDS, options=replace(QUIET, seasonal=False)).getbbox())

    def test_first_flight_at_dawn_but_not_evening_or_midnight(self):
        def birds(when, wildlife=True):
            opts = replace(QUIET, wildlife=wildlife)
            im = frame(3, 26, when, options=opts, tone=180)
            return ImageChops.difference(im, Image.new('L', im.size, 180)).getbbox()
        dawn = PERSEIDS.replace(hour=5, minute=45)
        self.assertIsNotNone(birds(dawn))
        self.assertIsNone(birds(dawn, False))
        self.assertIsNone(birds(EVENING))
        self.assertIsNone(birds(PERSEIDS))

    def test_daytime_noop_and_deterministic_resume(self):
        self.assertIsNone(frame(9, 12, FULL.replace(hour=12)).getbbox())
        for index in range(20):
            with self.subTest(index=index):
                a = frame(index, 12.34, FULL, options=Options())
                frame(index, 987654.321, EVENING, options=Options())
                b = frame(index, 12.34, FULL, options=Options())
                self.assertEqual(a.tobytes(), b.tobytes())
        for cache in (nl._slot, nl._rooms, nl._window_layer, nl._cover):
            self.assertLessEqual(cache.cache_info().currsize, cache.cache_info().maxsize)


if __name__ == '__main__':
    unittest.main()
