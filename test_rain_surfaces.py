"""Offline checks of native-scale contacts; no app, network or display needed."""
from types import SimpleNamespace
from unittest import TestCase

from PIL import Image, ImageChops

from bridge_art import bridge, western_span
from rainfall import Drop, RainFrame
from rain_surfaces import draw, intercept


HEAVY = RainFrame(10., -.21, 1., (), 1.)
SIZE = (400,240)


def contacts(index, t, exposure=HEAVY, night=False, weather=None):
    im = Image.new('L', SIZE, 128)
    draw(im, index, t, weather, exposure, night)
    return im


class SurfaceTests(TestCase):
    def test_all_twenty_animate_replay_and_leave_room_for_type_and_arrivals(self):
        signatures = set()
        for index in range(20):
            with self.subTest(index=index):
                a = contacts(index, 3.14)
                b = contacts(index, 3.47)
                self.assertNotEqual(a, b)
                self.assertEqual(a, contacts(index, 3.14))
                self.assertNotEqual(a, contacts(index, 3.14, night=True))
                for im in (a, b):
                    self.assertEqual(im.crop((0,192,400,240)).getextrema(), (128,128))
                    changed = 400*240 - im.histogram()[128]
                    self.assertGreater(changed, 0)
                    self.assertLess(changed, 500)
                signatures.add(a.tobytes())
        self.assertEqual(len(signatures), 20)

    def test_rain_field_controls_density_without_replaying_primary_drops(self):
        drizzle = HEAVY._replace(rate=.15, wet=.1)
        for index in (0, 1, 5, 10, 11, 19):
            def count(frame):
                return sum(96000-contacts(index, t/5, frame).histogram()[128]
                           for t in range(12))
            self.assertGreater(count(HEAVY), count(drizzle))
            self.assertEqual(contacts(index,.51), contacts(index,.51,
                             HEAVY._replace(drops=(Drop(.1,130,2,True),))))
        self.assertNotEqual(contacts(5,.53), contacts(5,.53,HEAVY._replace(tilt=.45)))
        self.assertNotEqual(contacts(11,.53), contacts(11,.53,HEAVY._replace(wet=0)))

    def test_weather_only_and_inactive_cases(self):
        weather = SimpleNamespace(rain=None, code=65, wind=0, wet=1.)
        self.assertEqual(contacts(0,2,None,weather=weather), contacts(0,2,HEAVY._replace(tilt=0)))
        self.assertEqual(contacts(0,2,HEAVY._replace(rate=0),weather=weather).getextrema(), (128,128))
        self.assertEqual(contacts(20,2).getextrema(), (128,128))

    def test_cable_contacts_and_runoff_use_actual_bridge_geometry(self):
        # At t=0 the bead starts on the main cable. The subsequent frames
        # show it reaching a vertical hanger and then the roadway.
        for index, art, x0, hanger, deck in ((0,bridge,195,130,135),
                                           (6,lambda:western_span(False),215,161,129)):
            _, mask = art()
            im = contacts(index,0)
            top = next(y for y in range(20,116) if im.getpixel((x0,y)) == 255)
            self.assertTrue(mask.getpixel((x0,top)))
            self.assertEqual(contacts(index,1.21).getpixel((hanger,
                             108 if index == 0 else 103)), 255)
            self.assertNotEqual(contacts(index,1.82).getpixel((hanger,deck)), 128)
            # Spray from under the truss, not just the roadway above.
            x,y = (113,143) if index == 0 else (103,142)
            self.assertNotEqual(contacts(index,.13).getpixel((x,y)),128)

    def test_forest_restores_trunks_but_not_the_clearing_or_led_row(self):
        base = Image.new('1', SIZE, 0)
        base.putpixel((101,54),255)  # engraved highlight under a black rain tail
        original = base.copy()
        frame = ImageChops.invert(base)
        before = frame.copy()
        intercept(frame, 5, base)
        self.assertEqual(base, original)
        for xy in ((101,54), (327,85), (160,22)):
            self.assertEqual(frame.getpixel(xy),base.getpixel(xy))
        self.assertEqual(frame.getpixel((212,42)),255)
        self.assertEqual(frame.crop((0,160,400,240)),before.crop((0,160,400,240)))
        intercept(before,10,base)
        self.assertEqual(before, ImageChops.invert(base))

    def test_roof_cliff_lake_and_branch_placements(self):
        # Unrelated regions of the same artwork must stay untouched.
        for index, active, quiet in (
            (1, (45,76,339,125), (50,157,330,180)),
            (5, (125,35,292,112), (202,18,235,105)),
            (10, (135,166,282,188), (125,139,199,158)),
            (11, (63,74,136,128), (171,15,240,130)),
            (15, (166,35,259,57), (185,76,242,98)),
            (16, (10,178,386,192), (332,98,366,107)),
            (17, (145,132,265,172), (201,72,223,117)),
        ):
            im = Image.new('L', SIZE, 128)
            for tick in range(16):
                draw(im,index,tick/8,None,HEAVY,False)
            with self.subTest(index=index):
                self.assertNotEqual(im.crop(active).getextrema(), (128,128))
                self.assertEqual(im.crop(quiet).getextrema(), (128,128))
