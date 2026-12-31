"""Offline checks on the Argentine plates, their motion and their overscan."""
import unittest
from datetime import datetime
from types import SimpleNamespace

from PIL import Image, ImageChops

import argentina_art as art
import argentina_life
import destinations
import panorama
import place_weather
import scene_choice
import soundscape
import travel
from auto_location import City
from california import Options, TRAVEL_COLLECTIONS, Weather
from wallpaper import font
from weather_effects import monochrome


def render(key, t=1.25, night=False, kind=None, tilt=0, sky=186, motion=True,
           wildlife=False, traffic=True):
    im = Image.new('L', (400, 240), sky)
    options = SimpleNamespace(motion=motion, wildlife=wildlife, traffic=traffic)
    art.draw(im, key, t, night, kind or ('moon' if night else 'sun'), options, tilt)
    return im


def changed(a, b):
    diff = ImageChops.logical_xor(monochrome(a), monochrome(b))
    return diff.crop((0, 0, 400, 215)).histogram()[255]


class ArgentinaTests(unittest.TestCase):
    def test_collection_is_registered_everywhere(self):
        self.assertIn('Argentina', TRAVEL_COLLECTIONS)
        self.assertEqual(travel.BOOKS['Argentina'], art.SCENES)
        self.assertEqual(tuple(key for key, _ in art.SCENES), art.KEYS)
        self.assertEqual(set(art.KEYS), argentina_life.SITES)
        moods = {key for keys in scene_choice.TRAVEL.values() for key in keys}
        for key in art.KEYS:
            self.assertEqual(destinations.SITES[key][0], 'AR')
            self.assertIn(key, soundscape._DEST)
            self.assertIn(key, moods)
        for group, keys in scene_choice.TRAVEL.items():
            self.assertTrue(set(keys) & set(art.KEYS), group)

    def test_accented_names_have_glyphs(self):
        face = font(20, 650)
        missing = bytes(face.getmask('\uffff'))
        for char in {c for _, name in art.SCENES for c in name if ord(c) > 127}:
            self.assertNotEqual(bytes(face.getmask(char)), missing, char)

    def test_local_landmarks_use_the_coordinates(self):
        for key in ('iguazu', 'bariloche', 'ushuaia', 'mendoza'):
            _, lat, lon, _ = destinations.SITES[key]
            station = City('Cerca', 'AR', lat+.05, lon-.05, destinations.station(key).zone)
            self.assertEqual(travel.collection('Local', station)[0].key, key)

    def test_distinct_panels_day_and_night(self):
        images = [monochrome(render(key, traffic=False)).crop((0, 40, 400, 175)) for key in art.KEYS]
        for i, frame in enumerate(images):
            self.assertGreater(changed(render(art.KEYS[i]), render(art.KEYS[i], night=True)), 1000)
            for other in images[:i]:
                self.assertGreater(ImageChops.logical_xor(frame, other).histogram()[255], 4500)

    def test_sky_and_overscan_at_full_tilt(self):
        for key in art.KEYS:
            for tilt in (-28, 0, 28):
                with self.subTest(key=key, tilt=tilt):
                    a, b = (render(key, kind='storm', tilt=tilt, sky=sky) for sky in (186, 23))
                    diff = ImageChops.difference(a, b)
                    self.assertEqual(diff.crop((0, 0, 400, 7)).getextrema(), (163, 163))
                    self.assertGreater(diff.histogram()[163], 400*30)
                    self.assertIsNone(diff.crop((0, 180, 400, 240)).getbbox())
                    self.assertEqual(a, render(key, kind='storm', tilt=tilt*3 if tilt else 0))

    def test_motion_and_independent_switches(self):
        for key in art.KEYS:
            with self.subTest(key=key):
                for night in (False, True):
                    a, b = (render(key, t, night, traffic=False) for t in (1.25, 3.5))
                    self.assertGreater(changed(a, b), 30)
                    a, b = (render(key, t, night, motion=False, wildlife=True) for t in (1.25, 51))
                    self.assertEqual(a, b)
                plain = render(key, traffic=False)
                self.assertGreater(changed(plain, render(key)), 50)
                self.assertGreater(changed(plain, render(key, traffic=False, wildlife=True)), 0)
                for kind in ('rain', 'storm', 'fog', 'snow'):
                    wet = render(key, kind=kind, traffic=False)
                    self.assertGreater(changed(plain, wet), 25)
                    if kind in ('rain', 'storm'):
                        self.assertEqual(wet, render(key, kind=kind, traffic=False, wildlife=True))

    def test_every_moment_of_the_long_cycles_draws(self):
        # Fluke-up and blow, the falling serac, and traffic across the frame.
        for key in ('valdes', 'peritomoreno', 'cardones', 'obelisco'):
            frames = [render(key, t/2) for t in range(0, 60)]
            for a, b in zip(frames, frames[1:]):
                self.assertNotEqual(a, b)

    def test_wings_continue_the_same_engraving(self):
        for key in art.KEYS:
            for night in (False, True):
                wide = art._panorama(key, night)
                self.assertEqual([im.size for im in wide], [(art.WIDTH, 240)]*2)
                (back, _), (front, _) = art._plates(key, night)
                for right in (False, True):
                    plates = art.wing(key, right, night)
                    size = (panorama.WING+panorama.JOIN, 240)
                    self.assertEqual({im.size for im in plates}, {size})
                    for native, ink in ((back, plates[0]), (front, plates[2])):
                        if right:
                            ink = ink.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                            a, b = native.crop((378, 0, 400, 240)), ink.crop((0, 0, 22, 240))
                        else:
                            a, b = native.crop((0, 0, 22, 240)), ink.crop((144, 0, 166, 240))
                        self.assertEqual(a.tobytes(), b.tobytes(), (key, right, night))

    def test_world_context_mirrors_boxes_and_arcs(self):
        images = []
        for flip in (False, True):
            im = Image.new('L', (166, 60))
            d = art.World(art.ImageDraw.Draw(im), 165 if flip else 0, flip)
            d.rectangle((10, 5, 30, 20), 90)
            d.arc((50, 5, 90, 45), 20, 110, 255, 3)
            d.line((100, 7, 140, 30), 200)
            images.append(im)
        mirrored = images[1].transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        diff = ImageChops.difference(images[0], mirrored).histogram()
        self.assertLess(sum(diff[1:]), 40)

    def test_local_weather_accents(self):
        now = datetime(2026, 11, 8, 15)
        cases = {'mendoza': dict(wind=30), 'cardones': dict(wind=-30), 'ischigualasto': dict(wind=30),
                 'aconcagua': dict(wind=30), 'ushuaia': dict(wind=30), 'valdes': dict(wind=30),
                 'obelisco': {}, 'colon': {}}
        for key, values in cases.items():
            with self.subTest(key=key):
                a = render(key)
                b = a.copy()
                weather = Weather(60, 0, True, now, {}, **values)
                place_weather.draw(b, key, now, 1.25, False, 'sun', weather, Options())
                self.assertGreater(changed(a, b), 40)
        for key in ('ibera', 'puertomadero', 'lanin', 'bariloche'):
            a = render(key, kind='fog')
            b = a.copy()
            place_weather.draw(b, key, now, 1.25, False, 'fog', Weather(60, 45, True, now, {}), Options())
            self.assertGreater(changed(a, b), 40)


if __name__ == '__main__':
    unittest.main()
