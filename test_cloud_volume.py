"""Offline acceptance checks on the L compositor and its actual ink screen."""
from dataclasses import replace
from datetime import datetime
from unittest import TestCase
from unittest.mock import patch

from PIL import Image, ImageChops, ImageStat

import cloud_volume as clouds
import living_bay
import sky_time
from california import Options, SF, Weather
from travel import View
from weather_story import Passage


DAY = datetime(2026, 3, 3, 13, tzinfo=SF)
NIGHT = DAY.replace(hour=23)
WEATHER = Weather(62, 2, True, DAY, {}, wind=12)
BASE = Image.new('L', (400, 240), 145)


def sky(kind='partly', t=1, index=0, wind=1, story=None, period='afternoon',
        when=DAY, view=None, base=BASE):
    im = base.copy()
    clouds.sky(im, index, kind, period == 'night', t, when, period, wind, story, 0, view)
    return im


def foreground(index=0, t=1, kind='partly', weather=WEATHER, night=False,
               options=None, view=None, story=None):
    im = BASE.copy()
    clouds.foreground(im, index, kind, night, t, NIGHT if night else DAY,
                      'night' if night else 'afternoon', weather, options or Options(), story, view)
    return im


def ink(im):
    return living_bay.monochrome(im.point(living_bay.TONES))


def mean(im):
    return ImageStat.Stat(im).mean[0]


class CloudTests(TestCase):
    def test_depth_owns_occlusion_and_cloud_shadow_in_composed_frame(self):
        import bay_area_weather as app
        import sun_shadows
        from weather_atlas import Layers
        def render(code, depth):
            w=replace(WEATHER,code=code)
            return app.render(DAY.date(),0,w,minute=DAY.timetz(),phase=3,
                              options=Options(cloud_depth=depth,deep_fog=False,shadows=True),
                              layers=Layers(w,story=Passage(cloud=.5)))
        with patch.object(sky_time,'sky',wraps=sky_time.sky) as plate, \
             patch.object(sun_shadows,'draw',wraps=sun_shadows.draw) as light, \
             patch.object(sun_shadows,'_clouds',side_effect=AssertionError('duplicate shadow')), \
             patch.object(living_bay,'drift',side_effect=AssertionError('legacy cloud')):
            render(2,True)
            self.assertEqual(light.call_args.args[7],'sun')
            self.assertAlmostEqual(light.call_args.kwargs['cover'],.6)
            for code in (3,45,63,73,95):
                render(code,True)
                self.assertFalse(plate.call_args.args[6])
            self.assertEqual(light.call_count,1)

    def test_legacy_cloud_switch_retains_old_sky_and_shadow(self):
        import bay_area_weather as app
        import sun_shadows
        with patch.object(sky_time,'sky',wraps=sky_time.sky) as plate, \
             patch.object(sun_shadows,'_clouds',wraps=sun_shadows._clouds) as shadows, \
             patch.object(clouds,'sky',side_effect=AssertionError('unexpected depth pass')):
            for code in (2,3,45):
                app.render(DAY.date(),0,replace(WEATHER,code=code),minute=DAY.timetz(),
                           options=Options(cloud_depth=False,deep_fog=False,shadows=True))
                self.assertEqual(plate.call_args.args[6],code!=2)
            self.assertEqual(shadows.call_count,2)

    def test_clear_and_offline_keep_sky_catalog(self):
        for kind in ('moon', 'sun', 'unknown'):
            self.assertEqual(sky(kind), BASE)
            self.assertEqual(foreground(kind=kind), BASE)
        self.assertEqual(sky('storm', story=Passage(arriving=0)), BASE)
        self.assertEqual(sky('moon', story=Passage(wind_offset=200)), BASE)

    def test_one_bit_openings_and_depth(self):
        base = sky_time.sky(0, living_bay.CELESTIAL[0], DAY, None, None, 'afternoon', False, 1)
        levels = {}
        for kind in ('partly', 'cloud', 'rain', 'storm', 'snow', 'fog'):
            im = sky(kind, base=base)
            self.assertEqual(im.mode, 'L')
            self.assertEqual(im.crop((0, 145, 400, 240)), base.crop((0, 145, 400, 240)))
            panel = ink(im)
            self.assertEqual((panel.mode, len(panel.tobytes())), ('1', 12000))
            self.assertGreater(ImageChops.logical_xor(ink(base), panel).histogram()[255], 500)
            levels[kind] = panel.crop((0, 0, 400, 80)).histogram()[255]
        self.assertGreater(levels['partly'], levels['cloud'])
        self.assertGreater(levels['cloud'], levels['rain'])
        self.assertGreater(levels['rain'], levels['storm'])
        self.assertGreater(levels['snow'], levels['rain'])
        changes = ImageChops.difference(sky(), BASE).crop((0, 0, 400, 70))
        self.assertGreater(changes.histogram()[0], 4000)
        self.assertGreater(sum(changes.histogram()[36:]), 500)

    def test_continuous_at_wind_change_and_texture_seam(self):
        t = 100001.25
        for kind in ('partly', 'cloud', 'fog', 'storm'):
            self.assertEqual(sky(kind, t), sky(kind, t, wind=-1, story=Passage(wind_offset=2*t % 800)))
        a, b = sky(t=-.01), sky(t=.01)
        self.assertLess(mean(ImageChops.difference(a, b)), 1)
        self.assertNotEqual(a, b)
        held = sky(t=7)
        sky('storm', t=90)
        self.assertEqual(held, sky(t=7))
        self.assertNotEqual(ink(sky(t=1, wind=0)), ink(sky(t=12, wind=0)))

    def test_signed_transport_and_evolution_in_moving_frame(self):
        before = sky('cloud', t=0).crop((24, 0, 376, 70))
        for wind in (-1, 1):
            after = sky('cloud', t=2, wind=wind)
            def error(dx):
                return mean(ImageChops.difference(before, after.crop((24+dx, 0, 376+dx, 70))))
            self.assertGreater(error(14*wind), .5)  # more than a rigid pan
            self.assertLess(error(14*wind), .7*error(-14*wind))

    def test_approach_direction_arrival_and_clearing_arc(self):
        for kind in ('sun', 'storm'):
            levels = []
            for fraction in (0., .33, .67, 1.):
                story = Passage(cloud=fraction, arriving=fraction)
                levels.append(mean(sky(kind, story=story)))
            self.assertTrue(all(a > b for a, b in zip(levels, levels[1:])))
        for wind in (1, -1):
            im = sky('sun', wind=wind, t=0, story=Passage(cloud=.4))
            left, _, right, _ = ImageChops.difference(im, BASE).getbbox()
            self.assertLess(right if wind > 0 else 400-left, 340)
        a = sky('sun', story=Passage(cloud=.2, clearing=True, rainbow=.8))
        b = sky('sun', story=Passage(cloud=.2, clearing=True))
        self.assertGreater(mean(a), mean(b))
        self.assertIsNone(ImageChops.subtract(b, a).getbbox())

    def test_scatter_uses_lunar_position_and_travel_center(self):
        # Compare the very same cloud field, not two different timed skies.
        for view in (None, View('taj', 'Taj Mahal', 30, 31)):
            kw = dict(index=30 if view else 0, view=view, period='night')
            lit = sky('cloud', when=NIGHT, **kw)
            dark = sky('cloud', when=DAY, **kw)
            delta = ImageChops.subtract(lit, dark)
            self.assertGreater(delta.getextrema()[1], 35)
            self.assertIsNone(delta.crop((0, 0, 20, 240)).getbbox())
            self.assertIsNone(delta.crop((320, 0, 400, 240)).getbbox())
            if view:
                self.assertLess(delta.getbbox()[2], 265)

    def test_sun_shafts_and_cast_shadows_respect_landmarks(self):
        with patch.object(living_bay, 'cloud_plate', side_effect=AssertionError):
            shafts = sky().crop((0, 91, 400, 120))
            self.assertNotEqual(shafts, sky(period='morning').crop((0, 91, 400, 120)))
            self.assertGreater(ImageStat.Stat(shafts).stddev[0], 3)
            for i in (0, 3, 5, 10, 11, 19):
                a = foreground(i)
                self.assertNotEqual(a, foreground(i, t=8))
                box = ImageChops.difference(a, BASE).getbbox()
                self.assertGreaterEqual(box[1], 91)
                self.assertLessEqual(box[3], 175)
            self.assertEqual(foreground().getpixel((190, 99)), 145)
        self.assertEqual(foreground(night=True), BASE)
        self.assertEqual(foreground(options=Options(shadows=False)), BASE)
        self.assertEqual(foreground(options=Options(effects=False)), BASE)

    def test_ridge_height_motion_depth_and_switches(self):
        low = ImageChops.difference(foreground(0, kind='fog'), BASE)
        high = ImageChops.difference(foreground(2, kind='fog'), BASE)
        self.assertGreater(low.getbbox()[1], high.getbbox()[1]+35)
        self.assertNotEqual(high, ImageChops.difference(foreground(2, t=8, kind='fog'), BASE))
        self.assertNotEqual(foreground(11, weather=replace(WEATHER, fog=.7), kind='sun'), BASE)
        self.assertEqual(foreground(kind='fog', options=Options(deep_fog=False)), BASE)
        self.assertNotEqual(foreground(28, kind='fog', view=View('alps', 'Alps', 28, 30)), BASE)
